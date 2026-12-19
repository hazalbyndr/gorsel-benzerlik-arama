"""Geçici test arayüzü, 3. adım (PyTorch, FAISS YOK): sorgu + 100 adayı SigLIP2 ve FashionCLIP ile yeniden sıralar.

Kullanım: compare_rerank.py <sorgu_gorseli> <adaylar.json> <cikti.json>
 - Modeller yalnızca yerel Hugging Face önbelleğinden yüklenir (indirme yapılmaz).
 - Aday vektörleri yeni önbellek dosyalarına yazılır: eval/cache/ui/{siglip2,fashionclip}.npz
   Mevcut deney önbelleği eval/cache/siglip2_base.npz yalnızca OKUNUR, değiştirilmez.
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
from transformers import AutoModel, AutoProcessor, CLIPModel, CLIPProcessor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import CATALOG_PATH, catalog_image_path  # noqa: E402

UI_CACHE = ROOT / "eval" / "cache" / "ui"
READONLY_SIGLIP = ROOT / "eval" / "cache" / "siglip2_base.npz"
device = "mps" if torch.backends.mps.is_available() else "cpu"
products = None


def load_cache(path):
    if not path.is_file():
        return {}
    data = np.load(path)
    return dict(zip(data["positions"].tolist(), data["vectors"]))


def save_cache(path, cache):
    positions = np.array(sorted(cache), dtype=np.int64)
    np.savez(path, positions=positions, vectors=np.stack([cache[p] for p in positions]))


def image_at(position):
    with Image.open(catalog_image_path(products[position]["image_path"])) as image:
        return ImageOps.exif_transpose(image).convert("RGB")


class SigLip2:
    name = "siglip2"

    def __init__(self):
        self.model = AutoModel.from_pretrained("google/siglip2-base-patch16-224", local_files_only=True).to(device).eval()
        self.processor = AutoProcessor.from_pretrained("google/siglip2-base-patch16-224", local_files_only=True)

    def embed(self, images):
        out = []
        for start in range(0, len(images), 32):
            with torch.inference_mode():
                inputs = self.processor(images=images[start:start + 32], return_tensors="pt").to(device)
                features = self.model.get_image_features(**inputs)
                if not torch.is_tensor(features):
                    features = features.pooler_output
                out.append(torch.nn.functional.normalize(features, dim=-1).cpu().numpy())
        return np.concatenate(out).astype(np.float32)


class FashionClip:
    name = "fashionclip"

    def __init__(self):
        self.model = CLIPModel.from_pretrained("patrickjohncyh/fashion-clip", local_files_only=True).to(device).eval()
        self.processor = CLIPProcessor.from_pretrained("patrickjohncyh/fashion-clip", local_files_only=True)

    def embed(self, images):
        out = []
        for start in range(0, len(images), 32):
            with torch.inference_mode():
                pixel = self.processor(images=images[start:start + 32], return_tensors="pt")["pixel_values"].to(device)
                pooled = self.model.vision_model(pixel_values=pixel).pooler_output  # encode_query.py ile aynı yol
                features = self.model.visual_projection(pooled)
                out.append(torch.nn.functional.normalize(features, dim=-1).cpu().numpy())
        return np.concatenate(out).astype(np.float32)


def main():
    global products
    query_path, candidates_path, out_path = sys.argv[1:4]
    products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
    candidates = json.loads(Path(candidates_path).read_text())
    positions = [c["pos"] for c in candidates]
    query_image = ImageOps.exif_transpose(Image.open(query_path)).convert("RGB")
    UI_CACHE.mkdir(parents=True, exist_ok=True)
    result = {"clip": candidates, "timing": {}}

    for model_class in (SigLip2, FashionClip):
        started = time.time()
        model = model_class()
        load_seconds = time.time() - started
        cache_path = UI_CACHE / f"{model.name}.npz"
        readonly = load_cache(READONLY_SIGLIP) if model.name == "siglip2" else {}  # önceki deneyin vektörleri, yalnızca okunur
        own = load_cache(cache_path)  # bu arayüzün kendi önbelleği (yeni dosya)
        cache = {**readonly, **own}
        started = time.time()
        query_vector = model.embed([query_image])[0]
        missing = [p for p in positions if p not in cache]
        if missing:
            fresh = dict(zip(missing, model.embed([image_at(p) for p in missing])))
            cache.update(fresh)
            own.update(fresh)
            save_cache(cache_path, own)
        scores = {p: float(query_vector @ cache[p]) for p in positions}
        ranked = sorted(positions, key=scores.get, reverse=True)
        result[model.name] = [{"pos": p, "score": scores[p]} for p in ranked]
        result["timing"][model.name] = {"yukleme_sn": round(load_seconds, 2), "kodlama_sn": round(time.time() - started, 2),
                                        "yeni_gorsel": len(missing)}
        del model
    Path(out_path).write_text(json.dumps(result))


if __name__ == "__main__":
    main()
