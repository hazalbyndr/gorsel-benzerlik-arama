"""Grafikler ve örnek sayfaları (ozet.json, sorgu_sonuclari.json, maliyet.json okunur).

    PYTHONPATH=src .venv/bin/python eval/results/final_comparison/gorseller.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont, ImageOps

from project_paths import catalog_image_path

NAMES = ("clip", "fashionclip", "siglip2", "marqo")
LABEL = {"clip": "CLIP", "fashionclip": "FashionCLIP", "siglip2": "SigLIP2", "marqo": "Marqo-FashionSigLIP"}
COLOR = {"clip": "#257de0", "fashionclip": "#f47230", "siglip2": "#00b894", "marqo": "#f2a600"}
S = json.loads((OUT / "ozet.json").read_text())
C = {m: {"index_mb": v["indeks_MB"], "encode_process_s": v["encode"]["surec_sn"],
         "encode_peak_ram_gb": v["encode"]["tepe_RAM_GB"], "params_m": v["encode"]["parametre_milyon"],
         "search_ms": v["search"]["arama_ms"], "images_per_s": v["hiz"]["gorsel_sn"]}
     for m, v in json.loads((OUT / "maliyet.json").read_text()).items()}


def grid(file, title, panels, cols=2):
    rows = (len(panels) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(6.2 * cols, 3.3 * rows + .9), squeeze=False)
    for ax, (name, groups, values, fmt) in zip(axes.flat, panels):
        top = max(max(v) for v in values.values())
        for i, model in enumerate(NAMES):
            x = [g + (i - 1.5) * .21 for g in range(len(groups))]
            bars = ax.bar(x, values[model], .19, color=COLOR[model], label=LABEL[model])
            ax.bar_label(bars, labels=[fmt.format(v) for v in values[model]], fontsize=7, padding=2, color="#444444")
        ax.set_title(name, fontsize=10, loc="left")
        ax.set_xticks(range(len(groups)), groups, fontsize=9)
        ax.set_ylim(0, top * 1.16)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", labelsize=8, colors="#666666", length=0)
        ax.grid(axis="y", color="#e8e8e8", linewidth=.6)
        ax.set_axisbelow(True)
    for ax in axes.flat[len(panels):]:
        ax.axis("off")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.suptitle(title, fontsize=12, x=.01, ha="left")
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(.01, 1 - .35 / fig.get_figheight()), ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 1 - .65 / fig.get_figheight()))
    fig.savefig(OUT / file, dpi=150)
    plt.close(fig)


def scores(title, items):
    """items: (grup adı, tablo, ölçüt)"""
    return (title, [g for g, _, _ in items],
            {m: [S[t]["ortalama"][m][k] for _, t, k in items] for m in NAMES}, "{:.2f}")


SAME = [("Hit@1", "hit@1"), ("Hit@10", "hit@10"), ("Recall@10", "recall@10"), ("MRR", "mrr")]
grid("grafik_ayni_urun.png", "Görselden aynı ürünü bulma",
     [scores(title, [(g, table, k) for g, k in SAME]) for title, table in (
         ("Giyim · ham model (n=291)", "gorsel_giyim_ham"), ("Giyim · uygulama akışı", "gorsel_giyim_uygulama"),
         ("Ayakkabı · ham model (n=300)", "gorsel_ayakkabi_ham"), ("Ayakkabı · uygulama akışı", "gorsel_ayakkabi_uygulama"))])
grid("grafik_metin_hibrit.png", "Metinle ve görsel + metinle arama",
     [scores("Açıklamadan aynı ürün · ham (n=200)", [(g, "metin_aciklama", k) for g, k in SAME]),
      scores("Renk + tür metni (n=96)", [("tür (ham)", "metin_ham", "tur"), ("renk, piksel (ham)", "metin_ham", "renk_piksel"),
                                        ("tür (uygulama)", "metin_uygulama", "tur"), ("renk, piksel (uygulama)", "metin_uygulama", "renk_piksel")]),
      scores("Görsel + metin %50 · giyim (n=71)", [("tür", "hibrit_kiyafet_yuzde50", "tur"), ("renk, etiket", "hibrit_kiyafet_yuzde50", "renk_etiket"),
                                                 ("renk, piksel", "hibrit_kiyafet_yuzde50", "renk_piksel")]),
      scores("Görsel + metin %50 · ayakkabı (n=60)", [("tür", "hibrit_ayakkabi_yuzde50", "tur"), ("ana renk", "hibrit_ayakkabi_yuzde50", "ana_renk"),
                                                    ("renk, piksel", "hibrit_ayakkabi_yuzde50", "renk_piksel")])])
grid("grafik_gercek_foto.png", "Gerçek fotoğraf kesimleri (n=34)",
     [scores("İlk 10 sonuçta ürün türü uyumu", [("ham model", "gercek_ham", "tur"), ("uygulama akışı", "gercek_uygulama", "tur")]),
      scores("Renk paleti benzerliği", [("ham model", "gercek_ham", "renk_palet"), ("uygulama akışı", "gercek_uygulama", "renk_palet")])])
rate = {m: C[m]["images_per_s"] for m in NAMES}
cost = [("Tek sorgu vektörleme süreci (s, düşük iyi)", "encode_process_s", "{:.1f}"),
        ("Vektörleme en yüksek bellek (GB)", "encode_peak_ram_gb", "{:.2f}"),
        ("100 adaylı FAISS araması (ms)", "search_ms", "{:.1f}"),
        ("FAISS indeksi (MB)", "index_mb", "{:.0f}")]
grid("grafik_maliyet.png", "Maliyet (Apple M2, 16 GB; düşük değer iyi, son panel hariç)",
     [(t, [""], {m: [C[m][k]] for m in NAMES}, f) for t, k, f in cost]
     + [("Parametre sayısı (milyon)", [""], {m: [C[m]["params_m"]] for m in NAMES}, "{:.0f}"),
        ("Katalog vektörleme hızı (görsel/s, yüksek iyi)", [""], {m: [rate[m]] for m in NAMES}, "{:.0f}")])

# ---------- örnek sayfaları ----------
records = json.loads((OUT / "sorgu_sonuclari.json").read_text())
FONT = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 15)


def thumb(path, ok=None):
    with Image.open(path) as im:
        tile = ImageOps.pad(im.convert("RGB"), (110, 140), color="white")
    if ok is not None:
        ImageDraw.Draw(tile).rectangle([0, 0, 109, 139], outline="#008a17" if ok else "#c9c9c9", width=4 if ok else 1)
    return tile


def sheet(file, rows, mode, correct):
    """rows: (başlık, kayıt). Her model için ilk 5 sonuç; yeşil çerçeve = doğru."""
    width = 130 + 4 * (5 * 112 + 14)
    page = Image.new("RGB", (width, 40 + len(rows) * 170), "white")
    draw = ImageDraw.Draw(page)
    for i, m in enumerate(NAMES):
        draw.text((130 + i * 574, 10), LABEL[m], fill="#191919", font=FONT)
    for r, (title, rec) in enumerate(rows):
        y = 40 + r * 170
        draw.text((8, y), title, fill="#191919", font=FONT)
        page.paste(thumb(rec["query"] if rec["set"] == "gercek" else catalog_image_path(rec["query"])), (8, y + 22))
        for i, m in enumerate(NAMES):
            res = rec["models"][m][mode]
            if "dogru" in res:
                ranks = ", ".join(str(k + 1) for k, d in enumerate(res["dogru"]) if d) or "yok"
                draw.text((130 + i * 574 + 150, y), f"ilk 10'da doğru sıra: {ranks}", fill="#666666", font=FONT)
            for k, path in enumerate(res["sonuc"][:5]):
                page.paste(thumb(catalog_image_path(path), correct(rec, m, k)), (130 + i * 574 + k * 112, y + 22))
    page.save(OUT / file)


counts = {}
for group, file in (("giyim", "ornek_giyim.png"), ("ayakkabi", "ornek_ayakkabi.png")):
    pool = [r for r in records if r["set"] == group]
    hit = lambda r, m: any(r["models"][m]["uygulama"]["dogru"])
    rules = [("Dördü de buldu", lambda r: all(hit(r, m) for m in NAMES)),
             ("Hiçbiri yok", lambda r: not any(hit(r, m) for m in NAMES)),
             ("Yalnız Marqo", lambda r: [m for m in NAMES if hit(r, m)] == ["marqo"]),
             ("Yalnız F.CLIP", lambda r: [m for m in NAMES if hit(r, m)] == ["fashionclip"]),
             ("F.CLIP kaçırdı", lambda r: not hit(r, "fashionclip") and any(hit(r, m) for m in NAMES))]
    counts[group] = {title: sum(map(rule, pool)) for title, rule in rules} | {"toplam": len(pool)}
    rows = [(title, next(r for r in pool if rule(r))) for title, rule in rules if any(map(rule, pool))]
    # ilk 5 gösterilir; 6-10. sıradaki doğru sonuç görünmeyebilir
    sheet(file, rows, "uygulama", lambda rec, m, k: rec["models"][m]["uygulama"]["dogru"][k])
real = [r for r in records if r["set"] == "gercek"]
tur = lambda r, m: r["models"][m]["uygulama"]["tur"]
rules = [("Hepsi iyi", lambda r: all(tur(r, m) >= .8 for m in NAMES)),
         ("Hepsi kötü", lambda r: all(tur(r, m) <= .2 for m in NAMES)),
         ("F.CLIP önde", lambda r: tur(r, "fashionclip") - tur(r, "marqo") >= .5),
         ("Marqo önde", lambda r: tur(r, "marqo") - tur(r, "fashionclip") >= .5)]
counts["gercek"] = {t: sum(map(f, real)) for t, f in rules} | {"toplam": len(real)}
sheet("ornek_gercek.png", [(t, next(r for r in real if f(r))) for t, f in rules if any(map(f, real))],
      "uygulama", lambda rec, m, k: None)
(OUT / "ornek_sayimlari.json").write_text(json.dumps(counts, ensure_ascii=False, indent=1))
print(json.dumps(counts, ensure_ascii=False))
