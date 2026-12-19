"""Gerçek fotoğraf testinin SigLIP2 aşaması (PyTorch, FAISS yok).

Girdi: eval/cache/real/candidates.json  [{"id":..., "crop": yol, "candidates": [katalog konumları]}]
Çıktı: eval/cache/real/siglip_ranked.json  {"id": [konumlar, SigLIP2 kosinüsüne göre azalan]}
"""
import csv
import json
import sys
from pathlib import Path

import torch
from PIL import Image
from transformers import AutoModel, AutoProcessor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import CATALOG_PATH, catalog_image_path  # noqa: E402

REAL = ROOT / "eval" / "cache" / "real"
device = "mps" if torch.backends.mps.is_available() else "cpu"
model = AutoModel.from_pretrained("google/siglip2-base-patch16-224").to(device).eval()
processor = AutoProcessor.from_pretrained("google/siglip2-base-patch16-224")
products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
cache = {}


def embed(images):
    out = []
    for start in range(0, len(images), 32):
        with torch.inference_mode():
            inputs = processor(images=images[start:start + 32], return_tensors="pt").to(device)
            features = model.get_image_features(**inputs)
            if not torch.is_tensor(features):
                features = features.pooler_output
            out.append(torch.nn.functional.normalize(features, dim=-1).cpu())
    return torch.cat(out)


ranked = {}
for item in json.loads((REAL / "candidates.json").read_text()):
    query = embed([Image.open(item["crop"]).convert("RGB")])[0]
    todo = [p for p in item["candidates"] if p not in cache]
    if todo:
        vectors = embed([Image.open(catalog_image_path(products[p]["image_path"])).convert("RGB") for p in todo])
        cache.update(zip(todo, vectors))
    scores = {p: float(query @ cache[p]) for p in item["candidates"]}
    ranked[item["id"]] = sorted(scores, key=scores.get, reverse=True)
    print("tamam:", item["id"], flush=True)
(REAL / "siglip_ranked.json").write_text(json.dumps(ranked))
