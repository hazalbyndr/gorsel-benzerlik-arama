import json
import os
import re
from hashlib import sha256

import cv2
import numpy as np

from project_paths import TYPE_EVIDENCE_PATH
from query_intent import RELATED_COLORS, catalog_colors

# FashionCLIP tür olasılığı bu değerin altındaysa tür zorlanmaz (eval/type_recognition/RAPOR.md: 0,70-0,80).
# torch içe aktarılmasın diye burada tutulur (FAISS ile aynı süreçte kullanılır).
CONFIDENCE = 0.80

SUBCATEGORIES = {
    "dresses": "dress", "sweaters": "sweater", "pants": "trousers", "denim": "trousers",
    "tees": "t-shirt", "graphic": "t-shirt", "blouses": "blouse", "shirts": "shirt",
    "jackets": "jacket", "suiting": "jacket", "skirts": "skirt", "shorts": "shorts",
    "rompers": "jumpsuit", "sweatshirts": "sweatshirt", "cardigans": "cardigan",
    "leggings": "leggings", "ankle": "boots", "mid-calf": "boots", "knee high": "boots",
    "over the knee": "boots", "boot": "boots", "sneakers and athletic shoes": "sneakers",
    "athletic": "sneakers", "heels": "heels", "heel": "heels", "slipper heels": "heels",
    "flat": "flats", "flats": "flats", "slipper flats": "flats", "loafers": "loafers",
}
FLAT_SUBCATEGORIES = {"flat", "flats", "slipper flats", "sneakers and athletic shoes", "athletic"}
PATTERN_WORDS = re.compile(r"\b(?:print(?:ed|s)?|stripe[ds]?|striped|plaid|floral|paisley|polka dots?|checkered|houndstooth|graphic)\b", re.I)
PLAIN_WORDS = re.compile(r"\b(?:solid(?:[- ]colou?r(?:ed)?)?|unpatterned)\b", re.I)

SWATCHES = {
    "black": [(13, 13, 17), (37, 34, 40)], "white": [(250, 250, 250), (226, 227, 230)],
    "cream": [(243, 234, 208), (221, 211, 182)],
    "purple": [(108, 42, 150), (64, 28, 90), (171, 127, 200)],
    "blue": [(26, 83, 167), (104, 160, 210), (19, 151, 161)], "navy": [(29, 42, 84), (24, 28, 56)],
    "red": [(184, 37, 48), (222, 40, 40)], "burgundy": [(103, 30, 50), (78, 22, 34)], "green": [(45, 130, 67), (90, 96, 51), (133, 185, 141)],
    "yellow": [(236, 202, 56), (186, 139, 24)], "orange": [(232, 117, 37), (172, 72, 39)],
    "pink": [(231, 172, 191), (232, 140, 170)], "fuchsia": [(210, 30, 130), (225, 70, 150)], "gray": [(128, 128, 132), (75, 75, 81), (173, 173, 177)],
    "brown": [(99, 61, 39), (151, 99, 60)], "beige": [(207, 182, 145), (160, 136, 109)],
}
SWATCH_LAB = {
    name: cv2.cvtColor(np.array([rgb], dtype=np.float32) / 255, cv2.COLOR_RGB2LAB)[0]
    for name, rgb in SWATCHES.items()
}


def product_kind(product):
    subcategory = (product.get("subcategory") or "").casefold()
    description = (product.get("description") or "").casefold()
    if product.get("category") == "shoes" and "sandal" in description:
        return "sandals"
    return SUBCATEGORIES.get(subcategory) or ("shoes" if product.get("category") == "shoes" else "")


def matches_kind(product, kinds):
    return product_kind(product) in kinds or ("shoes" in kinds and product.get("category") == "shoes")


def predict_kind(products, hits):
    if not hits or hits[0][1] < 0.52:
        return ""
    counts = {}
    near = [(position, score) for position, score in hits[:16] if score >= hits[0][1] - 0.07]
    for position, _ in near:
        kind = product_kind(products[position])
        if kind:
            counts[kind] = counts.get(kind, 0) + 1
    kind = max(counts, key=counts.get, default="")
    return kind if kind and counts[kind] >= max(3, 0.60 * len(near)) else ""


