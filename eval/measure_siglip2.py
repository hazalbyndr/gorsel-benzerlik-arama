"""SigLIP2 canlı yeniden sıralama maliyeti: model yükleme, 1 sorgu + N aday görselini kodlama süresi.

Tek başına çalıştırılır (PyTorch). Bellek tepe değeri için /usr/bin/time -l ile sarmalanır.
Kullanım: .venv/bin/python eval/measure_siglip2.py [mps|cpu] [aday_sayisi]
"""
import csv
import json
import sys
import time
from pathlib import Path

import torch
from PIL import Image
from transformers import AutoModel, AutoProcessor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import CATALOG_PATH, catalog_image_path  # noqa: E402

device = sys.argv[1] if len(sys.argv) > 1 else "mps"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 100
paths = []
with open(CATALOG_PATH, encoding="utf-8", newline="") as f:
    for i, row in enumerate(csv.DictReader(f)):
        if i % 500 == 0:
            paths.append(catalog_image_path(row["image_path"]))
        if len(paths) == n + 1:
            break

t = time.time()
model = AutoModel.from_pretrained("google/siglip2-base-patch16-224").to(device).eval()
processor = AutoProcessor.from_pretrained("google/siglip2-base-patch16-224")
load = time.time() - t

images = [Image.open(p).convert("RGB") for p in paths]
with torch.inference_mode():  # ısınma
    model.get_image_features(**processor(images=images[:2], return_tensors="pt").to(device))
t = time.time()
with torch.inference_mode():
    for start in range(0, len(images), 32):
        inputs = processor(images=images[start:start + 32], return_tensors="pt").to(device)
        features = model.get_image_features(**inputs)
        if not torch.is_tensor(features):
            features = features.pooler_output
        features.cpu()
encode = time.time() - t
print(json.dumps({"cihaz": device, "gorsel": len(images), "model_yukleme_sn": round(load, 2),
                  "kodlama_sn": round(encode, 2), "gorsel_basina_ms": round(1000 * encode / len(images), 1)}))
