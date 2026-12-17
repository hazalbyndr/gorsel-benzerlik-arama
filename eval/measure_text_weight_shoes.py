"""Ayakkabıda "metnin etkisi" ve renk için bakılan aday sayısı (70 / 300) ölçümü. Ana uygulamayı değiştirmez.

Kullanım: .venv/bin/python eval/measure_text_weight_shoes.py
Sorgular (sabit, seed 42): 5 ayakkabı türünden 12'şer katalog görseli + görselde olmayan bir renk adı.
Ölçütler (ilk 10 sonuçta ortalama; ayakkabıda katalog renk etiketi yoktur):
  ayakkabi : sonuç ayakkabı mı
  tur      : sorgudakiyle aynı ayakkabı türü
  piksel   : istenen renk görselin belirgin renklerinden biri (beyaz taban da sayılabilir)
  ana_renk : istenen renk ürün maskesinin EN BÜYÜK renk kümesi (daha sıkı)
  benzerlik: sorgu fotoğrafına CLIP kosinüsü (bağımsız hakem)
"""
import json
import random
import statistics
import time
from functools import lru_cache

import numpy as np

import measure_text_weight as base  # ortam ayarlarını da kurar
import smart_search
from fashion_catalog import SWATCH_LAB, matches_kind, palette_colors, product_kind
from image_ranking import read_features
from model_config import MODELS
from project_paths import SHARED_EMBEDDINGS, catalog_image_path
from query_intent import parse_query

ROOT = base.ROOT
OUT = base.OUT / "shoes"
CACHE = base.CACHE / "shoes"
KINDS = ("sneakers", "boots", "heels", "flats", "loafers")
PER_KIND = 12
COLORS = (("siyah", "black"), ("beyaz", "white"), ("kahverengi", "brown"), ("kırmızı", "red"), ("mavi", "blue"))
BUDGETS = (70, 300)
METRICS = ("ayakkabi", "tur", "piksel", "ana_renk", "benzerlik")


@lru_cache(maxsize=None)
def palette(path):
    return read_features(catalog_image_path(path), describe=False, include_texture=False)[0]


def main_color(path):
    centers, weights = palette(path)
    center = centers[int(np.argmax(weights))]
    color, distance = min(((n, np.linalg.norm(s - center, axis=1).min()) for n, s in SWATCH_LAB.items()),
                          key=lambda pair: pair[1])
    return color if distance <= 23 else ""


def build_queries(products):
    rng = random.Random(42)
    queries = []
    for kind in KINDS:
        rows = [p for p in products if p["category"] == "shoes" and product_kind(p) == kind]
        rng.shuffle(rows)
        chosen = 0
        for product in rows:
            path = product["image_path"]
            if not catalog_image_path(path).is_file():
                continue
            present = palette_colors(palette(path))
            for step in range(len(COLORS)):
                word, color = COLORS[(len(queries) + step) % len(COLORS)]
                if color not in present:
                    queries.append({"image": path, "kind": kind, "text": word, "color": color})
                    chosen += 1
                    break
            if chosen == PER_KIND:
                break
    return queries


