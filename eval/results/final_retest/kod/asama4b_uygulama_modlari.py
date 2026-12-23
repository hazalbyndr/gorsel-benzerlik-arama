"""Aşama 4b: güncel FashionCLIP uygulamasının üç modu, uygulamanın gerçek alt süreç zinciriyle.
Kaynak görseller yeni sorgu kümesinden (seed 2026) alınır; elle ayarlanmamış metin ve değişiklik tarifleri kullanılır.
Başarı ölçütleri katalog etiketlerine dayanır (alt sınır): renk = katalog renk etiketi; tür = fashion_catalog.matches_kind;
kol/yaka/desen/paça/uzunluk = ürün açıklamasında ilgili kelimenin geçmesi (geçmemesi 'yok' demek değildir → gerçek oran bunun üstünde olabilir);
ayakkabı topuk/konç = katalog alt kategorisi. Değişmesi istenmeyen özellik: renk (rengi değiştirmeyen sorgularda) ve ürün türü."""
import re, time
from ortak import *
import features as F
from app_boru import search
indexes, products = searchers()
row_of = {p["image_path"]: i for i, p in enumerate(products)}
Q = json.load(open(OUT / "ham/yeni_sorgular.json"))
rng = random.Random(2026)
CASES_PATH = OUT / "ham/asama4b_vakalar.json"; RES_PATH = OUT / "ham/asama4b_sonuclar.jsonl"

DESC = {"stripe": r"stripe", "floral": r"floral|flower", "plaid": r"plaid|check|tartan|gingham", "dot": r"polka|\bdots?\b",
        "long_sleeve": r"long[- ]sleeve", "short_sleeve": r"short[- ]sleeve", "sleeveless": r"sleeveless|tank",
        "v": r"v-?\s?neck", "crew": r"crew|round neck|scoop", "turtle": r"turtleneck|mock neck|roll neck",
        "skinny": r"skinny|slim", "wide": r"wide|flare|palazzo|bell", "straight": r"straight",
        "mini": r"\bmini\b", "midi": r"\bmidi\b", "maxi": r"\bmaxi\b"}
SHOE_SUB = {"heeled": {"Heels"}, "flat": {"Flats", "Flat", "Sneakers and Athletic Shoes", "Slipper Flats", "Boat Shoes", "Loafers", "Oxfords"},
            "ankle": {"Ankle"}, "knee": {"Knee High"}}
COLORS = {"kırmızı": "red", "mavi": "blue", "siyah": "black", "beyaz": "white", "yeşil": "green", "sarı": "yellow", "pembe": "pink"}
KIND_TR = {"elbise": "dress", "ceket": "jacket", "kazak": "sweater", "pantolon": "trousers", "etek": "skirt", "gömlek": "shirt", "tişört": "t-shirt"}
def desc(p): return (products[p]["description"] or "").lower()
def check(row, req):
    """req: {'color':..,'desc':key,'kind':..,'shoe':..} → hepsi sağlanıyor mu."""
    p = products[row]; ok = True
    if "color" in req: ok &= req["color"] in catalog_colors(p.get("color"))
    if "kind" in req: ok &= matches_kind(p, (req["kind"],))
    if "desc" in req: ok &= bool(re.search(DESC[req["desc"]], desc(row)))
    if "shoe" in req: ok &= p["subcategory"] in SHOE_SUB[req["shoe"]]
    return ok
def source_ok(row, req):  # kaynak zaten isteneni sağlıyorsa vaka seçilmez
    return not check(row, req)

# ---- vaka üretimi ----
cloth = [(c["query"], product_kind(products[c["query"]])) for c in Q["giyim"]]
shoes = [c["query"] for c in Q["ayakkabi"]]
def pick(pool, n, pred):
    items = [x for x in pool if pred(x)]; rng.shuffle(items); return items[:n]
cases = []
def add(tip, row, text, req, keep=("color", "kind"), n_tip=None):
    cases.append({"tip": tip, "kaynak": products[row]["image_path"], "kaynak_satir": row, "metin": text, "istek": req,
                  "korunacak": [k for k in keep if k not in req]})
tops = lambda k: k in ("sweater", "cardigan", "sweatshirt", "t-shirt", "shirt", "jacket")
for r, k in pick(cloth, 12, lambda x: True):
    tr, en = rng.choice(list(COLORS.items()))
    if en in catalog_colors(products[r].get("color")): tr, en = [(a, b) for a, b in COLORS.items() if b not in catalog_colors(products[r].get("color"))][0]
    add("renk", r, tr, {"color": en})
for r, k in pick(cloth, 12, lambda x: tops(x[1]) or x[1] in ("dress", "skirt")):
    tr, key = rng.choice([("çizgili", "stripe"), ("çiçekli", "floral"), ("ekose", "plaid"), ("puantiyeli", "dot")])
    if source_ok(r, {"desc": key}): add("desen", r, tr, {"desc": key})
for r, k in pick(cloth, 14, lambda x: tops(x[1]) and x[1] != "jacket"):
    tr, key = rng.choice([("kısa kollu", "short_sleeve"), ("uzun kollu", "long_sleeve"), ("kolsuz", "sleeveless")])
    if source_ok(r, {"desc": key}): add("kol", r, tr, {"desc": key})
