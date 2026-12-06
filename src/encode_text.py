import sys
import torch
import numpy as np

from pathlib import Path
from functools import lru_cache
from transformers import CLIPTokenizer, CLIPTextModelWithProjection

from text_translator import translate_text


MODEL_NAME = "openai/clip-vit-base-patch32"

ROOT = Path(__file__).resolve().parent.parent

OUTPUT_PATH = (
    ROOT / "data" / "embeddings" / "text_query_vector.npy"
)


@lru_cache(maxsize=1)
def load_clip_model():

    tokenizer = CLIPTokenizer.from_pretrained(MODEL_NAME)

    model = CLIPTextModelWithProjection.from_pretrained(
        MODEL_NAME
    )

    model.eval()

    return tokenizer, model


def encode_text(text):

    # Turkceden Ingilizceye ceviri
    translated_text = translate_text(text)

    print("Türkçe sorgu:", text)
    print("İngilizce sorgu:", translated_text)

    tokenizer, model = load_clip_model()

    # Metni modele hazirla
    inputs = tokenizer(
        translated_text,
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=77
    )

    # Metin embedding olustur
    with torch.inference_mode():

        outputs = model(**inputs)

        features = outputs.text_embeds

        # L2 normalizasyonu
        features = features / features.norm(
            dim=-1,
            keepdim=True
        )

    vector = features.cpu().numpy().astype(np.float32)

    # Embedding dosyasini kaydet
    np.save(OUTPUT_PATH, vector)

    print("Vektör boyutu:", vector.shape)
    print("Vektör normu:", np.linalg.norm(vector))
    print("Metin embedding başarıyla kaydedildi.")

    return vector


if __name__ == "__main__":

    if len(sys.argv) > 1:
        text = " ".join(sys.argv[1:])
    else:
        text = input("Aramak istediğiniz ürün: ")

    if not text.strip():
        print("Arama metni boş olamaz.")
        sys.exit(1)

    encode_text(text)