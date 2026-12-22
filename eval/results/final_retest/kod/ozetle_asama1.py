"""Aşama 1 özeti: ortalamalar, %95 bootstrap aralığı (10.000, seed 0), eşleştirilmiş farklar."""
from ortak import *
R = json.load(open(OUT / "ham/asama1_sonuclar.json"))
METRICS = ("hit@1", "hit@5", "hit@10", "recall@10", "precision@10", "mrr")
rng = np.random.default_rng(0)

def series(set_name, model, mode, d, metric):
    vals = []
    for r in R:
        if r["set"] != set_name: continue
        m = r["models"][model][mode]
        vals.append(m[d][metric] if metric in m.get(d, {}) else m[metric] if metric in m else np.nan)
    return np.array(vals, float)

def ci(x):
    x = x[~np.isnan(x)]
    b = rng.integers(0, len(x), (10000, len(x)))
    m = x[b].mean(1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)), len(x)

def paired(a, b):
    ok = ~(np.isnan(a) | np.isnan(b)); d = (a - b)[ok]
    idx = rng.integers(0, len(d), (10000, len(d))); m = d[idx].mean(1)
    lo, hi = np.percentile(m, [2.5, 97.5]); return float(d.mean()), float(lo), float(hi)

out = {"ozet": {}, "fark": {}}
for set_name, defs in (("giyim", ("tum", "on")), ("ayakkabi", ("ayni_urun",))):
    for mode in ("ham", "filtre", "uygulama"):
        for d in defs:
            for model in NAMES:
                key = f"{set_name}|{mode}|{d}|{model}"
                out["ozet"][key] = {mt: ci(series(set_name, model, mode, d, mt)) for mt in METRICS}
        for model in NAMES:
            for ex in ("tur", "renk_palet", "renk_etiket"):
                out["ozet"][f"{set_name}|{mode}|{ex}|{model}"] = ci(series(set_name, model, mode, None, ex))
    # havuz
    for model in NAMES:
        for hv in ("havuz_100_ilgili_var", "havuz_100_on_ilgili_var"):
            out["ozet"][f"{set_name}|havuz|{hv}|{model}"] = ci(np.array([r["models"][model][hv] for r in R if r["set"] == set_name]))
    # çiftli farklar (Hit@10, uygulama, ön tanım)
    d = "on" if set_name == "giyim" else "ayni_urun"
    for a, b in (("fashionclip", "clip"), ("siglip2", "fashionclip"), ("marqo", "fashionclip"), ("marqo", "siglip2")):
        for mode in ("ham", "uygulama"):
            dd = "tum" if (set_name == "giyim" and mode == "ham") else d
            out["fark"][f"{set_name}|{mode}|{dd}|hit@10|{a}-{b}"] = paired(series(set_name, a, mode, dd, "hit@10"), series(set_name, b, mode, dd, "hit@10"))
json.dump(out, open(OUT / "tablolar/asama1_ozet.json", "w"), ensure_ascii=False, indent=1)
f = lambda t: f"{t[0]:.3f} [{t[1]:.3f}–{t[2]:.3f}]"
lines = []
for set_name, defs in (("giyim", ("tum", "on")), ("ayakkabi", ("ayni_urun",))):
    for d in defs:
        for mode in ("ham", "filtre", "uygulama"):
            lines.append(f"\n### {set_name} · ilgili={d} · koşul={mode} (n={out['ozet'][f'{set_name}|{mode}|{d}|clip']['hit@10'][3]})\n")
            lines.append("| Ölçüt | " + " | ".join(NAMES) + " |\n|---|" + "---|" * 4)
            for mt in METRICS:
                lines.append(f"| {mt} | " + " | ".join(f(out["ozet"][f"{set_name}|{mode}|{d}|{m}"][mt]) for m in NAMES) + " |")
            for ex in ("tur", "renk_palet", "renk_etiket"):
                lines.append(f"| {ex} | " + " | ".join(f(out["ozet"][f"{set_name}|{mode}|{ex}|{m}"]) for m in NAMES) + " |")
open(OUT / "tablolar/asama1_tablolar.md", "w").write("\n".join(lines))
print("\n".join(lines))
print(json.dumps(out["fark"], indent=1))
