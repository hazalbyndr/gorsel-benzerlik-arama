"""Alternatif yontemlerin 'tam havuz'dan farkli urunlerine elle (kor, tek yargic) verilen yargilar.
Renk: d=dogru, y=yakin, w=yanlis. Kesim: u=uygun, k=kismen, x=uzak (etek icin kesim yargisi yok).
Mutlak sayilar = 'tam havuz' sayilari (yargilar.py) + (yontemin urunleri - tam havuzun urunleri) farki."""
import json
from pathlib import Path
import sys
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from yargilar import Y, ACIK, KOYU
P = {
 "gomlek_krem": {1:"yk",2:"dk",3:"wk",4:"wu",5:"yu",6:"dk",7:"yk",8:"yu",9:"wk"},
 "gomlek_siyah": {1:"yk",2:"dk"},
 "gomlek_yesil": {1:"yk",2:"yu",3:"yu",4:"dk"},
 "kazak_yesil": {1:"du",2:"du",3:"du",4:"wu",5:"yu",6:"yu",7:"yu",8:"wu"},
 "kazak_pembe": {1:"du",2:"du",3:"du",4:"du"},
 "kazak_beyaz": {1:"dk",2:"yu",3:"du",4:"du",5:"yk"},
 "ceket_gribej": {1:"yk",2:"yu",3:"yk",4:"yu",5:"wu",6:"yk"},
 "ceket_siyah": {1:"yk",2:"dk",3:"du",4:"dk",5:"dk",6:"dk",7:"dk"},
 "pantolon_bej": {1:"du",2:"dk",3:"wu",4:"yx",5:"dx",6:"dk",7:"dk"},
 "pantolon_lacivert": {1:"du",2:"yk",3:"dk",4:"yk",5:"yu"},
 "etek_kirmizi": {1:"y-",2:"d-",3:"d-",4:"d-",5:"y-"},
 "ayakkabi_lacivert": {1:"yu",2:"yu",3:"du",4:"dk",5:"yk",6:"dk"},
 "ayakkabi_siyah": {1:"dk",2:"du",3:"yu",4:"du"},
 "ayakkabi_beyaz": {1:"dk",2:"yk"},
}
CI = {"d": 0, "y": 1, "w": 2}; KI = {"u": 0, "k": 1, "x": 2}
key = json.load(open(H / "fark_anahtar.json"))
METHODS = ["floor06", "balanced25", "balanced40", "floor06_bal30"]

def vec(q, method):
    c = [0, 0, 0]; k = [0, 0, 0]
    for num, item in key[q].items():
        if method in item["in"]:
            j = P[q][int(num)]; c[CI[j[0]]] += 1
            if j[1] != "-": k[KI[j[1]]] += 1
    return c, k

def absolute(q, method):
    base_c, base_k = Y[q]["full"]
    fc, fk = vec(q, "full"); mc, mk = vec(q, method)
    c = [b + m - f for b, m, f in zip(base_c, mc, fc)]
    k = None if base_k is None else [b + m - f for b, m, f in zip(base_k, mk, fk)]
    return c, k

def total(queries, method):
    c = [0, 0, 0]; k = [0, 0, 0]
    for q in queries:
        cc, kk = (Y[q]["full"] if method == "full" else Y[q]["once"] if method == "once" else absolute(q, method))
        c = [a + b for a, b in zip(c, cc)]
        if kk: k = [a + b for a, b in zip(k, kk)]
    return c, k

if __name__ == "__main__":
    groups = {"tum": list(Y), "acik": sorted(ACIK), "koyu": sorted(KOYU), "diger": sorted(set(Y) - ACIK - KOYU)}
    for g, qs in groups.items():
        for m in ["once", "full"] + METHODS:
            c, k = total(qs, m); n = sum(c); kn = sum(k)
            print(f"{g:6s} {m:14s} renk dogru {c[0]}/{n} (%{100*c[0]/n:.0f}) yakin {c[1]} yanlis {c[2]} (%{100*c[2]/n:.0f}) | kesim uygun {k[0]}/{kn} (%{100*k[0]/kn:.0f}) kismen {k[1]} uzak {k[2]}")
        print()
