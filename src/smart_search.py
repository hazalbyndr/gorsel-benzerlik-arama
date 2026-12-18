import os

import cv2
import faiss
import numpy as np
from PIL import Image

from color_check import active_colors, is_dominant, load_table, verified_paths
from color_similarity import calculate_color_similarity
from fashion_catalog import (
    catalog_colors, color_affinity, matches_constraints, matches_kind, palette_colors, infer_kind, product_kind, excluded_with_related, label_score,
)
from image_ranking import read_features
from product_comparison import compare_shapes
from product_views import prefer_front_views
from project_paths import catalog_image_path


TOP_K = 10
# DENEME: GIYBUL_PIXEL_COLOR=1 ile renk puani katalog etiketine ek olarak gorselin
# gercek baskin rengiyle de hesaplanir. Varsayilan kapalidir.
PIXEL_COLOR = os.environ.get("GIYBUL_PIXEL_COLOR") == "1"
VISUAL_BUDGET = 150 if PIXEL_COLOR else 70
CATALOG_BUDGET = 2500
# Dogru renkli sonuc yetmezse benzerlik sirasindaki sonraki adaylar taranir (en fazla EXTRA_LIMIT).
EXTRA_STEP, EXTRA_LIMIT = 100, 300


def cosine(index, score):
    if index.metric_type == faiss.METRIC_INNER_PRODUCT:
        return float(score)
    if index.metric_type == faiss.METRIC_L2:
        return 1.0 - float(score) / 2.0
    raise ValueError("Desteklenmeyen FAISS metrigi.")


def nearest(index, vector, size):
    scores, indices = index.search(vector, min(index.ntotal, size))
    return [(int(i), cosine(index, score)) for score, i in zip(scores[0], indices[0]) if i >= 0]


def query_weights(intent, has_image, text_weight=None):
    weights = automatic_weights(intent, has_image)
    if text_weight is None or not has_image:
        return weights
    # Kullanici kaydiricisi: yazilan metnin payi text_weight, fotografin payi 1 - text_weight olur.
    # Metinde renk yazildiysa renk puani metne, yazilmadiysa fotografa aittir.
    text_side = {"text", "color"} if intent.colors else {"text"}
    totals = {side: sum(v for k, v in weights.items() if (k in text_side) == side) for side in (True, False)}
    share = {True: text_weight, False: 1.0 - text_weight}
    return {k: v / totals[k in text_side] * share[k in text_side] for k, v in weights.items()}


def automatic_weights(intent, has_image):
    if not has_image:
        return {"text": 0.75, "color": 0.25} if intent.colors else {"text": 1.0}
    only_type = intent.kinds and not (intent.colors or intent.excluded_colors or intent.modifiers or intent.remainder)
    if only_type:  # yalniz urun turu yazildi/secildi: asil sorgu fotograftir
        return {"image": 0.45, "text": 0.15, "shape": 0.15, "color": 0.25}
    if intent.only_color:
        return {"image": 0.42, "text": 0.10, "shape": 0.18, "color": 0.30}
    if intent.colors:
        return {"image": 0.26, "text": 0.39, "shape": 0.12, "color": 0.23}
    if intent.excluded_colors:
        return {"image": 0.43, "text": 0.42, "shape": 0.15}
    return {"image": 0.30, "text": 0.49, "shape": 0.15, "color": 0.06}


def stretch(values):
    """Puanlari 0-1 araligina ceker: gorsel-metin kosinusleri cok dar bir aralikta kalir."""
    return (values - values.min()) / max(float(values.max() - values.min()), 1e-9)


def combine(scores, weights, type_match):
    available = [(scores[name], weight) for name, weight in weights.items() if scores.get(name) is not None]
    score = sum(value * weight for value, weight in available) / sum(weight for _, weight in available)
    return (score + 0.15 * type_match) / 1.15 if type_match is not None else score


