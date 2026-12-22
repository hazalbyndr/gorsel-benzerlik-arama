"""Aşama 1: dört model, ortak katalog, yeni sorgu grubu (seed 2026). Görsel arama: giyim ve ayakkabı.
Koşullar: ham (modelin sıralaması), filtre (ilk 100 + arka/yan filtresi), uygulama (ilk 100 + renk/doku/şekil + filtre).
Giyimde her koşul iki ilgili-ürün tanımına göre ölçülür: 'tum' (tüm görünümler) ve 'on' (yalnız ön görünüm).
"""
from functools import lru_cache
from ortak import *

indexes, products = searchers()
read = lru_cache(maxsize=None)(image_ranking.read_features)
image_ranking.read_features = read
Q = json.load(open(OUT / "ham/yeni_sorgular.json"))
log = open(OUT / "ham/asama1.log", "a")
def say(*a):
    print(*a, file=log, flush=True)

def colour(p):
    return read(p, describe=False, include_texture=False)[0]

def search(name, vec, skip, k=100):
    s, r = indexes[name].search(np.ascontiguousarray(vec, dtype=np.float32), k + 1)
    return [{"image_path": products[int(i)]["image_path"], "score": float(x), "row": int(i)}
            for x, i in zip(s[0], r[0]) if i >= 0 and int(i) != skip][:k]

records = []
for set_name in ("giyim", "ayakkabi"):
    for n, q in enumerate(Q[set_name]):
        qrow = q["query"]; path = catalog_image_path(products[qrow]["image_path"])
        kind = product_kind(products[qrow]); labels = catalog_colors(products[qrow].get("color"))
        rec = {"set": set_name, "query": products[qrow]["image_path"], "n_relevant": len(q["relevant"]),
               "n_visible": len(q["visible"]), "models": {}}
        rel, vis = set(q["relevant"]), set(q["visible"])
        for name in NAMES:
            pool = search(name, indexes[name].reconstruct(qrow).reshape(1, -1), qrow)
            modes = {"ham": [c["row"] for c in pool[:10]],
                     "filtre": [c["row"] for c in prefer_front_views(pool, 10)[:10]],
                     "uygulama": [c["row"] for c in prefer_front_views(image_ranking.rerank_images(path, pool), 10)[:10]]}
            out = {"havuz_100_ilgili_var": float(any(c["row"] in rel for c in pool)),
                   "havuz_100_on_ilgili_var": float(any(c["row"] in vis for c in pool))}
            for mode, found in modes.items():
                m = {"sonuc": found}
                defs = {"tum": rel, "on": vis} if set_name == "giyim" else {"ayni_urun": rel}
                for d, rs in defs.items():
                    m[d] = retrieval(found, rs)
                m["tur"] = float(np.mean([matches_kind(products[r], (kind,)) for r in found]))
                m["renk_palet"] = float(np.mean([calculate_color_similarity(colour(path), colour(catalog_image_path(products[r]["image_path"]))) for r in found]))
                if labels:
                    m["renk_etiket"] = float(np.mean([bool(labels & catalog_colors(products[r].get("color"))) for r in found]))
                out[mode] = m
            rec["models"][name] = out
        records.append(rec)
        if n % 25 == 24: say(set_name, n + 1, flush=True) if False else say(set_name, n + 1)
json.dump(records, open(OUT / "ham/asama1_sonuclar.json", "w"), ensure_ascii=False)
say("BİTTİ", len(records))
