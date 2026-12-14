
import json
from pathlib import Path

import matplotlib.pyplot as plt
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
from project_paths import QUERY_OUTPUT_DIR, catalog_image_path

RESULTS_PATH = QUERY_OUTPUT_DIR / "search_results.json"
OUTPUT_PATH = QUERY_OUTPUT_DIR / "search_results.png"

# Arama sonuçlarını yükle
with open(RESULTS_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

query_path = Path(data["query_path"])
results = data["results"]

if not query_path.is_absolute():
    query_path = ROOT / query_path

if not query_path.is_file():
    raise FileNotFoundError(
        f"Sorgu görseli bulunamadı: {query_path}"
    )

# Sorgu görseli + 10 benzer ürün
fig, axes = plt.subplots(2, 6, figsize=(18, 8))
axes = axes.flatten()

# Sorgu görseli
with Image.open(query_path) as image:
    axes[0].imshow(image.convert("RGB"))

axes[0].set_title("SORGU GÖRSELİ", fontweight="bold")
axes[0].axis("off")

# Benzer ürünler
for i, product in enumerate(results[:10], start=1):
    image_path = Path(product["image_path"])

    if not image_path.is_absolute():
        image_path = catalog_image_path(image_path)

    with Image.open(image_path) as image:
        axes[i].imshow(image.convert("RGB"))

    axes[i].set_title(
        f"{i}. Sonuç\nSkor: {product['score']:.3f}",
        fontsize=10
    )
    axes[i].axis("off")

# Kullanılmayan alanları gizle
for ax in axes[len(results[:10]) + 1:]:
    ax.axis("off")

plt.suptitle(
    "FindSimilar - Görsel Benzerlik Arama Motoru",
    fontsize=16
)

plt.tight_layout()

# Sonuçları kaydet
plt.savefig(OUTPUT_PATH, dpi=150, bbox_inches="tight")

print("Sonuç görseli kaydedildi:", OUTPUT_PATH)

# Görseli ekranda aç
plt.show()
