"""CLIP, FashionCLIP, SigLIP2, Marqo-FashionSigLIP: ortak katalog, ortak sorgular (PyTorch yok).

    PYTHONPATH=eval .venv/bin/python eval/results/final_comparison/karsilastir.py
Koşullar (görsel):  ham = model sıralaması; filtre = ilk 100 + arka/yan filtresi; uygulama = ilk 100 +
renk/şekil/doku sıralaması + filtre.  Metin: ham / uygulama (rank_query).  Görsel+metin: ham (eşit vektör
karışımı) / uygulama %50 / uygulama otomatik.  Tüm modeller aynı 102.612 görselde arar.
"""
import json
import os
import random
import sys
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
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

NAMES = ("clip", "fashionclip", "siglip2", "marqo")
N_IMAGE = 300


def searchers():
    reference, products = base.load(MODELS["fashionclip"].index_path, MODELS["fashionclip"].catalog_path)
    paths = [p["image_path"] for p in products]
    found = {"fashionclip": reference}
    for name, folder in (("siglip2", "siglip2"), ("marqo", "marqo_fashionsiglip")):
        index, catalog = base.load(SHARED_EMBEDDINGS / folder / "index.faiss", SHARED_EMBEDDINGS / folder / "catalog.csv")
        assert [p["image_path"] for p in catalog] == paths, f"{name}: katalog sırası farklı"
        found[name] = index
    # CLIP'in eski indeksinde diskte olmayan 3 görsel de var; ortak 102.612 satır bellekte alınır.
    index, catalog = base.load(MODELS["clip"].index_path, MODELS["clip"].catalog_path)
    row = {p["image_path"]: i for i, p in enumerate(catalog)}
    subset = faiss.IndexFlatIP(index.d)
    subset.add(index.reconstruct_batch(np.array([row[p] for p in paths], dtype=np.int64)))
    found["clip"] = subset
    return {n: found[n] for n in NAMES}, products


