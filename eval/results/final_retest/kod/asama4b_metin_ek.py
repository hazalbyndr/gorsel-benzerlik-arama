"""Aşama 4b ek: Türkçe metin aramasında önceki renk×tür kümesinde olmayan renklerle yeni bileşimler (gri, bordo, lacivert, mor, kahverengi, turuncu)."""
from ortak import *
from app_boru import search
C = {"gri": "gray", "bordo": "burgundy", "lacivert": "navy", "mor": "purple", "kahverengi": "brown", "turuncu": "orange"}
K = {"elbise": "dress", "ceket": "jacket", "kazak": "sweater", "pantolon": "trousers", "etek": "skirt", "gömlek": "shirt", "tişört": "t-shirt"}
cases = [{"metin": f"{c} {k}", "istek": {"color": ce, "kind": ke}} for c, ce in C.items() for k, ke in K.items()]
json.dump(cases, open(OUT / "ham/asama4b_metin_ek_vakalar.json", "w"), ensure_ascii=False, indent=1)
out = open(OUT / "ham/asama4b_metin_ek_sonuclar.jsonl", "a")
for i, c in enumerate(cases):
    r = search("text", text=c["metin"]); out.write(json.dumps({"vaka": i, **{k: v for k, v in r.items() if k != "plan"}}, ensure_ascii=False) + "\n"); out.flush()
print("BİTTİ")
