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
from product_comparison import compare_shapes, compare_textures
from product_views import prefer_front_views
import attributes
import features
import kind_table
import region_color as region
from project_paths import catalog_image_path


TOP_K = 10
# DENEME: GIYBUL_PIXEL_COLOR=1 ile renk puani katalog etiketine ek olarak gorselin
# gercek baskin rengiyle de hesaplanir. Varsayilan kapalidir.
PIXEL_COLOR = os.environ.get("GIYBUL_PIXEL_COLOR") == "1"
VISUAL_BUDGET = 150 if PIXEL_COLOR else 70
CATALOG_BUDGET = 2500
GATE_SEARCH = 600  # tur kapisi acikken metin ve gorsel yakinlik aramasinin aday sayisi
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


def final_score(scores, scaled, weights, type_match, use_fit):
    total = combine({**scores, **scaled}, weights, type_match)
    return region.adjusted(total, scores["color"], type_match) if use_fit else total


def region_agreement(products, intent, visual_vector, mode):
    """Tiklayarak secilen urun icin renk uyumu (her katalog satiri); kosullar yoksa None (eski davranis).
    Kullanici metinde renk yazdiysa o gecerlidir."""
    if not mode or any(part not in region.BASE_MODES for part in mode.split("+")) or visual_vector is None \
            or intent.colors or intent.excluded_colors:
        return None
    query = region.load_query_colors()
    matrix = region.aligned_probabilities(products) if query is not None else None
    return None if matrix is None else region.agreement(query, matrix)


def widen_for_color(index, products, positions, vector, target, agreement, mode="full"):
    """Ayni turde ve renk uyumlu urunleri katalog genelinden gorsel benzerlige gore ekler (en cok EXTRA_LIMIT).
    floor: ek urunun benzerligi baslangic havuzunun FLOOR_RANK. urunundan dusukse eklenmez.
    lazy: baslangic havuzunda yeterli renk uyumlu ve gorsel olarak yakin urun varsa hic eklenmez."""
    seen = set(positions)
    same_kind = lambda i: not target or (matches_kind(products[i], target) and region.plausible_kind(products[i], target))
    pool_similarity = None
    if region.has(mode, "lazy") or region.has(mode, "floor"):
        pool = [i for i in positions if same_kind(i)]
        if pool:
            pool_similarity = dict(zip(pool, index.reconstruct_batch(np.asarray(pool, dtype=np.int64)) @ vector[0]))
    if region.has(mode, "lazy") and pool_similarity:
        nearest_pool = sorted(pool_similarity, key=pool_similarity.get, reverse=True)[:region.LAZY_LOOKUP]
        if sum(agreement[i] >= region.LAZY_AGREEMENT for i in nearest_pool) >= TOP_K:
            return positions
    extra = [i for i in np.flatnonzero(agreement >= region.EXTRA_MIN_AGREEMENT) if int(i) not in seen and same_kind(int(i))]
    if not extra:
        return positions
    similarity = index.reconstruct_batch(np.asarray(extra, dtype=np.int64)) @ vector[0]
    if region.has(mode, "floor") and pool_similarity:
        ranked = sorted(pool_similarity.values(), reverse=True)
        floor = ranked[min(region.FLOOR_RANK, len(ranked)) - 1] - region.FLOOR_MARGIN
        keep = similarity >= floor
        extra, similarity = [i for i, k in zip(extra, keep) if k], similarity[keep]
    best = [extra[i] for i in np.argsort(-similarity)[:region.EXTRA_LIMIT]]
    return sorted(seen | {int(i) for i in best})


def kind_gated_pool(index, products, positions, text_vector, visual_vector, intent, override=None):
    """Kullanici metinde tur yazmadiysa kaynak urunun (guvenilir) turunu/ust grubunu kapi olarak uygular.

    Tur yalniz puan bonusu degildir: kapidan gecmeyen adaylar havuza girmez. Kapidan once havuz, kapiya uyan
    daha cok adayla genisletilir ki kapi listeyi bosaltmasin; uygun urun azsa liste kisa kalir."""
    if visual_vector is None or intent.kinds:
        return positions
    target = ("kind", override) if override else kind_table.source_target()
    if target is None or kind_table.load_table() is None or not kind_table.enabled():
        return positions
    wider = set(positions)
    for vector in (visual_vector, text_vector):
        wider.update(position for position, _ in nearest(index, vector, GATE_SEARCH))
    return kind_table.gate(products, sorted(wider), target)


