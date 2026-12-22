"""Aşama 2: FashionCLIP görsel arama aşama analizi (ablasyon) ve aday havuzu etkisi.
Her sorgu için FAISS ilk 500 aday + renk/doku/şekil bileşen skorları bir kez hesaplanır; varyantlar bu skorlardan
uygulamanın kendi formülüyle (image_ranking.image_similarity) yeniden birleştirilir. Ağırlıklar DEĞİŞTİRİLMEZ.
Sorgu kümeleri: 'yeni' (seed 2026) ve 'eski' (seed 42; önceki rapordakiyle aynı).
"""
from functools import lru_cache
from ortak import *

indexes, products = searchers()
index = indexes["fashionclip"]
read = lru_cache(maxsize=None)(image_ranking.read_features)
image_ranking.read_features = read
row_of = {p["image_path"]: i for i, p in enumerate(products)}
Q = json.load(open(OUT / "ham/yeni_sorgular.json"))
log = open(OUT / "ham/asama2.log", "a")
def say(*a): print(*a, file=log, flush=True)

# ---- eski sorgular (karsilastir.py ile aynı kural) ----
ctx = ev.load_context()
old_cloth = []
for q in ev.build_queries(ctx, 300, 42):
    rows = lambda ps: {row_of[ctx["products"][p]["image_path"]] for p in ps if ctx["products"][p]["image_path"] in row_of}
    qp = ctx["products"][q["query"]]["image_path"]
    if qp in row_of and rows(q["relevant"]) and rows(q["visible"]):
        old_cloth.append({"query": row_of[qp], "relevant": sorted(rows(q["relevant"])), "visible": sorted(rows(q["visible"]))})
groups = defaultdict(list)
for row, p in enumerate(products):
    if p["category"] == "shoes":
        groups[(os.path.dirname(p["image_path"]), os.path.basename(p["image_path"]).split(".")[0])].append(row)
elig = sorted(k for k, v in groups.items() if len(v) >= 2); rng = random.Random(42); rng.shuffle(elig)
old_shoes = []
for k in elig[:300]:
    q = rng.choice(groups[k]); o = sorted(set(groups[k]) - {q}); old_shoes.append({"query": q, "relevant": o, "visible": o})

SETS = (("yeni_giyim", Q["giyim"], "giyim"), ("eski_giyim", old_cloth, "giyim"),
        ("yeni_ayakkabi", Q["ayakkabi"], "ayakkabi"), ("eski_ayakkabi", old_shoes, "ayakkabi"))
POOLS = (20, 50, 100, 200, 500)
VARIANTS = {"faiss": (False, False, False), "renk": (True, False, False), "renk_doku": (True, True, False),
            "renk_sekil": (True, False, True), "tam": (True, True, True)}  # (renk, doku, şekil)
TOP = {}
for set_name, queries, kind in SETS:
    for n, q in enumerate(queries):
        qrow = q["query"]; path = catalog_image_path(products[qrow]["image_path"])
        s, r = index.search(np.ascontiguousarray(index.reconstruct(qrow).reshape(1, -1), dtype=np.float32), 501)
        pool = [{"image_path": products[int(i)]["image_path"], "score": float(x), "row": int(i), "frank": k}
                for k, (x, i) in enumerate((x, i) for x, i in zip(s[0], r[0]) if i >= 0 and int(i) != qrow)][:500]
        comp = image_ranking.rerank_images(path, pool)  # bileşen skorları (sıralı döner; frank korunur)
        comp.sort(key=lambda c: c["frank"])
        rec = {"set": set_name, "query": qrow, "relevant_faiss_rank": {}, "stages": {}}
        for c in comp:
            pass
        rel = set(q["relevant"]); vis = set(q["visible"])
        rec["relevant_faiss_rank"] = {"tum": [c["frank"] for c in comp if c["row"] in rel],
                                       "on": [c["frank"] for c in comp if c["row"] in vis]}
        rec["n_rel"] = len(rel); rec["n_vis"] = len(vis); rec["n_pool_dropped"] = 500 - len(comp)
        for K in POOLS:
            sub = [c for c in comp if c["frank"] < K]
            for vname, (uc, ut, us) in VARIANTS.items():
                if vname == "faiss":
                    ordered = sorted(sub, key=lambda c: c["frank"])
                else:
                    ordered = sorted(sub, key=lambda c: image_ranking.image_similarity(
                        c["clip_score"], c["color_score"] if uc else 0.0,  # renk her zaman kullanılır; aşağıda düzeltilir
                        c["texture_score"] if ut else None, c["shape_score"] if us else None), reverse=True)
                rec["stages"][f"{K}|{vname}|yok"] = [c["row"] for c in ordered[:10]]
                rec["stages"][f"{K}|{vname}|on"] = [c["row"] for c in prefer_front_views(ordered, 10)[:10]]
                if K == 100 and vname == "tam":
                    rec["tam100_sira"] = [c["row"] for c in ordered]  # 100'lük havuzun yeniden sıralanmış hali (filtre öncesi)
        records_key = set_name
        TOP.setdefault(records_key, []).append(rec)
        if n % 25 == 24: say(set_name, n + 1)
    json.dump(TOP[set_name], open(OUT / f"ham/asama2_{set_name}.json", "w"))
say("BİTTİ")
