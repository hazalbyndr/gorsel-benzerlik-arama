"""Karşılaştırma için sorgu vektörleri (PyTorch; FAISS yok).

Çalıştırma: PYTHONPATH=eval/cache/marqo_deps:eval .venv/bin/python eval/prepare_marqo_compare.py
Metinler: uygulamanın encode_text() işlevi çalıştırılır; Marqo'ya aynı İngilizce metin verilir.
Bağımsız görseller: eval/cache/real (DeepFashion dışı fotoğraflardan kesilmiş 36 ürün bölgesi).
"""
import contextlib
import io
import json
import os
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
FOLDER = TemporaryDirectory(prefix="giybul-marqo-")
os.environ["GIYBUL_QUERY_OUTPUT_DIR"] = FOLDER.name
os.environ["GIYBUL_SEARCH_MODEL"] = "fashionclip"
os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import open_clip
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

from encode_text import encode_text

OUT = ROOT / "eval" / "cache" / "marqo_compare.npz"


def main():
    queries = json.loads((ROOT / "eval/cache/textcmp/queries.json").read_text())["queries"]
    shoes = json.loads((ROOT / "eval/results/text_weight/shoes/queries.json").read_text())
    words = sorted({q["text"] for q in queries if q["set"] in ("metin_96", "hibrit_12", "hibrit_60")}
                   | {q["text"] for q in shoes})
    local = "local-dir:" + (ROOT / "eval/cache/marqo_path.txt").read_text()
    marqo, _, preprocess = open_clip.create_model_and_transforms(local)
    marqo.eval()
    tokenizer = open_clip.get_tokenizer(local)

    store, english = {}, {}
    for number, word in enumerate(words):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            store[f"fc_text_{number}"] = encode_text(word)
        english[word] = re.search(r"İngilizce sorgu: (.*)", printed.getvalue())[1]
        with torch.inference_mode():
            store[f"mq_text_{number}"] = marqo.encode_text(tokenizer([english[word]]), normalize=True).numpy()

    crops = json.loads((ROOT / "eval/cache/real/candidates.json").read_text())
    models = {name: (CLIPModel.from_pretrained(repo).eval(), CLIPProcessor.from_pretrained(repo))
              for name, repo in (("fc", "patrickjohncyh/fashion-clip"), ("clip", "openai/clip-vit-base-patch32"))}
    for number, job in enumerate(crops):
        with Image.open(job["crop"]) as image:
            image = image.convert("RGB")
        with torch.inference_mode():
            for name, (model, processor) in models.items():
                pooled = model.vision_model(pixel_values=processor(images=image, return_tensors="pt")["pixel_values"])
                features = model.visual_projection(pooled.pooler_output)
                store[f"{name}_real_{number}"] = torch.nn.functional.normalize(features, dim=-1).numpy()
            store[f"mq_real_{number}"] = marqo.encode_image(preprocess(image)[None], normalize=True).numpy()
    np.savez(OUT, **store)
    OUT.with_suffix(".json").write_text(json.dumps({"words": words, "english": english,
                                                    "real": [[j["crop"], j["region"]] for j in crops]},
                                                   ensure_ascii=False), encoding="utf-8")
    print(f"BİTTİ: {len(words)} metin, {len(crops)} bağımsız görsel")


if __name__ == "__main__":
    main()
