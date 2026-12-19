"""CLIP, SigLIP2, FashionCLIP ve FashionCLIP+SigLIP2 birleşimleri; aynı 20.679 görsellik alt katalog,
aynı sorgular, aynı seed ve aynı metrikler (eval/evaluate_subcatalog.py ile). PyTorch kullanılmaz.

  rrf      : FashionCLIP ve SigLIP2 ilk 100'leri bağımsız üretilir, sıra tabanlı birleştirilir (k=60)
  normskor : aynı birleşik aday havuzu; iki modelin kosinüsleri havuz içinde z-normalize edilip toplanır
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
import evaluate_subcatalog as es
from product_views import view_of

METHODS = ("clip", "siglip2", "fashionclip", "rrf", "normskor")
LABEL = {"clip": "CLIP", "siglip2": "SigLIP2", "fashionclip": "FashionCLIP",
         "rrf": "FashionCLIP+SigLIP2 (RRF)", "normskor": "FashionCLIP+SigLIP2 (norm. skor)"}
KEYS = ("hit_at_1", "hit_at_10", "recall_at_10", "mrr")
PAIRS = (("fashionclip", "clip"), ("siglip2", "clip"), ("fashionclip", "siglip2"), ("rrf", "siglip2"),
         ("normskor", "siglip2"), ("rrf", "fashionclip"), ("normskor", "fashionclip"), ("normskor", "rrf"))
OUT = ROOT / "eval" / "results" / "fashionclip"


class Sub3(es.Sub):
    def __init__(self, ctx):
        super().__init__(ctx)
        data = np.load(ROOT / "eval" / "cache" / "fashionclip_subcatalog.npz")
        fc = dict(zip(data["positions"].tolist(), data["vectors"]))
        missing = [p for p in self.positions.tolist() if p not in fc]
        if missing:
            raise SystemExit(f"{len(missing)} görselin FashionCLIP vektörü yok.")
        self.fashion = np.stack([fc[p] for p in self.positions.tolist()]).astype(np.float32)
        self.matrix = {"clip": self.clip, "siglip2": self.sig, "fashionclip": self.fashion}

    def scores(self, query_pos, model):
        r = self.row[query_pos]
        values = self.matrix[model] @ self.matrix[model][r]
        values[r] = -np.inf
        return values

    def ranked_rows(self, query_pos, method):
        if method in self.matrix:
            return [int(i) for i in np.argsort(-self.scores(query_pos, method), kind="stable")]
        f, s = self.scores(query_pos, "fashionclip"), self.scores(query_pos, "siglip2")
        top_f, top_s = np.argsort(-f, kind="stable")[:es.POOL], np.argsort(-s, kind="stable")[:es.POOL]
        union = np.array(sorted(set(top_f.tolist()) | set(top_s.tolist())))
        if method == "rrf":
            score = defaultdict(float)
            for ranking in (top_f, top_s):
                for rank, row in enumerate(ranking):
                    score[int(row)] += 1.0 / (60 + rank + 1)
            values = np.array([score[int(row)] for row in union])
        else:
            z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
            values = z(f[union]) + z(s[union])
        return [int(i) for i in union[np.argsort(-values, kind="stable")]]

    def pool(self, query_pos, method, n):
        return {int(i) for i in np.argsort(-self.scores(query_pos, method), kind="stable")[:n]}


def paired(a, b, rng):
    mean, low, high = es.boot(a, b, rng)
    return {"diff": float(mean), "low": float(low), "high": float(high), "significant": bool(low > 0 or high < 0)}


def fmt(c):
    return f"{c['diff']:+.3f} [{c['low']:+.3f}, {c['high']:+.3f}]{' *' if c['significant'] else '  '}"


def main():
    ctx = ev.load_context()
    sub = Sub3(ctx)
    queries = ev.build_queries(ctx, 200, 42)
    rng = np.random.default_rng(0)
    report = {"alt_katalog": len(sub.positions), "sorgu": len(queries), "seed": 42}

    # 1) Aynı ürün
    per = {m: defaultdict(list) for m in METHODS}
    pools = {n: {c: {"hit": [], "cover": []} for c in ("clip", "siglip2", "fashionclip", "fashion∪siglip2")} for n in es.CUTOFFS}
    for item in queries:
        rel = {sub.row[p] for p in item["relevant"]}
        vis = {sub.row[p] for p in item["visible"]}
        for m in METHODS:
            rows = sub.ranked_rows(item["query"], m)
            for k, v in es.metrics(rows, rel).items():
                per[m]["tum_" + k].append(v)
            if vis:
                for k, v in es.metrics(sub.front_filtered(rows), vis).items():
                    per[m]["gor_" + k].append(v)
        for n in es.CUTOFFS:
            found = {m: sub.pool(item["query"], m, n) for m in ("clip", "siglip2", "fashionclip")}
            found["fashion∪siglip2"] = found["fashionclip"] | found["siglip2"]
            for name, top in found.items():
                pools[n][name]["hit"].append(bool(rel & top))
                pools[n][name]["cover"].append(len(rel & top) / len(rel))
    for prefix, key, title in (("tum_", "ayni_urun_tum", "A) Aynı ürün, tüm görünümler"),
                               ("gor_", "ayni_urun_gorunur_filtreli", "B) Aynı ürün, gösterilebilir görünümler, arka/yan filtreli")):
        print(f"\n{title}\n{'Yöntem':34}{'Hit@1':>8}{'Hit@10':>8}{'Rec@10':>8}{'MRR':>8}")
        report[key] = {}
        for m in METHODS:
            values = {k: float(np.mean(per[m][prefix + k])) for k in KEYS}
            report[key][m] = values
            print(f"{LABEL[m]:34}" + "".join(f"{values[k]:8.3f}" for k in KEYS))
        report["bootstrap_" + key] = {}
        print("Eşleştirilmiş bootstrap (A-B), %95, * = 0'ı içermiyor")
        for a, b in PAIRS:
            result = {k: paired(per[a][prefix + k], per[b][prefix + k], rng) for k in KEYS}
            report["bootstrap_" + key][f"{a}-{b}"] = result
            print(f"  {a + ' - ' + b:26}" + "  ".join(f"{k}: {fmt(result[k])}" for k in KEYS))

    print("\n2) Aday havuzu: Hit / Kapsam")
    report["aday_havuzu"] = {}
    for name in pools[es.CUTOFFS[0]]:
        row = {str(n): {k: float(np.mean(v)) for k, v in pools[n][name].items()} for n in es.CUTOFFS}
        report["aday_havuzu"][name] = row
        print(f"{name:18}" + "".join(f"  N={n}: {row[str(n)]['hit']:.3f}/{row[str(n)]['cover']:.3f}" for n in es.CUTOFFS))

    # 3) Görünüş uyumu
    members = defaultdict(list)
    for p, g in ctx["group_of"].items():
        if p in sub.row:
            members[g].append(p)
    groups = sorted({item["group"] for item in queries})
    report["gorunus"] = {}
    print("\n3) Görünüş uyumu (sorgu görünümü -> hedef görünüm ilk 10'da)")
    for m in METHODS:
        for qv in es.VIEWS:
            hit, same = {t: [] for t in es.VIEWS}, []
            for g in groups:
                qs = sorted(p for p in members[g] if view_of(ctx["products"][p]["image_path"]) == qv)
                if not qs:
                    continue
                rows = sub.ranked_rows(qs[0], m)[:es.TOP_K]
                same.append(np.mean([sub.views[r] == qv for r in rows]))
                for t in es.VIEWS:
                    targets = {sub.row[p] for p in members[g] if p != qs[0] and view_of(ctx["products"][p]["image_path"]) == t}
                    if targets:
                        hit[t].append(bool(targets & set(rows)))
            row = {**{t: (float(np.mean(hit[t])) if hit[t] else None) for t in es.VIEWS},
                   "ayni_gorunum": float(np.mean(same)), "n": len(same)}
            report["gorunus"][f"{m}:{qv}"] = row
            print(f"  {m:12}{qv:6}->" + "".join(f" {t}={row[t]:.3f}" for t in es.VIEWS if row[t] is not None)
                  + f"  aynı-görünüm={row['ayni_gorunum']:.3f} n={row['n']}")

    # 4) Kategori (evaluate_subcatalog.py ile aynı 200+200 sorgu: random.Random(11))
    rng_q = random.Random(11)
    by_cat = {c: [p for p in sub.positions.tolist() if ctx["products"][p]["category"] == c] for c in ("clothing", "shoes")}
    report["kategori"] = {}
    print("\n4) Kategori: alt kategori P@10 ve kategori sızıntısı")
    for category, pool_positions in by_cat.items():
        sample = rng_q.sample(pool_positions, 200)
        values = {m: {"p10": [], "leak": []} for m in METHODS}
        for q in sample:
            wanted = ctx["products"][q]["subcategory"]
            for m in METHODS:
                prods = [ctx["products"][int(sub.positions[r])] for r in sub.ranked_rows(q, m)[:es.TOP_K]]
                values[m]["p10"].append(np.mean([p["subcategory"] == wanted for p in prods]))
                values[m]["leak"].append(np.mean([p["category"] != category for p in prods]))
        report["kategori"][category] = {m: {k: float(np.mean(v)) for k, v in values[m].items()} for m in METHODS}
        report["kategori"][category + "_bootstrap"] = {}
        print(f"  {category}: " + " | ".join(f"{m} P@10={np.mean(values[m]['p10']):.3f} sızıntı={np.mean(values[m]['leak']):.3f}" for m in METHODS))
        for a, b in PAIRS:
            result = paired(values[a]["p10"], values[b]["p10"], rng)
            report["kategori"][category + "_bootstrap"][f"{a}-{b}"] = result
            print(f"      {a + ' - ' + b:26}{fmt(result)}")

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "subcatalog.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nKaydedildi:", OUT / "subcatalog.json")


if __name__ == "__main__":
    main()
