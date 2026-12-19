"""Ortak test için sorgu vektörleri (PyTorch; FAISS yok).

    PYTHONPATH=eval/cache/marqo_deps .venv/bin/python eval/results/final_comparison/hazirla_vektorler.py
Dört modele aynı İngilizce metin verilir (uygulamanın encode_text çevirisi, eval/cache/marqo_compare.json).
FashionCLIP ve Marqo'nun renk/tür metin vektörleri ile gerçek fotoğraf vektörleri marqo_compare.npz'den alınır.
"""
import json
import os
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent

import numpy as np
import open_clip
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import AutoModel, AutoProcessor, CLIPModel, CLIPProcessor


def unit(out):
    return F.normalize(out if torch.is_tensor(out) else out.pooler_output, dim=-1).numpy().astype(np.float32)


def main():
    meta = json.loads((ROOT / "eval/cache/marqo_compare.json").read_text(encoding="utf-8"))
    english = [meta["english"][w] for w in meta["words"]]
    described = [q["en"] for q in json.loads((ROOT / "eval/cache/textcmp/queries.json").read_text())["queries"]
                 if q["set"] == "aciklama_200"]
    store = {}
    for key, repo in (("clip", "openai/clip-vit-base-patch32"), ("fashionclip", "patrickjohncyh/fashion-clip"),
                      ("siglip2", "google/siglip2-base-patch16-224")):
        net = AutoModel.from_pretrained(repo).eval()
        processor = AutoProcessor.from_pretrained(repo)
        options = ({"padding": "max_length", "max_length": 64} if key == "siglip2"
                   else {"padding": True, "max_length": 77})
        for name, texts in (("text", english), ("desc", described)):
            chunks = []
            for i in range(0, len(texts), 32):
                batch = texts[i:i + 32]
                if key == "siglip2":
                    batch = [t.lower() for t in batch]
                with torch.inference_mode():
                    tokens = processor(text=batch, return_tensors="pt", truncation=True, **options)
                    chunks.append(unit(net.get_text_features(**tokens)))
            store[f"{key}_{name}"] = np.concatenate(chunks)
        if key == "siglip2":
            for number, (crop, _) in enumerate(meta["real"]):
                with Image.open(crop) as image, torch.inference_mode():
                    tensors = processor(images=image.convert("RGB"), return_tensors="pt")
                    store[f"siglip2_real_{number}"] = unit(net.get_image_features(**tensors))

    local = "local-dir:" + (ROOT / "eval/cache/marqo_path.txt").read_text()
    net, _, _ = open_clip.create_model_and_transforms(local)
    net.eval()
    tokenizer = open_clip.get_tokenizer(local)
    for name, texts in (("text", english), ("desc", described)):
        with torch.inference_mode():
            store[f"marqo_{name}"] = np.concatenate(
                [net.encode_text(tokenizer(texts[i:i + 32]), normalize=True).numpy()
                 for i in range(0, len(texts), 32)]).astype(np.float32)
    np.savez(OUT / "vektorler.npz", **store)
    print("BİTTİ", {k: v.shape for k, v in store.items() if "real" not in k})


if __name__ == "__main__":
    main()
