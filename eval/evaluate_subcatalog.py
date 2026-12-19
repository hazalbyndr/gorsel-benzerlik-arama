"""CLIP, SigLIP2 ve birleşimlerini 20 bin görsellik ALT KATALOG üzerinde aynı koşulda karşılaştırır.

Amaç: SigLIP2'nin tüm katalog için ayrı FAISS indeksi kurmanın sağlayacağı katkıyı, 1,5 saatlik
tam vektörleme yapmadan tahmin etmek. Alt katalog: rastgele 20.000 görsel + 200 sorgu grubunun tüm
fotoğrafları (eval/cache/subcatalog_seed7.json). Alt katalog tam katalogdan küçük olduğu için
mutlak değerler tam kataloga göre ŞİŞİKTİR; yöntemler arası göreli fark yorumlanmalıdır.

Yöntemler (hepsi katalog görselini sorgu alır, sorgunun kendisi çıkarılır):
  clip      : CLIP vektör benzerliği
  siglip2   : SigLIP2 vektör benzerliği (bağımsız indeks)
  rrf       : CLIP ve SigLIP2 ilk 100'leri bağımsız üretilir, sıra tabanlı birleştirilir (RRF, k=60)
  normskor  : aynı birleşik aday havuzu; her modelin kosinüsleri havuz içinde z-normalize edilip toplanır
PyTorch kullanılmaz.
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
import numpy as np

import evaluate_retrieval as ev
from product_views import HIDDEN_VIEWS, view_of

TOP_K = 10
POOL = 100
CUTOFFS = (50, 100, 200, 500)
METHODS = ("clip", "siglip2", "rrf", "normskor")
VIEWS = ("front", "side", "back")
N_BOOT = 10000


class Sub:
    def __init__(self, ctx):
        positions = json.loads((ROOT / "eval" / "cache" / "subcatalog_seed7.json").read_text())
        cache = np.load(ROOT / "eval" / "cache" / "siglip2_base.npz")
        sig = dict(zip(cache["positions"].tolist(), cache["vectors"]))
        missing = [p for p in positions if p not in sig]
        if len(missing) > 0.01 * len(positions):
            raise SystemExit(f"{len(missing)} görselin SigLIP2 vektörü yok. Önce embed_siglip2.py bitmeli.")
        positions = [p for p in positions if p in sig]  # diskte bulunmayan birkaç görsel dışarıda bırakılır
        print(f"Alt katalog: {len(positions)} görsel ({len(missing)} eksik dosya hariç)")
        self.ctx = ctx
        self.positions = np.array(positions)
        self.row = {p: i for i, p in enumerate(positions)}
        self.clip = ctx["index"].reconstruct_batch(self.positions.astype(np.int64)).astype(np.float32)
        self.sig = np.stack([sig[p] for p in positions]).astype(np.float32)
        self.views = [view_of(ctx["products"][p]["image_path"]) for p in positions]

    def ranked_rows(self, query_pos, method):
        """Alt katalog satır numaralarını, en iyiden başlayarak döndürür (sorgu hariç)."""
        r = self.row[query_pos]
        c_scores, s_scores = self.clip @ self.clip[r], self.sig @ self.sig[r]
        c_scores[r] = s_scores[r] = -np.inf
        if method == "clip":
            order = np.argsort(-c_scores)
        elif method == "siglip2":
            order = np.argsort(-s_scores)
        else:
            top_c = np.argsort(-c_scores)[:POOL]
            top_s = np.argsort(-s_scores)[:POOL]
            union = np.array(sorted(set(top_c.tolist()) | set(top_s.tolist())))
            if method == "rrf":
                score = defaultdict(float)
                for ranking in (top_c, top_s):
                    for rank, row in enumerate(ranking):
                        score[int(row)] += 1.0 / (60 + rank + 1)
                union_scores = np.array([score[int(row)] for row in union])
            else:
                z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
                union_scores = z(c_scores[union]) + z(s_scores[union])
            order = union[np.argsort(-union_scores)]
        return [int(i) for i in order]

    def pool(self, query_pos, method, n):
        r = self.row[query_pos]
        scores = (self.clip @ self.clip[r]) if method == "clip" else (self.sig @ self.sig[r])
        scores[r] = -np.inf
        return {int(i) for i in np.argsort(-scores)[:n]}

    def front_filtered(self, rows):
        shown = [r for r in rows if self.views[r] not in HIDDEN_VIEWS]
        return shown if len(shown) >= TOP_K else shown + [r for r in rows if self.views[r] in HIDDEN_VIEWS]


def metrics(rows, relevant_rows):
    hits = [r in relevant_rows for r in rows[:TOP_K]]
    first = next((i for i, h in enumerate(hits) if h), None)
    return {"hit_at_1": float(bool(hits and hits[0])), "hit_at_10": float(any(hits)),
            "recall_at_10": sum(hits) / min(len(relevant_rows), TOP_K),
            "mrr": 1 / (first + 1) if first is not None else 0.0}


def boot(a, b, rng):
    diff = np.array([x - y for x, y in zip(a, b)], dtype=float)
    means = diff[rng.integers(0, len(diff), (N_BOOT, len(diff)))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return diff.mean(), low, high


def main():
    ctx = ev.load_context()
    sub = Sub(ctx)
    queries = ev.build_queries(ctx, 200, 42)
    rng = np.random.default_rng(0)
    report = {}

    # 1) Aynı ürün (item_ID) — tüm görünümler / gösterilebilir görünümler / filtreli
    per = {m: defaultdict(list) for m in METHODS}
    pool_stats = {name: {n: {"hit": [], "cover": []} for n in CUTOFFS} for name in ("clip", "siglip2", "birlesik")}
    for item in queries:
        rel = {sub.row[p] for p in item["relevant"]}
        vis = {sub.row[p] for p in item["visible"]}
        for m in METHODS:
            rows = sub.ranked_rows(item["query"], m)
            for k, v in metrics(rows, rel).items():
                per[m]["tum_" + k].append(v)
            if vis:
                filtered = sub.front_filtered(rows)
                for k, v in metrics(filtered, vis).items():
                    per[m]["gorunur_filtreli_" + k].append(v)
                per[m]["gorunur_idx"].append(len(per[m]["tum_mrr"]) - 1)
        for n in CUTOFFS:
            pc, ps = sub.pool(item["query"], "clip", n), sub.pool(item["query"], "siglip2", n)
            for name, found in (("clip", pc), ("siglip2", ps), ("birlesik", pc | ps)):
                pool_stats[name][n]["hit"].append(bool(rel & found))
                pool_stats[name][n]["cover"].append(len(rel & found) / len(rel))

    print("=" * 100)
    print("1) AYNI ÜRÜN ARAMASI, alt katalog (20.680 görsel), 200 sorgu")
    print(f"{'Yöntem':10}{'Hit@1':>8}{'Hit@10':>9}{'Rec@10':>9}{'MRR':>8}   | gösterilebilir+filtreli: {'Hit@1':>6}{'Hit@10':>8}{'Rec@10':>8}{'MRR':>7}")
    for m in METHODS:
        d = per[m]
        a = [np.mean(d["tum_" + k]) for k in ("hit_at_1", "hit_at_10", "recall_at_10", "mrr")]
        b = [np.mean(d["gorunur_filtreli_" + k]) for k in ("hit_at_1", "hit_at_10", "recall_at_10", "mrr")]
        print(f"{m:10}{a[0]:8.3f}{a[1]:9.3f}{a[2]:9.3f}{a[3]:8.3f}   |{'':26}{b[0]:6.3f}{b[1]:8.3f}{b[2]:8.3f}{b[3]:7.3f}")
        report[m] = {"tum": dict(zip(("hit_at_1", "hit_at_10", "recall_at_10", "mrr"), a)),
                     "gorunur_filtreli": dict(zip(("hit_at_1", "hit_at_10", "recall_at_10", "mrr"), b))}

    print("\nEşleştirilmiş bootstrap (A - B), %95 aralık, '*' = 0'ı içermiyor")
    for a_name, b_name in (("siglip2", "clip"), ("rrf", "clip"), ("rrf", "siglip2"), ("normskor", "siglip2"), ("rrf", "normskor")):
        for metric in ("hit_at_10", "recall_at_10", "mrr"):
            mean, low, high = boot(per[a_name]["tum_" + metric], per[b_name]["tum_" + metric], rng)
            star = "*" if low > 0 or high < 0 else " "
            print(f"  {a_name:9}-{b_name:9}{metric:>13}  {mean:+.3f}  [{low:+.3f}, {high:+.3f}] {star}  (tüm görünümler)")
    report["bootstrap_note"] = "Ayrıntılar yukarıdaki çıktıda"

    print("\n2) ADAY HAVUZU (alt katalogda ilk N içinde doğru görsel): Hit / Kapsam")
    print(f"{'Havuz':10}" + "".join(f"{'N=' + str(n):>16}" for n in CUTOFFS))
    for name in ("clip", "siglip2", "birlesik"):
        print(f"{name:10}" + "".join(f"{np.mean(pool_stats[name][n]['hit']):8.3f}/{np.mean(pool_stats[name][n]['cover']):.3f} " for n in CUTOFFS))
    print("  (birlesik = CLIP ilk N ∪ SigLIP2 ilk N; havuz büyüklüğü iki katına kadar çıkar)")
    report["pool"] = {name: {str(n): {k: float(np.mean(v)) for k, v in pool_stats[name][n].items()} for n in CUTOFFS}
                      for name in pool_stats}

    # 3) Görünüş uyumu: sorgu görünümü x hedef görünüm
    print("\n3) GÖRÜNÜŞ UYUMU: sorgu görünümü -> aynı ürünün hedef görünümü ilk 10'da mı? (% sorgu)")
    print("   (hedef görünüm grupta varsa sayılır; 'aynı görünüm' = ilk 10'daki sonuçların sorguyla aynı görünümde olma oranı)")
    members_of = defaultdict(list)
    for p, g in ctx["group_of"].items():
        if p in sub.row:
            members_of[g].append(p)
    group_queries = {g for g in (item["group"] for item in queries)}
    view_report = {}
    for m in ("clip", "siglip2", "rrf"):
        print(f"  Yöntem: {m}")
        print(f"   {'Sorgu→Hedef':14}" + "".join(f"{t:>9}" for t in VIEWS) + f"{'aynı-görünüm':>15}{'n':>6}")
        for qv in VIEWS:
            hit = {t: [] for t in VIEWS}
            same = []
            for g in group_queries:
                qs = [p for p in members_of[g] if view_of(ctx["products"][p]["image_path"]) == qv]
                if not qs:
                    continue
                q = qs[0]
                rows = sub.ranked_rows(q, m)[:TOP_K]
                same.append(np.mean([sub.views[r] == qv for r in rows]))
                for t in VIEWS:
                    targets = {sub.row[p] for p in members_of[g] if p != q and view_of(ctx["products"][p]["image_path"]) == t}
                    if targets:
                        hit[t].append(bool(targets & set(rows)))
            print(f"   {qv + '→':14}" + "".join(f"{(np.mean(hit[t]) if hit[t] else float('nan')):9.3f}" for t in VIEWS)
                  + f"{np.mean(same):15.3f}{len(same):6d}")
            view_report[f"{m}:{qv}"] = {**{t: (float(np.mean(hit[t])) if hit[t] else None) for t in VIEWS},
                                        "ayni_gorunum": float(np.mean(same)), "n": len(same)}
    report["gorunus"] = view_report

    # 4) Kategori: giyim ve ayakkabı (alt kategori isabeti, rastgele sorgular)
    print("\n4) KATEGORİ: alt kategori isabeti P@10 (sonuç, sorguyla aynı alt kategoride) ve kategori sızıntısı")
    rng_q = random.Random(11)
    by_cat = {c: [p for p in sub.positions.tolist() if ctx["products"][p]["category"] == c] for c in ("clothing", "shoes")}
    cat_report = {}
    cat_per = {}
    for category, pool_positions in by_cat.items():
        sample = rng_q.sample(pool_positions, 200)
        per_m = {m: {"p10": [], "leak": []} for m in ("clip", "siglip2", "rrf", "normskor")}
        for q in sample:
            sub_q = ctx["products"][q]["subcategory"]
            for m in per_m:
                rows = sub.ranked_rows(q, m)[:TOP_K]
                prods = [ctx["products"][int(sub.positions[r])] for r in rows]
                per_m[m]["p10"].append(np.mean([p["subcategory"] == sub_q for p in prods]))
                per_m[m]["leak"].append(np.mean([p["category"] != category for p in prods]))
        cat_per[category] = per_m
        print(f"  {category} (200 rastgele sorgu)")
        for m, d in per_m.items():
            print(f"    {m:9} P@10={np.mean(d['p10']):.3f}  kategori sızıntısı={np.mean(d['leak']):.3f}")
            cat_report[f"{category}:{m}"] = {"p10": float(np.mean(d["p10"])), "leak": float(np.mean(d["leak"]))}
        for a_name, b_name in (("siglip2", "clip"), ("rrf", "clip")):
            mean, low, high = boot(per_m[a_name]["p10"], per_m[b_name]["p10"], rng)
            star = "*" if low > 0 or high < 0 else " "
            print(f"    fark {a_name}-{b_name} P@10: {mean:+.3f} [{low:+.3f}, {high:+.3f}] {star}")
    report["kategori"] = cat_report

    out = ROOT / "eval" / "results" / "subcatalog_comparison.json"
    out.write_text(json.dumps(report, indent=2, default=float), encoding="utf-8")
    print("\nKaydedildi:", out)


if __name__ == "__main__":
    main()
