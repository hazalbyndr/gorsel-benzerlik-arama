
from pathlib import Path
import json
from hashlib import sha256
import sys

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import CLIPModel, CLIPProcessor
from image_validator import validate_image

# Proje yolları
from project_paths import ROOT, QUERY_OUTPUT_DIR, TYPE_EVIDENCE_PATH
from model_config import SEARCH, VALIDATION_MODEL_NAME
from type_prompts import kind_probabilities

# Kapsam kontrolu ve urun turu tahmini icin CLIP; arama vektoru icin SEARCH.model_name
MODEL_NAME = VALIDATION_MODEL_NAME

TYPE_PROMPTS = {
    "dress": "a dress", "sweater": "a knitted pullover sweater",
    "trousers": "a pair of trousers or jeans", "boots": "a pair of boots",
    "t-shirt": "a t-shirt", "shirt": "a buttoned shirt", "blouse": "a blouse",
    "skirt": "a skirt", "jacket": "a jacket or coat", "sneakers": "a pair of sneakers",
    "sandals": "a pair of sandals", "flats": "a pair of flat shoes", "heels": "a pair of high heels",
    "loafers": "a pair of loafers", "shorts": "a pair of shorts", "cardigan": "a cardigan",
    "sweatshirt": "a sweatshirt", "jumpsuit": "a jumpsuit", "leggings": "a pair of leggings",
}


def type_similarities(model, processor, features):
    labels = list(TYPE_PROMPTS.values())
    prompts = [f"a product photo of {label}" for label in labels]
    prompts += [f"a photo of {label}" for label in labels]
    inputs = processor(text=prompts, return_tensors="pt", padding=True)
    with torch.inference_mode():
        text = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
        vectors = F.normalize(model.text_projection(text.pooler_output), dim=-1)
        combined = F.normalize(vectors[:len(labels)] + vectors[len(labels):], dim=-1)
        scores = (combined @ features[0]).tolist()
    return dict(zip(TYPE_PROMPTS, scores))


# Terminalden görsel yolunu al
query_path = (
    sys.argv[1]
    if len(sys.argv) > 1
    else input("Aramak istediğin görselin yolunu gir: ").strip()
)

image_path = Path(query_path).expanduser()

if not image_path.is_absolute():
    image_path = ROOT / image_path

image_path = image_path.resolve()

if not image_path.is_file():
    raise FileNotFoundError(
        f"Görsel bulunamadı: {image_path}"
    )

print("Seçilen görsel:", image_path)

# Modeli yükle
model = CLIPModel.from_pretrained(MODEL_NAME)
processor = CLIPProcessor.from_pretrained(MODEL_NAME)
model.eval()
# Gorsel kategori dogrulamasi
validation = validate_image(
    image_path,
    model,
    processor
)

print("\n===== GORSEL DOGRULAMA =====")
print("Kategori:", validation["label"])
print(f"Guven skoru: {validation['confidence']:.4f}")

# Web arayuzu kontrolu
web_mode = "--web" in sys.argv[2:]
allow_uncertain = "--allow-uncertain" in sys.argv[2:]

if not validation["is_supported"]:

    if validation["confidence"] >= 0.70:

        print("\nDesteklenmeyen görsel türü!")
        print(
            "FindSimilar yalnızca kıyafet ve "
            "ayakkabı görsellerini destekler."
        )

        sys.exit(2)

    else:

        print("\nGörselin kategorisi kesin olarak belirlenemedi.")

        if web_mode:

            if not allow_uncertain:
                sys.exit(3)

        else:

            choice = input(
                "Yine de aramaya devam etmek ister misiniz? (e/h): "
            ).strip().lower()

            if choice != "e":
                sys.exit(2)

else:
    print("Görsel doğrulaması başarılı.")

# Görseli aç
with Image.open(image_path) as image:
    query_image = image.convert("RGB")

def image_features(model, processor, image):
    inputs = processor(images=image, return_tensors="pt")
    with torch.no_grad():
        pooled_output = model.vision_model(pixel_values=inputs["pixel_values"]).pooler_output
        return F.normalize(model.visual_projection(pooled_output), p=2, dim=-1)


# Urun turu tahmini CLIP ozellikleriyle yapilir
validation_features = image_features(model, processor, query_image)

# Arama vektoru, arama indeksiyle ayni modelden uretilir
if SEARCH.model_name == MODEL_NAME:
    features = validation_features
else:
    search_model = CLIPModel.from_pretrained(SEARCH.model_name)
    search_model.eval()
    features = image_features(search_model, CLIPProcessor.from_pretrained(SEARCH.model_name), query_image)

# FashionCLIP ile ayrıntılı tarifli tür olasılıkları (yalnız arama modeli CLIP'ten farklıysa)
kind_scores = {}
if SEARCH.model_name != MODEL_NAME:
    kind_scores = kind_probabilities(search_model, CLIPProcessor.from_pretrained(SEARCH.model_name), features)

# NumPy dizisine dönüştür
query_vector = features.cpu().numpy().astype(np.float32)

# Kaydet
QUERY_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

output_path = QUERY_OUTPUT_DIR / "query_vector.npy"

scores = type_similarities(model, processor, validation_features)
np.save(output_path, query_vector)
TYPE_EVIDENCE_PATH.write_text(
    json.dumps({"vector_sha256": sha256(output_path.read_bytes()).hexdigest(), "scores": scores, "fc_probs": kind_scores}),
    encoding="utf-8",
)

print("\nSorgu vektörü başarıyla kaydedildi!")
print("Vektör boyutu:", query_vector.shape)
print("Kayıt konumu:", output_path)
