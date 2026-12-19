"""Katalog özellik tablosunu (kol, yaka, uzunluk, kalıp, paça, topuk, konç) mevcut FashionCLIP embedding'lerinden üretir.

Yeni embedding üretilmez: katalog vektörleri mevcut FAISS indeksinden okunur, ürün türüne özel cümlelerle karşılaştırılır
(`build_attribute_table.py` ile aynı yöntem). Kullanım: python src/build_feature_table.py
Çıktı: data/feature_table_fc.npz (uint8 olasılıklar). PyTorch (metin) ve FAISS (vektör) ayrı süreçte çalışır.
"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import features
from kind_table import KINDS, TABLE_PATH as KIND_TABLE_PATH
from model_config import SEARCH

MODEL_NAME = "patrickjohncyh/fashion-clip"


def encode_texts(output):
    import os

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import torch
    import torch.nn.functional as F
    from transformers import CLIPModel, CLIPProcessor

    model, processor = CLIPModel.from_pretrained(MODEL_NAME).eval(), CLIPProcessor.from_pretrained(MODEL_NAME)
    arrays = {}
    for kind in KINDS:
        for group, (values, prompts) in features.prompts_for(kind).items():
            inputs = processor(text=prompts, return_tensors="pt", padding=True)
            with torch.inference_mode():
                out = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
                arrays[f"{kind}|{group}"] = F.normalize(model.text_projection(out.pooler_output), dim=-1).numpy()
    np.savez(output, **arrays)


def main():
    if "--text" in sys.argv:
        return encode_texts(sys.argv[sys.argv.index("--text") + 1])
    import faiss

    with tempfile.TemporaryDirectory() as folder:
        text_file = Path(folder) / "text.npz"
        subprocess.run([sys.executable, __file__, "--text", str(text_file)], check=True)
        with np.load(text_file) as data:
            text = {key: data[key] for key in data.files}
    with open(SEARCH.catalog_path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    index = faiss.read_index(str(SEARCH.index_path))
    if index.ntotal != len(rows):
        raise ValueError("FAISS indeksi ve katalog uyumsuz.")
    vectors = index.reconstruct_n(0, index.ntotal)
    with np.load(KIND_TABLE_PATH) as data:
        kind_ids = data["probabilities"].argmax(1)  # her görselin kendi görüntüsünden çıkan türü
    arrays = {group: np.zeros((len(rows), len(values)), np.uint8) for group, values in features.TABLE_VALUES.items()}
    for number, kind in enumerate(KINDS):
        members = np.flatnonzero(kind_ids == number)
        if not len(members):
            continue
        for group, (values, _) in features.prompts_for(kind).items():
            scores = features.TEMPERATURE * vectors[members] @ text[f"{kind}|{group}"].T
            scores = np.exp(scores - scores.max(1, keepdims=True))
            probabilities = np.round(255 * scores / scores.sum(1, keepdims=True)).astype(np.uint8)
            columns = [features.TABLE_VALUES[group].index(value) for value in values]
            arrays[group][np.ix_(members, columns)] = probabilities
    temporary = features.TABLE_PATH.with_suffix(".tmp.npz")
    np.savez_compressed(temporary, paths=np.array([row["image_path"] for row in rows]), complete=True, **arrays)
    temporary.replace(features.TABLE_PATH)
    print("tamam", len(rows), "görsel;", {g: len(v) for g, v in features.TABLE_VALUES.items()})


if __name__ == "__main__":
    main()
