"""Aşamaları aynı sorgularda karşılaştırır (ozet.json).

    .venv/bin/python eval/results/color_stages/degerlendir.py
Renk: renk_puanlari.json (aşama bilgisi gizli görsel puanlama; katalog etiketi kullanılmaz).
Tür: katalog türü. Görsel benzerlik: kaynak görselle CLIP kosinüsü ve siluet benzerliği.
"""
import csv
import json
import sys
from functools import lru_cache
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT / "src"))

import cv2
import faiss
import numpy as np

from fashion_catalog import matches_kind
from image_ranking import read_features
from product_comparison import compare_shapes
from project_paths import CATALOG_PATH, INDEX_PATH, catalog_image_path

cv2.setNumThreads(1)
STAGES = ("baslangic", "A", "AB", "ABC")
load = lambda name: json.loads((OUT / name).read_text(encoding="utf-8"))
queries, found = load("sorgular.json"), load("sonuclar.json")
keys, judged = load("puanlama_anahtari.json"), load("renk_puanlari.json")
rows = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8")))
position = {r["image_path"]: i for i, r in enumerate(rows)}
index = faiss.read_index(str(INDEX_PATH))  # CLIP: arama modelinden bağımsız benzerlik ölçüsü


@lru_cache(maxsize=None)
def shape(path):
    return read_features(catalog_image_path(path), describe=True, include_texture=False, retry_mask=True)[2]


def vector(path):
    return index.reconstruct(position[path])


table = {}
for q in queries:
    correct = {keys[q["id"]][i] for i in judged[q["id"]]} if q["id"] in judged else None
    table[q["id"]] = {}
    for stage in STAGES:
        results = found[q["id"]][stage]["results"]
        v = {"sonuc": len(results), "sure": found[q["id"]][stage]["seconds"],
             "tur": float(np.mean([matches_kind(rows[position[p]], (q["kind"],)) for p in results]))}
        if correct is not None:
            v["renk"] = float(np.mean([p in correct for p in results]))
            v["ilk"] = float(results[0] in correct)
            v["ilk3"] = float(np.mean([p in correct for p in results[:3]]))
        if "image" in q:
            v["clip"] = float(np.mean([vector(q["image"]) @ vector(p) for p in results]))
            scores = [compare_shapes(shape(q["image"]), shape(p)) for p in results]
            known = [s for s in scores if s is not None]
            v["siluet"] = float(np.mean(known)) if known else float("nan")
        table[q["id"]][stage] = v

rng = np.random.default_rng(0)
summary = {"sorgu": table, "ortalama": {}, "fark": {}}
for mode in ("text", "hybrid", "image"):
    ids = [q["id"] for q in queries if q["mode"] == mode]
    metrics = list(table[ids[0]]["baslangic"])
    if "siluet" in metrics:  # siluet çıkarılamayan sorgular yalnız bu ölçütten düşer
        shaped = [i for i in ids if all(np.isfinite(table[i][s]["siluet"]) for s in STAGES)]
        summary.setdefault("siluet_sorgu_sayisi", {})[mode] = len(shaped)
    summary["ortalama"][mode] = {s: {m: float(np.mean([table[i][s][m] for i in (shaped if m == "siluet" else ids)])) for m in metrics} for s in STAGES}
    for s in STAGES:
        summary["ortalama"][mode][s]["sure"] = float(np.median([table[i][s]["sure"] for i in ids]))
    picks = rng.integers(0, len(ids), (10000, len(ids)))
    for a, b in (("baslangic", "A"), ("A", "AB"), ("AB", "ABC"), ("baslangic", "ABC")):
        for m in metrics:
            d = np.array([table[i][b][m] - table[i][a][m] for i in (shaped if m == "siluet" else ids)])
            sample = picks if len(d) == len(ids) else rng.integers(0, len(d), (10000, len(d)))
            low, high = np.percentile(d[sample].mean(axis=1), [2.5, 97.5])
            summary["fark"].setdefault(mode, {}).setdefault(f"{a}->{b}", {})[m] = [float(d.mean()), float(low), float(high)]
(OUT / "ozet.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

for mode, stages in summary["ortalama"].items():
    print("\n##", mode)
    for m in stages["baslangic"]:
        print(f"  {m:6}", "  ".join(f"{s}={stages[s][m]:.3f}" for s in STAGES))
    for pair, values in summary["fark"][mode].items():
        sig = [f"{m}:{d:+.3f}" for m, (d, low, high) in values.items() if m != "sure" and (low > 0 or high < 0)]
        print("  anlamlı", pair, sig)
print("\nsorgu bazında doğru renk (ilk 10): baslangic A AB ABC | tür baslangic ABC")
for q in queries:
    t = table[q["id"]]
    if "renk" in t["baslangic"]:
        print(f"  {q['id']} {q['text']:22}", " ".join(f"{t[s]['renk'] * t[s]['sonuc']:.0f}" for s in STAGES),
              f"| {t['baslangic']['tur']:.1f} {t['ABC']['tur']:.1f}", "| n", [t[s]["sonuc"] for s in STAGES] if len({t[s]["sonuc"] for s in STAGES} | {10}) > 1 else "")
