"""Alt katalogda FashionCLIP, SigLIP2 ve Marqo-FashionSigLIP karşılaştırması (PyTorch yok).

Kullanım: .venv/bin/python eval/evaluate_marqo_subcatalog.py   (önce embed_marqo_subcatalog.py)
1) Aynı ürünü bulma: 200 giyim sorgusu (seed 42), ham vektör benzerliği.
2) Görsel + metin (renk): 71 kıyafet ve 60 ayakkabı sorgusu, uygulamanın sıralama kuralları, 70 aday.
Üç model de aynı görsel kümesinde arar. "benzerlik" hakemi CLIP'tir.
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))

import measure_text_weight as base  # ortam ayarlarını da kurar

import faiss
import numpy as np

import evaluate_retrieval as ev
import measure_text_weight_shoes as sh
import scenarios_text_hybrid as sc
import smart_search
from image_ranking import read_features
from model_config import MODELS
from product_views import HIDDEN_VIEWS, view_of
from project_paths import SHARED_EMBEDDINGS, catalog_image_path
from query_intent import parse_query

MODELS_HERE = ("fashionclip", "siglip2", "marqo")
WEIGHTS = (None, 0.5)
OUT = ROOT / "eval" / "results" / "marqo_subcatalog"


def subset(full_index, full_products, paths):
    row = {p["image_path"]: i for i, p in enumerate(full_products)}
    rows = np.array([row[p] for p in paths], dtype=np.int64)
    index = faiss.IndexFlatIP(full_index.d)
    index.add(full_index.reconstruct_batch(rows))
    return index, [full_products[i] for i in rows]


def interval(a, b, rng):
    diff = np.array(a) - np.array(b)
    low, high = np.percentile(diff[rng.integers(0, len(diff), (10000, len(diff)))].mean(axis=1), [2.5, 97.5])
    return {"fark": float(diff.mean()), "low": float(low), "high": float(high)}


def table(title, values, metrics, report):
    rng = np.random.default_rng(0)
    print(f"\n{title}\n{'model':14}" + "".join(f"{m:>12}" for m in metrics) + "   (* FashionCLIP'ten anlamlı farklı)")
    report[title] = {}
    for model in MODELS_HERE:
        cells, report[title][model] = [], {}
        for metric in metrics:
            d = interval(values[model][metric], values["fashionclip"][metric], rng)
            mean = float(np.mean(values[model][metric]))
            report[title][model][metric] = {"ortalama": mean, "fashionclipten": d, "n": len(values[model][metric])}
            cells.append(f"{mean:>11.3f}" + ("*" if d["low"] > 0 or d["high"] < 0 else " "))
        print(f"{model:14}" + "".join(cells))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = ev.load_context()
    full = ctx["products"]
    data = np.load(ROOT / "eval/cache/marqo_subcatalog.npz")
    marqo = dict(zip(data["positions"].tolist(), data["vectors"]))
    siglip_dir = SHARED_EMBEDDINGS / "siglip2"
    sources = {"fashionclip": base.load(MODELS["fashionclip"].index_path, MODELS["fashionclip"].catalog_path),
               "siglip2": base.load(siglip_dir / "index.faiss", siglip_dir / "catalog.csv")}
    present = [set(p["image_path"] for p in products) for _, products in sources.values()]
    positions = [p for p in sorted(marqo) if all(full[p]["image_path"] in s for s in present)]
    paths = [full[p]["image_path"] for p in positions]
    searchers = {name: subset(*source, paths) for name, source in sources.items()}
    index = faiss.IndexFlatIP(data["vectors"].shape[1])
    index.add(np.stack([marqo[p] for p in positions]).astype(np.float32))
    searchers["marqo"] = (index, searchers["fashionclip"][1])
    row_of = {p: i for i, p in enumerate(paths)}
    print(f"Alt katalog: {len(paths)} görsel (üç modelde de aynı)")
    report = {"gorsel_sayisi": len(paths)}

    # 1) Aynı ürünü bulma
    position_row = {p: i for i, p in enumerate(positions)}
    queries = [q for q in ev.build_queries(ctx, 200, 42) if q["query"] in position_row]
    matrices = {m: s[0].reconstruct_n(0, s[0].ntotal) for m, s in searchers.items()}
    views = [view_of(p) for p in paths]
    for title, key, filtered in (("Aynı ürün (tüm görünümler)", "relevant", False),
                                 ("Aynı ürün (arka/yan gizli)", "visible", True)):
        values = {m: {"hit_at_1": [], "hit_at_10": [], "mrr": []} for m in MODELS_HERE}
        for item in queries:
            relevant = {position_row[p] for p in item[key] if p in position_row}
            if not relevant:
                continue
            row = position_row[item["query"]]
            for model in MODELS_HERE:
                scores = matrices[model] @ matrices[model][row]
                scores[row] = -np.inf
                order = np.argsort(-scores)[:200]
                if filtered:
                    order = [i for i in order if views[i] not in HIDDEN_VIEWS]
                hits = [int(i) in relevant for i in order[:10]]
                first = next((i for i, h in enumerate(hits) if h), None)
                values[model]["hit_at_1"].append(float(bool(hits and hits[0])))
                values[model]["hit_at_10"].append(float(any(hits)))
                values[model]["mrr"].append(1 / (first + 1) if first is not None else 0.0)
        table(f"{title}, n={len(values['marqo']['mrr'])}", values, ("hit_at_1", "hit_at_10", "mrr"), report)

    # 2) Görsel + metin (renk)
    judge_index, judge_products = base.load(MODELS["clip"].index_path, MODELS["clip"].catalog_path)
    judge_row = {p["image_path"]: i for i, p in enumerate(judge_products)}
    items = {p["image_path"]: p for p in judge_products}
    sc.ITEM, sc.read_features = items, lru_cache(maxsize=None)(read_features)
    smart_search.read_features = lru_cache(maxsize=None)(smart_search.read_features)
    smart_search.VISUAL_BUDGET = 70
    texts = np.load(ROOT / "eval/cache/marqo_texts.npz")
    marqo_text = {w: v.reshape(1, -1) for w, v in zip(texts["words"].tolist(), texts["vectors"])}
    clothing = [q for q in json.loads((ROOT / "eval/cache/textcmp/queries.json").read_text())["queries"]
                if q["set"] in ("hibrit_12", "hibrit_60")]
    shoes = json.loads((ROOT / "eval/results/text_weight/shoes/queries.json").read_text())

    for name, queries, cache, metrics in (
            ("Kıyafet", clothing, base.CACHE, ("tur", "etiket", "piksel", "benzerlik")),
            ("Ayakkabı", shoes, sh.CACHE, ("tur", "ana_renk", "piksel", "benzerlik"))):
        values = {w: {m: {k: [] for k in metrics} for m in MODELS_HERE} for w in WEIGHTS}
        for number, q in enumerate(queries):
            image = catalog_image_path(q["image"]).resolve()
            row = row_of[q["image"]]
            vectors = {
                "fashionclip": (np.load(cache / f"image_{number:03d}.npy"), np.load(base.CACHE / f"text_{q['text']}.npy")),
                "siglip2": (matrices["siglip2"][row], np.load(base.CACHE / f"siglip2_text_{q['text']}.npy")),
                "marqo": (matrices["marqo"][row], marqo_text[q["text"]]),
            }
            kinds = json.loads((cache / f"kinds_{number:03d}.json").read_text(encoding="utf-8"))["scores"]
            query_judge = judge_index.reconstruct(judge_row[q["image"]])
            for model in MODELS_HERE:
                visual, text = (np.ascontiguousarray(v, dtype=np.float32).reshape(1, -1).copy() for v in vectors[model])
                faiss.normalize_L2(visual)
                faiss.normalize_L2(text)
                base.write_evidence(visual, kinds)
                for weight in WEIGHTS:
                    results, _ = smart_search.rank_query(*searchers[model], text, parse_query(q["text"]),
                                                         image_path=image, visual_vector=visual, text_weight=weight)
                    found = [{"image_path": r["image_path"]} for r in results]
                    scores = (sc.judge(found, q["kind"], q["color"], q["negative"]) if name == "Kıyafet"
                              else sh.judge(found, q, items))
                    scores["benzerlik"] = float(np.mean(
                        [judge_index.reconstruct(judge_row[r["image_path"]]) @ query_judge for r in results]))
                    for k in metrics:
                        values[weight][model][k].append(scores[k])
            if number % 20 == 19:
                print(f"{name}: {number + 1}/{len(queries)}", flush=True)
        for weight in WEIGHTS:
            table(f"{name} görsel+metin, {base.name(weight)}, n={len(queries)}", values[weight], metrics, report)

    (OUT / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("BİTTİ")


if __name__ == "__main__":
    main()
