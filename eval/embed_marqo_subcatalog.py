"""Marqo-FashionSigLIP ile alt katalog vektörlemesi (yalnız deney; FAISS yok).

Çalıştırma: PYTHONPATH=eval/cache/marqo_deps .venv/bin/python eval/embed_marqo_subcatalog.py
Ağırlıklar yalnız indirilmiş dosyalardan okunur (depodaki özel Python kodu çalıştırılmaz).
Konumlar: eval/cache/subcatalog_seed7.json + renk sorgularının görselleri. Çıktı kaldığı yerden sürer.
"""
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import open_clip
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "eval" / "cache" / "marqo_subcatalog.npz"
TEXTS = ROOT / "eval" / "cache" / "marqo_texts.npz"
BATCH = 32
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"


def main():
    products = list(csv.DictReader(open(ROOT / "data/embeddings/full_catalog.csv", encoding="utf-8", newline="")))
    position_of = {p["image_path"]: i for i, p in enumerate(products)}
    wanted = set(json.loads((ROOT / "eval/cache/subcatalog_seed7.json").read_text()))
    colour = [q for q in json.loads((ROOT / "eval/cache/textcmp/queries.json").read_text())["queries"]
              if q["set"] in ("hibrit_12", "hibrit_60")]
    shoes = json.loads((ROOT / "eval/results/text_weight/shoes/queries.json").read_text())
    wanted |= {position_of[q["image"]] for q in colour + shoes}

    local = "local-dir:" + (ROOT / "eval/cache/marqo_path.txt").read_text()
    model, _, preprocess = open_clip.create_model_and_transforms(local)
    model.to(DEVICE).eval()
    tokenizer = open_clip.get_tokenizer(local)

    # Metinler: FashionCLIP'e giden İngilizce metnin aynısı (model Türkçe bilmez).
    english = {"siyah": "black", "beyaz": "white", "kahverengi": "brown", "kırmızı": "red", "mavi": "blue",
               "mor": "purple", "gri": "gray", "yeşil": "green", "sarı": "yellow", "pembe": "pink",
               "turuncu": "orange", "bej": "beige"}
    words = sorted({q["text"] for q in colour + shoes})
    with torch.inference_mode():
        vectors = model.encode_text(tokenizer([f"{english[w]} clothing or footwear" for w in words]).to(DEVICE),
                                    normalize=True).cpu().numpy().astype(np.float32)
    np.savez(TEXTS, words=np.array(words), vectors=vectors)

    done = {}
    if CACHE.is_file():
        data = np.load(CACHE)
        done = dict(zip(data["positions"].tolist(), data["vectors"]))

    def load(position):
        try:
            with Image.open(ROOT / products[position]["image_path"]) as image:
                return position, preprocess(image.convert("RGB"))
        except FileNotFoundError:
            return position, None

    def save():
        keys = sorted(done)
        tmp = CACHE.with_name("marqo_subcatalog.tmp.npz")
        np.savez(tmp, positions=np.array(keys), vectors=np.stack([done[k] for k in keys]))
        tmp.replace(CACHE)

    todo = sorted(wanted - set(done))
    print(f"vektörlenecek: {len(todo)}", flush=True)
    start = time.time()
    with ThreadPoolExecutor(6) as pool:
        for i in range(0, len(todo), BATCH):
            batch = [(p, t) for p, t in pool.map(load, todo[i:i + BATCH]) if t is not None]
            if batch:
                with torch.inference_mode():
                    features = model.encode_image(torch.stack([t for _, t in batch]).to(DEVICE), normalize=True)
                done.update(zip((p for p, _ in batch), features.cpu().numpy().astype(np.float32)))
            if (i // BATCH) % 60 == 59:
                save()
                print(f"{i + BATCH}/{len(todo)} ({(i + BATCH) / (time.time() - start):.0f} görsel/sn)", flush=True)
    save()
    print(f"BİTTİ: {len(done)} vektör, {time.time() - start:.0f} sn")


if __name__ == "__main__":
    main()
