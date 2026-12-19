"""Fotoğraftaki giysi bölgelerini bulur (tıklayarak ürün seçme için).

Kullanım: python src/segment_clothes.py <gorsel>
Çıktı (GIYBUL_QUERY_OUTPUT_DIR altında):
  segment_labels.png  -> uint8 etiket haritası (0 = arka plan / aranmayan bölge)
  segments.json       -> bulunan bölgeler ve etiket haritası boyutu
PyTorch ayrı süreçte çalışır; FAISS ile aynı süreçte birleştirilmez.
"""
import json
import sys

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageOps
from transformers import SegformerForSemanticSegmentation, SegformerImageProcessor

from project_paths import QUERY_OUTPUT_DIR

MODEL_NAME = "sayeed99/segformer-b3-fashion"
MAX_SIDE = 1024
MIN_AREA_RATIO = 0.02
# Boydan kombin fotoğraflarında ayakkabı fotoğrafın %0,1-1,6'sını kaplar; yalnız bu sınıf için düşük eşik.
MIN_AREA_BY_REGION = {13: 0.001}

# Modelin sınıf numarası -> (bölge numarası, Türkçe ad). Ayakkabılar tek bölgede birleşir.
CLASS_TO_REGION = {
    1: (1, "Gömlek / Bluz"), 2: (2, "Tişört / Üst"), 3: (3, "Kazak"), 4: (4, "Hırka"),
    5: (5, "Ceket"), 6: (6, "Yelek"), 10: (7, "Mont / Palto"), 7: (8, "Pantolon"),
    8: (9, "Şort"), 9: (10, "Etek"), 11: (11, "Elbise"), 12: (12, "Tulum"), 24: (13, "Ayakkabı"),
}
# Yaka, kol, cep gibi parçalar en yakın giysiye eklenir.
PART_CLASSES = [28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46]


def assign_parts(classes):
    """Parça sınıflarını (kol, yaka...) en yakın giysi sınıfına çevirir."""
    from scipy.ndimage import distance_transform_edt

    garment = np.isin(classes, list(CLASS_TO_REGION))
    parts = np.isin(classes, PART_CLASSES)
    if not parts.any() or not garment.any():
        return
    _, (iy, ix) = distance_transform_edt(~garment, return_indices=True)
    classes[parts] = classes[iy[parts], ix[parts]]


def main():
    image = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert("RGB")
    scale = min(1, MAX_SIDE / max(image.size))
    if scale < 1:
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)

    processor = SegformerImageProcessor.from_pretrained(MODEL_NAME)
    model = SegformerForSemanticSegmentation.from_pretrained(MODEL_NAME).eval()
    with torch.inference_mode():
        logits = model(**processor(images=image, return_tensors="pt")).logits
        logits = F.interpolate(logits, size=(image.height, image.width), mode="bilinear", align_corners=False)
        classes = logits.argmax(dim=1)[0].numpy()

    labels = np.zeros(classes.shape, dtype=np.uint8)
    names = {}
    assign_parts(classes)
    for class_id, (region_id, name) in CLASS_TO_REGION.items():
        labels[classes == class_id] = region_id
        names[region_id] = name

    regions = []
    for region_id, name in sorted(names.items()):
        area = float((labels == region_id).mean())
        if area >= MIN_AREA_BY_REGION.get(region_id, MIN_AREA_RATIO):
            regions.append({"id": region_id, "name": name, "area": round(area, 4)})
        else:
            labels[labels == region_id] = 0

    QUERY_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    Image.fromarray(labels).save(QUERY_OUTPUT_DIR / "segment_labels.png")
    with open(QUERY_OUTPUT_DIR / "segments.json", "w", encoding="utf-8") as f:
        json.dump({"width": image.width, "height": image.height, "regions": regions}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
