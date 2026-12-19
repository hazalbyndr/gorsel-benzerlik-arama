"""Katalog tür tablosu ve tür kapısı (torch/faiss içermez).

Her katalog görseli için FashionCLIP tür olasılıkları `build_kind_table.py` ile mevcut embedding'lerden
önceden hesaplanır (yeni embedding üretilmez). Katalog etiketi hatalı olabilir (ör. gömlek "sweaters" altında),
bu yüzden etiket tek başına güvenilmez; ürünün kendi görselinden çıkan olasılık da kullanılır.
Kapı yalnız kaynak türü güvenilir belirlendiğinde ve kullanıcı metinde tür yazmadığında uygulanır.
"""
import json
import os
from functools import lru_cache
from hashlib import sha256

import numpy as np

from project_paths import SHARED_ROOT, TYPE_EVIDENCE_PATH

TABLE_PATH = SHARED_ROOT / "data" / "kind_table_fc.npz"
KINDS = ("sweater", "cardigan", "sweatshirt", "t-shirt", "shirt", "jacket", "trousers", "dress", "skirt",
         "shorts", "jumpsuit", "leggings", "sneakers", "boots", "sandals", "flats", "heels", "loafers")
# Üst düzey gruplar: üst giyim ile ceket birlikte (hırka/ceket/sweatshirt birbirine çok karışır).
GROUPS = {
    "upper": ("sweater", "cardigan", "sweatshirt", "t-shirt", "shirt", "jacket"),
    "bottoms": ("trousers", "skirt", "shorts", "leggings"),
    "dress": ("dress", "jumpsuit"),
    "shoes": ("sneakers", "boots", "sandals", "flats", "heels", "loafers"),
}
CONFIDENCE = 0.80          # kaynak türü/grubu için en düşük olasılık (deneysel; type_recognition raporu 0,70-0,80)
KIND_MIN = 0.25            # aday bu türün olasılığına en az bu kadar sahip olmalı
KIND_LABEL_MIN = 0.05      # etiket de aynı türü söylüyorsa bu kadar yeter
GROUP_MIN = 0.50
GROUP_LABEL_MIN = 0.20
LABEL_ALIASES = {"blouse": "shirt"}


def enabled():
    return os.environ.get("GIYBUL_KIND_GATE", "1") != "0"


def group_of(kind):
    kind = LABEL_ALIASES.get(kind, kind)
    return next((name for name, kinds in GROUPS.items() if kind in kinds), "shoes" if kind == "shoes" else "")


@lru_cache(maxsize=1)
def load_table():
    """(katalog yolu -> satır numarası, olasılıklar (N, 18)); tablo yoksa veya yarımsa None (kapı kapalı kalır)."""
    if not TABLE_PATH.is_file():
        return None
    with np.load(TABLE_PATH) as data:
        if "complete" not in data or not data["complete"] or tuple(data["kinds"].tolist()) != KINDS:
            return None
        paths = data["paths"].tolist()
        return {path: i for i, path in enumerate(paths)}, data["probabilities"].astype(np.float32) / 255


def source_probabilities():
    """Sorgu görselinin FashionCLIP tür olasılıkları (vektör özetiyle doğrulanır); yoksa {}."""
    try:
        evidence = json.loads(TYPE_EVIDENCE_PATH.read_text(encoding="utf-8"))
        vector = TYPE_EVIDENCE_PATH.with_name("query_vector.npy").read_bytes()
    except (OSError, ValueError):
        return {}
    if evidence.get("vector_sha256") != sha256(vector).hexdigest():
        return {}
    return evidence.get("fc_probs") or {}


def source_target(probabilities=None):
    """('kind', tür) | ('group', grup) | None: kaynak türü güvenilir değilse üst grup, o da değilse None."""
    probabilities = source_probabilities() if probabilities is None else probabilities
    if not probabilities:
        return None
    best = max(probabilities, key=probabilities.get)
    if probabilities[best] >= CONFIDENCE:
        return "kind", best
    totals = {name: sum(probabilities.get(k, 0.0) for k in kinds) for name, kinds in GROUPS.items()}
    group = max(totals, key=totals.get)
    return ("group", group) if totals[group] >= CONFIDENCE else None


def gate(products, positions, target):
    """positions içinden hedef tür/gruba uyanları döndürür. Tablo yoksa veya hedef yoksa değişmez."""
    table = load_table()
    if target is None or table is None or not enabled():
        return positions
    from fashion_catalog import product_kind

    rows, probabilities = table
    keep = []
    for position in positions:
        row = rows.get(products[position]["image_path"])
        if row is None:
            continue  # tabloda olmayan ürünün türü doğrulanamaz
        label = LABEL_ALIASES.get(product_kind(products[position]) or "", product_kind(products[position]) or "")
        if label == "shoes" or products[position].get("category") == "shoes":
            label = label if label in KINDS else ""
        p = probabilities[row]
        if target[0] == "kind":
            value = p[KINDS.index(target[1])]
            ok = value >= KIND_MIN or (label == target[1] and value >= KIND_LABEL_MIN)
        else:
            value = sum(p[KINDS.index(k)] for k in GROUPS[target[1]])
            ok = value >= GROUP_MIN or (group_of(label) == target[1] and value >= GROUP_LABEL_MIN)
        if ok:
            keep.append(position)
    return keep
