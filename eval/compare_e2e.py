"""e2e_app.py çıktıları: entegrasyon öncesi, sonrası (CLIP ayarı) ve sonrası (FashionCLIP)."""
import csv
import json
import statistics
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))
import numpy as np

import scenarios_text_hybrid as sc
from fashion_catalog import matches_kind
from fashionclip_regions import REGION_KINDS
from image_ranking import read_features

OUT = ROOT / "eval" / "results" / "integration"
queries = json.loads((OUT / "queries.json").read_text())
runs = {n: json.loads((OUT / f"{n}.json").read_text()) for n in ("before", "after_clip", "after_fashionclip")}
catalog = list(csv.DictReader(open(ROOT / "data/embeddings/full_catalog.csv", encoding="utf-8", newline="")))
sc.CATALOG, sc.ITEM = catalog, {r["image_path"]: r for r in catalog}
sc.read_features = lru_cache(maxsize=None)(read_features)

parity = [i for i, (a, b) in enumerate(zip(runs["before"], runs["after_clip"]))
          if (a["sonuclar"], a["ilk_durum"], a["uyari"]) != (b["sonuclar"], b["ilk_durum"], b["uyari"])]
report = {"geri_donus_farkli_sorgu": parity, "sorgu": len(queries)}
print("Öncesi ile CLIP ayarı arasında farklı sorgu:", len(parity), parity[:10])


def score(q, row):
    found = row["sonuclar"]
    if q["set"] == "gorsel_katalog":
        relevant = set(q["relevant"])
        if not relevant:
            return None
        hits = [p in relevant for p in found]
        first = next((i for i, h in enumerate(hits) if h), None)
        return {"hit_at_10": float(any(hits)), "mrr": 1 / (first + 1) if first is not None else 0.0}
    if q["set"] == "gorsel_gercek":
        return {"tur": float(np.mean([matches_kind(sc.ITEM[p], REGION_KINDS[q["region"]]) for p in found])) if found else 0.0}
    judged = sc.judge([{"image_path": p} for p in found], q["kind"], q["color"], q["negative"])
    return {k: judged[k] for k in ("tur", "etiket", "piksel")}


rng = np.random.default_rng(0)
report["kume"] = {}
for name in dict.fromkeys(q["set"] for q in queries):
    ids = [i for i, q in enumerate(queries) if q["set"] == name]
    values = {r: [score(queries[i], runs[r][i]) for i in ids] for r in ("before", "after_fashionclip")}
    keep = [k for k in range(len(ids)) if values["before"][k] is not None]
    block = {"n": len(keep)}
    for metric in values["before"][keep[0]]:
        a = np.array([values["before"][k][metric] for k in keep])
        b = np.array([values["after_fashionclip"][k][metric] for k in keep])
        means = (b - a)[rng.integers(0, len(a), (10000, len(a)))].mean(axis=1)
        low, high = np.percentile(means, [2.5, 97.5])
        block[metric] = {"once": float(a.mean()), "sonra": float(b.mean()), "low": float(low), "high": float(high)}
    report["kume"][name] = block
    print(name, "n=", len(keep), {m: (round(v["once"], 3), round(v["sonra"], 3), "*" if v["low"] > 0 or v["high"] < 0 else "")
                                  for m, v in block.items() if m != "n"})

report["islem"] = {}
for mode in ("image", "text", "hybrid"):
    for run in ("before", "after_clip", "after_fashionclip"):
        rows = [r for q, r in zip(queries, runs[run]) if q["mode"] == mode]
        stats = {
            "n": len(rows), "sure_s_ortanca": round(statistics.median(r["saniye"] for r in rows), 2),
            "tepe_GB": round(max(r["tepe_GB"] or 0 for r in rows), 2),
            "bos_sonuc": sum(not r["sonuclar"] for r in rows), "hata": sum(r["durum"] == "error" for r in rows),
            "belirsiz": sum(r["ilk_durum"] == "uncertain" for r in rows),
            "ret": sum(r["ilk_durum"].startswith("unsupported") for r in rows),
            "uyari": sum(bool(r["uyari"]) for r in rows),
        }
        report["islem"][f"{mode}:{run}"] = stats
        print(mode, run, stats)
(OUT / "comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
