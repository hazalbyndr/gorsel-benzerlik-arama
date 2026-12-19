"""Katalog tür tablosunu mevcut FashionCLIP embedding'lerinden üretir (yeni embedding üretmez).

Kullanım: python src/build_kind_table.py
Çıktı: data/kind_table_fc.npz (görsel başına 18 tür olasılığı, uint8). Birkaç saniye sürer.
PyTorch (tarif metinlerini kodlama) ve FAISS (vektör okuma) ayrı süreçte çalışır.
"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from kind_table import KINDS, TABLE_PATH
from model_config import SEARCH

MODEL_NAME = "patrickjohncyh/fashion-clip"
TEMPERATURE = 100.0


def encode_texts(output):
    import os

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import torch
    import torch.nn.functional as F
    from transformers import CLIPModel, CLIPProcessor

    from type_prompts import KIND_PROMPTS

    assert tuple(KIND_PROMPTS) == KINDS, "tür sırası kind_table.KINDS ile aynı olmalı"
    model, processor = CLIPModel.from_pretrained(MODEL_NAME).eval(), CLIPProcessor.from_pretrained(MODEL_NAME)
    rows = []
    with torch.inference_mode():
        for prompts in KIND_PROMPTS.values():
            inputs = processor(text=prompts, return_tensors="pt", padding=True)
            out = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
            vectors = F.normalize(model.text_projection(out.pooler_output), dim=-1)
            rows.append(F.normalize(vectors.mean(0), dim=-1))
    np.save(output, torch.stack(rows).numpy())


def main():
    if "--text" in sys.argv:
        return encode_texts(sys.argv[sys.argv.index("--text") + 1])
    import faiss

    with tempfile.TemporaryDirectory() as folder:
        text_file = Path(folder) / "text.npy"
        subprocess.run([sys.executable, __file__, "--text", str(text_file)], check=True)
        text = np.load(text_file)
    with open(SEARCH.catalog_path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    index = faiss.read_index(str(SEARCH.index_path))
    if index.ntotal != len(rows):
        raise ValueError("FAISS indeksi ve katalog uyumsuz.")
    scores = TEMPERATURE * index.reconstruct_n(0, index.ntotal) @ text.T
    scores = np.exp(scores - scores.max(1, keepdims=True))
    probabilities = np.round(255 * scores / scores.sum(1, keepdims=True)).astype(np.uint8)
    temporary = TABLE_PATH.with_suffix(".tmp.npz")
    np.savez_compressed(temporary, paths=np.array([row["image_path"] for row in rows]), probabilities=probabilities,
                        kinds=np.array(KINDS), complete=True)
    temporary.replace(TABLE_PATH)
    print("tamam", len(rows), "görsel,", len(KINDS), "tür")


if __name__ == "__main__":
    main()
