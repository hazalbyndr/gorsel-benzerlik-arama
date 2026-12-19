"""Görsel aramanın "aynı ürünün diğer fotoğraflarını bulma" başarısını ölçer.

Doğru cevap: `metadata.csv` içindeki `item_ID` değerinden türetilen ürün grubu
(örnek: MEN_Denim_id_00000080_01). Sorgu, grubun bir fotoğrafıdır; grubun diğer
fotoğrafları (ön, yan, arka...) doğru cevap sayılır. Sorgunun kendisi sonuçlardan çıkarılır.

PyTorch kullanılmaz: katalogdaki hazır CLIP vektörleri sorgu olarak kullanılır.
Çalıştırma (proje kökünden):
    .venv/bin/python eval/evaluate_retrieval.py --n 200 --seed 42

Not: Sonuçlar "doğruluk oranı" değil, bu test kümesindeki Recall@10 vb. ölçümlerdir.
Sorgular stüdyo katalog fotoğraflarıdır; kullanıcı fotoğraflarındaki başarıyı temsil etmez.
"""
import argparse
import csv
import json
import os
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import cv2
import faiss
import numpy as np

from image_ranking import rerank_images
from product_views import METADATA_PATH, HIDDEN_VIEWS, prefer_front_views, view_of
from project_paths import CATALOG_PATH, INDEX_PATH, catalog_image_path

TOP_K = 10
CANDIDATE_K = 100  # search_faiss.py ile aynı


def group_id(item_id):
    """MEN_Denim_id_00000080_01_1_front -> MEN_Denim_id_00000080_01"""
    return item_id.rsplit("_", 2)[0]


def load_context():
    index = faiss.read_index(str(INDEX_PATH))
    with open(CATALOG_PATH, encoding="utf-8", newline="") as f:
        products = list(csv.DictReader(f))
    with open(METADATA_PATH, encoding="utf-8", newline="") as f:
        metadata = list(csv.DictReader(f))
    if index.ntotal != len(products):
        raise ValueError("İndeks ve katalog ürün sayıları eşleşmiyor.")
    if not all(p["image_path"].endswith(m["filename"]) for p, m in zip(products, metadata)):
        raise ValueError("Katalog sırası metadata ile uyuşmuyor.")

    groups = defaultdict(list)
    for position, row in enumerate(metadata):
        groups[group_id(row["item_ID"])].append(position)
    group_of = {p: group_id(row["item_ID"]) for p, row in enumerate(metadata)}
    path_to_position = {p["image_path"]: i for i, p in enumerate(products)}
    return {
        "index": index, "products": products, "groups": groups,
        "group_of": group_of, "path_to_position": path_to_position,
    }


def build_queries(ctx, n, seed):
    """En az 2 fotoğrafı olan gruplardan rastgele n sorgu seçer."""
    eligible = sorted(g for g, members in ctx["groups"].items() if len(members) >= 2)
    random.Random(seed).shuffle(eligible)
    queries = []
    for group in eligible[:n]:
        members = ctx["groups"][group]
        front = [p for p in members if view_of(ctx["products"][p]["image_path"]) == "front"]
        query = (front or members)[0]
        relevant = set(members) - {query}
        visible = {p for p in relevant if view_of(ctx["products"][p]["image_path"]) not in HIDDEN_VIEWS}
        queries.append({"group": group, "query": query, "relevant": relevant, "visible": visible})
    return queries


def candidates_from_faiss(ctx, query):
    vector = ctx["index"].reconstruct(query).reshape(1, -1).astype(np.float32)
    scores, indices = ctx["index"].search(vector, CANDIDATE_K + 1)
    results = []
    for score, position in zip(scores[0], indices[0]):
        if position < 0 or int(position) == query:
            continue
        product = ctx["products"][int(position)]
        results.append({
            "image_path": product["image_path"], "category": product.get("category", ""),
            "subcategory": product.get("subcategory", ""), "score": float(score),
        })
    return results[:CANDIDATE_K]


# --- Değerlendirilen varyantlar. Her biri sıralı katalog konumları döndürür. ---

def variant_clip(ctx, query):
    return [ctx["path_to_position"][r["image_path"]] for r in candidates_from_faiss(ctx, query)[:TOP_K]]


def reranked(ctx, query):
    cache = ctx.setdefault("rerank_cache", {})  # aynı sorgu için varyantlar arasında paylaşılır
    if query not in cache:
        candidates = candidates_from_faiss(ctx, query)
        cache[query] = rerank_images(catalog_image_path(ctx["products"][query]["image_path"]), candidates)
    return list(cache[query])