for r, k in pick(cloth, 14, lambda x: x[1] in ("sweater", "t-shirt", "shirt", "sweatshirt", "dress")):
    tr, key = rng.choice([("v yaka", "v"), ("bisiklet yaka", "crew"), ("boğazlı", "turtle")])
    if source_ok(r, {"desc": key}): add("yaka", r, tr, {"desc": key})
for r, k in pick(cloth, 12, lambda x: True):
    tr, en = rng.choice([(a, b) for a, b in KIND_TR.items() if b != k])
    add("tür", r, tr, {"kind": en}, keep=("color",))
for r, k in pick(cloth, 12, lambda x: x[1] == "trousers"):
    tr, key = rng.choice([("dar paça", "skinny"), ("geniş paça", "wide"), ("düz paça", "straight")])
    if source_ok(r, {"desc": key}): add("paça", r, tr, {"desc": key})
for r in pick(shoes, 12, lambda x: True):
    tr, key = rng.choice([("topuklu", "heeled"), ("topuksuz", "flat"), ("bilek boy", "ankle"), ("diz boyu", "knee")])
    if source_ok(r, {"shoe": key}): add("ayakkabı topuk/konç", r, tr, {"shoe": key}, keep=("color",))
for r, k in pick(cloth, 14, lambda x: tops(x[1]) and x[1] != "jacket"):
    c_tr, c_en = rng.choice(list(COLORS.items())); s_tr, s_key = rng.choice([("kısa kollu", "short_sleeve"), ("uzun kollu", "long_sleeve")])
    if source_ok(r, {"desc": s_key}) and c_en not in catalog_colors(products[r].get("color")):
        add("çoklu (renk + kol)", r, f"{c_tr} {s_tr}", {"color": c_en, "desc": s_key})
for r, k in pick(cloth, 8, lambda x: tops(x[1]) and x[1] != "jacket"):
    c_tr, c_en = rng.choice(list(COLORS.items())); d_tr, d_key = rng.choice([("çizgili", "stripe"), ("çiçekli", "floral")])
    if source_ok(r, {"desc": d_key}) and c_en not in catalog_colors(products[r].get("color")):
        add("çoklu (renk + desen)", r, f"{c_tr} {d_tr}", {"color": c_en, "desc": d_key})
# metin modu: renk × tür, önceki 96 sorgudan farklı bileşimler
old = {q["text"] for q in json.load(open(DATA_ROOT / "eval/cache/textcmp/queries.json"))["queries"]}
text_cases = []
for c_tr, c_en in COLORS.items():
    for k_tr, k_en in KIND_TR.items():
        t = f"{c_tr} {k_tr}"
        if t not in old: text_cases.append({"metin": t, "istek": {"color": c_en, "kind": k_en}})
rng.shuffle(text_cases); text_cases = text_cases[:40]
for t, d_tr, key in (("çizgili gömlek", "", "stripe"), ("çiçekli elbise", "", "floral"), ("uzun kollu kazak", "", "long_sleeve"), ("kısa kollu tişört", "", "short_sleeve"),
                     ("kolsuz elbise", "", "sleeveless"), ("v yaka kazak", "", "v"), ("ekose gömlek", "", "plaid"), ("dar paça pantolon", "", "skinny")):
    kind = {"gömlek": "shirt", "elbise": "dress", "kazak": "sweater", "tişört": "t-shirt", "pantolon": "trousers"}[t.split()[-1]]
    text_cases.append({"metin": t, "istek": {"kind": kind, "desc": key}})
for t, key in (("topuklu ayakkabı", "heeled"), ("spor ayakkabı", None), ("bilek boy bot", "ankle"), ("diz boyu çizme", "knee")):
    text_cases.append({"metin": t, "istek": {"shoe": key} if key else {}, "ayakkabi": True})
json.dump({"hibrit": cases, "metin": text_cases}, open(CASES_PATH, "w"), ensure_ascii=False, indent=1)
print("vaka:", {t: sum(c["tip"] == t for c in cases) for t in {c["tip"] for c in cases}}, "metin:", len(text_cases), flush=True)

# ---- koş (kaldığı yerden sürer) ----
done = set()
if RES_PATH.is_file():
    for line in open(RES_PATH): done.add(json.loads(line)["anahtar"])
out = open(RES_PATH, "a")
def save(rec): out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
img_cache = {}
for i, c in enumerate(cases):
    path = str(catalog_image_path(c["kaynak"]))
    if f"gorsel|{c['kaynak']}" not in done and c["kaynak"] not in img_cache:
        r = search("image", image=path); img_cache[c["kaynak"]] = r
        save({"anahtar": f"gorsel|{c['kaynak']}", "mod": "gorsel", "kaynak": c["kaynak"], **{k: v for k, v in r.items() if k != "plan"}})
    if f"hibrit|{i}" not in done:
        r = search("hybrid", image=path, text=c["metin"])
        save({"anahtar": f"hibrit|{i}", "mod": "hibrit", "vaka": i, **r})
    if i % 10 == 9: print("hibrit", i + 1, "/", len(cases), flush=True)
for i, c in enumerate(text_cases):
    if f"metin|{i}" not in done:
        r = search("text", text=c["metin"]); save({"anahtar": f"metin|{i}", "mod": "metin", "vaka": i, **{k: v for k, v in r.items() if k != "plan"}})
    if i % 10 == 9: print("metin", i + 1, "/", len(text_cases), flush=True)
print("BİTTİ", flush=True)
