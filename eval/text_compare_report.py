"""text_compare_search.py çıktılarından tablo ve eşleştirilmiş bootstrap güven aralıkları."""
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent / "results" / "siglip2_full"
MODELS = ("clip", "fashionclip", "siglip2", "siglip2tr")
data = {m: json.loads((OUT / f"text_{m}.json").read_text()) for m in MODELS}
rng = np.random.default_rng(0)
report = {}


def boot(a, b):
    d = np.array(a) - np.array(b)
    means = d[rng.integers(0, len(d), (10000, len(d)))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return {"diff": float(d.mean()), "low": float(low), "high": float(high), "significant": bool(low > 0 or high < 0)}


for name in dict.fromkeys(r["set"] for r in data["clip"]):
    ids = [k for k, r in enumerate(data["clip"]) if r["set"] == name]
    for mode in ("model", "sistem"):
        models = [m for m in MODELS if mode in data[m][ids[0]]]
        if not models:
            continue
        keys = list(data[models[0]][ids[0]][mode])
        block = {"n": len(ids), "ortalama": {m: {k: float(np.mean([data[m][i][mode][k] for i in ids])) for k in keys} for m in models}}
        block["fark"] = {f"{a}-{b}": {k: boot([data[a][i][mode][k] for i in ids], [data[b][i][mode][k] for i in ids]) for k in keys}
                         for a, b in (("fashionclip", "clip"), ("siglip2", "clip"), ("siglip2", "fashionclip"), ("siglip2tr", "siglip2"))
                         if a in models and b in models}
        report[f"{name}|{mode}"] = block
        print(f"\n{name} / {mode} (n={len(ids)})")
        for m in models:
            print(f"  {m:12}" + "".join(f"  {k}={v:.3f}" for k, v in block["ortalama"][m].items()))
        for pair, result in block["fark"].items():
            print(f"    {pair}: " + "  ".join(f"{k} {v['diff']:+.3f}{'*' if v['significant'] else ''}" for k, v in result.items()))
report["sure_ve_olcek"] = {m: {"sistem_arama_s_ortanca": float(np.median([r["sistem_s"] for r in data[m] if "sistem_s" in r])) if m != "siglip2tr" else None,
                               "en_iyi_kosinus_ortanca_metin": float(np.median([r["en_iyi_kosinus"] for r in data[m] if r["set"] == "metin_96"]))}
                           for m in MODELS}
print(json.dumps(report["sure_ve_olcek"], indent=1))
(OUT / "text_comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
