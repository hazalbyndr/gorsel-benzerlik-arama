"""Istenen rengin urunun baskin rengi olup olmadigini FashionCLIP embedding'inden belirler.

Her katalog gorseli icin "a photo of a <renk> <urun turu>" cumlelerine benzerlik onceden hesaplanir
(`build_color_table.py`); arama sirasinda yalniz bu tabloya bakilir. Yeni embedding uretilmez.
Katalogdaki renk etiketi urunun butun renk secenekleri icin ayni yazildigindan tek basina kullanilmaz.
Bu modul torch/faiss kullanmaz.
"""
from functools import lru_cache

import numpy as np

from project_paths import SHARED_ROOT

TABLE_PATH = SHARED_ROOT / "data" / "color_table_fc.npz"
# Tablodaki renk sirasi ve FashionCLIP'e sorulan renk adlari.
COLORS = ("red", "yellow", "green", "blue", "purple", "orange", "black", "white", "gray", "brown",
          "beige", "cream", "pink", "burgundy", "navy")
PROMPT_NAMES = {"navy": "navy blue"}
# Yalniz bu renklerde kati filtre uygulanir; siyah, beyaz, bej, krem, pembe vb. eski davranistadir.
STRICT_COLORS = {"red", "yellow", "green", "blue", "purple", "orange"}
PATTERN_REQUESTS = {"patterned", "multicolor", "striped pattern", "plaid pattern", "floral print",
                    "polka dots", "gingham"}
# Hedef renk en olasi renk olmali ve olasiligi en az bu kadar olmali.
MIN_PROBABILITY = 0.7  # elle yargilanan ~330 gorselde kesinlik %91, bulma %86
TEMPERATURE = 100.0


def kind_of(product):
    from fashion_catalog import product_kind

    return product_kind(product) or "clothing item"


def is_dominant(probabilities, colors, min_probability=None):
    limit = MIN_PROBABILITY if min_probability is None else min_probability
    best = int(np.argmax(probabilities))
    return any(best == COLORS.index(color) and probabilities[best] >= limit for color in colors)


def strict_colors(intent):
    """Kati filtre uygulanacak renkler; kosullar saglanmazsa bos."""
    if not intent.colors or not set(intent.colors) <= STRICT_COLORS or PATTERN_REQUESTS & set(intent.modifiers):
        return ()
    return tuple(intent.colors)


@lru_cache(maxsize=1)
def load_table():
    """{katalog yolu: renk olasiliklari}; tablo yoksa veya yarimsa None (filtre kapali kalir)."""
    if not TABLE_PATH.is_file():
        return None
    with np.load(TABLE_PATH) as data:
        if "complete" not in data or not data["complete"] or tuple(data["colors"].tolist()) != COLORS:
            return None
        return dict(zip(data["paths"].tolist(), data["probabilities"].astype(np.float32) / 255))


def verified_paths(table, colors):
    """Tabloda istenen rengi baskin gosteren butun katalog yollari (tek seferde, vektorlu)."""
    paths = list(table)
    shares = np.stack([table[path] for path in paths])
    best = shares.argmax(1)
    ok = np.isin(best, [COLORS.index(color) for color in colors]) & (shares[np.arange(len(paths)), best] >= MIN_PROBABILITY)
    return {paths[i] for i in np.flatnonzero(ok)}


def active_colors(intent):
    colors = strict_colors(intent)
    return colors if colors and load_table() is not None else ()
