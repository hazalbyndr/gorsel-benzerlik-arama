"""Tiklayarak secilen urunun rengini katalog urunleriyle karsilastirir (yeni model/embedding yok).

Secilen urunun renk dagilimi, kirpigin FashionCLIP embedding'inden ve ayni renk cumlelerinden bulunur
(`encode_text.py --region-color`). Adaylarin dagilimi `build_color_table.py` tablosundadir. Iki dagilim,
yakin renkleri (bej-krem-beyaz, kirmizi-bordo...) kismen sayan bir matrisle karsilastirilir.
Bu modul torch/faiss kullanmaz.
"""
import json
import os
import re

import numpy as np

from color_check import COLORS, PROMPT_NAMES, TABLE_PATH
from project_paths import QUERY_OUTPUT_DIR

QUERY_COLORS_PATH = QUERY_OUTPUT_DIR / "region_color.json"
# Uyum bunun altindaysa renk ailesi belirgin farklidir ve siralama puani dusurulur (deneysel).
FAMILY_LIMIT = 0.25
FAMILY_PENALTY = 0.12
# Secilen urunun turu biliniyorken baska turden urunlerin puani dusurulur (renk terimi turu bastirmasin).
TYPE_PENALTY = float(os.environ.get("GIYBUL_REGION_TYPE_PENALTY", 0.15))
# Renk uyumunun toplam puandaki agirligi (gorsel/sekil/metin agirliklari korunur).
COLOR_WEIGHT = float(os.environ.get("GIYBUL_REGION_COLOR_WEIGHT", 0.15))
# Siluet/oran (sekil) benzerliginin bolge modundaki agirligi (varsayilan hibrit yolda 0.15).
SHAPE_WEIGHT = float(os.environ.get("GIYBUL_REGION_SHAPE_WEIGHT", 0.15))
# Doku (LBP/GLCM) benzerliginin agirligi; yalniz bolge modunda hesaplanir.
TEXTURE_WEIGHT = float(os.environ.get("GIYBUL_REGION_TEXTURE_WEIGHT", 0.08))
# Havuz genisletmede renk uyumu en az bu kadar olan urunler eklenir; en cok EXTRA_LIMIT urun.
EXTRA_MIN_AGREEMENT = 0.5
EXTRA_LIMIT = 300
# score: yalniz renk uyumu; full: renk uyumu + genisletilmis havuz; floor: havuza yalniz gorsel benzerligi yeterli urunler
# eklenir; balanced: full + gorsel benzerlik havuz icinde olceklenerek daha cok agirlik alir; lazy: havuz yalniz mevcut
# adaylar yetmezse genisletilir. Sonekler birlestirilebilir (ornegin "floor+balanced").
BASE_MODES = ("score", "full", "floor", "balanced", "lazy")
MODES = ("score", "full", "floor", "balanced", "lazy", "floor+balanced", "floor+lazy", "floor+balanced+lazy", "balanced+lazy")
# Alt sinir: ek urunun gorsel benzerligi, baslangic havuzunun FLOOR_RANK. en benzer urununkinden dusuk olamaz.
FLOOR_RANK = int(os.environ.get("GIYBUL_REGION_FLOOR_RANK", 30))
FLOOR_MARGIN = float(os.environ.get("GIYBUL_REGION_FLOOR_MARGIN", 0.0))
# Dengeli yeniden siralama: gorsel benzerligin (havuz icinde 0-1'e olceklenmis) agirligi.
BALANCED_IMAGE_WEIGHT = float(os.environ.get("GIYBUL_REGION_BALANCED_IMAGE", 0.25))
# Tembel genisletme: baslangic havuzunda gorsel olarak en yakin LAZY_LOOKUP urun arasinda renk uyumu >= LAZY_AGREEMENT
# olan en az TOP_K (10) urun varsa havuz genisletilmez.
LAZY_LOOKUP = int(os.environ.get("GIYBUL_REGION_LAZY_LOOKUP", 50))
LAZY_AGREEMENT = float(os.environ.get("GIYBUL_REGION_LAZY_AGREEMENT", 0.6))


def has(mode, name):
    return mode is not None and name in mode.split("+")