def attribute_gated_pool(index, products, positions, visual_vector, intent):
    """Kullanicinin istedigi ozellik (renk, desen, malzeme) kapi olur: saglamayan urun havuza girmez.

    Tur yazilmadiysa ve kaynak gorsel varsa calisir. Ozelligi saglayan urunler arasindan kaynak gorsele
    (varsa ozelligi degistirilmis sorgu vektorune) en yakin olanlar havuza eklenir; uygun urun azsa liste kisa kalir."""
    if visual_vector is None or intent.kinds or not attributes.gate_enabled():
        return positions
    wanted = attributes.requested(intent)
    mask = attributes.passing_rows(products, wanted) if wanted else None
    if mask is None:
        return positions
    parameters = faiss.SearchParameters()
    parameters.sel = faiss.IDSelectorBatch(np.flatnonzero(mask).astype(np.int64))
    _, found = index.search(visual_vector, min(index.ntotal, 4000), params=parameters)
    candidates = [int(i) for i in found[0] if i >= 0]
    target = kind_table.source_target()
    if target is not None:
        candidates = kind_table.gate(products, candidates, target)
    kept = [p for p in positions if mask[p]]
    return sorted(set(kept) | set(candidates[:attributes.POOL_LIMIT]))


def feature_gated_pool(index, products, positions, visual_vector, mask, override=None):
    """Kullanicinin yazdigi yeni ozellikler (kol, yaka, boy, paca, konc) kapi olur: saglamayan urun havuza girmez.

    Ozelligi saglayan urunler arasindan kaynak gorsele en yakin olanlar havuza eklenir; uygun urun azsa liste kisa kalir."""
    parameters = faiss.SearchParameters()
    parameters.sel = faiss.IDSelectorBatch(np.flatnonzero(mask).astype(np.int64))
    _, found = index.search(visual_vector, min(index.ntotal, 4000), params=parameters)
    candidates = [int(i) for i in found[0] if i >= 0]
    target = ("kind", override) if override else kind_table.source_target()
    if target is not None:
        candidates = kind_table.gate(products, candidates, target)
    kept = [p for p in positions if mask[p]]
    return sorted(set(kept) | set(candidates[:attributes.POOL_LIMIT]))


