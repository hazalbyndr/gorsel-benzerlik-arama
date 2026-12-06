import faiss
import numpy as np
import csv
import json

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
EMBEDDINGS_DIR = ROOT / "data" / "embeddings"

INDEX_PATH = EMBEDDINGS_DIR / "full_index.faiss"
CATALOG_PATH = EMBEDDINGS_DIR / "full_catalog.csv"
QUERY_PATH = EMBEDDINGS_DIR / "text_query_vector.npy"
RESULTS_PATH = EMBEDDINGS_DIR / "text_search_results.json"

TOP_K = 10


def search_text(
    query_path=QUERY_PATH,
    results_path=RESULTS_PATH,
    search_mode="text"
):

    # FAISS indeksini yukle
    index = faiss.read_index(str(INDEX_PATH))

    # Urun katalogunu yukle
    with open(
        CATALOG_PATH,
        "r",
        encoding="utf-8",
        newline=""
    ) as f:
        products = list(csv.DictReader(f))

    # Indeks ve katalog uyumlulugu
    if index.ntotal != len(products):
        raise ValueError(
            "FAISS indeksi ve katalog uyumsuz."
        )

    # Metin embedding dosyasini yukle
    query_vector = np.load(query_path)
    query_vector = query_vector.astype(np.float32)

    if query_vector.shape != (1, index.d):
        raise ValueError("Metin vektoru boyutu hatali.")

    # Benzerlik aramasi
    scores, indices = index.search(
        query_vector,
        TOP_K
    )

    results = []

    for score, idx in zip(scores[0], indices[0]):

        if idx < 0 or idx >= len(products):
            continue

        product = products[int(idx)]

        # Normalizasyonlu vektorlerde kosinus benzerligi
        if index.metric_type == faiss.METRIC_INNER_PRODUCT:
            similarity = float(score)

        elif index.metric_type == faiss.METRIC_L2:
            similarity = 1.0 - float(score) / 2.0

        else:
            raise ValueError("Desteklenmeyen FAISS metrigi.")

        results.append({
            "rank": len(results) + 1,
            "image_path": product["image_path"],
            "category": product.get("category", ""),
            "score": similarity,
            "clip_score": similarity
        })

    # Sonuclari JSON dosyasina kaydet
    output = {
        "search_mode": search_mode,
        "results": results
    }

    with open(
    results_path,
    "w",
    encoding="utf-8"
) as f:
        json.dump(
            output,
            f,
            indent=4,
            ensure_ascii=False
        )

    # Terminal sonuclari
    print("\nMETINLE ARAMA SONUCLARI\n")

    for product in results:

        print(
            f"{product['rank']}. Sonuc | "
            f"Skor: {product['score']:.4f}"
        )

        print(product["image_path"])
        print("-" * 50)

    print("\nArama sonuclari kaydedildi.")

    return output


if __name__ == "__main__":
    search_text()