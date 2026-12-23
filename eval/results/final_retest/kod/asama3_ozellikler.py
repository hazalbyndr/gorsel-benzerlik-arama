"""Aşama 3: aynı ürün kimliğinin ötesinde görsel benzerlik özellikleri (yalnız katalog etiketi olanlar).
Kategori (giyim/ayakkabı), alt tür (katalog alt kategorisi), ürün türü (CLIP tabanlı kind), ana renk (katalog etiketi, yalnız giyim),
renk paleti (piksel). Desen, doku ve silüet için güvenilir etiket yok: oran üretilmez; insan değerlendirme sayfaları hazırlanır."""
from ortak import *
indexes, products = searchers()
R = json.load(open(OUT / "ham/asama1_sonuclar.json")); Q = json.load(open(OUT / "ham/yeni_sorgular.json"))
row_of = {p["image_path"]: i for i, p in enumerate(products)}
rng = np.random.default_rng(0)
def ci(x):
    x = np.array(x, float); m = x[rng.integers(0, len(x), (5000, len(x)))].mean(1)
    return f"{x.mean():.3f} [{np.percentile(m,2.5):.3f}–{np.percentile(m,97.5):.3f}]"
out = ["| Küme | Koşul | Özellik | " + " | ".join(NAMES) + " |", "|---|---|---|" + "---|" * 4]
for set_name in ("giyim", "ayakkabi"):
    recs = [r for r in R if r["set"] == set_name]
    for mode in ("ham", "uygulama"):
        vals = {n: defaultdict(list) for n in NAMES}
        for r in recs:
            q = products[row_of[r["query"]]]
            for n in NAMES:
                rows = r["models"][n][mode]["sonuc"]
                vals[n]["kategori"].append(np.mean([products[x]["category"] == q["category"] for x in rows]))
                vals[n]["alt_kategori"].append(np.mean([products[x]["subcategory"] == q["subcategory"] for x in rows]))
                vals[n]["urun_turu"].append(r["models"][n][mode]["tur"])
                if "renk_etiket" in r["models"][n][mode]: vals[n]["ana_renk_etiket"].append(r["models"][n][mode]["renk_etiket"])
                vals[n]["renk_paleti"].append(r["models"][n][mode]["renk_palet"])
        for feat in ("kategori", "alt_kategori", "urun_turu", "ana_renk_etiket", "renk_paleti"):
            if not vals["clip"][feat]: continue
            out.append(f"| {set_name} | {mode} | {feat} | " + " | ".join(ci(vals[n][feat]) for n in NAMES) + " |")
open(OUT / "tablolar/asama3_ozellik_uyumu.md", "w").write("\n".join(out)); print("\n".join(out))

# insan değerlendirme sayfaları: 20 giyim + 20 ayakkabı sorgusu, her modelin uygulama sonucu ilk 5
from PIL import Image, ImageDraw
import random as rd
sheet_dir = OUT / "ornekler/insan_degerlendirme"; sheet_dir.mkdir(exist_ok=True, parents=True)
def thumb(path, size=150):
    try: im = Image.open(path).convert("RGB")
    except Exception: im = Image.new("RGB", (size, size), "grey")
    im.thumbnail((size, size)); c = Image.new("RGB", (size, size), "white"); c.paste(im, ((size - im.width) // 2, (size - im.height) // 2)); return c
key = []
for set_name in ("giyim", "ayakkabi"):
    recs = [r for r in R if r["set"] == set_name]; pick = rd.Random(7).sample(range(len(recs)), 20)
    for page, idxs in enumerate((pick[:10], pick[10:])):
        W, H = 150 * 6 + 10, (150 + 20) * (len(idxs) * 4) // 1
        # her sorgu için 4 satır (model sırası karıştırılır: A–D); satır başına sorgu + 5 sonuç
        sheet = Image.new("RGB", (150 * 6 + 60, 160 * 4 * len(idxs)), "white"); d = ImageDraw.Draw(sheet); y = 0
        for qn, i in enumerate(idxs):
            r = recs[i]; order = list(NAMES); rd.Random(100 + i).shuffle(order)
            for letter, n in zip("ABCD", order):
                sheet.paste(thumb(catalog_image_path(r["query"])), (0, y))
                d.text((155, y + 5), f"Sorgu {qn + 1} · Sistem {letter}", fill="black")
                for k, x in enumerate(r["models"][n]["uygulama"]["sonuc"][:5]):
                    sheet.paste(thumb(catalog_image_path(products[x]["image_path"])), (150 * (k + 1) + 60, y))
                key.append({"sayfa": f"{set_name}_{page + 1}", "sorgu": qn + 1, "sistem": letter, "model": n})
                y += 160
        sheet.save(sheet_dir / f"{set_name}_sayfa{page + 1}.jpg", quality=80)
json.dump(key, open(sheet_dir / "ANAHTAR_gizli_model_eslesmesi.json", "w"), ensure_ascii=False, indent=1)
open(sheet_dir / "PUANLAMA_FORMU.md", "w").write("""# İnsan değerlendirme formu (hazırlandı, puanlanmadı)

Her satırda sol baştaki sorgu görseli ve 5 sonuç var. Sistem harfleri (A–D) rastgele; hangi modele ait olduğu `ANAHTAR_gizli_model_eslesmesi.json` içinde ve puanlama bitene kadar açılmamalı.
Her sorgu × sistem için 1 (hiç benzemiyor) – 5 (çok benziyor) arası puan: ürün türü, ana renk, desen, doku, silüet/şekil.

| Sayfa | Sorgu | Sistem | Tür | Renk | Desen | Doku | Silüet |
|---|---|---|---|---|---|---|---|
""")
print("sayfalar hazır")