def rank_query(index, products, text_vector, intent, *, image_path=None, visual_vector=None, text_weight=None,
               region_color=None, source_vector=None):
    cv2.setNumThreads(1)
    weights = query_weights(intent, visual_vector is not None, text_weight)
    # Ozellik bazli hibrit sorgu (src/features.py): kaynak ozellikleri + kullanicinin degistirdikleri.
    plan = features.load_plan() if visual_vector is not None else None
    feature_mask = features.gate_mask(products, plan) if plan else None
    bonus, bonus_max = features.feature_bonus(products, plan) if plan else (None, 0.0)
    if plan and features.conflicts_with_shape(plan):
        weights = {name: weight for name, weight in weights.items() if name != "shape"}  # eski siluet degisen ozellikle catisir
    inferred = infer_kind(products, nearest(index, visual_vector if source_vector is None else source_vector, 16),
                          use_fashionclip=True) if visual_vector is not None else ""
    target = intent.kinds or ((inferred,) if inferred else ())
    # Kullanici istegi kaynagin turunu degistiriyorsa (ornegin topuksuz + topuklu ayakkabi -> duz ayakkabi) eski tur catismaz.
    kind_override = plan["final_kind"] if plan and plan.get("kind") and plan.get("final_kind") != plan["kind"] \
        and not intent.kinds else None
    if kind_override:
        target = (kind_override,)
    positions = candidate_pool(index, products, text_vector, visual_vector, intent, target, weights)
    positions = kind_gated_pool(index, products, positions, text_vector, visual_vector, intent, kind_override)
    positions = attribute_gated_pool(index, products, positions, visual_vector, intent)
    if feature_mask is not None:
        positions = feature_gated_pool(index, products, positions, visual_vector, feature_mask, kind_override)
    colors = active_colors(intent)
    if colors:
        vector = visual_vector if visual_vector is not None else text_vector
        positions = verified_pool(index, products, positions, vector, color_verifier(products, colors, intent, target),
                                  load_table(), colors)
    if colors:
        # Renk artik sart olarak dogrulandi; siralamayi gorsel, bicim ve metin benzerligi belirler.
        weights = {name: weight for name, weight in weights.items() if name != "color"}
    fit = None if colors else region_agreement(products, intent, visual_vector, region_color)
    if fit is not None and "color" in weights:
        weights = {**weights, "color": region.COLOR_WEIGHT, "texture": region.TEXTURE_WEIGHT}
        if "shape" in weights:
            weights["shape"] = region.SHAPE_WEIGHT
    if fit is not None and region_color != "score":
        positions = widen_for_color(index, products, positions, visual_vector, target, fit, region_color)
    if not positions:
        return [], inferred

    embeddings = index.reconstruct_batch(np.asarray(positions, dtype=np.int64))
    text_scores = embeddings @ text_vector[0]
    visual_scores = embeddings @ visual_vector[0] if visual_vector is not None else [None] * len(positions)
    # Kaydirici kullanildiginda siralama olceklenmis puanlarla yapilir; raporlanan puanlar ham kalir.
    stretched = {}
    if fit is not None and region.has(region_color, "balanced"):
        # Dengeli siralama: gorsel benzerlik havuz icinde 0-1'e olceklenir ve daha fazla agirlik alir.
        weights = {**weights, "image": region.BALANCED_IMAGE_WEIGHT}
        stretched = {position: {"image": float(image)} for position, image in zip(positions, stretch(visual_scores))}
    elif text_weight is not None and visual_vector is not None:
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
        if fit is not None and type_match:
            type_match = region.plausible_kind(product, target)
        scores = {
            "text": float(semantic),
            "image": float(visual) if visual is not None else None,
            "color": label_score(product.get("color"), intent) if intent.colors else None,
        }
        if colors:
            scores["color"] = None  # sart olarak dogrulandi; puana katilmaz
        if fit is not None:
            scores["color"] = float(fit[position])  # secilen urunun renk dagilimiyla uyum
        scaled = stretched.get(position, {})
        total = combine({**scores, **scaled}, weights, type_match)
        if fit is not None:
            total = region.adjusted(total, fit[position], type_match)
        if bonus is not None:
            scores["bonus"] = float(bonus[position])
            total = (total + scores["bonus"]) / (1.0 + bonus_max)  # puan 1'i asmaz, siralama bonusu korur
        scored.append((total, product, labels, type_match, scores, scaled))

    scored.sort(key=lambda item: item[0], reverse=True)
    query_color, query_texture, query_shape = None, None, None
    if image_path is not None:
        query_color, query_texture, query_shape = read_features(
            image_path, describe=True, include_texture=fit is not None, retry_mask=True
        )

    results = []
    for _, product, labels, type_match, scores, scaled in scored:
        if len(results) == VISUAL_BUDGET:
            break
        path = catalog_image_path(product["image_path"])
        if not path.is_file() or (image_path is not None and path.resolve() == image_path):
            continue
        need_palette = (
            (not labels and (intent.colors or intent.excluded_colors))
            or (query_color is not None and "color" in weights and not intent.colors and fit is None)
            or (PIXEL_COLOR and bool(intent.colors) and bool(labels))
        )
        if need_palette or query_shape is not None:
            try:
                color, texture, shape = read_features(
                    path, describe=query_shape is not None, include_texture=fit is not None,
                    retry_mask=query_shape is not None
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
            elif fit is not None:
                pass  # renk uyumu tablodan geldi; piksel renk benzerligi kullanilmaz
            elif query_color is not None and not intent.colors and "color" in weights:
                scores["color"] = calculate_color_similarity(query_color, color)
            scores["shape"] = compare_shapes(query_shape, shape)
            if fit is not None:
                match = compare_textures(query_texture, texture)
                scores["texture"] = match.score if match is not None else None

        results.append({
            "image_path": product["image_path"],
            "category": product["category"],
            "subcategory": product["subcategory"],
            "product_kind": product_kind(product),
            "catalog_color": product.get("color", ""),
            "score": (final_score(scores, scaled, weights, type_match, fit is not None) + scores.get("bonus", 0.0))
            / (1.0 + bonus_max),
            "text_score": scores["text"],
            "image_score": scores["image"],
            "color_score": scores["color"],
            "shape_score": scores.get("shape"),
            "texture_score": scores.get("texture"),
        })

    results.sort(key=lambda item: item["score"], reverse=True)
    results = prefer_front_views(results, TOP_K)[:TOP_K]
    for rank, result in enumerate(results, 1):
        result["rank"] = rank
    return results, inferred