def main():
    indexes, products = searchers()
    row_of = {p["image_path"]: i for i, p in enumerate(products)}
    items = {p["image_path"]: p for p in products}
    read = lru_cache(maxsize=None)(image_ranking.read_features)
    image_ranking.read_features = read
    smart_search.read_features = lru_cache(maxsize=None)(smart_search.read_features)
    smart_search.VISUAL_BUDGET = 70
    sc.ITEM, sc.read_features = items, read
    store = np.load(OUT / "vektorler.npz")
    other = np.load(ROOT / "eval/cache/marqo_compare.npz")
    meta = json.loads((ROOT / "eval/cache/marqo_compare.json").read_text(encoding="utf-8"))
    word = {w: i for i, w in enumerate(meta["words"])}
    all_queries = json.loads((ROOT / "eval/cache/textcmp/queries.json").read_text())["queries"]

    def colour(path):
        return read(path, describe=False, include_texture=False)[0]

    def text_vector(name, text):
        return np.ascontiguousarray(store[f"{name}_text"][word[text]], dtype=np.float32).reshape(1, -1).copy()

    def nearest(name, vector, count, skip=-1):
        scores, rows = indexes[name].search(np.ascontiguousarray(vector, dtype=np.float32), count + 1)
        return [(int(r), float(s)) for s, r in zip(scores[0], rows[0]) if r >= 0 and int(r) != skip][:count]

    def candidates(name, vector, skip=-1):
        return [{"image_path": products[r]["image_path"], "score": s, "row": r} for r, s in nearest(name, vector, 100, skip)]

    def image_modes(name, path, vector, skip=-1):
        found = candidates(name, vector, skip)
        return {"ham": [c["row"] for c in found[:10]],
                "filtre": [c["row"] for c in prefer_front_views(found, 10)[:10]],
                "uygulama": [c["row"] for c in prefer_front_views(image_ranking.rerank_images(path, found), 10)[:10]]}

    data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    saved = []

    def add(table, name, **values):
        for key, value in values.items():
            data[table][name][key].append(float(value))

    def retrieval(found, relevant):
        hits = [r in relevant for r in found[:10]]
        first = next((i for i, h in enumerate(hits) if h), None)
        return {"hit@1": bool(hits and hits[0]), "hit@10": any(hits),
                "recall@10": sum(hits) / max(1, min(len(relevant), 10)),
                "mrr": 1 / (first + 1) if first is not None else 0.0}

    # 1) Görselle arama / aynı ürün
    ctx = ev.load_context()
    clothing = []
    for q in ev.build_queries(ctx, N_IMAGE, 42):
        rows = lambda ps: {row_of[ctx["products"][p]["image_path"]] for p in ps
                           if ctx["products"][p]["image_path"] in row_of}
        if ctx["products"][q["query"]]["image_path"] in row_of and rows(q["relevant"]) and rows(q["visible"]):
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

    for set_name, queries in (("giyim", clothing), ("ayakkabi", shoes_same)):
        for number, (query, relevant, visible) in enumerate(queries):
            path = catalog_image_path(products[query]["image_path"])
            kind = product_kind(products[query])
            labels = catalog_colors(products[query].get("color"))
            record = {"set": set_name, "query": products[query]["image_path"], "models": {}}
            for name in NAMES:
                vector = indexes[name].reconstruct(query).reshape(1, -1)
                record["models"][name] = {}
                for mode, found in image_modes(name, path, vector, query).items():
                    values = retrieval(found, relevant if mode == "ham" else visible)
                    values["tur"] = np.mean([matches_kind(products[r], (kind,)) for r in found])
                    values["renk_palet"] = np.mean([calculate_color_similarity(
                        colour(path), colour(catalog_image_path(products[r]["image_path"]))) for r in found])
                    if labels:
                        values["renk_etiket"] = np.mean(
                            [bool(labels & catalog_colors(products[r].get("color"))) for r in found])
                    add(f"gorsel_{set_name}_{mode}", name, **values)
                    record["models"][name][mode] = {"sonuc": [products[r]["image_path"] for r in found],
                                                    "dogru": [r in (relevant if mode == "ham" else visible) for r in found]}
            saved.append(record)
            if number % 50 == 49:
                print(f"{set_name} {number + 1}/{len(queries)}", flush=True)

    # 2) Metin: renk + tür (96) ve ürün açıklamasından aynı ürün (200)
    for q in (q for q in all_queries if q["set"] == "metin_96"):
        for name in NAMES:
            vector = text_vector(name, q["text"])
            raw = [{"image_path": products[r]["image_path"]} for r, _ in nearest(name, vector, 10)]
            app, _ = smart_search.rank_query(indexes[name], products, vector.copy(), parse_query(q["text"]))
            for mode, found in (("ham", raw), ("uygulama", app)):
                s = sc.judge(found, q["kind"], q["color"], q["negative"])
                add(f"metin_{mode}", name, tur=s["tur"], renk_etiket=s["etiket"], renk_piksel=s["piksel"])
    full_paths = [p["image_path"] for p in ctx["products"]]
    described = [q for q in all_queries if q["set"] == "aciklama_200"]
    for number, q in enumerate(described):
        relevant = {row_of[full_paths[p]] for p in json.loads(q["relevant"]) if full_paths[p] in row_of} \
            if isinstance(q["relevant"], str) else {row_of[full_paths[p]] for p in q["relevant"] if full_paths[p] in row_of}
        for name in NAMES:
            found = [r for r, _ in nearest(name, store[f"{name}_desc"][number].reshape(1, -1), 10)]
            add("metin_aciklama", name, **retrieval(found, relevant))
    print("metin bitti", flush=True)

    # 3) Görsel + metin (renk)
    hybrid = (("kiyafet", [q for q in all_queries if q["set"] in ("hibrit_12", "hibrit_60")], base.CACHE),
              ("ayakkabi", json.loads((ROOT / "eval/results/text_weight/shoes/queries.json").read_text()), sh.CACHE))
    for set_name, queries, cache in hybrid:
        for number, q in enumerate(queries):
            query = row_of[q["image"]]
            path = catalog_image_path(q["image"]).resolve()
            kinds = json.loads((cache / f"kinds_{number:03d}.json").read_text(encoding="utf-8"))["scores"]
            record = {"set": f"hibrit_{set_name}", "query": q["image"], "text": q["text"], "models": {}}
            for name in NAMES:
                visual = indexes[name].reconstruct(query).reshape(1, -1).copy()
                text = text_vector(name, q["text"])
                base.write_evidence(visual, kinds)
                mixed = visual + text
                faiss.normalize_L2(mixed)
                found = {"ham": [{"image_path": products[r]["image_path"]} for r, _ in nearest(name, mixed, 10, query)]}
                for mode, weight in (("yuzde50", 0.5), ("otomatik", None)):
                    found[mode], _ = smart_search.rank_query(
                        indexes[name], products, text.copy(), parse_query(q["text"]), image_path=path,
                        visual_vector=visual.copy(), text_weight=weight)
                record["models"][name] = {}
                for mode, results in found.items():
                    plain = [{"image_path": r["image_path"]} for r in results]
                    if set_name == "kiyafet":
                        s = sc.judge(plain, q["kind"], q["color"], q["negative"])
                        values = {"tur": s["tur"], "renk_etiket": s["etiket"], "renk_piksel": s["piksel"]}
                    else:
                        s = sh.judge(plain, q, items)
                        values = {"tur": s["tur"], "ana_renk": s["ana_renk"], "renk_piksel": s["piksel"]}
                    add(f"hibrit_{set_name}_{mode}", name, **values)
                    record["models"][name][mode] = {"sonuc": [r["image_path"] for r in plain], **values}
            saved.append(record)
        print(f"hibrit {set_name} bitti", flush=True)

    # 4) Gerçek fotoğraflar (yinelenen kesimler çıkarılır)
    clip_real = np.concatenate([other[f"clip_real_{i}"] for i in range(len(meta["real"]))])
    keep = []
    for i in range(len(meta["real"])):
        if all(clip_real[i] @ clip_real[j] < 0.995 for j in keep):
            keep.append(i)
    for number in keep:
        crop, region = meta["real"][number]
        record = {"set": "gercek", "query": crop, "region": region, "models": {}}
        for name in NAMES:
            vector = (store[f"siglip2_real_{number}"] if name == "siglip2" else
                      other[f"{ {'clip': 'clip', 'fashionclip': 'fc', 'marqo': 'mq'}[name]}_real_{number}"])
            record["models"][name] = {}
            for mode, found in image_modes(name, Path(crop), vector.reshape(1, -1).astype(np.float32)).items():
                tur = np.mean([matches_kind(products[r], REGION_KINDS[region]) for r in found])
                add(f"gercek_{mode}", name, tur=tur, renk_palet=np.mean([calculate_color_similarity(
                    colour(Path(crop)), colour(catalog_image_path(products[r]["image_path"]))) for r in found]))
                record["models"][name][mode] = {"sonuc": [products[r]["image_path"] for r in found], "tur": float(tur)}
        saved.append(record)
    print("gercek bitti", len(keep), flush=True)

    (OUT / "sorgu_sonuclari.json").write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
    boot = np.random.default_rng(0)
    report = {}
    for table, per_model in data.items():
        report[table] = {"ortalama": {}, "farklar": {}}
        n = len(next(iter(per_model["clip"].values())))
        picks = boot.integers(0, n, (10000, n))
        for name in NAMES:
            report[table]["ortalama"][name] = {m: float(np.mean(v)) for m, v in per_model[name].items()}
        for a, b in combinations(NAMES, 2):
            report[table]["farklar"][f"{b}-{a}"] = {}
            for metric in per_model[a]:
                diff = np.array(per_model[b][metric]) - np.array(per_model[a][metric])
                sample = picks if len(diff) == n else boot.integers(0, len(diff), (10000, len(diff)))
                low, high = np.percentile(diff[sample].mean(axis=1), [2.5, 97.5])
                report[table]["farklar"][f"{b}-{a}"][metric] = {
                    "fark": float(diff.mean()), "low": float(low), "high": float(high),
                    "anlamli": bool(low > 0 or high < 0)}
        report[table]["n"] = {m: len(v) for m, v in per_model["clip"].items()}
    (OUT / "ozet.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("BİTTİ")


if __name__ == "__main__":
    main()
