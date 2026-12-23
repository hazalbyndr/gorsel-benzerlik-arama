"""Ortak yardımcılar (PyTorch yok). Kod: giybul-final; veri: ana klasör (salt okunur)."""
import csv, json, os, random, re, sys
from collections import defaultdict
from pathlib import Path

FINAL = Path("/Users/hazal/Projeler/FindSimilar-final")
DATA_ROOT = Path("/Users/hazal/Projeler/FindSimilar")
os.environ["GIYBUL_SHARED_ROOT"] = str(DATA_ROOT)
os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, str(FINAL / "src"))
sys.path.insert(0, str(FINAL / "eval"))
OUT = FINAL / "eval/results/final_retest"

import faiss
import numpy as np

import evaluate_retrieval as ev
import image_ranking
from color_similarity import calculate_color_similarity
from fashion_catalog import matches_kind, product_kind
from model_config import MODELS
from product_views import HIDDEN_VIEWS, prefer_front_views, view_of
from project_paths import SHARED_EMBEDDINGS, catalog_image_path
from query_intent import catalog_colors

NAMES = ("clip", "fashionclip", "siglip2", "marqo")
FOLDERS = {"siglip2": "siglip2", "marqo": "marqo_fashionsiglip"}


def load_index(name):
    if name == "fashionclip":
        m = MODELS["fashionclip"]; return faiss.read_index(str(m.index_path)), list(csv.DictReader(open(m.catalog_path, encoding="utf-8")))
    if name == "clip":
        m = MODELS["clip"]; return faiss.read_index(str(m.index_path)), list(csv.DictReader(open(m.catalog_path, encoding="utf-8")))
    f = SHARED_EMBEDDINGS / FOLDERS[name]
    return faiss.read_index(str(f / "index.faiss")), list(csv.DictReader(open(f / "catalog.csv", encoding="utf-8")))


def searchers():
    """4 model, ortak 102.612 satır; satır sırası FashionCLIP kataloğu."""
    fc, products = load_index("fashionclip")
    paths = [p["image_path"] for p in products]
    found = {"fashionclip": fc}
    for n in ("siglip2", "marqo"):
        idx, cat = load_index(n)
        assert [p["image_path"] for p in cat] == paths and idx.ntotal == len(paths), n
        found[n] = idx
    idx, cat = load_index("clip")
    row = {p["image_path"]: i for i, p in enumerate(cat)}
    sub = faiss.IndexFlatIP(idx.d)
    sub.add(idx.reconstruct_batch(np.array([row[p] for p in paths], dtype=np.int64)))
    found["clip"] = sub
    return {n: found[n] for n in NAMES}, products


def retrieval(found, relevant, k_list=(1, 5, 10)):
    """found: ilk 10 satır numarası. Standart tanımlar (bkz. METODOLOJI.md)."""
    hits = [r in relevant for r in found[:10]]
    first = next((i for i, h in enumerate(hits) if h), None)
    out = {f"hit@{k}": float(any(hits[:k])) for k in k_list}
    out["recall@10"] = sum(hits) / max(1, len(relevant))
    out["precision@10"] = sum(hits) / 10
    out["mrr"] = 1 / (first + 1) if first is not None else 0.0
    return out