def variant_system_all_views(ctx, query):
    return [ctx["path_to_position"][r["image_path"]] for r in reranked(ctx, query)[:TOP_K]]


def variant_system(ctx, query):
    ranked = prefer_front_views(reranked(ctx, query), TOP_K)[:TOP_K]
    return [ctx["path_to_position"][r["image_path"]] for r in ranked]


# --- SigLIP2 varyantları: vektörler eval/embed_siglip2.py ile ayrı süreçte hesaplanır. ---

SIGLIP_CACHE = Path(os.environ.get("EVAL_SIGLIP_CACHE") or ROOT / "eval" / "cache" / "siglip2_base.npz")


def siglip_vectors(ctx):
    if "siglip" not in ctx:
        if not SIGLIP_CACHE.is_file():
            raise SystemExit("SigLIP2 önbelleği yok. Önce eval/embed_siglip2.py çalıştırın.")
        data = np.load(SIGLIP_CACHE)
        ctx["siglip"] = dict(zip(data["positions"].tolist(), data["vectors"]))
    return ctx["siglip"]


def siglip_ranked(ctx, query):
    """CLIP adaylarını SigLIP2 görsel-görsel kosinüsüyle yeniden sıralar."""
    vectors = siglip_vectors(ctx)
    candidates = candidates_from_faiss(ctx, query)
    for candidate in candidates:
        position = ctx["path_to_position"][candidate["image_path"]]
        candidate["siglip_score"] = float(vectors[query] @ vectors[position])
    return sorted(candidates, key=lambda c: c["siglip_score"], reverse=True)


def fused_ranked(ctx, query, k=60):
    """Mevcut sistem sırası ile SigLIP2 sırasını sıra tabanlı birleştirir (RRF)."""
    system = reranked(ctx, query)
    siglip_rank = {c["image_path"]: r for r, c in enumerate(siglip_ranked(ctx, query))}
    scored = [(1 / (k + r) + 1 / (k + siglip_rank[c["image_path"]]), c) for r, c in enumerate(system)]
    return [c for _, c in sorted(scored, key=lambda pair: pair[0], reverse=True)]


def positions_of(ctx, ranked):
    return [ctx["path_to_position"][r["image_path"]] for r in ranked]


def variant_siglip_all_views(ctx, query):
    return positions_of(ctx, siglip_ranked(ctx, query)[:TOP_K])


def variant_siglip(ctx, query):
    return positions_of(ctx, prefer_front_views(siglip_ranked(ctx, query), TOP_K)[:TOP_K])


def variant_fusion_all_views(ctx, query):
    return positions_of(ctx, fused_ranked(ctx, query)[:TOP_K])


def variant_fusion(ctx, query):
    return positions_of(ctx, prefer_front_views(fused_ranked(ctx, query), TOP_K)[:TOP_K])


VARIANTS = {
    "clip": ("Yalnızca CLIP (FAISS ilk 10)", variant_clip),
    "sistem_tum_gorunum": ("Mevcut sistem, arka/yan filtresiz", variant_system_all_views),
    "sistem": ("Mevcut sistem (arka/yan filtreli)", variant_system),
    "siglip2_tum_gorunum": ("CLIP adayları + SigLIP2, filtresiz", variant_siglip_all_views),
    "siglip2": ("CLIP adayları + SigLIP2 (filtreli)", variant_siglip),
    "sistem+siglip2_tum_gorunum": ("Mevcut sistem + SigLIP2 birleşik, filtresiz", variant_fusion_all_views),
    "sistem+siglip2": ("Mevcut sistem + SigLIP2 birleşik (filtreli)", variant_fusion),
}
BASE_VARIANTS = ["clip", "sistem_tum_gorunum", "sistem"]


def relevance_metrics(ranked, relevant):
    hits = [position in relevant for position in ranked]
    first = next((i for i, hit in enumerate(hits) if hit), None)
    return {
        "hit_at_1": float(bool(hits and hits[0])),
        "hit_at_10": float(any(hits)),
        "recall_at_10": sum(hits) / min(len(relevant), TOP_K),
        "mrr": 1.0 / (first + 1) if first is not None else 0.0,
    }


def list_metrics(ranked, ctx):
    return {
        "distinct_products": len({ctx["group_of"][p] for p in ranked}),
        "back_side_in_top10": sum(view_of(ctx["products"][p]["image_path"]) in HIDDEN_VIEWS for p in ranked),
    }


