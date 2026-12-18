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


def encode_text(text, region_color=False, compose_kind=False):

    intent = parse_query(text)
    if intent.unsupported:
        raise UnsupportedText(intent.unsupported)
    terms = list(intent.english_terms)
    if intent.remainder:
        terms.append(translate_text(intent.remainder))
    source_kind = source_kind_word() if compose_kind and not intent.kinds else ""
    if source_kind:
        terms.append(source_kind)  # "cizgili" + kazak kaynagi -> "striped ... sweater"
    translated_text = " ".join(terms) or "clothing or footwear"
    if not intent.kinds and not source_kind and (intent.colors or intent.modifiers) and not intent.remainder:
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

    if region_color:
        save_region_colors(intent, embed)

    # Embedding dosyasini kaydet
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    np.save(OUTPUT_PATH, vector)

    print("Vektör boyutu:", vector.shape)
    print("Vektör normu:", np.linalg.norm(vector))
    print("Metin embedding başarıyla kaydedildi.")

    return vector


def source_kind_word():
    """Kaynak gorselin guvenilir (>= 0,80) FashionCLIP turu; guvenilmezse bos (tur zorlanmaz)."""
    import kind_table

    if not kind_table.enabled():
        return ""
    target = kind_table.source_target()
    return target[1] if target and target[0] == "kind" else ""


def save_region_colors(intent, embed):
    """Secilen urunun renk dagilimi: kirpigin FashionCLIP vektoru ile "a photo of a <renk> <tur>" cumleleri."""
    import region_color

    image_path = QUERY_OUTPUT_DIR / "query_vector.npy"
    if not image_path.is_file():
        return
    image = torch.from_numpy(np.load(image_path).reshape(-1))
    image = image / image.norm()
    kind = intent.kinds[0] if intent.kinds else ""
    texts = embed(SEARCH.model_name, region_color.color_prompts(kind))
    probabilities = torch.softmax(100.0 * (texts @ image), dim=0).numpy()
    region_color.save_query_colors(probabilities, kind)


if __name__ == "__main__":

    region_flag = "--region-color" in sys.argv[1:]
    compose_flag = "--compose-kind" in sys.argv[1:]
    sys.argv = [a for a in sys.argv if a not in ("--region-color", "--compose-kind")]
    if len(sys.argv) > 1:
        text = " ".join(sys.argv[1:])
    else:
        text = input("Aramak istediğiniz ürün: ")

    if not text.strip():
        print("Arama metni boş olamaz.")
        sys.exit(1)

    try:
        encode_text(text, region_flag, compose_flag)
    except UnsupportedText:
        print("GiyBul yalnızca giyim ve ayakkabı sorgularını destekler.")
        sys.exit(4)
