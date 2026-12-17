"""FashionCLIP ve Marqo-FashionSigLIP: aynı katalog, aynı sorgular, eşit koşullar (PyTorch yok).

Çalıştırma: PYTHONPATH=eval .venv/bin/python eval/compare_fc_marqo.py
"ham": modelin vektör sıralaması. "uygulama": mevcut sıralama algoritması
(görsel: ilk 100 aday + renk/şekil/doku yeniden sıralama + görünüş filtresi; metin ve görsel+metin: rank_query).
"benzerlik" hakemi CLIP'tir. Farklar eşleştirilmiş bootstrap ile (%95) verilir.
"""
import json
import os
import random
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))

import measure_text_weight as base  # ortam ayarlarını da kurar

import faiss
import numpy as np

import evaluate_retrieval as ev
import image_ranking
import measure_text_weight_shoes as sh
import scenarios_text_hybrid as sc
import smart_search
from color_similarity import calculate_color_similarity
from fashion_catalog import matches_kind, product_kind
from fashionclip_regions import REGION_KINDS
from model_config import MODELS
from product_views import HIDDEN_VIEWS, prefer_front_views, view_of
from project_paths import SHARED_EMBEDDINGS, catalog_image_path
from query_intent import catalog_colors, parse_query

N_IMAGE = 300
MODEL_NAMES = ("fashionclip", "marqo")
OUT = ROOT / "eval" / "results" / "marqo_full"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    marqo_dir = SHARED_EMBEDDINGS / "marqo_fashionsiglip"
    searchers = {"fashionclip": base.load(MODELS["fashionclip"].index_path, MODELS["fashionclip"].catalog_path),
                 "marqo": base.load(marqo_dir / "index.faiss", marqo_dir / "catalog.csv")}
    products = searchers["fashionclip"][1]
    assert [p["image_path"] for p in products] == [p["image_path"] for p in searchers["marqo"][1]]
    searchers["marqo"] = (searchers["marqo"][0], products)
    row_of = {p["image_path"]: i for i, p in enumerate(products)}
    judge_index, judge_products = base.load(MODELS["clip"].index_path, MODELS["clip"].catalog_path)
    judge_row = {p["image_path"]: i for i, p in enumerate(judge_products)}
    items = {p["image_path"]: p for p in judge_products}

    read = lru_cache(maxsize=None)(image_ranking.read_features)
    image_ranking.read_features = read
    smart_search.read_features = lru_cache(maxsize=None)(smart_search.read_features)
    smart_search.VISUAL_BUDGET = 70
    sc.ITEM, sc.read_features = items, read

    def colour(path):
        return read(path, describe=False, include_texture=False)[0]

    def nearest(model, vector, count, skip=-1):
        scores, rows = searchers[model][0].search(np.ascontiguousarray(vector, dtype=np.float32), count + 1)
        return [(int(r), float(s)) for s, r in zip(scores[0], rows[0]) if r >= 0 and int(r) != skip][:count]

    def app_image(model, query_path, vector, skip=-1):
        candidates = [{"image_path": products[r]["image_path"], "score": s, "row": r}
                      for r, s in nearest(model, vector, 100, skip)]
        ranked = image_ranking.rerank_images(query_path, candidates)
        return [c["row"] for c in prefer_front_views(ranked, 10)[:10]]

    def similarity(judge_vector, rows):
        return float(np.mean([judge_index.reconstruct(judge_row[products[r]["image_path"]]) @ judge_vector
                              for r in rows]))

    data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))  # tablo -> model -> ölçüt

    def add(table, model, **values):
        for key, value in values.items():
            data[table][model][key].append(float(value))

    # 1) Görselden aynı ürün (giyim) ve aynı model farklı renk (ayakkabı)
    ctx = ev.load_context()
    clothing = []
    for q in ev.build_queries(ctx, N_IMAGE, 42):
        rows = lambda ps: {row_of[ctx["products"][p]["image_path"]] for p in ps
                           if ctx["products"][p]["image_path"] in row_of}
        if ctx["products"][q["query"]]["image_path"] in row_of and rows(q["relevant"]):
            clothing.append((row_of[ctx["products"][q["query"]]["image_path"]], rows(q["relevant"]), rows(q["visible"])))
    groups = defaultdict(list)
    for row, p in enumerate(products):
        if p["category"] == "shoes":
            groups[(os.path.dirname(p["image_path"]), os.path.basename(p["image_path"]).split(".")[0])].append(row)
    eligible = sorted(k for k, v in groups.items() if len(v) >= 2)
    rng = random.Random(42)
    rng.shuffle(eligible)
    shoes_same = []
    for key in eligible[:N_IMAGE]:
        query = rng.choice(groups[key])
        others = set(groups[key]) - {query}
        shoes_same.append((query, others, others))

    for set_name, queries in (("Giyim: aynı ürün", clothing), ("Ayakkabı: aynı model, başka renk", shoes_same)):
        for number, (query, relevant, visible) in enumerate(queries):
            path = catalog_image_path(products[query]["image_path"])
            judge_vector = judge_index.reconstruct(judge_row[products[query]["image_path"]])
            kind = product_kind(products[query])
            labels = catalog_colors(products[query].get("color"))
            for model in MODEL_NAMES:
                vector = searchers[model][0].reconstruct(query).reshape(1, -1)
                for how in ("ham", "uygulama"):
                    found = ([r for r, _ in nearest(model, vector, 10, query)] if how == "ham"
                             else app_image(model, path, vector, query))
                    hits = [r in relevant for r in found]
                    first = next((i for i, h in enumerate(hits) if h), None)
                    values = {"hit@1": hits[0], "hit@10": any(hits), "mrr": 1 / (first + 1) if first is not None else 0,
                              "tur": np.mean([matches_kind(products[r], (kind,)) for r in found]),
                              "renk_palet": np.mean([calculate_color_similarity(
                                  colour(path), colour(catalog_image_path(products[r]["image_path"]))) for r in found]),
                              "benzerlik": similarity(judge_vector, found)}
                    if labels:
                        values["renk_etiket"] = np.mean(
                            [bool(labels & catalog_colors(products[r].get("color"))) for r in found])
                    if set_name.startswith("Giyim"):
                        shown = [r for r in found if view_of(products[r]["image_path"]) not in HIDDEN_VIEWS]
                        values["hit@10_onden"] = any(r in visible for r in shown)
                    add(f"{set_name} [{how}]", model, **values)
            if number % 50 == 49:
                print(f"{set_name}: {number + 1}/{len(queries)}", flush=True)

    # Metin vektörleri ve bağımsız görseller (prepare_marqo_compare.py)
    store = np.load(ROOT / "eval/cache/marqo_compare.npz")
    meta = json.loads((ROOT / "eval/cache/marqo_compare.json").read_text(encoding="utf-8"))
    prefix = {"fashionclip": "fc", "marqo": "mq"}
    word_number = {w: i for i, w in enumerate(meta["words"])}

    def text_vector(model, word):
        return np.ascontiguousarray(store[f"{prefix[model]}_text_{word_number[word]}"], dtype=np.float32).reshape(1, -1)

    all_queries = json.loads((ROOT / "eval/cache/textcmp/queries.json").read_text())["queries"]

    # 2) Yalnız metin
    for q in (q for q in all_queries if q["set"] == "metin_96"):
        for model in MODEL_NAMES:
            vector = text_vector(model, q["text"])
            raw = [{"image_path": products[r]["image_path"]} for r, _ in nearest(model, vector, 10)]
            app, _ = smart_search.rank_query(*searchers[model], vector.copy(), parse_query(q["text"]))
            for how, found in (("ham", raw), ("uygulama", app)):
                s = sc.judge(found, q["kind"], q["color"], q["negative"])
                add(f"Yalnız metin [{how}]", model, tur=s["tur"], renk_etiket=s["etiket"], renk_piksel=s["piksel"])
    print("metin bitti", flush=True)

    # 3) Görsel + metin (renk)
    hybrid = (("Görsel+metin kıyafet", [q for q in all_queries if q["set"] in ("hibrit_12", "hibrit_60")], base.CACHE),
              ("Görsel+metin ayakkabı", json.loads((ROOT / "eval/results/text_weight/shoes/queries.json").read_text()),
               sh.CACHE))
    for set_name, queries, cache in hybrid:
        for number, q in enumerate(queries):
            query = row_of[q["image"]]
            path = catalog_image_path(q["image"]).resolve()
            judge_vector = judge_index.reconstruct(judge_row[q["image"]])
            kinds = json.loads((cache / f"kinds_{number:03d}.json").read_text(encoding="utf-8"))["scores"]
            for model in MODEL_NAMES:
                visual = searchers[model][0].reconstruct(query).reshape(1, -1).copy()
                text = text_vector(model, q["text"]).copy()
                base.write_evidence(visual, kinds)
                mixed = visual + text
                faiss.normalize_L2(mixed)
                found = {"ham": [{"image_path": products[r]["image_path"]} for r, _ in nearest(model, mixed, 10, query)]}
                for how, weight in (("uygulama otomatik", None), ("uygulama %50", 0.5)):
                    found[how], _ = smart_search.rank_query(
                        *searchers[model], text.copy(), parse_query(q["text"]), image_path=path,
                        visual_vector=visual.copy(), text_weight=weight)
                for how, results in found.items():
                    rows = [row_of[r["image_path"]] for r in results]
                    plain = [{"image_path": r["image_path"]} for r in results]
                    if "kıyafet" in set_name:
                        s = sc.judge(plain, q["kind"], q["color"], q["negative"])
                        values = {"tur": s["tur"], "renk_etiket": s["etiket"], "renk_piksel": s["piksel"]}
                    else:
                        s = sh.judge(plain, q, items)
                        values = {"tur": s["tur"], "ana_renk": s["ana_renk"], "renk_piksel": s["piksel"]}
                    add(f"{set_name} [{how}]", model, benzerlik=similarity(judge_vector, rows), **values)
        print(f"{set_name} bitti", flush=True)

    # 4) Bağımsız (DeepFashion dışı) görseller: doğru ürün bilinmiyor
    found_real = []
    for number, (crop, region) in enumerate(meta["real"]):
        entry = {"crop": crop, "region": region}
        for model in MODEL_NAMES:
            vector = store[f"{prefix[model]}_real_{number}"].astype(np.float32).reshape(1, -1)
            for how in ("ham", "uygulama"):
                rows = ([r for r, _ in nearest(model, vector, 10)] if how == "ham"
                        else app_image(model, Path(crop), vector))
                add(f"Bağımsız görseller [{how}]", model,
                    tur=np.mean([matches_kind(products[r], REGION_KINDS[region]) for r in rows]),
                    renk_palet=np.mean([calculate_color_similarity(
                        colour(Path(crop)), colour(catalog_image_path(products[r]["image_path"]))) for r in rows]),
                    benzerlik=similarity(store[f"clip_real_{number}"][0], rows))
                entry[f"{model}:{how}"] = [products[r]["image_path"] for r in rows]
        found_real.append(entry)
    (OUT / "real_results.json").write_text(json.dumps(found_real, ensure_ascii=False), encoding="utf-8")

    boot = np.random.default_rng(0)
    report = {}
    for table, per_model in data.items():
        report[table] = {}
        print(f"\n{table} (n={len(per_model['marqo']['tur'])})\n{'ölçüt':16}{'FashionCLIP':>13}{'Marqo':>9}{'fark':>9}")
        for metric in per_model["marqo"]:
            a, b = np.array(per_model["fashionclip"][metric]), np.array(per_model["marqo"][metric])
            diff = b - a
            low, high = np.percentile(diff[boot.integers(0, len(diff), (10000, len(diff)))].mean(axis=1), [2.5, 97.5])
            report[table][metric] = {"n": len(a), "fashionclip": float(a.mean()), "marqo": float(b.mean()),
                                     "fark": float(diff.mean()), "low": float(low), "high": float(high)}
            print(f"{metric:16}{a.mean():13.3f}{b.mean():9.3f}{diff.mean():+9.3f}{'*' if low > 0 or high < 0 else ''}")
    (OUT / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("BİTTİ")


if __name__ == "__main__":
    main()
