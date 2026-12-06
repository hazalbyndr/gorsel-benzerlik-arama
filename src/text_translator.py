import torch
from functools import lru_cache
from transformers import MarianMTModel, MarianTokenizer

MODEL_NAME = "Helsinki-NLP/opus-mt-tr-en"


@lru_cache(maxsize=1)
def load_translation_model():

    tokenizer = MarianTokenizer.from_pretrained(MODEL_NAME)
    model = MarianMTModel.from_pretrained(MODEL_NAME)

    model.eval()

    return tokenizer, model


def translate_text(text):

    text = text.strip()

    if not text:
        raise ValueError("Arama metni boş olamaz.")

    tokenizer, model = load_translation_model()

    inputs = tokenizer(
        text,
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=128
    )

    with torch.inference_mode():

        translated = model.generate(
            **inputs,
            max_new_tokens=64,
            num_beams=4
        )

    result = tokenizer.decode(
        translated[0],
        skip_special_tokens=True
    )

    return result.strip()


# Bagimsiz test
if __name__ == "__main__":

    print("Türkçe çeviri modülü hazır.")
    print("Çıkmak için 0 yazınız.")

    while True:

        text = input("\nAramak istediğiniz ürün: ")

        if text == "0":
            break

        if not text.strip():
            continue

        translation = translate_text(text)

        print("Türkçe:", text)
        print("İngilizce:", translation)