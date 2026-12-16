"""Verilen katalog konumları için SigLIP2 görsel vektörlerini hesaplar (PyTorch, FAISS yok).

Kullanım:  .venv/bin/python eval/embed_siglip2.py eval/cache/needed_n200_seed42.json
Çıktı:     eval/cache/siglip2_base.npz  (positions, vectors)  - kaldığı yerden devam eder.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from transformers import AutoModel, AutoProcessor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import CATALOG_PATH, catalog_image_path  # noqa: E402

MODEL_NAME = "google/siglip2-base-patch16-224"
CACHE = ROOT / "eval" / "cache" / "siglip2_base.npz"
BATCH = 32


def main():
    needed = json.loads(Path(sys.argv[1]).read_text())
    with open(CATALOG_PATH, encoding="utf-8", newline="") as f:
        products = list(csv.DictReader(f))

    done = {}
    if CACHE.is_file():
        data = np.load(CACHE)
        done = dict(zip(data["positions"].tolist(), data["vectors"]))
    todo = [p for p in needed if p not in done]
    print(f"{len(needed)} gerekli, {len(done)} hazır, {len(todo)} hesaplanacak", flush=True)

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = AutoModel.from_pretrained(MODEL_NAME).to(device).eval()
    processor = AutoProcessor.from_pretrained(MODEL_NAME)

    for start in range(0, len(todo), BATCH):
        chunk = todo[start:start + BATCH]
        images, usable = [], []
        for position in chunk:
            try:
                with Image.open(catalog_image_path(products[position]["image_path"])) as image:
                    images.append(image.convert("RGB"))
                usable.append(position)
            except OSError:  # katalogda olup diskte bulunmayan / okunamayan görsel
                print("  atlandı:", products[position]["image_path"], flush=True)
        if not images:
            continue
        chunk = usable
        with torch.inference_mode():
            inputs = processor(images=images, return_tensors="pt").to(device)
            features = model.get_image_features(**inputs)
            if not torch.is_tensor(features):  # transformers 5.x çıktı nesnesi döndürür
                features = features.pooler_output
            features = torch.nn.functional.normalize(features, dim=-1).cpu().numpy().astype(np.float32)
        done.update(zip(chunk, features))
        if (start // BATCH) % 20 == 19 or start + BATCH >= len(todo):
            positions = np.array(sorted(done), dtype=np.int64)
            np.savez(CACHE, positions=positions, vectors=np.stack([done[p] for p in positions]))
            print(f"  {len(done)}/{len(needed)}", flush=True)


if __name__ == "__main__":
    main()
