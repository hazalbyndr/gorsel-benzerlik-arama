"""Test ekranı için SigLIP2 sorgu vektörü (PyTorch süreci; FAISS burada yok).

Kullanım: python eval/siglip2_encode.py image|text <görsel yolu | metin> <çıktı.npy>
"""
import sys

import numpy as np
from PIL import Image

from embed_full_siglip2 import DEVICE, embed, load_model, torch


def main():
    kind, value, out = sys.argv[1:4]
    model, processor = load_model()
    if kind == "image":
        with Image.open(value) as image:  # indeksle aynı ön işleme: yalnız RGB
            vector = embed(model, processor, [image.convert("RGB")])
    else:
        with torch.inference_mode():
            inputs = processor(text=[value.lower()], padding="max_length", max_length=64,
                               truncation=True, return_tensors="pt").to(DEVICE)
            features = model.get_text_features(**inputs)
            if not torch.is_tensor(features):
                features = features.pooler_output
            vector = torch.nn.functional.normalize(features, dim=-1).cpu().numpy().astype(np.float32)
    np.save(out, vector)


if __name__ == "__main__":
    main()
