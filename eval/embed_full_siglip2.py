"""Tüm katalog için SigLIP2 görsel vektörleri (PyTorch; FAISS yok). Kesilirse kaldığı yerden sürer.

Çıktı: data/embeddings/siglip2/parts/part_XXXXXX.npz + manifest.json
Ön işleme eval/embed_siglip2.py ile aynıdır (RGB, EXIF döndürme yok); eval/cache/siglip2_base.npz
içindeki vektörler yeniden hesaplanmaz. Diskte bulunmayan görseller atlanır ve parçaya yazılır.
"""
import csv
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import torch
from PIL import Image
from transformers import AutoModel, AutoProcessor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import CATALOG_PATH, SHARED_EMBEDDINGS, catalog_image_path  # noqa: E402

MODEL_NAME = "google/siglip2-base-patch16-224"
OUT = SHARED_EMBEDDINGS / "siglip2"
PARTS = OUT / "parts"
PART_SIZE = 1000
BATCH = 32
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"


def load_model():
    model = AutoModel.from_pretrained(MODEL_NAME, local_files_only=True).to(DEVICE).eval()
    return model, AutoProcessor.from_pretrained(MODEL_NAME, local_files_only=True)


def load_image(path):
    try:
        with Image.open(path) as image:
            return image.convert("RGB")
    except FileNotFoundError:
        return None


def embed(model, processor, images):
    with torch.inference_mode():
        features = model.get_image_features(**processor(images=images, return_tensors="pt").to(DEVICE))
        if not torch.is_tensor(features):
            features = features.pooler_output
        return torch.nn.functional.normalize(features, dim=-1).cpu().numpy().astype(np.float32)


def main():
    products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
    revision = Path.home() / ".cache/huggingface/hub/models--google--siglip2-base-patch16-224/refs/main"
    identity = {
        "model": MODEL_NAME, "revision": revision.read_text().strip(), "part_size": PART_SIZE,
        "catalog_rows": len(products), "catalog_sha256": hashlib.sha256(CATALOG_PATH.read_bytes()).hexdigest(),
    }
    PARTS.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / "manifest.json"
    if manifest_path.is_file():
        old = json.loads(manifest_path.read_text())
        changed = {k for k in identity if old.get(k) != identity[k]}
        if changed:
            raise SystemExit(f"Önceki parçalar farklı girdiyle üretilmiş: {changed}. Devam edilmedi.")
    else:
        manifest_path.write_text(json.dumps(identity, indent=2))
    data = np.load(ROOT / "eval" / "cache" / "siglip2_base.npz")
    cache = dict(zip(data["positions"].tolist(), data["vectors"]))

    model, processor = load_model()
    written, started = 0, time.time()
    with ThreadPoolExecutor(6) as pool:
        for start in range(0, len(products), PART_SIZE):
            part = PARTS / f"part_{start:06d}.npz"
            if part.is_file():
                continue
            span = range(start, min(start + PART_SIZE, len(products)))
            vectors = {p: cache[p] for p in span if p in cache}
            todo = [p for p in span if p not in cache]
            missing = []
            for i in range(0, len(todo), BATCH):
                chunk = todo[i:i + BATCH]
                images = list(pool.map(load_image, [catalog_image_path(products[p]["image_path"]) for p in chunk]))
                missing += [p for p, image in zip(chunk, images) if image is None]
                usable = [(p, image) for p, image in zip(chunk, images) if image is not None]
                if usable:
                    vectors.update(zip([p for p, _ in usable], embed(model, processor, [im for _, im in usable])))
            keys = sorted(vectors)
            tmp = part.with_suffix(".tmp.npz")
            np.savez(tmp, positions=np.array(keys, dtype=np.int64), vectors=np.stack([vectors[p] for p in keys]),
                     missing=np.array(missing, dtype=np.int64))
            os.replace(tmp, part)
            written += 1
            print(f"{part.name}: {len(keys)} vektör, {len(missing)} eksik, toplam {time.time() - started:.0f} sn", flush=True)

    total = (len(products) + PART_SIZE - 1) // PART_SIZE
    have = len(list(PARTS.glob("part_??????.npz")))
    print(f"{'BİTTİ' if have == total else 'YARIM'}: {have}/{total} parça, bu çalıştırmada {written}, {time.time() - started:.0f} sn")


if __name__ == "__main__":
    main()
