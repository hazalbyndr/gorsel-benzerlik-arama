"""Bir modelin TAM indeksinde metin/hibrit sorgularını çalıştırır (FAISS; PyTorch yok).

Kullanım: .venv/bin/python eval/text_compare_search.py <clip|fashionclip|siglip2|siglip2tr>
  model  : yalnız vektör araması + arka/yan filtresi (hibrit: 0.35 görsel + 0.65 metin)
  sistem : uygulamanın arama kodu (src/search_text.py + smart_search.py) aynen; yalnız indeks, katalog ve
           sorgu vektörü seçilen modelinki. Ürün türü kanıtı üç modelde de CLIP'ten gelir.
"""
import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import time
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

WORK = Path(tempfile.mkdtemp())
os.environ["GIYBUL_QUERY_OUTPUT_DIR"] = str(WORK)
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))
import cv2
import faiss
import numpy as np

import scenarios_text_hybrid as sc
import search_text as app_search
from image_ranking import read_features
from product_views import prefer_front_views
from project_paths import CATALOG_PATH, INDEX_PATH, SHARED_EMBEDDINGS, catalog_image_path

name = sys.argv[1]
model = name.replace("tr", "") if name == "siglip2tr" else name
index_path, catalog_path = INDEX_PATH, CATALOG_PATH
if model != "clip":
    index_path, catalog_path = SHARED_EMBEDDINGS / model / "index.faiss", SHARED_EMBEDDINGS / model / "catalog.csv"
index = faiss.read_index(str(index_path))
catalog = list(csv.DictReader(open(catalog_path, encoding="utf-8", newline="")))
full = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
full_position = {r["image_path"]: i for i, r in enumerate(full)}
sc.CATALOG, sc.ITEM = full, {r["image_path"]: r for r in full}
# Aynı görsel birçok sorguda değerlendirilir; yalnız sonuç puanlamasındaki okuma önbelleklenir.
sc.read_features = lru_cache(maxsize=None)(read_features)
app_search.INDEX_PATH, app_search.CATALOG_PATH = index_path, catalog_path

data = json.loads((ROOT / "eval" / "cache" / "textcmp" / "queries.json").read_text())
vectors = np.load(ROOT / "eval" / "cache" / "textcmp" / "vectors.npz")
texts = vectors[f"{name}_text"].astype(np.float32)
images = vectors[f"{model}_image"].astype(np.float32)
image_row = {p: i for i, p in enumerate(data["images"])}


def unit(v):
    return (v / np.linalg.norm(v)).astype(np.float32)


def model_only(i, q):
    vector = texts[i]
    if "image" in q:
        vector = unit(0.35 * images[image_row[q["image"]]] + 0.65 * vector)
    scores, rows = index.search(vector[None], 120)
    found = [{"image_path": catalog[r]["image_path"], "score": float(s)} for s, r in zip(scores[0], rows[0])
             if catalog[r]["image_path"] != q.get("image") and catalog_image_path(catalog[r]["image_path"]).is_file()]
    return found, float(scores[0][0])


def system(i, q):
    np.save(WORK / "text_query_vector.npy", texts[i][None])
    kwargs = {}
    if "image" in q:
        row = image_row[q["image"]]
        np.save(WORK / "query_vector.npy", images[row][None])
        digest = sha256((WORK / "query_vector.npy").read_bytes()).hexdigest()
        (WORK / "image_kind.json").write_text(json.dumps({"vector_sha256": digest, "scores": data["evidence"][row]}))
        kwargs = {"image_path": catalog_image_path(q["image"]).resolve(), "visual_vector": images[row][None].copy()}
    with contextlib.redirect_stdout(io.StringIO()):
        out = app_search.search_text(query_path=WORK / "text_query_vector.npy", results_path=WORK / "out.json",
                                     search_mode="hybrid" if "image" in q else "text", text=q["text"], **kwargs)
    return out["results"]


cv2.setNumThreads(1)
rows = []
for i, q in enumerate(data["queries"]):
    found, best = model_only(i, q)
    row = {"i": i, "set": q["set"], "en_iyi_kosinus": best}
    if q["set"] == "aciklama_200":
        ranked = [full_position[r["image_path"]] for r in found[:10]]
        relevant = set(q["relevant"])
        hits = [p in relevant for p in ranked]
        first = next((k for k, h in enumerate(hits) if h), None)
        row["model"] = {"hit_at_1": float(hits[0]), "hit_at_10": float(any(hits)),
                        "mrr": 1 / (first + 1) if first is not None else 0.0}
    else:
        judged = lambda r: {k: v for k, v in sc.judge(r, q["kind"], q["color"], q["negative"]).items() if k != "n"}
        row["model"] = judged(prefer_front_views(found, 10)[:10])
        if name != "siglip2tr":
            start = time.perf_counter()
            results = system(i, q)
            row["sistem_s"] = time.perf_counter() - start
            row["sistem"] = judged(results)
    rows.append(row)
    if i % 50 == 49:
        print(f"{name}: {i + 1}/{len(data['queries'])}", flush=True)
(ROOT / "eval" / "results" / "siglip2_full" / f"text_{name}.json").write_text(json.dumps(rows))
print(name, "bitti")
