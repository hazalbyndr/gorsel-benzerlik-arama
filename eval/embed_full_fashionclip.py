"""Tüm katalog için FashionCLIP görsel vektörleri (PyTorch; FAISS yok). Kesilirse kaldığı yerden sürer.

Çıktı: data/embeddings/fashionclip/parts/part_XXXXXX.npz (katalog konumları + vektörler) ve manifest.json
Her parça önce geçici dosyaya yazılıp sonra adlandırılır; yarım dosya "tamamlandı" sayılmaz.
Diskte bulunmayan görseller atlanır ve manifest'e yazılır. Başka her hata işlemi durdurur.
eval/cache/fashionclip_subcatalog.npz içindeki (aynı ön işlemeyle üretilmiş) vektörler yeniden hesaplanmaz.

Çalıştırma: .venv/bin/python eval/embed_full_fashionclip.py [--max-parts N]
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
from PIL import Image, ImageOps
from transformers import CLIPModel, CLIPProcessor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import CATALOG_PATH, SHARED_EMBEDDINGS, catalog_image_path  # noqa: E402

MODEL_NAME = "patrickjohncyh/fashion-clip"
OUT = SHARED_EMBEDDINGS / "fashionclip"
PARTS = OUT / "parts"
PART_SIZE = 1000
BATCH = 32
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"


def load_model():
    model = CLIPModel.from_pretrained(MODEL_NAME, local_files_only=True).to(DEVICE).eval()
    return model, CLIPProcessor.from_pretrained(MODEL_NAME, local_files_only=True)


def load_image(path):
    try:
        with Image.open(path) as image:
            return ImageOps.exif_transpose(image).convert("RGB")
    except FileNotFoundError:
        return None


def embed(model, processor, images):
    with torch.inference_mode():
        pixel = processor(images=images, return_tensors="pt")["pixel_values"].to(DEVICE)
        features = model.visual_projection(model.vision_model(pixel_values=pixel).pooler_output)
        return torch.nn.functional.normalize(features, dim=-1).cpu().numpy().astype(np.float32)


def save_atomic(path, **arrays):
    tmp = path.with_suffix(".tmp.npz")
    np.savez(tmp, **arrays)
    os.replace(tmp, path)


def main():
    limit = int(sys.argv[sys.argv.index("--max-parts") + 1]) if "--max-parts" in sys.argv else None
    products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
    revision = Path.home() / ".cache/huggingface/hub/models--patrickjohncyh--fashion-clip/refs/main"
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

    cache_path = ROOT / "eval" / "cache" / "fashionclip_subcatalog.npz"
    cache = {}
    if cache_path.is_file():
        data = np.load(cache_path)
        cache = dict(zip(data["positions"].tolist(), data["vectors"]))

    model = processor = None
    written, started = 0, time.time()
    with ThreadPoolExecutor(6) as pool:
        for start in range(0, len(products), PART_SIZE):
            part = PARTS / f"part_{start:06d}.npz"
            if part.is_file():
                continue
            if limit is not None and written >= limit:
                break
            if model is None:
                model, processor = load_model()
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
            save_atomic(part, positions=np.array(keys, dtype=np.int64), vectors=np.stack([vectors[p] for p in keys]),
                        missing=np.array(missing, dtype=np.int64), from_cache=np.array(len(span) - len(todo)))
            written += 1
            print(f"{part.name}: {len(keys)} vektör, {len(missing)} eksik, toplam {time.time() - started:.0f} sn", flush=True)

    total = (len(products) + PART_SIZE - 1) // PART_SIZE
    have = len(list(PARTS.glob("part_??????.npz")))
    print(f"{'BİTTİ' if have == total else 'YARIM'}: {have}/{total} parça, bu çalıştırmada {written}, {time.time() - started:.0f} sn")


if __name__ == "__main__":
    main()
