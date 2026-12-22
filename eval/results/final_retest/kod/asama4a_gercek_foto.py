"""Aşama 4a: mevcut gerçek kullanıcı fotoğrafı kırpmalarıyla dört model (21 fotoğraf, 36 kırpma → yinelenenler çıkarılınca 34).
UYARI: Bu fotoğraflar geliştirme sırasında kullanıldı; bağımsız (yeni) test değildir. Doğru ürün kimliği yoktur:
ölçütler ürün türü uyumu ve renk paleti benzerliğidir. Vektörler önceki çalışmadan (eval/cache/marqo_compare.npz, vektorler.npz) yeniden kullanılır; yeni embedding çıkarılmadı."""
from functools import lru_cache
from ortak import *
from fashionclip_regions import REGION_KINDS
indexes, products = searchers()
read = lru_cache(maxsize=None)(image_ranking.read_features); image_ranking.read_features = read
store = np.load(DATA_ROOT / "eval/results/final_comparison/vektorler.npz")
other = np.load(DATA_ROOT / "eval/cache/marqo_compare.npz")
meta = json.load(open(DATA_ROOT / "eval/cache/marqo_compare.json"))
clip_real = np.concatenate([other[f"clip_real_{i}"] for i in range(len(meta["real"]))])
keep = []
for i in range(len(meta["real"])):
    if all(clip_real[i] @ clip_real[j] < 0.995 for j in keep): keep.append(i)
colour = lambda p: read(p, describe=False, include_texture=False)[0]
rng = np.random.default_rng(0); res = {}; records = []
def ci(x):
    x = np.array(x, float); m = x[rng.integers(0, len(x), (5000, len(x)))].mean(1); return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))
for n in keep:
    crop, region = meta["real"][n]; crop = Path(crop)
    for name in NAMES:
        vec = (store[f"siglip2_real_{n}"] if name == "siglip2" else other[f"{ {'clip': 'clip', 'fashionclip': 'fc', 'marqo': 'mq'}[name]}_real_{n}"])
        vec = np.ascontiguousarray(vec.reshape(1, -1), dtype=np.float32)
        s, r = indexes[name].search(vec, 100)
        pool = [{"image_path": products[int(i)]["image_path"], "score": float(x), "row": int(i)} for x, i in zip(s[0], r[0])]
        modes = {"ham": [c["row"] for c in pool[:10]], "filtre": [c["row"] for c in prefer_front_views(pool, 10)[:10]],
                 "uygulama": [c["row"] for c in prefer_front_views(image_ranking.rerank_images(crop, pool), 10)[:10]]}
        for mode, found in modes.items():
            tur = np.mean([matches_kind(products[x], REGION_KINDS[region]) for x in found])
            pal = np.mean([calculate_color_similarity(colour(crop), colour(catalog_image_path(products[x]["image_path"]))) for x in found])
            res.setdefault((mode, name), {"tur": [], "renk_palet": []}); res[(mode, name)]["tur"].append(float(tur)); res[(mode, name)]["renk_palet"].append(float(pal))
            records.append({"crop": str(crop), "region": region, "model": name, "mode": mode, "tur": float(tur), "renk_palet": float(pal), "sonuc": [products[x]["image_path"] for x in found]})
lines = [f"Kırpma sayısı (yinelenenler çıkarıldıktan sonra): {len(keep)} / {len(meta['real'])}\n", "| Koşul | Ölçüt | " + " | ".join(NAMES) + " |", "|---|---|" + "---|" * 4]
for mode in ("ham", "filtre", "uygulama"):
    for m in ("tur", "renk_palet"):
        lines.append(f"| {mode} | {m} | " + " | ".join("{:.3f} [{:.3f}–{:.3f}]".format(*ci(res[(mode, n)][m])) for n in NAMES) + " |")
json.dump(records, open(OUT / "ham/asama4a_gercek_foto.json", "w"), ensure_ascii=False)
open(OUT / "tablolar/asama4a_gercek_foto.md", "w").write("\n".join(lines)); print("\n".join(lines))