def candidate_pool(index, products, text_vector, visual_vector, intent, target, weights):
    positions = {position for position, _ in nearest(index, text_vector, 240)}
    if visual_vector is not None:
        positions.update(position for position, _ in nearest(index, visual_vector, 140))
        mixed = weights["image"] * visual_vector + weights["text"] * text_vector
        faiss.normalize_L2(mixed)
        positions.update(position for position, _ in nearest(index, mixed, 200))

    if intent.colors or intent.plain or intent.flat:
        matches = []
        for i, product in enumerate(products):
            if target and not matches_kind(product, target):
                continue
            if not matches_constraints(product, intent):
                continue
            if intent.colors and not catalog_colors(product.get("color")).intersection(intent.colors):
                continue
            matches.append(i)
        if len(matches) > CATALOG_BUDGET:
            matches = [matches[i * len(matches) // CATALOG_BUDGET] for i in range(CATALOG_BUDGET)]
        positions.update(matches)
    return sorted(positions)


def color_verifier(products, colors, intent, target):
    """Urunun piksel rengi istenen renk mi? Turu biliniyorsa yanlis tur de eklenmez."""
    table = load_table()

    def verified(position):
        product = products[position]
        shares = table.get(product["image_path"])
        return (shares is not None and is_dominant(shares, colors)
                and (not target or matches_kind(product, target))
                and matches_constraints(product, intent))

    return verified


def verified_pool(index, products, positions, vector, verified, table, colors):
    """Dogrulanan adaylar. 10'dan azsa, kataloktaki dogrulanmis urunler kaynaga benzerlik
    sirasiyla 100'er 100'er eklenir (toplam en fazla EXTRA_LIMIT)."""
    found = [position for position in positions if verified(position)]
    if len(found) >= TOP_K:
        return sorted(found)
    seen = set(positions)
    ok = verified_paths(table, colors)
    extra = [i for i, product in enumerate(products) if i not in seen and product["image_path"] in ok and verified(i)]
    if extra:
        similarity = index.reconstruct_batch(np.asarray(extra, dtype=np.int64)) @ vector[0]
        extra = [extra[i] for i in np.argsort(-similarity)[:EXTRA_LIMIT]]
    for start in range(0, EXTRA_LIMIT, EXTRA_STEP):
        if len(found) >= TOP_K:
            break
        found += extra[start:start + EXTRA_STEP]
    return sorted(found)


def rank_query(index, products, text_vector, intent, *, image_path=None, visual_vector=None, text_weight=None):
    cv2.setNumThreads(1)
    weights = query_weights(intent, visual_vector is not None, text_weight)
    inferred = infer_kind(products, nearest(index, visual_vector, 16)) if visual_vector is not None else ""
    target = intent.kinds or ((inferred,) if inferred else ())
    positions = candidate_pool(index, products, text_vector, visual_vector, intent, target, weights)
    colors = active_colors(intent)
    if colors:
        vector = visual_vector if visual_vector is not None else text_vector
        positions = verified_pool(index, products, positions, vector, color_verifier(products, colors, intent, target),
                                  load_table(), colors)
    if colors:
        # Renk artik sart olarak dogrulandi; siralamayi gorsel, bicim ve metin benzerligi belirler.
        weights = {name: weight for name, weight in weights.items() if name != "color"}
    if not positions:
        return [], inferred

    embeddings = index.reconstruct_batch(np.asarray(positions, dtype=np.int64))
    text_scores = embeddings @ text_vector[0]
    visual_scores = embeddings @ visual_vector[0] if visual_vector is not None else [None] * len(positions)
    # Kaydirici kullanildiginda siralama olceklenmis puanlarla yapilir; raporlanan puanlar ham kalir.
    stretched = {}
    if text_weight is not None and visual_vector is not None:
        stretched = {
            position: {"text": float(text), "image": float(image)}
            for position, text, image in zip(positions, stretch(text_scores), stretch(visual_scores))
        }
    scored = []
    for position, semantic, visual in zip(positions, text_scores, visual_scores):
        product = products[position]
        if not matches_constraints(product, intent):
            continue
        labels = catalog_colors(product.get("color"))
        type_match = matches_kind(product, target) if target else None
        scores = {
            "text": float(semantic),
            "image": float(visual) if visual is not None else None,
            "color": label_score(product.get("color"), intent) if intent.colors else None,
        }
        if colors:
            scores["color"] = None  # sart olarak dogrulandi; puana katilmaz
        scaled = stretched.get(position, {})
        total = combine({**scores, **scaled}, weights, type_match)
        scored.append((total, product, labels, type_match, scores, scaled))

    scored.sort(key=lambda item: item[0], reverse=True)
    query_color, query_shape = None, None
    if image_path is not None:
        query_color, _, query_shape = read_features(image_path, describe=True, include_texture=False, retry_mask=True)

    results = []
    for _, product, labels, type_match, scores, scaled in scored:
        if len(results) == VISUAL_BUDGET:
            break
        path = catalog_image_path(product["image_path"])
        if not path.is_file() or (image_path is not None and path.resolve() == image_path):
            continue
        need_palette = (
            (not labels and (intent.colors or intent.excluded_colors))
            or (query_color is not None and "color" in weights and not intent.colors)
            or (PIXEL_COLOR and bool(intent.colors) and bool(labels))
        )
        if need_palette or query_shape is not None:
            try:
                color, _, shape = read_features(
                    path, describe=query_shape is not None, include_texture=False, retry_mask=query_shape is not None
                )
            except (OSError, Image.DecompressionBombError):
                continue
            if intent.excluded_colors and not labels:
                estimated = palette_colors(color)
                if not estimated or estimated.intersection(excluded_with_related(intent.excluded_colors)):
                    continue
            if colors:
                pass
            elif intent.colors and not labels:
                scores["color"] = color_affinity(color, intent.colors)
            elif PIXEL_COLOR and intent.colors:
                scores["color"] = 0.5 * scores["color"] + 0.5 * color_affinity(color, intent.colors)
            elif query_color is not None and not intent.colors and "color" in weights:
                scores["color"] = calculate_color_similarity(query_color, color)
            scores["shape"] = compare_shapes(query_shape, shape)

        results.append({
            "image_path": product["image_path"],
            "category": product["category"],
            "subcategory": product["subcategory"],
            "product_kind": product_kind(product),
            "catalog_color": product.get("color", ""),
            "score": combine({**scores, **scaled}, weights, type_match),
            "text_score": scores["text"],
            "image_score": scores["image"],
            "color_score": scores["color"],
            "shape_score": scores.get("shape"),
        })

    results.sort(key=lambda item: item["score"], reverse=True)
    results = prefer_front_views(results, TOP_K)[:TOP_K]
    for rank, result in enumerate(results, 1):
        result["rank"] = rank
    return results, inferred