def judge(results, q, items):
    n = max(len(results), 1)
    paths = [r["image_path"] for r in results]
    return {
        "ayakkabi": sum(items[p]["category"] == "shoes" for p in paths) / n,
        "tur": sum(matches_kind(items[p], (q["kind"],)) for p in paths) / n,
        "piksel": sum(q["color"] in palette_colors(palette(p)) for p in paths) / n,
        "ana_renk": sum(main_color(p) == q["color"] for p in paths) / n,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    siglip = SHARED_EMBEDDINGS / "siglip2"
    searchers = {
        "fashionclip": base.load(MODELS["fashionclip"].index_path, MODELS["fashionclip"].catalog_path),
        "siglip2": base.load(siglip / "index.faiss", siglip / "catalog.csv"),
    }
    judge_index, judge_products = base.load(MODELS["clip"].index_path, MODELS["clip"].catalog_path)
    judge_row = {p["image_path"]: i for i, p in enumerate(judge_products)}
    items = {p["image_path"]: p for p in judge_products}
    siglip_row = {p["image_path"]: i for i, p in enumerate(searchers["siglip2"][1])}
    queries = build_queries(judge_products)
    (OUT / "queries.json").write_text(json.dumps(queries, ensure_ascii=False, indent=1), encoding="utf-8")

    original_read = smart_search.read_features
    cached_read = lru_cache(maxsize=None)(original_read)
    rows, times = [], {str(b): [] for b in BUDGETS}
    for number, q in enumerate(queries):
        image = catalog_image_path(q["image"]).resolve()
        visual = {
            "fashionclip": base.encode("encode_query.py", [str(image), "--web", "--allow-uncertain"],
                                       "query_vector.npy", CACHE / f"image_{number:03d}.npy"),
            "siglip2": searchers["siglip2"][0].reconstruct(siglip_row[q["image"]]).reshape(1, -1),
        }
        text = {
            "fashionclip": base.encode("encode_text.py", [q["text"]], "text_query_vector.npy",
                                       base.CACHE / f"text_{q['text']}.npy"),
            "siglip2": base.siglip_text(q["text"]),
        }
        kinds = base.type_scores(image, CACHE / f"kinds_{number:03d}.json")
        query_judge = judge_index.reconstruct(judge_row[q["image"]])
        row = dict(q)

        # Süre: önbelleksiz, FashionCLIP otomatik ayarı (her 6. sorgu).
        if number % 6 == 0:
            base.write_evidence(visual["fashionclip"], kinds)
            smart_search.read_features = original_read
            for budget in BUDGETS:
                smart_search.VISUAL_BUDGET = budget
                start = time.perf_counter()
                smart_search.rank_query(*searchers["fashionclip"], text["fashionclip"], parse_query(q["text"]),
                                        image_path=image, visual_vector=visual["fashionclip"])
                times[str(budget)].append(time.perf_counter() - start)

        smart_search.read_features = cached_read
        for model, (index, products) in searchers.items():
            base.write_evidence(visual[model], kinds)
            row[model] = {}
            for budget in BUDGETS:
                smart_search.VISUAL_BUDGET = budget
                for weight in base.WEIGHTS:
                    results, _ = smart_search.rank_query(
                        index, products, text[model], parse_query(q["text"]), image_path=image,
                        visual_vector=visual[model], text_weight=weight)
                    similar = [float(judge_index.reconstruct(judge_row[r["image_path"]]) @ query_judge)
                               for r in results]
                    row[model][f"{budget}:{base.name(weight)}"] = {
                        **judge(results, q, items), "benzerlik": float(np.mean(similar)) if similar else 0.0,
                        "sonuclar": [r["image_path"] for r in results]}
        rows.append(row)
        if number % 10 == 9:
            print(f"{number + 1}/{len(queries)} sorgu", flush=True)

    (OUT / "rows.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    picks = np.random.default_rng(0).integers(0, len(rows), (10000, len(rows)))

    def difference(a, b):
        low, high = np.percentile((a - b)[picks].mean(axis=1), [2.5, 97.5])
        return {"fark": float((a - b).mean()), "low": float(low), "high": float(high)}

    def column(model, key, metric):
        return np.array([r[model][key][metric] for r in rows])

    keys = [f"{b}:{base.name(w)}" for b in BUDGETS for w in base.WEIGHTS]
    summary = {"sorgu": len(rows), "sure_s_ortanca": {b: statistics.median(t) for b, t in times.items()}}
    for model in searchers:
        summary[model] = {k: {m: {"ortalama": float(column(model, k, m).mean()),
                                  "70_otomatikten": difference(column(model, k, m), column(model, "70:otomatik", m))}
                              for m in METRICS} for k in keys}
        print(f"\n{model}\n{'aday:ağırlık':16}" + "".join(f"{m:>12}" for m in METRICS))
        for key in keys:
            cells = []
            for metric in METRICS:
                d = summary[model][key][metric]["70_otomatikten"]
                cells.append(f"{summary[model][key][metric]['ortalama']:>11.3f}"
                             + ("*" if d["low"] > 0 or d["high"] < 0 else " "))
            print(f"{key:16}" + "".join(cells))
    summary["siglip2_eksi_fashionclip"] = {
        k: {m: difference(column("siglip2", k, m), column("fashionclip", k, m)) for m in METRICS} for k in keys}
    print("\nSigLIP2 - FashionCLIP (* anlamlı fark)")
    for key, metrics in summary["siglip2_eksi_fashionclip"].items():
        print(f"{key:16}" + "".join(
            f"{d['fark']:>+11.3f}" + ("*" if d["low"] > 0 or d["high"] < 0 else " ") for d in metrics.values()))
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("süre (sn, ortanca):", summary["sure_s_ortanca"])
    print("BİTTİ:", len(rows), "sorgu")


if __name__ == "__main__":
    main()
