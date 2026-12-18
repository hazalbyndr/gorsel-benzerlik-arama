"""Katalog renk tablosunu mevcut FashionCLIP embedding'lerinden uretir (yeni embedding uretmez).

Kullanim: python src/build_color_table.py
Cikti: data/color_table_fc.npz (gorsel basina 15 renk olasiligi). Birkac dakika surer.
PyTorch (metin kodlama) ve FAISS (vektor okuma) ayri surecte calisir; bu betik torch icermez.
"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from color_check import COLORS, PROMPT_NAMES, TABLE_PATH, TEMPERATURE, kind_of
from model_config import SEARCH

MODEL_NAME = "patrickjohncyh/fashion-clip"


def encode_texts(output):
    """Ayri surec: her urun turu icin renk cumlelerinin metin vektorleri."""
    import os

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import torch
    import torch.nn.functional as F
    from transformers import CLIPModel, CLIPProcessor

    model, processor = CLIPModel.from_pretrained(MODEL_NAME).eval(), CLIPProcessor.from_pretrained(MODEL_NAME)
    with open(SEARCH.catalog_path, encoding="utf-8", newline="") as f:
        kinds = sorted({kind_of(row) for row in csv.DictReader(f)})
    vectors = {}
    for kind in kinds:
        prompts = [f"a photo of a {PROMPT_NAMES.get(color, color)} {kind}" for color in COLORS]
        inputs = processor(text=prompts, return_tensors="pt", padding=True)
        with torch.inference_mode():
            out = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
            vectors[kind] = F.normalize(model.text_projection(out.pooler_output), dim=-1).numpy()
    np.savez(output, kinds=np.array(kinds), vectors=np.stack([vectors[k] for k in kinds]))


def main():
    if "--text" in sys.argv:
        return encode_texts(sys.argv[sys.argv.index("--text") + 1])
    import faiss

    with tempfile.TemporaryDirectory() as folder:
        text_file = Path(folder) / "text.npz"
        subprocess.run([sys.executable, __file__, "--text", str(text_file)], check=True)
        with np.load(text_file) as data:
            kinds, text = data["kinds"].tolist(), data["vectors"]
    with open(SEARCH.catalog_path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    index = faiss.read_index(str(SEARCH.index_path))
    if index.ntotal != len(rows):
        raise ValueError("FAISS indeksi ve katalog uyumsuz.")
    vectors = index.reconstruct_n(0, index.ntotal)
    kind_ids = np.array([kinds.index(kind_of(row)) for row in rows])
    probabilities = np.zeros((len(rows), len(COLORS)), np.uint8)
    for number in range(len(kinds)):
        rows_of_kind = np.flatnonzero(kind_ids == number)
        if not len(rows_of_kind):
            continue
        scores = TEMPERATURE * vectors[rows_of_kind] @ text[number].T
        scores = np.exp(scores - scores.max(1, keepdims=True))
        probabilities[rows_of_kind] = np.round(255 * scores / scores.sum(1, keepdims=True)).astype(np.uint8)
    temporary = TABLE_PATH.with_suffix(".tmp.npz")
    np.savez_compressed(temporary, paths=np.array([row["image_path"] for row in rows]), probabilities=probabilities,
                        colors=np.array(COLORS), complete=True)
    temporary.replace(TABLE_PATH)
    print("tamam", len(rows), "gorsel,", len(kinds), "urun turu")


if __name__ == "__main__":
    main()
