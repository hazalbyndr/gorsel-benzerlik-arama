"""Once/sonra karsilastirmasi: renk dogrulugu (elle, kor), sonuc sayisi, gorsel benzerlik, kontrol sorgulari, sureler."""
import json, statistics
from pathlib import Path
H = Path(__file__).resolve().parent
once, sonra = (json.load(open(H / f"{m}.json")) for m in ("once", "sonra"))
key = {int(k): v for k, v in json.load(open(H / "cache/kor_anahtar.json")).items()}
# (dogru, belirsiz, yanlis) renk: A / B satirlari icin kor yargilar
J = {0: ((8, 1, 1), (5, 0, 5)), 1: ((3, 0, 7), (2, 0, 0)), 2: ((7, 3, 0), (2, 5, 3)), 3: ((8, 1, 1), (10, 0, 0)),
     4: ((0, 0, 10), (5, 2, 3)), 5: ((4, 2, 4), (1, 4, 5)), 6: ((9, 0, 1), (4, 0, 6)), 10: ((9, 1, 0), (1, 3, 6)),
     11: ((6, 4, 0), (3, 4, 3)),
     12: ((3, 1, 6), (7, 3, 0)), 13: ((5, 2, 3), (10, 0, 0)), 15: ((8, 2, 0), (7, 0, 3)),
     16: ((7, 3, 0), (5, 2, 3)), 17: ((2, 2, 6), (8, 2, 0)), 19: ((8, 1, 1), (10, 0, 0)),
     20: ((8, 2, 0), (1, 1, 8)), 21: ((10, 0, 0), (1, 1, 8)), 22: ((0, 2, 8), (4, 6, 0))}
total = {"once": [0, 0, 0], "sonra": [0, 0, 0]}
print("sorgu | once (dogru/belirsiz/yanlis) | sonra")
for n, (a, b) in J.items():
    got = dict(zip(key[n], (a, b)))
    for m in total: total[m] = [x + y for x, y in zip(total[m], got[m])]
    print(f"#{n:2d} {once[n]['image']:8s} {once[n]['text']:14s} {got['once']} -> {got['sonra']}   sonuc sayisi {len(once[n]['results'])} -> {len(sonra[n]['results'])}")
for m, (y, u, w) in total.items():
    shown = y + u + w
    print(f"{m:6s}: dogru renk {y}/{shown} (%{100*y/shown:.0f}), belirsiz {u}, yanlis {w} (%{100*w/shown:.0f})")
rows = [("renk", [i for i, q in enumerate(once) if i in J]),
        ("kontrol (kurklu/deri/uzun kollu/beyaz)", [i for i, q in enumerate(once) if i not in J])]
print("\nGorsel benzerlik (ilk 10 ortalamasi; FashionCLIP kosinus / bicim)")
def mean(items, key):
    v = [r[key] for q in items for r in q["results"] if r.get(key) is not None]
    return statistics.mean(v) if v else float("nan")
for name, ids in rows:
    o, s = [once[i] for i in ids], [sonra[i] for i in ids]
    print(f"  {name}: gorsel {mean(o,'image_score'):.3f} -> {mean(s,'image_score'):.3f} | bicim {mean(o,'shape_score'):.3f} -> {mean(s,'shape_score'):.3f}")
print("\nKontrol sorgulari: ilk 10 ayni mi?")
for i, q in enumerate(once):
    if i in J: continue
    same = [r["image_path"] for r in q["results"]] == [r["image_path"] for r in sonra[i]["results"]]
    overlap = len({r["image_path"] for r in q["results"]} & {r["image_path"] for r in sonra[i]["results"]})
    print(f"  {q['image']:8s} {q['text']:12s} ayni sira: {same} | ortak {overlap}/10")
print("\nSure (sn, 3 adim toplam): median once/sonra; yalniz arama adimi")
t = lambda d, f: statistics.median(sum(q["times"].values()) if f is None else q["times"][f] for q in d)
print(f"  toplam {t(once,None):.2f} -> {t(sonra,None):.2f}; search_hybrid {t(once,'search_hybrid.py'):.2f} -> {t(sonra,'search_hybrid.py'):.2f}")
col = [i for i in J]
print(f"  renk sorgulari search_hybrid: {statistics.median(once[i]['times']['search_hybrid.py'] for i in col):.2f} -> {statistics.median(sonra[i]['times']['search_hybrid.py'] for i in col):.2f}; en yavas sonra {max(sonra[i]['times']['search_hybrid.py'] for i in col):.2f}")
print("\nSonuc sayisi (tum renk sorgulari, sonra):", sorted(len(sonra[i]['results']) for i in range(len(sonra)) if i in J or sonra[i]['color_filter']))
print("filtre acik olan sorgu sayisi:", sum(q["color_filter"] for q in sonra), "/", len(sonra), "| once:", sum(q["color_filter"] for q in once))
