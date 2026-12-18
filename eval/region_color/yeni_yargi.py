"""YENI sorgular icin renk yargilari (kor, tek yargic). d=dogru y=yakin w=yanlis. Yalniz renk; kesim yargilanmadi."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent
J = {
"kazak_mor": "y d y d y y w d w d y w y w w w w w w y w y w w",
"kazak_kirmizi": "w w d y d d w d w d d d d w d y d",
"kazak_mavi": "d d d y d d y d y y d d w y",
"gomlek_cizgili": "d d y y y y y y y y y y d y y y d d",
"pantolon_gri": "w y w w y y y w d d d w y w y d y w y w y",
"ceket_deri": " ".join("d"*13),
"ayakkabi_suet": "w w d w d d w w y y d d w d d d d",
}
key = json.load(open(H / "yeni_anahtar.json"))
tot = {m: [0, 0, 0] for m in ("once", "full", "floor06")}; per = {}
for q, s in J.items():
    j = s.split(); assert len(j) == len(key[q]), (q, len(j), len(key[q]))
    per[q] = {}
    for m in tot:
        c = [0, 0, 0]
        for n, it in key[q].items():
            if m in it["in"]: c["dyw".index(j[int(n) - 1])] += 1
        per[q][m] = c; tot[m] = [a + b for a, b in zip(tot[m], c)]
for q, v in per.items(): print(q, v)
for m, c in tot.items(): n = sum(c); print(m, c, f"dogru {c[0]/n:.0%} yanlis {c[2]/n:.0%}")
