
from pathlib import Path
import sys

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import CLIPModel, CLIPProcessor
from image_validator import validate_image

# Proje yolları
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
EMBEDDINGS_DIR = DATA_DIR / "embeddings"

# CLIP modeli
MODEL_NAME = "openai/clip-vit-base-patch32"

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

# Görseli CLIP'e hazırla
inputs = processor(
    images=query_image,
    return_tensors="pt"
)

# Görsel özelliklerini çıkar
with torch.no_grad():
    vision_outputs = model.vision_model(
        pixel_values=inputs["pixel_values"]
    )

    pooled_output = vision_outputs.pooler_output

    features = model.visual_projection(
        pooled_output
    )

# Vektörü normalize et
features = F.normalize(features, p=2, dim=-1)

# NumPy dizisine dönüştür
query_vector = features.cpu().numpy().astype(np.float32)

# Kaydet
EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)

output_path = EMBEDDINGS_DIR / "query_vector.npy"

np.save(output_path, query_vector)

print("\nSorgu vektörü başarıyla kaydedildi!")
print("Vektör boyutu:", query_vector.shape)
print("Kayıt konumu:", output_path)