CLOSE_COLORS = {
    ("white", "cream"): 0.6, ("cream", "beige"): 0.8, ("white", "beige"): 0.35, ("beige", "brown"): 0.45,
    ("white", "gray"): 0.35, ("gray", "black"): 0.35, ("black", "navy"): 0.45, ("navy", "blue"): 0.5,
    ("gray", "navy"): 0.25, ("red", "burgundy"): 0.6, ("red", "orange"): 0.3, ("red", "pink"): 0.35,
    ("burgundy", "brown"): 0.35, ("burgundy", "purple"): 0.3, ("pink", "beige"): 0.2, ("pink", "cream"): 0.2,
    ("pink", "white"): 0.2, ("yellow", "orange"): 0.4, ("yellow", "cream"): 0.3, ("green", "blue"): 0.2,
    ("brown", "black"): 0.25, ("brown", "orange"): 0.25, ("gray", "beige"): 0.2, ("cream", "yellow"): 0.3,
}


def closeness_matrix():
    matrix = np.eye(len(COLORS), dtype=np.float32)
    for (first, second), value in CLOSE_COLORS.items():
        matrix[COLORS.index(first), COLORS.index(second)] = matrix[COLORS.index(second), COLORS.index(first)] = value
    return matrix


CLOSENESS = closeness_matrix()


def color_prompts(kind):
    return [f"a photo of a {PROMPT_NAMES.get(color, color)} {kind or 'clothing item'}" for color in COLORS]


def save_query_colors(probabilities, kind):
    QUERY_COLORS_PATH.parent.mkdir(parents=True, exist_ok=True)
    QUERY_COLORS_PATH.write_text(json.dumps({"kind": kind, "colors": list(COLORS), "probabilities": [float(p) for p in probabilities]}),
                                 encoding="utf-8")


def load_query_colors(path=None):
    """Secilen urunun renk dagilimi; dosya yoksa veya uyumsuzsa None (eski davranis)."""
    try:
        data = json.loads((path or QUERY_COLORS_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if tuple(data.get("colors", ())) != COLORS:
        return None
    return np.asarray(data["probabilities"], dtype=np.float32)


def aligned_probabilities(products):
    """Her katalog satiri icin renk olasiliklari (N x 15); tablo yoksa/yarimsa/uyumsuzsa None."""
    if not TABLE_PATH.is_file():
        return None
    with np.load(TABLE_PATH) as data:
        if "complete" not in data or not data["complete"] or tuple(data["colors"].tolist()) != COLORS:
            return None
        paths, matrix = data["paths"].tolist(), data["probabilities"]
    if paths != [product["image_path"] for product in products]:
        lookup = dict(zip(paths, matrix))
        zero = np.zeros(len(COLORS), matrix.dtype)
        matrix = np.stack([lookup.get(product["image_path"], zero) for product in products])
    return matrix.astype(np.float32) / 255


def agreement(query, matrix):
    """0-1 arasi renk uyumu: sorgu dagilimi ile her adayin dagilimi (yakin renkler kismen sayilir)."""
    return matrix @ (CLOSENESS @ query)


def adjusted(score, agreement_value, type_match=None):
    """Renk ailesi belirgin farkliysa veya urun turu uymuyorsa puani dusurur."""
    if agreement_value < FAMILY_LIMIT:
        score -= FAMILY_PENALTY
    if type_match is False:
        score -= TYPE_PENALTY
    return score


# Katalog alt turu bazen yanlistir (ornegin "sweaters" altinda oxford gomlekler). Aciklama baska bir ust giyim
# turunu acikca anip hedef turu anmiyorsa urun hedef tur sayilmaz. Yalniz ust giyim turleri icin gecerlidir.
_SHIRT = r"(?<!t-)(?<!t )\b(?:shirts?|button[- ]?downs?|oxford|polo|flannel)\b"
GARMENT_WORDS = {
    "shirt": re.compile(_SHIRT, re.I),
    "blouse": re.compile(r"\bblouses?\b|" + _SHIRT, re.I),
    "sweater": re.compile(r"\b(?:sweaters?|pullovers?|jumpers?|knit|knitted|cardigans?|turtlenecks?|cowl)\b", re.I),
    "t-shirt": re.compile(r"\b(?:tees?|t-shirts?|tank|tanks)\b", re.I),
    "jacket": re.compile(r"\b(?:jackets?|blazers?|coats?|bombers?|parkas?)\b", re.I),
    "sweatshirt": re.compile(r"\b(?:sweatshirts?|hoodies?)\b", re.I),
    "cardigan": re.compile(r"\b(?:cardigans?|sweaters?)\b", re.I),
}


def plausible_kind(product, target):
    """Aciklama, urunun hedef turden baska bir ust giyim oldugunu acikca soyluyorsa False."""
    description = product.get("description") or ""
    for kind in target or ():
        if kind not in GARMENT_WORDS:
            continue
        if GARMENT_WORDS[kind].search(description):
            return True
        if any(words.search(description) for other, words in GARMENT_WORDS.items() if other not in (kind, "cardigan")):
            return False
    return True
