"""Elle (tek yargic, kor A/B/C) yargilar. Renk: (dogru, yakin, yanlis); kesim: (uygun, kismen, uzak).
Kesim = model/yaka/kol yapisi/siluet kaynak urune ne kadar benziyor. Kesim yargisi 'etek_kirmizi' icin yapilmadi
(kaynak kirpik bozuk). 'yakin' = renk ailesi komsusu (beyaz~krem, siyah~lacivert, bordo~kirmizi gibi)."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent
# her sorgu icin: {varyant: (renk, kesim)}
Y = {
 "gomlek_krem":   {"full": ((2,7,1),(5,5,0)), "once": ((1,4,5),(6,4,0)), "score": ((1,7,2),(6,4,0))},
 "gomlek_siyah":  {"full": ((10,0,0),(4,6,0)), "once": ((7,3,0),(6,4,0)), "score": ((9,1,0),(4,6,0))},
 "gomlek_yesil":  {"score": ((5,4,1),(5,4,1)), "full": ((6,4,0),(3,7,0)), "once": ((2,3,5),(7,3,0))},
 "kazak_yesil":   {"full": ((9,1,0),(7,3,0)), "once": ((5,1,4),(9,1,0)), "score": ((5,1,4),(9,1,0))},
 "kazak_pembe":   {"score": ((4,6,0),(6,4,0)), "once": ((4,5,1),(6,4,0)), "full": ((4,6,0),(6,4,0))},
 "kazak_beyaz":   {"score": ((2,7,1),(8,2,0)), "full": ((9,1,0),(8,2,0)), "once": ((3,4,3),(7,2,1))},
 "ceket_gribej":  {"once": ((1,7,2),(8,2,0)), "full": ((0,9,1),(8,2,0)), "score": ((0,9,1),(8,2,0))},
 "ceket_siyah":   {"score": ((10,0,0),(3,7,0)), "full": ((10,0,0),(3,7,0)), "once": ((9,1,0),(4,6,0))},
 "pantolon_bej":  {"full": ((10,0,0),(2,7,1)), "score": ((9,0,1),(5,5,0)), "once": ((5,0,5),(4,6,0))},
 "pantolon_lacivert": {"score": ((6,4,0),(3,7,0)), "full": ((7,3,0),(4,6,0)), "once": ((5,5,0),(3,7,0))},
 "etek_kirmizi":  {"score": ((2,7,1),None), "full": ((9,1,0),None), "once": ((2,3,5),None)},
 "ayakkabi_lacivert": {"once": ((3,7,0),(9,1,0)), "score": ((8,2,0),(6,4,0)), "full": ((8,2,0),(6,4,0))},
 "ayakkabi_siyah": {"score": ((8,2,0),(9,1,0)), "full": ((8,2,0),(9,1,0)), "once": ((10,0,0),(8,2,0))},
 "ayakkabi_beyaz": {"score": ((10,0,0),(8,2,0)), "full": ((10,0,0),(8,2,0)), "once": ((10,0,0),(9,1,0))},
}
ACIK = {"gomlek_krem", "kazak_pembe", "kazak_beyaz", "ceket_gribej", "pantolon_bej", "ayakkabi_beyaz"}
KOYU = {"gomlek_siyah", "ceket_siyah", "pantolon_lacivert", "ayakkabi_siyah", "ayakkabi_lacivert"}

def toplam(queries, v, i):
    t = [0, 0, 0]
    for q in queries:
        x = Y[q][v][i]
        if x: t = [a + b for a, b in zip(t, x)]
    return t

if __name__ == "__main__":
    groups = {"tum": list(Y), "acik": sorted(ACIK), "koyu": sorted(KOYU), "diger": sorted(set(Y) - ACIK - KOYU)}
    out = {}
    for g, qs in groups.items():
        for v in ("once", "score", "full"):
            r = toplam(qs, v, 0); k = toplam([q for q in qs if Y[q][v][1]], v, 1)
            out[f"{g}/{v}"] = {"renk": r, "kesim": k}
            n = sum(r); m = sum(k)
            print(f"{g:6s} {v:6s} renk dogru {r[0]}/{n} (%{100*r[0]/n:.0f}) yakin {r[1]} yanlis {r[2]} (%{100*r[2]/n:.0f}) | kesim uygun {k[0]}/{m} (%{100*k[0]/m:.0f}) kismen {k[1]} uzak {k[2]}")
    (H / "yargilar_toplam.json").write_text(json.dumps(out, indent=1))