def evaluate(ctx, queries, variant_name):
    _, function = VARIANTS[variant_name]
    totals = defaultdict(float)
    visible_totals = defaultdict(float)
    visible_count = 0
    per_query = defaultdict(list)  # bootstrap güven aralıkları için sorgu bazında değerler
    started = time.time()
    for done, item in enumerate(queries, 1):
        ranked = function(ctx, item["query"])
        for key, value in {**relevance_metrics(ranked, item["relevant"]), **list_metrics(ranked, ctx)}.items():
            totals[key] += value
            per_query[key].append(value)
        visible_metrics = relevance_metrics(ranked, item["visible"]) if item["visible"] else None
        for key in ("hit_at_1", "hit_at_10", "recall_at_10", "mrr"):
            per_query[f"gorunur_{key}"].append(visible_metrics[key] if visible_metrics else None)
        if visible_metrics:
            visible_count += 1
            for key, value in visible_metrics.items():
                visible_totals[key] += value
        if done % 25 == 0:
            print(f"  {variant_name}: {done}/{len(queries)}", flush=True)
    metrics = {key: round(value / len(queries), 4) for key, value in totals.items()}
    metrics.update({f"gorunur_{key}": round(value / max(visible_count, 1), 4) for key, value in visible_totals.items()})
    metrics["gorunur_sorgu_sayisi"] = visible_count
    metrics["seconds_per_query"] = round((time.time() - started) / len(queries), 3)
    metrics["per_query"] = dict(per_query)
    return metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=200, help="Sorgu sayısı")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--variants", nargs="+", default=BASE_VARIANTS, choices=list(VARIANTS))
    parser.add_argument("--dump-candidates", action="store_true",
                        help="Yalnızca SigLIP2 için gereken görsel konumlarını dosyaya yazar")
    args = parser.parse_args()

    cv2.setNumThreads(1)
    ctx = load_context()
    queries = build_queries(ctx, args.n, args.seed)
    print(f"{len(queries)} sorgu, katalog: {len(ctx['products'])} ürün, seed={args.seed}")

    if args.dump_candidates:
        needed = set()
        for item in queries:
            needed.add(item["query"])
            needed.update(ctx["path_to_position"][c["image_path"]] for c in candidates_from_faiss(ctx, item["query"]))
        target = ROOT / "eval" / "cache" / f"needed_n{len(queries)}_seed{args.seed}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(sorted(needed)), encoding="utf-8")
        print(f"{len(needed)} görsel gerekiyor ->", target)
        return

    results = {}
    for name in args.variants:
        print(f"\n== {VARIANTS[name][0]}")
        results[name] = evaluate(ctx, queries, name)
        print(json.dumps({k: v for k, v in results[name].items() if k != "per_query"}, ensure_ascii=False))

    output_dir = ROOT / "eval" / "results"
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"retrieval_n{len(queries)}_seed{args.seed}.json"
    output.write_text(json.dumps(
        {"n_queries": len(queries), "seed": args.seed, "results": results}, ensure_ascii=False, indent=2
    ), encoding="utf-8")

    header = f"{'Varyant':40}{'Hit@1':>7}{'Hit@10':>8}{'Rec@10':>8}{'MRR':>7}"
    print("\nA) Doğru cevap: aynı ürünün TÜM görünümleri")
    print(header + f"{'Ürün/10':>9}{'Arka-yan':>10}{'sn/sorgu':>10}")
    for name, m in results.items():
        print(f"{VARIANTS[name][0]:40}{m['hit_at_1']:7.3f}{m['hit_at_10']:8.3f}{m['recall_at_10']:8.3f}{m['mrr']:7.3f}"
              f"{m['distinct_products']:9.1f}{m['back_side_in_top10']:10.2f}{m['seconds_per_query']:10.2f}")
    first = next(iter(results.values()))
    print(f"\nB) Doğru cevap: yalnızca GÖSTERİLEBİLİR görünümler (arka/yan hariç), {first['gorunur_sorgu_sayisi']} sorgu")
    print(header)
    for name, m in results.items():
        print(f"{VARIANTS[name][0]:40}{m['gorunur_hit_at_1']:7.3f}{m['gorunur_hit_at_10']:8.3f}"
              f"{m['gorunur_recall_at_10']:8.3f}{m['gorunur_mrr']:7.3f}")
    print("\nKaydedildi:", output)


if __name__ == "__main__":
    main()
