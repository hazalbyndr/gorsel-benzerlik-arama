
from pathlib import Path
import csv
import json
import sys

import faiss
import numpy as np

from color_similarity import (
    extract_color_histogram,
    calculate_color_similarity
)

# Proje yolları
ROOT = Path(__file__).resolve().parent.parent
EMBEDDINGS = ROOT / "data" / "embeddings"

INDEX_PATH = EMBEDDINGS / "full_index.faiss"
CATALOG_PATH = EMBEDDINGS / "full_catalog.csv"
QUERY_PATH = EMBEDDINGS / "query_vector.npy"
RESULTS_PATH = EMBEDDINGS / "search_results.json"

TOP_K = 10
CANDIDATE_K = 100

CLIP_WEIGHT = 0.75
COLOR_WEIGHT = 0.25
LOW_SIMILARITY_THRESHOLD = 0.65

# Sorgu görselinin yolu (varsa)
query_image = None

if len(sys.argv) > 1:
    query_image = Path(sys.argv[1]).expanduser()
    if not query_image.is_absolute():
        query_image = ROOT / query_image
    query_image = query_image.resolve()

# Hazır FAISS indeksini yükle
index = faiss.read_index(str(INDEX_PATH))

# CLIP sorgu vektörünü yükle
query_vector = np.load(QUERY_PATH)
query_vector = np.ascontiguousarray(
    query_vector.reshape(1, -1),
    dtype=np.float32
)

faiss.normalize_L2(query_vector)

# Ürün kataloğunu yükle
with open(CATALOG_PATH, "r", encoding="utf-8", newline="") as f:
    products = list(csv.DictReader(f))

# İndeks kontrolleri
if index.ntotal != len(products):
    raise ValueError("İndeks ve katalog ürün sayıları eşleşmiyor.")

if index.d != query_vector.shape[1]:
    raise ValueError("CLIP ve FAISS vektör boyutları eşleşmiyor.")

print("FAISS indeksindeki ürün sayısı:", index.ntotal)

# En benzer ürünleri ara
scores, indices = index.search(
    query_vector, CANDIDATE_K + 1
)

results = []

for score, idx in zip(scores[0], indices[0]):
    if idx < 0:
        continue

    product = products[int(idx)]
    product_path = Path(product["image_path"])

    if not product_path.is_absolute():
        product_path = ROOT / product_path

    # Sorgu görselinin kendisini atla
    if query_image is not None:
        if product_path.resolve() == query_image:
            continue

    results.append({
        "image_path": product["image_path"],
        "category": product.get("category", ""),
        "subcategory": product.get("subcategory", ""),
        "gender": product.get("gender", ""),
        "color": product.get("color", ""),
        "description": product.get("description", ""),
        "score": float(score)
    })

    if len(results) == CANDIDATE_K:
        break
# En yuksek ham CLIP skorunu belirle
best_clip_score = max(
    (product["score"] for product in results),
    default=None
)

low_similarity = (
    best_clip_score is not None
    and best_clip_score < LOW_SIMILARITY_THRESHOLD
)

if low_similarity:
    print("\n===== DUSUK BENZERLIK UYARISI =====")
    print(
        "Aradığınız ürüne yüksek benzerlik gösteren "
        "bir ürün bulunamadı. Kataloğumuzdaki en yakın "
        "ürünler aşağıda listelenmiştir."
    )
# Renk analizi ve hibrit yeniden siralama
if query_image is not None:

    query_hist = extract_color_histogram(query_image)

    for product in results:

        image_path = ROOT / product["image_path"]

        product_hist = extract_color_histogram(image_path)

        color_score = calculate_color_similarity(
            query_hist,
            product_hist
        )

        clip_score = product["score"]

        hybrid_score = (
            CLIP_WEIGHT * clip_score
            + COLOR_WEIGHT * color_score
        )

        product["clip_score"] = clip_score
        product["color_score"] = color_score
        product["score"] = hybrid_score

    results.sort(
        key=lambda product: product["score"],
        reverse=True
    )

# En benzer 10 urunu sec
results = results[:TOP_K]

# JSON dosyasına kaydet
output = {
    "query_path": str(query_image) if query_image else "",
    "best_clip_score": best_clip_score,
    "low_similarity": low_similarity,
    "results": results
}

with open(RESULTS_PATH, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=4, ensure_ascii=False)

print("\nEn benzer ürünler:")

for rank, product in enumerate(results, start=1):
    print(
        f"{rank}. {product['image_path']} "
        f"| Benzerlik: {product['score']:.4f}"
    )

print("\nSonuçlar kaydedildi:", RESULTS_PATH)
