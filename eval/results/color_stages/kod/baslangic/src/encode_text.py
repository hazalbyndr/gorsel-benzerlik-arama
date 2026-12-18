import sys
import torch
import numpy as np

from functools import lru_cache
from transformers import CLIPTokenizer, CLIPTextModelWithProjection

from text_translator import translate_text
from query_intent import parse_query


from model_config import SEARCH, VALIDATION_MODEL_NAME
from project_paths import QUERY_OUTPUT_DIR

# Metin kapsam denetimi CLIP ile, arama vektoru SEARCH.model_name ile uretilir
MODEL_NAME = VALIDATION_MODEL_NAME

OUTPUT_PATH = QUERY_OUTPUT_DIR / "text_query_vector.npy"


FASHION_PROMPTS = (
    "a piece of clothing", "a fashion outfit", "a pair of shoes", "a garment fabric",
    "a dress", "a pair of boots", "a shirt",
)
OTHER_PROMPTS = (
    "a vehicle", "a smartphone", "an electronic device", "a kitchen appliance", "a piece of furniture",
    "a toy", "food or a drink", "an animal", "a musical instrument", "a book", "a power tool",
    "a coffee cup", "a frying pan", "a microscope", "wallpaper", "a lamp",
)


class UnsupportedText(ValueError):
    pass



@lru_cache(maxsize=2)
def load_clip_model(model_name=MODEL_NAME):

    tokenizer = CLIPTokenizer.from_pretrained(model_name)

    model = CLIPTextModelWithProjection.from_pretrained(
        model_name
    )

    model.eval()

    return tokenizer, model


def encode_text(text):

    intent = parse_query(text)
    if intent.unsupported:
        raise UnsupportedText(intent.unsupported)
    terms = list(intent.english_terms)
    if intent.remainder:
        terms.append(translate_text(intent.remainder))
    translated_text = " ".join(terms) or "clothing or footwear"
    if not intent.kinds and (intent.colors or intent.modifiers) and not intent.remainder:
        translated_text += " clothing or footwear"

    print("Türkçe sorgu:", text)
    print("İngilizce sorgu:", translated_text)

    def embed(model_name, prompts):
        tokenizer, model = load_clip_model(model_name)
        inputs = tokenizer(prompts, return_tensors="pt", padding=True, truncation=True, max_length=77)
        with torch.inference_mode():
            features = model(**inputs).text_embeds
            return features / features.norm(dim=-1, keepdim=True)

    # Metin kapsam disi mi? (esikler CLIP icin ayarlidir)
    check_scope = bool(intent.remainder and not intent.kinds and not intent.modifiers)
    if check_scope:
        checked = embed(MODEL_NAME, [translated_text, *FASHION_PROMPTS, *OTHER_PROMPTS])
        scores = checked[1:] @ checked[0]
        fashion = float(scores[:len(FASHION_PROMPTS)].max())
        other = float(scores[len(FASHION_PROMPTS):].max())
        if other >= 0.80 and other - fashion >= 0.05:
            raise UnsupportedText(translated_text)

    # Arama vektoru, arama indeksiyle ayni modelden uretilir
    features = embed(SEARCH.model_name, [translated_text])

    vector = features[:1].cpu().numpy().astype(np.float32)

    # Embedding dosyasini kaydet
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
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

    try:
        encode_text(text)
    except UnsupportedText:
        print("GiyBul yalnızca giyim ve ayakkabı sorgularını destekler.")
        sys.exit(4)
