import re, statistics
from ortak import *
indexes, products = searchers()
row_of = {p["image_path"]: i for i, p in enumerate(products)}
DESC = {"stripe": r"stripe", "floral": r"floral|flower", "plaid": r"plaid|check|tartan|gingham", "dot": r"polka|\bdots?\b",
        "long_sleeve": r"long[- ]sleeve", "short_sleeve": r"short[- ]sleeve", "sleeveless": r"sleeveless|tank",
        "v": r"v-?\s?neck", "crew": r"crew|round neck|scoop", "turtle": r"turtleneck|mock neck|roll neck",
        "skinny": r"skinny|slim", "wide": r"wide|flare|palazzo|bell", "straight": r"straight"}
SHOE_SUB = {"heeled": {"Heels"}, "flat": {"Flats", "Flat", "Sneakers and Athletic Shoes", "Slipper Flats", "Boat Shoes", "Loafers", "Oxfords"},
            "ankle": {"Ankle"}, "knee": {"Knee High"}}
def check(row, req):
    p = products[row]; ok = True
    if "color" in req: ok &= req["color"] in catalog_colors(p.get("color"))
    if "kind" in req: ok &= matches_kind(p, (req["kind"],))
    if "desc" in req: ok &= bool(re.search(DESC[req["desc"]], (p["description"] or "").lower()))
    if "shoe" in req and req["shoe"]: ok &= p["subcategory"] in SHOE_SUB[req["shoe"]]
    return ok
C = json.load(open(OUT / "ham/asama4b_vakalar.json")); R = [json.loads(l) for l in open(OUT / "ham/asama4b_sonuclar.jsonl")]
res = {r["anahtar"]: r for r in R}; rng = np.random.default_rng(0)
def ci(x):
    x = np.array(x, float); m = x[rng.integers(0, len(x), (5000, len(x)))].mean(1); return f"{x.mean():.3f} [{np.percentile(m,2.5):.3f}–{np.percentile(m,97.5):.3f}]"
def rows(r): return [row_of[p] for p in r["sonuc"] if p in row_of]
lines = ["## Hibrit arama: istenen değişiklik ve korunan özellikler\n",
         "| Değişiklik tipi | n | İstenen özellik (ilk 10 oranı) | Yalnız görsel (aynı kaynak) | İlk 10'da en az 1 | Renk korunması (hibrit / yalnız görsel) | Tür korunması (hibrit / yalnız görsel) | Başarısız çalışma |", "|---|---|---|---|---|---|---|---|"]
per_case = []
for tip in dict.fromkeys(c["tip"] for c in C["hibrit"]):
    ch, base, hit, kc, kk, fail = [], [], [], [], [], 0; bkc, bkk = [], []
    for i, c in enumerate(C["hibrit"]):
        if c["tip"] != tip: continue
        r = res.get(f"hibrit|{i}"); g = res.get(f"gorsel|{c['kaynak']}")
        if not r or r["status"] != "ok" or not g or g["status"] != "ok": fail += 1; continue
        rr = rows(r); gr = rows(g); src = products[c["kaynak_satir"]]; kind = product_kind(src); lab = catalog_colors(src.get("color"))
        ch.append(np.mean([check(x, c["istek"]) for x in rr])); base.append(np.mean([check(x, c["istek"]) for x in gr]))
        hit.append(float(any(check(x, c["istek"]) for x in rr)))
        if "color" in c["korunacak"] and lab: kc.append(np.mean([bool(lab & catalog_colors(products[x].get("color"))) for x in rr]))
        if "color" in c["korunacak"] and lab: bkc.append(np.mean([bool(lab & catalog_colors(products[x].get("color"))) for x in gr]))
        if "kind" in c["korunacak"]: kk.append(np.mean([matches_kind(products[x], (kind,)) for x in rr])); bkk.append(np.mean([matches_kind(products[x], (kind,)) for x in gr]))
        per_case.append({"vaka": i, "tip": tip, "metin": c["metin"], "istek_orani": float(ch[-1]), "gorsel_orani": float(base[-1]), "sonuc": r["sonuc"]})
    if ch:
        lines.append(f"| {tip} | {len(ch)} | {ci(ch)} | {ci(base)} | {ci(hit)} | {(ci(kc)+' / '+ci(bkc)) if kc else '–'} | {(ci(kk)+' / '+ci(bkk)) if kk else '–'} | {fail} |")
# metin modu
lines += ["\n## Türkçe metinle arama\n", "| Küme | n | İstenen özelliklerin tümünü sağlayan sonuç oranı (ilk 10) | İlk 10'da en az 1 | Başarısız çalışma |", "|---|---|---|---|---|"]
groups = {"renk × tür (yeni bileşimler)": [i for i, c in enumerate(C["metin"]) if set(c["istek"]) == {"color", "kind"}],
          "özellik cümleleri (giyim)": [i for i, c in enumerate(C["metin"]) if "desc" in c["istek"]],
          "ayakkabı": [i for i, c in enumerate(C["metin"]) if c.get("ayakkabi")]}
for g, idx in groups.items():
    vals, hit, fail = [], [], 0
    for i in idx:
        r = res.get(f"metin|{i}")
        if not r or r["status"] != "ok": fail += 1; continue
        ok = [check(x, C["metin"][i]["istek"]) for x in rows(r)]; vals.append(np.mean(ok)); hit.append(float(any(ok)))
    if vals: lines.append(f"| {g} | {len(vals)} | {ci(vals)} | {ci(hit)} | {fail} |")
ek_c = json.load(open(OUT / "ham/asama4b_metin_ek_vakalar.json")); ek_r = [json.loads(l) for l in open(OUT / "ham/asama4b_metin_ek_sonuclar.jsonl")]
vals, hit, fail = [], [], 0
for r in ek_r:
    if r["status"] != "ok": fail += 1; continue
    ok = [check(x, ek_c[r["vaka"]]["istek"]) for x in rows(r)]; vals.append(np.mean(ok)); hit.append(float(any(ok)))
lines.append(f"| renk × tür (ek: gri, bordo, lacivert, mor, kahverengi, turuncu) | {len(vals)} | {ci(vals)} | {ci(hit)} | {fail} |")
# süreler
lines += ["\n## Uygulama süreleri (saniye; her çağrı yeni alt süreçler; ilk çağrı ayrı)\n", "| Mod | n | toplam ortanca | toplam min–maks | görsel kodlama | metin kodlama | arama | ilk çağrı |", "|---|---|---|---|---|---|---|---|"]
for mod in ("gorsel", "metin", "hibrit"):
    rs = [r for r in R if r["mod"] == mod and r["status"] == "ok"]
    if not rs: continue
    tot = [r["toplam"] for r in rs]; med = lambda k: (f"{statistics.median([r['adim'][k] for r in rs if k in r['adim']]):.2f}" if any(k in r["adim"] for r in rs) else "–")
    lines.append(f"| {mod} | {len(rs)} | {statistics.median(tot):.2f} | {min(tot):.2f}–{max(tot):.2f} | {med('gorsel_kodlama')} | {med('metin_kodlama')} | {med('arama')} | {tot[0]:.2f} |")
json.dump(per_case, open(OUT / "ham/asama4b_vaka_puanlari.json", "w"), ensure_ascii=False)
open(OUT / "tablolar/asama4b_uygulama_modlari.md", "w").write("\n".join(lines)); print("\n".join(lines))
