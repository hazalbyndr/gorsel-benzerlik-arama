"""Kullanıcının istediği özellik (renk, desen, malzeme) için katalog tablosu ve özellik kapısı (torch/faiss içermez).

Katalog tablosu `build_attribute_table.py` ile mevcut FashionCLIP embedding'lerinden üretilir (yeni embedding yok).
Renk için `color_check` tablosu kullanılır. Kapı yalnız kullanıcı metinde ürün türü yazmadığında ve kaynak görsel
varken uygulanır; geçmeyen ürünler havuza girmez, uygun ürün azsa liste kısa kalır.
"""
import os
import re
from functools import lru_cache

import numpy as np

from color_check import COLORS, PROMPT_NAMES, load_table as load_color_table
from project_paths import SHARED_ROOT
from query_intent import fold

TABLE_PATH = SHARED_ROOT / "data" / "attribute_table_fc.npz"
# {grup: {değer: cümle şablonu}}; {kind} kaynak türüyle (veya "garment") doldurulur.
VOCABULARY = {
    "pattern": {
        "solid": "a plain solid-color {kind}", "striped": "a striped {kind}", "plaid": "a plaid checked {kind}",
        "floral": "a floral print {kind}", "dotted": "a polka dot {kind}",
    },
    "material": {
        "woven": "a smooth woven fabric {kind}", "knit": "a chunky knitted {kind}", "fur": "a faux fur furry {kind}",
        "leather": "a leather {kind}", "denim": "a denim {kind}", "lace": "a lace {kind}", "satin": "a shiny satin {kind}",
    },
}
# parse_query modifier adı -> (grup, değer)
MODIFIER_VALUES = {
    "striped pattern": ("pattern", "striped"), "plaid pattern": ("pattern", "plaid"), "gingham": ("pattern", "plaid"),
    "floral print": ("pattern", "floral"), "polka dots": ("pattern", "dotted"), "solid color": ("pattern", "solid"),
    "leather": ("material", "leather"), "denim": ("material", "denim"), "satin": ("material", "satin"),
    "knitted": ("material", "knit"), "ribbed knit": ("material", "knit"),
}
# parse_query'nin tanımadığı kalan sözcükler (Türkçe, aksansız)
REMAINDER_VALUES = (
    (re.compile(r"kurklu|tuylu|\bfur\b"), ("material", "fur")),
    (re.compile(r"dantel"), ("material", "lace")),
)
GATE_MIN = 0.45          # istenen desen/malzeme olasılığı en az bu kadar olmalı (deneysel)
COLOR_MIN = 0.50         # istenen renk olasılığı en az bu kadar olmalı (deneysel)
POOL_LIMIT = 400         # kapıdan geçen adaylardan görsel benzerliğe göre alınan en çok ürün
ALPHA = float(os.environ.get("GIYBUL_ATTR_ALPHA", 1.0))


def gate_enabled():
    return os.environ.get("GIYBUL_ATTR_GATE", "1") != "0"


def arithmetic_enabled():
    return os.environ.get("GIYBUL_ATTR_ARITH", "0") == "1"


def gate_active(intent, has_image):
    """Özellik kapısı bu sorguda uygulanır mı? (arayüzdeki 'uygun ürün bulunamadı' mesajı için de kullanılır)"""
    return bool(has_image and not intent.kinds and gate_enabled() and requested(intent) and load_table() is not None)


def requested(intent):
    """Metinde istenen özellikler: {'pattern': değer, 'material': değer, 'color': (renkler)}; hiçbiri yoksa {}."""
    found = {}
    for modifier in intent.modifiers:
        if modifier in MODIFIER_VALUES:
            group, value = MODIFIER_VALUES[modifier]
            found.setdefault(group, value)
    folded = fold(intent.remainder or "")
    for pattern, (group, value) in REMAINDER_VALUES:
        if pattern.search(folded):
            found.setdefault(group, value)
    colors = tuple(color for color in intent.colors if color in COLORS)
    if colors:
        found["color"] = colors
    return found


@lru_cache(maxsize=1)
def load_table():
    if not TABLE_PATH.is_file():
        return None
    with np.load(TABLE_PATH) as data:
        if "complete" not in data or not data["complete"]:
            return None
        return {group: data[group].astype(np.float32) / 255 for group in VOCABULARY}, data["paths"]


_COLOR_CACHE = {}


def color_matrix(products):
    """Katalog sırasına hizalı renk olasılıkları (N, 15); tablo yoksa None."""
    key = len(products)
    if key not in _COLOR_CACHE:
        table = load_color_table()
        _COLOR_CACHE[key] = None if table is None else np.stack(
            [table.get(product["image_path"], np.zeros(len(COLORS), np.float32)) for product in products])
    return _COLOR_CACHE[key]


def passing_rows(products, wanted):
    """Katalog satırlarından tüm istenen özellikleri sağlayanlar (bool dizisi); tablo eksikse None (kapı kapalı)."""
    table = load_table()
    if table is None:
        return None
    tables, paths = table
    if len(paths) != len(products) or paths[0] != products[0]["image_path"] or paths[-1] != products[-1]["image_path"]:
        return None
    mask = np.ones(len(products), bool)
    for group, value in wanted.items():
        if group == "color":
            matrix = color_matrix(products)
            if matrix is None:
                return None
            mask &= np.max(matrix[:, [COLORS.index(c) for c in value]], axis=1) >= COLOR_MIN
        else:
            mask &= tables[group][:, list(VOCABULARY[group]).index(value)] >= GATE_MIN
    return mask
