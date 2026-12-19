"""Alt katalog (eval/cache/subcatalog_seed7.json) için FashionCLIP görsel vektörleri (PyTorch, FAISS yok).

Model yalnızca yerel Hugging Face önbelleğinden yüklenir. Yeni dosya: eval/cache/fashionclip_subcatalog.npz
Ön işleme ve projeksiyon yolu eval/compare_rerank.py ve src/encode_query.py ile aynıdır.
"""
import csv
import json
import os
import sys
import time
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import torch
from PIL import Image, ImageOps
from transformers import CLIPModel, CLIPProcessor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import CATALOG_PATH, catalog_image_path  # noqa: E402

MODEL_NAME = "patrickjohncyh/fashion-clip"
OUTPUT = ROOT / "eval" / "cache" / "fashionclip_subcatalog.npz"
BATCH = 32


def main():
    started = time.time()
    positions = json.loads((ROOT / "eval" / "cache" / "subcatalog_seed7.json").read_text())
    products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = CLIPModel.from_pretrained(MODEL_NAME, local_files_only=True).to(device).eval()
    processor = CLIPProcessor.from_pretrained(MODEL_NAME, local_files_only=True)

    done = {}
    for start in range(0, len(positions), BATCH):
        images, usable = [], []
        for position in positions[start:start + BATCH]:
            try:
                with Image.open(catalog_image_path(products[position]["image_path"])) as image:
                    images.append(ImageOps.exif_transpose(image).convert("RGB"))
                usable.append(position)
            except OSError:
                print("atlandı:", products[position]["image_path"], flush=True)
        if not images:
            continue
        with torch.inference_mode():
            pixel = processor(images=images, return_tensors="pt")["pixel_values"].to(device)
            features = model.visual_projection(model.vision_model(pixel_values=pixel).pooler_output)
            features = torch.nn.functional.normalize(features, dim=-1).cpu().numpy().astype(np.float32)
        done.update(zip(usable, features))
        if (start // BATCH) % 100 == 99:
            print(f"{len(done)}/{len(positions)}  {time.time() - started:.0f} sn", flush=True)

    keys = np.array(sorted(done), dtype=np.int64)
    np.savez(OUTPUT, positions=keys, vectors=np.stack([done[p] for p in keys]))
    print(f"BİTTİ: {len(done)} vektör, boyut {features.shape[1]}, cihaz {device}, toplam {time.time() - started:.0f} sn")


if __name__ == "__main__":
    main()
