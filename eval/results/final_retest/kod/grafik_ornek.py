import json, random
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw
from ortak import *
indexes, products = searchers()
S = json.load(open(OUT / "tablolar/asama1_ozet.json"))["ozet"]; Q = json.load(open(OUT / "ham/yeni_sorgular.json"))
R = json.load(open(OUT / "ham/asama1_sonuclar.json"))
COL = {"clip": "#999999", "fashionclip": "#0072B2", "siglip2": "#E69F00", "marqo": "#009E73"}
LAB = {"clip": "CLIP", "fashionclip": "FashionCLIP", "siglip2": "SigLIP2", "marqo": "Marqo-FashionSigLIP"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
# 1) dört model Hit@10 (ham ve uygulama), giyim (ön görünüm tanımı) ve ayakkabı
fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, (set_, d, title) in zip(axes, (("giyim", "on", "Giyim (n=400, ilgili = ön görünümdeki aynı ürün)"), ("ayakkabi", "ayni_urun", "Ayakkabı (n=400, aynı modelin başka rengi)"))):
    for j, mode in enumerate(("ham", "uygulama")):
        for i, m in enumerate(NAMES):
            v = S[f"{set_}|{mode}|{d}|{m}"]["hit@10"]
            ax.bar(j * 5 + i, v[0], color=COL[m], yerr=[[v[0] - v[1]], [v[2] - v[0]]], capsize=3, label=LAB[m] if j == 0 else None)
            ax.text(j * 5 + i, v[2] + 0.015, f"{v[0]:.2f}", ha="center", fontsize=8)
    ax.set_xticks([1.5, 6.5]); ax.set_xticklabels(["Ham sıralama", "Uygulama sıralaması"]); ax.set_title(title, fontsize=10); ax.set_ylim(0, 1.05)
axes[0].set_ylabel("Hit@10 (%95 aralık)"); axes[0].legend(frameon=False, fontsize=8, loc="upper left")
plt.tight_layout(); plt.savefig(OUT / "grafikler/grafik_dort_model_hit10.png", dpi=150); plt.close()
# 2) aşama etkisi
import re
t = open(OUT / "tablolar/asama2_tablolar.md").read()
def stage(setname, d):
    sec = t.split(f"## {setname}")[1].split("\n## ")[0]; sec = sec.split(f"ilgili={d}")[1].split("###")[0]
    out = {}
    for line in sec.splitlines():
        if line.startswith("|") and ("yalnız FAISS" in line or "+ renk" in line or "renk + doku" in line):
            c = [x.strip() for x in line.strip("|").split("|")]; m = re.match(r"([\d.]+) \[([\d.]+)–([\d.]+)\]", c[4]); out[(c[0], c[1])] = tuple(map(float, m.groups()))
    return out
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
for ax, (setname, d, title) in zip(axes, (("yeni_giyim", "on", "Giyim (yeni küme, ön görünüm tanımı)"), ("yeni_ayakkabi", "ayni_urun", "Ayakkabı (yeni küme)"))):
    st = stage(setname, d); labels = ["yalnız FAISS", "+ renk", "+ renk + doku", "+ renk + şekil", "renk + doku + şekil (uygulama formülü)"]
    for i, lab in enumerate(labels):
        for j, flt in enumerate(("yok", "var")):
            key = [k for k in st if k[0].startswith(lab if lab != "+ renk" else "+ renk (") and k[1] == flt]
            if lab == "+ renk + doku": key = [k for k in st if k[0] == "+ renk + doku" and k[1] == flt]
            if lab == "+ renk + şekil": key = [k for k in st if k[0] == "+ renk + şekil" and k[1] == flt]
            if not key: continue
            v = st[key[0]]; ax.bar(i * 3 + j, v[0], color="#0072B2" if j else "#9ec5e6", yerr=[[v[0] - v[1]], [v[2] - v[0]]], capsize=2, label=("Ön görünüm filtresi var" if j else "Filtre yok") if i == 0 else None)
    ax.set_xticks([i * 3 + .5 for i in range(5)]); ax.set_xticklabels(["FAISS", "+renk", "+renk\n+doku", "+renk\n+şekil", "tam\n(uygulama)"], fontsize=8); ax.set_title(title, fontsize=10); ax.set_ylim(0, 1)
axes[0].set_ylabel("FashionCLIP Hit@10 (%95 aralık)"); axes[0].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, 1.0))
plt.tight_layout(); plt.savefig(OUT / "grafikler/grafik_asama_etkisi.png", dpi=150); plt.close()
# 3) hibrit değişiklik tipleri
rows = []
for line in open(OUT / "tablolar/asama4b_uygulama_modlari.md").read().split("## Türkçe")[0].splitlines():
    if line.startswith("| ") and not line.startswith("| Değ") and not line.startswith("|---"):
        c = [x.strip() for x in line.strip("|").split("|")]; a = re.match(r"([\d.]+) \[([\d.]+)–([\d.]+)\]", c[2]); b = re.match(r"([\d.]+)", c[3]); rows.append((c[0] + f" (n={c[1]})", tuple(map(float, a.groups())), float(b.group(1))))
