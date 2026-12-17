"""Marqo-FashionSigLIP ile tam katalog vektörlemesi (yalnız deney; FAISS yok).

Çalıştırma: PYTHONPATH=eval/cache/marqo_deps .venv/bin/python eval/embed_full_marqo.py
Satır sırası FashionCLIP kataloğuyla aynıdır (102.612 görsel). 1.000'lik parçalar; kaldığı yerden sürer.
Alt katalog vektörleri (eval/cache/marqo_subcatalog.npz, aynı ön işleme) yeniden hesaplanmaz.
"""
import csv
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import open_clip
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
EMB = ROOT / "data" / "embeddings"
OUT = EMB / "marqo_fashionsiglip"
CATALOG = EMB / "fashionclip" / "catalog.csv"
PART, BATCH = 1000, 32
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"


def main():
    products = list(csv.DictReader(open(CATALOG, encoding="utf-8", newline="")))
    model_dir = Path((ROOT / "eval/cache/marqo_path.txt").read_text())
    identity = {"model": "Marqo/marqo-fashionSigLIP", "revision": model_dir.name, "part_size": PART,
                "catalog_rows": len(products), "catalog_sha256": hashlib.sha256(CATALOG.read_bytes()).hexdigest()}
    (OUT / "parts").mkdir(parents=True, exist_ok=True)
    manifest = OUT / "manifest.json"
    if manifest.is_file():
        old = json.loads(manifest.read_text())
        if any(old.get(k) != v for k, v in identity.items()):
            raise SystemExit("Önceki parçalar farklı girdiyle üretilmiş. Devam edilmedi.")
    else:
        manifest.write_text(json.dumps(identity, indent=2))

    full = list(csv.DictReader(open(EMB / "full_catalog.csv", encoding="utf-8", newline="")))
    data = np.load(ROOT / "eval/cache/marqo_subcatalog.npz")
    cache = {full[p]["image_path"]: v for p, v in zip(data["positions"].tolist(), data["vectors"])}

    model, _, preprocess = open_clip.create_model_and_transforms("local-dir:" + str(model_dir))
    model.to(DEVICE).eval()

    def load(row):
        with Image.open(ROOT / products[row]["image_path"]) as image:
            return row, preprocess(image.convert("RGB"))

    start, computed = time.time(), 0
    with ThreadPoolExecutor(6) as pool:
        for first in range(0, len(products), PART):
            part = OUT / "parts" / f"part_{first:06d}.npz"
            if part.is_file():
                continue
            rows = range(first, min(first + PART, len(products)))
            vectors = {r: cache[products[r]["image_path"]] for r in rows if products[r]["image_path"] in cache}
            todo = [r for r in rows if r not in vectors]
            for i in range(0, len(todo), BATCH):
                batch = list(pool.map(load, todo[i:i + BATCH]))
                with torch.inference_mode():
                    features = model.encode_image(torch.stack([t for _, t in batch]).to(DEVICE), normalize=True)
                vectors.update(zip((r for r, _ in batch), features.cpu().numpy().astype(np.float32)))
            computed += len(todo)
            tmp = part.with_suffix(".tmp.npz")
            np.savez(tmp, vectors=np.stack([vectors[r] for r in rows]))
            tmp.replace(part)
            print(f"{part.name}: toplam {computed} yeni vektör, {time.time() - start:.0f} sn", flush=True)
    print(f"BİTTİ: {computed} yeni vektör, {time.time() - start:.0f} sn")


if __name__ == "__main__":
    main()
