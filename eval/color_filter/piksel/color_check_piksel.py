"""Istenen rengin urunun baskin rengi olup olmadigini piksellerden dogrular.

Katalog renk etiketi urunun butun renk secenekleri icin ayni yazildigindan tek basina guvenilmez.
Renk paylari `build_color_table.py` ile her gorselin yalniz urun bolgesinden onceden cikarilir.
Bu modul torch/faiss kullanmaz.
"""
from functools import lru_cache

import cv2
import numpy as np

from project_paths import SHARED_ROOT

TABLE_PATH = SHARED_ROOT / "data" / "color_table.npz"
CLASSES = ("neutral", "red", "burgundy", "orange", "brown", "yellow", "green", "blue", "navy", "purple", "pink")
# Yalniz bu renklerde kati filtre uygulanir; siyah, beyaz, bej, krem, pembe vb. eski davranistadir.
STRICT_COLORS = {"red", "yellow", "green", "blue", "purple", "orange"}
PATTERN_REQUESTS = {"patterned", "multicolor", "striped pattern", "plaid pattern", "floral print",
                    "polka dots", "gingham"}
# Hedef renk en buyuk dilim olmali ve urun bolgesinin en az bu kadarini kaplamali.
MIN_SHARE = 0.35

# SegFormer (sayeed99/segformer-b3-fashion) sinif numaralari: urun turune ait sayilan bolgeler.
_UPPER = (1, 2, 3, 4)
REGIONS = {
    "jacket": (5, 10, 6, 4), "cardigan": (4, 3, 5), "sweater": _UPPER, "sweatshirt": _UPPER + (5,),
    "t-shirt": _UPPER, "shirt": _UPPER, "blouse": _UPPER, "trousers": (7,), "leggings": (7, 22),
    "shorts": (8, 7, 9), "skirt": (9, 11), "dress": (11, 9, 1, 2), "jumpsuit": (12, 11, 7, 1, 2),
}


_BODY = ((1, 2, 3, 4, 5, 6, 10), (7, 8, 9, 22), (11, 12))


def region_mask(labels, kind):
    """Urunun kendi bolgesi; icteki veya yandaki diger giysiler disarida kalir."""
    classes = REGIONS.get(kind, sum(_BODY, ()))
    mask = np.isin(labels, classes)
    if mask.mean() >= 0.005:
        return mask
    # Model urunu komsu bir sinifa koymus olabilir: ayni vucut grubundaki en buyuk giysi alinir.
    group = next((body for body in _BODY if classes[0] in body), sum(_BODY, ()))
    areas = {c: int((labels == c).sum()) for c in group}
    best = max(areas, key=areas.get)
    return labels == best if areas[best] else mask


def color_fractions(rgb, mask):
    """Maskedeki piksellerin renk siniflarina dagilimi (CLASSES sirasiyla)."""
    pixels = rgb[mask].reshape(-1, 1, 3).astype(np.float32) / 255
    if not len(pixels):
        return np.zeros(len(CLASSES), np.float32)
    hsv = cv2.cvtColor(pixels, cv2.COLOR_RGB2HSV)[:, 0]
    lab = cv2.cvtColor(pixels, cv2.COLOR_RGB2LAB)[:, 0]
    hue, saturation, value = hsv[:, 0], hsv[:, 1], hsv[:, 2]
    chroma = np.hypot(lab[:, 1], lab[:, 2])
    red_hue = (hue >= 345) | (hue < 14)
    pinkish = (hue >= 320) & (hue < 345)
    conditions = [
        (value < 0.16) | (chroma < 12),
        red_hue & (saturation < 0.55) & (value > 0.75),
        red_hue & (value >= 0.45),
        red_hue,
        (hue < 40) & (value >= 0.6) & (saturation >= 0.55),
        hue < 40,
        (hue < 68) & ((value >= 0.6) | (hue < 50)),
        hue < 170,
        (hue < 260) & (value >= 0.38),
        hue < 260,
        (hue < 320) & (value < 0.3) & (hue < 275),
        hue < 320,
        pinkish & (value >= 0.45),
        pinkish,
    ]
    names = ["neutral", "pink", "red", "burgundy", "orange", "brown", "yellow", "green", "blue", "navy",
             "navy", "purple", "pink", "burgundy"]
    chosen = np.select(conditions, [CLASSES.index(n) for n in names], default=CLASSES.index("neutral"))
    return (np.bincount(chosen, minlength=len(CLASSES)) / len(chosen)).astype(np.float32)


def is_dominant(fractions, colors, min_share=MIN_SHARE):
    shares = [float(fractions[CLASSES.index(color)]) for color in colors]
    return any(share >= min_share and share >= float(np.max(fractions)) - 1e-6 for share in shares)


def strict_colors(intent):
    """Kati filtre uygulanacak renkler; kosullar saglanmazsa bos."""
    if not intent.colors or not set(intent.colors) <= STRICT_COLORS or PATTERN_REQUESTS & set(intent.modifiers):
        return ()
    return tuple(intent.colors)


@lru_cache(maxsize=1)
def load_table():
    """{katalog yolu: renk paylari}; tablo yoksa veya yarimsa None (filtre kapali kalir)."""
    if not TABLE_PATH.is_file():
        return None
    with np.load(TABLE_PATH) as data:
        if "complete" not in data or not data["complete"]:
            return None
        return dict(zip(data["paths"].tolist(), data["shares"].astype(np.float32) / 255))


def active_colors(intent):
    colors = strict_colors(intent)
    return colors if colors and load_table() is not None else ()
