"""Doğrulama için bağımsız vektörler (PyTorch; FAISS yok): rastgele 200 katalog görseli önbellek
kullanılmadan yeniden vektörlenir; 36 gerçek fotoğraf kırpığı iki modelle vektörlenir."""
import csv
import json
import random

import numpy as np

from embed_full_fashionclip import (CATALOG_PATH, DEVICE, MODEL_NAME, ROOT, CLIPModel, CLIPProcessor,
                                    catalog_image_path, embed, load_image)

products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
sample = [p for p in random.Random(5).sample(range(len(products)), 205)
          if catalog_image_path(products[p]["image_path"]).is_file()][:200]
jobs = json.loads((ROOT / "eval" / "cache" / "real" / "candidates.json").read_text())
out = {"sample": np.array(sample), "jobs": np.array([j["id"] for j in jobs])}
for key, name in (("fc", MODEL_NAME), ("clip", "openai/clip-vit-base-patch32")):
    model = CLIPModel.from_pretrained(name, local_files_only=True).to(DEVICE).eval()
    processor = CLIPProcessor.from_pretrained(name, local_files_only=True)
    if key == "fc":
        out["sample_vectors"] = np.concatenate(
            [embed(model, processor, [load_image(catalog_image_path(products[p]["image_path"])) for p in sample[i:i + 32]])
             for i in range(0, len(sample), 32)])
    out[f"crops_{key}"] = embed(model, processor, [load_image(j["crop"]) for j in jobs])
np.savez(ROOT / "eval" / "cache" / "fashionclip_check.npz", **out)
print("hazır:", len(sample), "örnek,", len(jobs), "kırpık")
