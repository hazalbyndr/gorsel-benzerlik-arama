"""Katalog desen/malzeme tablosunu mevcut FashionCLIP embedding'lerinden üretir (yeni embedding üretmez).

Kullanım: python src/build_attribute_table.py
Çıktı: data/attribute_table_fc.npz (görsel başına desen ve malzeme olasılıkları, uint8). Birkaç saniye sürer.
PyTorch (metin kodlama) ve FAISS (vektör okuma) ayrı süreçte çalışır.
"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from attributes import TABLE_PATH, VOCABULARY
from kind_table import KINDS, TABLE_PATH as KIND_TABLE_PATH
from model_config import SEARCH

MODEL_NAME = "patrickjohncyh/fashion-clip"
TEMPERATURE = 100.0


def encode_texts(output):
    import os

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import torch
    import torch.nn.functional as F
    from transformers import CLIPModel, CLIPProcessor

    model, processor = CLIPModel.from_pretrained(MODEL_NAME).eval(), CLIPProcessor.from_pretrained(MODEL_NAME)
    arrays = {}
    for group, values in VOCABULARY.items():
        per_kind = []
        for kind in KINDS:  # ürün türüne özel cümleler (renk tablosundaki gibi); ayakkabı/giysi karışmaz
            prompts = [template.format(kind=kind) for template in values.values()]
            inputs = processor(text=prompts, return_tensors="pt", padding=True)
            with torch.inference_mode():
                out = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
                per_kind.append(F.normalize(model.text_projection(out.pooler_output), dim=-1).numpy())
        arrays[group] = np.stack(per_kind)  # (tür, değer, boyut)
    np.savez(output, **arrays)


def main():
    if "--text" in sys.argv:
        return encode_texts(sys.argv[sys.argv.index("--text") + 1])
    import faiss

    with tempfile.TemporaryDirectory() as folder:
        text_file = Path(folder) / "text.npz"
        subprocess.run([sys.executable, __file__, "--text", str(text_file)], check=True)
        with np.load(text_file) as data:
            text = {group: data[group] for group in VOCABULARY}
    with open(SEARCH.catalog_path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    index = faiss.read_index(str(SEARCH.index_path))
    if index.ntotal != len(rows):
        raise ValueError("FAISS indeksi ve katalog uyumsuz.")
    vectors = index.reconstruct_n(0, index.ntotal)
    with np.load(KIND_TABLE_PATH) as data:
        kind_ids = data["probabilities"].argmax(1)  # her görselin kendi görüntüsünden çıkan türü
    arrays = {}
    for group, matrix in text.items():
        out = np.zeros((len(rows), matrix.shape[1]), np.uint8)
        for number in range(len(KINDS)):
            members = np.flatnonzero(kind_ids == number)
            if not len(members):
                continue
            scores = TEMPERATURE * vectors[members] @ matrix[number].T
            scores = np.exp(scores - scores.max(1, keepdims=True))
            out[members] = np.round(255 * scores / scores.sum(1, keepdims=True)).astype(np.uint8)
        arrays[group] = out
    temporary = TABLE_PATH.with_suffix(".tmp.npz")
    np.savez_compressed(temporary, paths=np.array([row["image_path"] for row in rows]), complete=True, **arrays)
    temporary.replace(TABLE_PATH)
    print("tamam", len(rows), "görsel;", {g: len(v) for g, v in VOCABULARY.items()})


if __name__ == "__main__":
    main()
