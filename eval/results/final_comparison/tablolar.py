"""ozet.json ve maliyet.json -> ISTATISTIK.md (bütün ikili farklar, %95 güven aralığı)."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
S = json.loads((OUT / "ozet.json").read_text())
L = {"clip": "CLIP", "fashionclip": "FashionCLIP", "siglip2": "SigLIP2", "marqo": "Marqo"}
num = lambda v: f"{v:.3f}".replace(".", ",")
sig = lambda v: f"{v:+.3f}".replace(".", ",")
lines = ["# İstatistik eki", "",
         "Eşleştirilmiş bootstrap (10.000 tekrar, aynı sorgular). Fark = ikinci model − birinci model. "
         "`*`: %95 aralık sıfırı içermiyor. Çoklu karşılaştırma düzeltmesi yapılmadı.", ""]
for table, v in S.items():
    metrics = list(v["ortalama"]["clip"])
    lines += [f"## {table} (n={v['n'][metrics[0]]})", "", "| Ölçüt | " + " | ".join(L.values()) + " |", "|---" * 5 + "|"]
    lines += [f"| {m} | " + " | ".join(num(v["ortalama"][k][m]) for k in L) + " |" for m in metrics]
    lines += ["", "| Karşılaştırma | Ölçüt | Fark | %95 aralık |", "|---|---|---|---|"]
    for pair, diffs in v["farklar"].items():
        second, first = pair.split("-")
        for m, d in diffs.items():
            star = "*" if d["anlamli"] else ""
            lines.append(f"| {L[second]} − {L[first]} | {m} | {sig(d['fark'])}{star} | [{sig(d['low'])}; {sig(d['high'])}] |")
    lines.append("")
(OUT / "ISTATISTIK.md").write_text("\n".join(lines), encoding="utf-8")
