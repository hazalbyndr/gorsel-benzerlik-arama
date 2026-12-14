import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from color_similarity import (
    extract_color_histogram,
    calculate_color_similarity
)

from project_paths import QUERY_OUTPUT_DIR, catalog_image_path

RESULTS_PATH = QUERY_OUTPUT_DIR / "search_results.json"

# Önceki arama sonuçlarını oku
with open(RESULTS_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

# Sorgu görselinin renk histogramını çıkar
query_path = ROOT / data["query_path"]
query_hist = extract_color_histogram(query_path)

print("\n===== RENK BENZERLIGI TESTI =====\n")

# Her ürünün renk benzerliğini hesapla
for rank, product in enumerate(data["results"], start=1):

    image_path = catalog_image_path(product["image_path"])

    product_hist = extract_color_histogram(image_path)

    color_score = calculate_color_similarity(
        query_hist,
        product_hist
    )

    clip_score = product.get("clip_score", product["score"])
    print(
        f"{rank}. Sonuc | "
        f"CLIP: {clip_score:.3f} | "
        f"Renk: {color_score:.3f}"
    )