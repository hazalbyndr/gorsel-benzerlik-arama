import faiss
import numpy as np
import csv
import json
import sys

import attributes
import features
from color_check import active_colors
from query_intent import KINDS, parse_query
from smart_search import rank_query

from project_paths import QUERY_OUTPUT_DIR, catalog_image_path
from model_config import SEARCH

INDEX_PATH, CATALOG_PATH = SEARCH.index_path, SEARCH.catalog_path

QUERY_PATH = QUERY_OUTPUT_DIR / "text_query_vector.npy"
RESULTS_PATH = QUERY_OUTPUT_DIR / "text_search_results.json"

TOP_K = 10


def search_text(
    query_path=QUERY_PATH,
    results_path=RESULTS_PATH,
    search_mode="text",
    *,
    text=None,
    image_path=None,
    visual_vector=None,
    text_weight=None,
    region_color=None,
    source_vector=None,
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

    inferred = ""
    color_filter = False
    attribute_filter = False
    if text is not None:
        intent = parse_query(text)
        if intent.unsupported:
            raise ValueError("GiyBul yalnızca giyim ve ayakkabı sorgularını destekler.")
        color_filter = bool(active_colors(intent))
        attribute_filter = attributes.gate_active(intent, visual_vector is not None)
        plan = features.load_plan() if visual_vector is not None else None
        if plan and features.gate_mask(products, plan) is not None:
            attribute_filter = True  # yazilan kol/yaka/boy gibi ozellikler kapi: uygun urun azsa liste kisa kalir
        results, inferred = rank_query(
            index, products, query_vector, intent, image_path=image_path, visual_vector=visual_vector,
            text_weight=text_weight, region_color=region_color, source_vector=source_vector,
        )
    else:
        # Benzerlik aramasi
        scores, indices = index.search(
            query_vector,
            TOP_K + 1
        )

        results = []

        for score, idx in zip(scores[0], indices[0]):

            if idx < 0 or idx >= len(products):
                continue

            product = products[int(idx)]
            if not catalog_image_path(product["image_path"]).is_file():
                continue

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

            if len(results) == TOP_K:
                break

    # Sonuclari JSON dosyasina kaydet
    output = {
        "search_mode": search_mode,
        "detected_kind": KINDS[inferred][0] if inferred else None,
        "color_filter": color_filter,
        "attribute_filter": attribute_filter,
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
    search_text(text=" ".join(sys.argv[1:]) if len(sys.argv) > 1 else None)