fig, ax = plt.subplots(figsize=(9, 4.5)); y = range(len(rows))
ax.barh([i + .2 for i in y], [r[1][0] for r in rows], height=.38, color="#0072B2", xerr=[[r[1][0] - r[1][1] for r in rows], [r[1][2] - r[1][0] for r in rows]], capsize=2, label="Hibrit (görsel + metin)")
ax.barh([i - .2 for i in y], [r[2] for r in rows], height=.38, color="#cccccc", label="Yalnız görsel (aynı kaynak)")
ax.set_yticks(list(y)); ax.set_yticklabels([r[0] for r in rows], fontsize=8); ax.invert_yaxis(); ax.set_xlim(0, 1); ax.set_xlabel("İstenen özelliği sağlayan sonuç oranı (ilk 10; katalog etiketi/açıklama, alt sınır)")
ax.legend(frameon=False, fontsize=8, loc="lower right"); plt.tight_layout(); plt.savefig(OUT / "grafikler/grafik_hibrit_degisiklik.png", dpi=150); plt.close()
# 4) süre ve bellek
M = json.load(open(OUT / "ham/asama5_maliyet.json"))
fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
for ax, (key, f, title) in zip(axes, (("encode", "surec_sn", "Sorgu kodlama süreci (sn, CPU)"), ("search", "arama_ms", "FAISS arama (ms / sorgu)"), ("encode", "tepe_RAM_GB", "Kodlama tepe belleği (GB)"))):
    vals = [M[m][key][f] for m in NAMES]; ax.bar(range(4), vals, color=[COL[m] for m in NAMES]); ax.set_xticks(range(4)); ax.set_xticklabels(["CLIP", "FashionCLIP", "SigLIP2", "Marqo"], fontsize=8, rotation=20)
    ax.set_title(title, fontsize=9)
    for i, v in enumerate(vals): ax.text(i, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
plt.tight_layout(); plt.savefig(OUT / "grafikler/grafik_sure_bellek.png", dpi=150); plt.close()
# başarılı / başarısız örnekler (FashionCLIP, uygulama)
def thumb(p, s=140, border=None):
    try: im = Image.open(p).convert("RGB")
    except Exception: im = Image.new("RGB", (s, s), "grey")
    im.thumbnail((s - 8, s - 8)); c = Image.new("RGB", (s, s), "white"); c.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    if border: ImageDraw.Draw(c).rectangle([0, 0, s - 1, s - 1], outline=border, width=5)
    return c
def sheet(set_, defn, name, ok):
    recs = [(r, k) for r, k in zip([x for x in R if x["set"] == set_], Q["giyim" if set_ == "giyim" else "ayakkabi"])]
    sel = [(r, k) for r, k in recs if (r["models"]["fashionclip"]["uygulama"][defn]["hit@10"] == 1.0) == ok]
    random.Random(5).shuffle(sel); sel = sel[:8]
    im = Image.new("RGB", (140 * 7, 145 * len(sel)), "white")
    for i, (r, k) in enumerate(sel):
        rel = set(k["visible"] if defn == "on" else k["relevant"]); im.paste(thumb(catalog_image_path(r["query"]), border="black"), (0, 145 * i))
        for j, x in enumerate(r["models"]["fashionclip"]["uygulama"]["sonuc"][:6]):
            im.paste(thumb(catalog_image_path(products[x]["image_path"]), border="#00A000" if x in rel else "#C00000"), (140 * (j + 1), 145 * i))
    im.save(OUT / f"ornekler/{name}.jpg", quality=82)
sheet("giyim", "on", "giyim_basarili_fashionclip", True); sheet("giyim", "on", "giyim_basarisiz_fashionclip", False)
sheet("ayakkabi", "ayni_urun", "ayakkabi_basarili_fashionclip", True); sheet("ayakkabi", "ayni_urun", "ayakkabi_basarisiz_fashionclip", False)
open(OUT / "ornekler/README.md", "w").write("Örnek sayfaları: sol baştaki siyah çerçeveli görsel sorgu; sağdaki 6 sonuç FashionCLIP uygulama sıralaması. Yeşil çerçeve: katalogdaki aynı ürün (doğru), kırmızı: aynı ürün değil (görsel olarak benzer olabilir). Örnekler sorgu kümesinden rastgele (seed 5) seçilmiştir; seçilmiş en iyi örnekler değildir.\n`insan_degerlendirme/` altında puanlanmamış değerlendirme formu ve sayfaları vardır.\n")
print("tamam")
