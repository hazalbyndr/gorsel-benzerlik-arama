
from pathlib import Path
import csv
import json
import sys

import cv2
import faiss
import numpy as np

from image_ranking import rerank_images
from product_views import prefer_front_views
from fashion_catalog import infer_kind
from query_intent import KINDS

# Proje yolları
from project_paths import ROOT, QUERY_OUTPUT_DIR, catalog_image_path
from model_config import SEARCH

INDEX_PATH, CATALOG_PATH = SEARCH.index_path, SEARCH.catalog_path

QUERY_PATH = QUERY_OUTPUT_DIR / "query_vector.npy"
RESULTS_PATH = QUERY_OUTPUT_DIR / "search_results.json"

TOP_K = 10
CANDIDATE_K = 100

LOW_SIMILARITY_THRESHOLD = SEARCH.low_similarity_threshold

# Sorgu görselinin yolu (varsa)
query_image = None

if len(sys.argv) > 1:
    query_image = Path(sys.argv[1]).expanduser()
    if not query_image.is_absolute():
        query_image = ROOT / query_image
    query_image = query_image.resolve()

# Hazır FAISS indeksini yükle
index = faiss.read_index(str(INDEX_PATH))

# Sorgu vektörünü yükle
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
    raise ValueError("Sorgu ve FAISS vektör boyutları eşleşmiyor.")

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
    product_path = catalog_image_path(product["image_path"])
    if not product_path.is_file():
        continue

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
# FAISS adaylarını dört benzerlik sinyaliyle yeniden sırala.
if query_image is not None:
    # Keep small candidate masks from incurring thread-pool overhead.
    cv2.setNumThreads(1)
    results = rerank_images(query_image, results)

image_hits = [(int(idx), float(score)) for idx, score in zip(indices[0], scores[0]) if idx >= 0]
detected_kind = infer_kind(products, image_hits)

# En benzer 10 urunu sec
results = prefer_front_views(results, TOP_K)[:TOP_K]

# JSON dosyasına kaydet
output = {
    "query_path": str(query_image) if query_image else "",
    "detected_kind": KINDS[detected_kind][0] if detected_kind else None,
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
