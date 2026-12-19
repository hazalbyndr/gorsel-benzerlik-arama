import sys
import torch
import numpy as np

from functools import lru_cache
from transformers import CLIPTokenizer, CLIPTextModelWithProjection

from text_translator import translate_text
from query_intent import parse_query
import features as feature_query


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
    scope_text = translated_text  # kapsam denetimi her zaman yazilan metinle yapilir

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
        checked = embed(MODEL_NAME, [scope_text, *FASHION_PROMPTS, *OTHER_PROMPTS])
        scores = checked[1:] @ checked[0]
        fashion = float(scores[:len(FASHION_PROMPTS)].max())
        other = float(scores[len(FASHION_PROMPTS):].max())
        if other >= 0.80 and other - fashion >= 0.05:
            raise UnsupportedText(translated_text)

    # Hibrit aramada sorgu, kaynak urunun ozellikleri ve kullanicinin degistirdikleriyle kurulur (src/features.py).
    feature_plan = build_feature_plan(intent, embed) if compose_kind and feature_query.enabled() else None
    if feature_plan is None:
        feature_query.clear_plan()
    else:
        translated_text = feature_plan["query_en"]

    # Arama vektoru, arama indeksiyle ayni modelden uretilir
    features = embed(SEARCH.model_name, [translated_text])

    vector = features[:1].cpu().numpy().astype(np.float32)

    if region_color:
        save_region_colors(intent, embed)
    save_composed_vector(intent, embed, compose_kind and not intent.kinds)

    # Embedding dosyasini kaydet
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    np.save(OUTPUT_PATH, vector)

    print("Vektör boyutu:", vector.shape)
    print("Vektör normu:", np.linalg.norm(vector))
    print("Metin embedding başarıyla kaydedildi.")

    return vector


def build_feature_plan(intent, embed):
    """Ozellik bazli hibrit sorgu: kaynak gorselin ozelliklerini cikarir, kullanicinin degistirdiklerini uygular.

    Hata olursa None doner (eski sorgu kurma davranisi kullanilir). Plan JSON olarak yazilir; arama asamasi okur."""
    import attributes
    import color_check
    import kind_table

    image_file = QUERY_OUTPUT_DIR / "query_vector.npy"
    if not image_file.is_file():
        return None
    try:
        image = torch.from_numpy(np.load(image_file).reshape(-1)).float()
        image = image / image.norm()
        target = kind_table.source_target()
        kind = target[1] if target and target[0] == "kind" else ""
        noun = kind or "garment"

        groups = {  # grup -> (degerler, cumleler)
            "color": (list(color_check.COLORS), [f"a photo of a {color_check.PROMPT_NAMES.get(c, c)} {kind or 'clothing item'}"
                                                 for c in color_check.COLORS]),
        }
        for group in ("pattern", "material"):
            values = attributes.VOCABULARY[group]
            groups[group] = (list(values), [template.format(kind=noun) for template in values.values()])
        groups.update(feature_query.prompts_for(kind))
        prompts = [prompt for _, (_, texts) in groups.items() for prompt in texts]
        vectors = embed(SEARCH.model_name, prompts)
        probabilities, start = {}, 0
        for group, (values, texts) in groups.items():
            chunk = vectors[start:start + len(texts)]
            start += len(texts)
            scores = torch.softmax(feature_query.TEMPERATURE * (chunk @ image), dim=0).numpy()
            probabilities[group] = dict(zip(values, map(float, scores)))

        source = feature_query.source_features(kind, probabilities, intent.excluded_colors)
        changes, remainder, free = feature_query.parse_user_changes(intent)
        final_kind, final, kept, replaced, dropped = feature_query.merge(kind, source, changes)
        remainder_english = translate_text(remainder) if remainder.strip() else ""
        query_en, query_tr = feature_query.build_query(final_kind, final, free, remainder_english)
        if not final_kind and not remainder_english:
            query_en += " clothing or footwear"
        plan = {
            "kind": kind, "final_kind": final_kind, "source": source, "changes": changes, "replaced": replaced,
            "kept": kept, "dropped": dropped, "final": final, "query_en": query_en, "query_tr": query_tr,
            "user_text": " ".join(filter(None, [intent.remainder])),
            "unreliable_groups": sorted(feature_query.UNRELIABLE),
            "unreliable_values": sorted("/".join(item) for item in feature_query.UNRELIABLE_VALUES),
        }
        feature_query.save_plan(plan, image_file)
        print("--- Ozellik bazli sorgu ---")
        for line in feature_query.plan_summary(plan):
            print(line)
        return plan
    except Exception as error:  # ozellik cikarimi basarisizsa eski sorgu kurma kullanilir
        print("Ozellik bazli sorgu kurulamadi, eski yontem kullaniliyor:", error)
        return None


def source_kind_word():
    """Kaynak gorselin guvenilir (>= 0,80) FashionCLIP turu; guvenilmezse bos (tur zorlanmaz)."""
    import kind_table

    if not kind_table.enabled():
        return ""
    target = kind_table.source_target()
    return target[1] if target and target[0] == "kind" else ""


def save_composed_vector(intent, embed, active):
    """Vektor aritmetigi (deneysel): v' = v + alfa * (metin(yeni ozellik) - metin(kaynagin eski ozelligi)).

    Kaynagin ilgili gruptaki degeri, ayni cumlelerle kaynak gorselden bulunur; belirsizse yalniz yeni ozellik
    eklenir (grup ortalamasi cikarilarak). Kapaliysa veya ozellik yoksa dosya silinir."""
    from hashlib import sha256

    import attributes
    from color_check import COLORS, PROMPT_NAMES

    path = QUERY_OUTPUT_DIR / "query_vector_composed.npz"
    path.unlink(missing_ok=True)
    image_file = QUERY_OUTPUT_DIR / "query_vector.npy"
    wanted = attributes.requested(intent) if active and attributes.arithmetic_enabled() else {}
    if not wanted or not image_file.is_file():
        return
    image = torch.from_numpy(np.load(image_file).reshape(-1)).float()
    image = image / image.norm()
    kind = source_kind_word() or "garment"
    delta = torch.zeros_like(image)
    for group, value in wanted.items():
        if group == "color":
            names = list(COLORS)
            templates = [f"a {PROMPT_NAMES.get(name, name)} {{kind}}" for name in names]
            new = names.index(value[0])
        else:
            names = list(attributes.VOCABULARY[group])
            templates = list(attributes.VOCABULARY[group].values())
            new = names.index(value)
        texts = embed(SEARCH.model_name, [t.format(kind=kind) for t in templates])
        probabilities = torch.softmax(100.0 * (texts @ image), dim=0)
        old = int(probabilities.argmax())
        removed = texts[old] if probabilities[old] >= 0.4 and old != new else texts.mean(0)
        delta += texts[new] - removed
    composed = image + attributes.ALPHA * delta
    composed = (composed / composed.norm()).numpy().astype(np.float32)
    np.savez(path, vector=composed, source_sha256=sha256(image_file.read_bytes()).hexdigest())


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