def resolve_kind(neighbor_kind, evidence):
    if len(evidence) < 2:
        return neighbor_kind
    ranked = sorted(evidence, key=evidence.get, reverse=True)
    best, alternative = ranked[:2]
    if {best, neighbor_kind} == {"trousers", "leggings"}:
        return neighbor_kind
    if evidence[best] >= 0.245 and evidence[best] - evidence[alternative] >= 0.012:
        return best
    return ""


def infer_kind(products, hits, use_fashionclip=False):
    neighborhood = predict_kind(products, hits)
    near = hits[:16]
    shoes = sum(products[position].get("category") == "shoes" for position, _ in near)
    # Alt tur (spor, loafer...) belirsiz olsa da komsularin cogu ayakkabiysa tur "ayakkabi"dir.
    fallback = "shoes" if near and shoes >= 0.8 * len(near) else ""
    try:
        evidence = json.loads(TYPE_EVIDENCE_PATH.read_text(encoding="utf-8"))
        image_vector = TYPE_EVIDENCE_PATH.with_name("query_vector.npy").read_bytes()
    except (OSError, ValueError):
        return neighborhood or fallback
    if evidence.get("vector_sha256") != sha256(image_vector).hexdigest():
        return neighborhood or fallback
    probabilities = evidence.get("fc_probs") or {}
    if use_fashionclip and probabilities:
        best = max(probabilities, key=probabilities.get)
        if probabilities[best] >= CONFIDENCE and os.environ.get("GIYBUL_FC_KIND", "1") != "0":
            return best
    return resolve_kind(neighborhood, evidence.get("scores", {})) or fallback


def is_plain(product):
    description = product.get("description") or ""
    if not description or PATTERN_WORDS.search(description):
        return False
    return bool(PLAIN_WORDS.search(description))


def is_flat(product):
    return (product.get("category") == "shoes"
            and (product.get("subcategory") or "").casefold() in FLAT_SUBCATEGORIES)


def color_affinity(palette, colors):
    centers, weights = palette
    swatches = np.concatenate([SWATCH_LAB[color] for color in colors])
    distances = np.linalg.norm(centers[:, None] - swatches, axis=2).min(axis=1)
    return float(np.dot(weights, np.exp(-(distances / 27) ** 2)))


def palette_colors(palette):
    centers, weights = palette
    # Classify substantial clusters only and abstain on colors far from every swatch.
    selected = set()
    for center, weight in zip(centers, weights):
        if weight < 0.12:
            continue
        name, distance = min(
            ((name, np.linalg.norm(swatches - center, axis=1).min()) for name, swatches in SWATCH_LAB.items()),
            key=lambda pair: pair[1],
        )
        if distance <= 23:
            selected.add(name)
    return selected


# Kademeli renk puani (deneysel): duz renkte tam eslesme en ustte.
EXACT, MAIN_OF_SEVERAL, CLOSE, SECOND, CLOSE_OF_SEVERAL = 1.0, 0.6, 0.35, 0.25, 0.15
PATTERN_REQUESTS = {"patterned", "multicolor", "striped pattern", "plaid pattern", "floral print",
                    "polka dots", "gingham"}


def label_score(label, intent):
    """Katalog etiketinin istenen renge uyumu (0-1); etikette taninan renk yoksa None.

    "Cream-red" gibi etiketlerde ilk ad ana renk sayilir. Etiketler hatali olabilecegi icin
    bu puan eleme yapmaz; siralamada model benzerligiyle birlikte kullanilir.
    """
    parts = [catalog_colors(part) for part in (label or "").split("-")]
    every = set().union(*parts)
    if not every:
        return None
    wanted = set(intent.colors)
    close = set().union(*(RELATED_COLORS[color] for color in wanted)) - wanted
    if len(wanted) > 1 or PATTERN_REQUESTS.intersection(intent.modifiers):
        return EXACT if every & wanted else CLOSE if every & close else 0.0
    if len(parts) == 1:
        return EXACT if every & wanted else CLOSE if every & close else 0.0
    if parts[0] & wanted:
        return MAIN_OF_SEVERAL
    if every & wanted:
        return SECOND
    return CLOSE_OF_SEVERAL if every & close else 0.0


def excluded_with_related(colors):
    return set(colors).union(*(RELATED_COLORS[color] for color in colors))


def matches_constraints(product, intent):
    return (
        (not intent.plain or is_plain(product))
        and (not intent.flat or is_flat(product))
        and not catalog_colors(product.get("color")).intersection(excluded_with_related(intent.excluded_colors))
    )
