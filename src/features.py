"""Özellik bazlı hibrit sorgu: kaynak ürünün özellikleri + kullanıcının değiştirdikleri -> nihai sorgu.

Akış (hibrit arama):
1. Kaynak görselin özellikleri mevcut FashionCLIP vektöründen çıkarılır (`encode_text.py`; yeni model yok):
   ürün türü, renk, desen, malzeme, kol, yaka, uzunluk, kalıp, paça, topuk, konç. Her grup için olasılık hesaplanır;
   yalnız yeterince güvenilir olanlar "tespit edilmiş" sayılır, diğerleri sorguya eklenmez ve filtreye dönüştürülmez.
2. Kullanıcının metni analiz edilir; açıkça yazdığı özellikler değişiklik olarak ayrılır.
3. Nihai özellikler = kaynağın güvenilir özellikleri, kullanıcının değiştirdikleriyle üzerine yazılmış hâli.
   Nihai sorgu bu özelliklerden kurulur ve metin embedding'i bu sorguyla üretilir.
4. Arama aşaması (`smart_search.py`) aynı özellikleri katalog tablosuyla (`feature_table_fc.npz`) karşılaştırır:
   değiştirilen özellik için yeni değer aranır, eski değer sıralamada cezalandırılır; korunan özellikler yumuşak puanla
   desteklenir. Zorunlu filtre yalnızca kullanıcının açıkça yazdığı ve güvenilir tablosu olan özelliklerde uygulanır.

Bu modül yalnız standart kütüphane ve numpy kullanır (torch/faiss içermez).
"""
import json
import os
import re
from hashlib import sha256

import numpy as np

from project_paths import QUERY_OUTPUT_DIR, SHARED_ROOT
from query_intent import COLORS as QUERY_COLORS, KINDS as QUERY_KINDS, fold

PLAN_PATH = QUERY_OUTPUT_DIR / "feature_query.json"
TABLE_PATH = SHARED_ROOT / "data" / "feature_table_fc.npz"
TEMPERATURE = 100.0

UPPER = ("sweater", "cardigan", "sweatshirt", "t-shirt", "shirt", "jacket")
DRESS = ("dress", "jumpsuit")
BOTTOM = ("trousers", "skirt", "shorts", "leggings")
SHOES = ("sneakers", "boots", "sandals", "flats", "heels", "loafers")
HEELED = ("heels", "boots", "sandals", "flats", "loafers")

# grup -> {değer: (İngilizce ifade, Türkçe ifade, geçerli ürün türleri)}
VOCABULARY = {
    "sleeve": {
        "short": ("short sleeve", "kısa kollu", UPPER[:5] + DRESS),
        "long": ("long sleeve", "uzun kollu", UPPER + DRESS),
        "sleeveless": ("sleeveless", "kolsuz", UPPER[:5] + DRESS),
    },
    "neckline": {
        "crew": ("crew neck", "bisiklet yaka", ("sweater", "sweatshirt", "t-shirt", "cardigan", "dress")),
        "v": ("v-neck", "v yaka", ("sweater", "t-shirt", "cardigan", "dress", "shirt")),
        "turtleneck": ("turtleneck", "boğazlı", ("sweater", "t-shirt", "dress", "sweatshirt")),
        "collar": ("collared", "yakalı", ("shirt", "jacket", "dress")),
        "hooded": ("hooded", "kapüşonlu", ("sweatshirt", "jacket", "sweater")),
    },
    "length": {
        "cropped": ("cropped", "kısa boy (crop)", UPPER),  # pantolonda doğrulanamadı: kırpılmış ürün görseli "crop" görünür
        "regular": ("regular length", "normal boy", UPPER),
        "longline": ("longline long", "uzun boy", UPPER),
        "mini": ("mini", "mini", DRESS[:1] + ("skirt",)),
        "midi": ("midi", "midi", DRESS[:1] + ("skirt",)),
        "maxi": ("maxi floor-length", "maxi", DRESS[:1] + ("skirt",)),
    },
    "fit": {
        "fitted": ("slim fitted", "dar kesim", UPPER + DRESS + ("trousers", "skirt")),
        "regular": ("regular fit", "normal kalıp", UPPER + DRESS + ("trousers", "skirt")),
        "loose": ("oversized loose", "bol kesim", UPPER + DRESS + ("trousers", "skirt")),
    },
    "leg": {
        "skinny": ("skinny", "dar paça", ("trousers",)),
        "straight": ("straight leg", "düz paça", ("trousers",)),
        "wide": ("wide leg", "geniş paça", ("trousers",)),
        "flared": ("flared", "ispanyol paça", ("trousers",)),
    },
    "heel": {
        "flat": ("flat", "topuksuz", HEELED),
        "heeled": ("high heeled", "topuklu", HEELED),
    },
    "shaft": {
        "ankle": ("ankle", "bilek boy", ("boots",)),
        "mid": ("mid-calf", "orta boy konç", ("boots",)),
        "knee": ("knee-high", "diz boyu konç", ("boots",)),
    },
}
GROUP_ORDER = ("sleeve", "neckline", "length", "fit", "leg", "heel", "shaft")
# Tablo sütunları: grup içindeki tüm değerler (geçerli olmayanlar 0 kalır).
TABLE_VALUES = {group: tuple(values) for group, values in VOCABULARY.items()}
# Sorguya ve filtreye ancak bu kadar olasılıkla tespit edilen özellikler girer; build_feature_table + değerlendirme
# raporuyla ayarlanır (docs: README "Özellik bazlı hibrit sorgu"). None = bu grup güvenilir değil, hiç kullanılmaz.
CONFIDENCE = {
    "color": 0.70, "pattern": 0.90, "material": 0.80,
    "sleeve": 0.70, "neckline": 0.80, "length": 0.80, "fit": 0.80, "leg": 0.80, "heel": 0.80, "shaft": 0.80,
}
# Katalog açıklamaları ve alt kategorilerle yapılan doğruluk ölçümüne göre (README "Özellik bazlı hibrit sorgu"):
# - "fit" (kalıp): doğruluk %41 (rastgeleden kötü) -> grup hiç güvenilir değil.
# - değer bazında: v yaka (kesinlik %42), boğazlı (%23), midi (%56), düz paça (bulma %8) tespit edilemiyor.
# Güvenilir olmayan grup/değer kaynakta "tespit edilmiş" sayılmaz; katalogda filtre veya puan için de kullanılmaz.
# Kullanıcı yazarsa yine nihai sorguya (metne) girer.
# - "heel" (topuk): topuklu tahmininin kesinliği %49, düz %83 -> grup güvenilir değil; topuk bilgisi zaten tür
#   ("heels", "flats", "boots") ve katalog alt kategorisi (intent.flat) üzerinden kullanılır.
UNRELIABLE = set(json.loads(os.environ.get("GIYBUL_FEATURE_UNRELIABLE", '["fit", "heel"]')))
# - desen: düz (kesinlik %15) ve puantiyeli (%25) güvenilmez; çizgili (%96), ekose (%77), çiçekli (%78) kullanılabilir.
# - malzeme: yalnız deri (%95) ve triko (%84) kullanılabilir; kot (%1), dantel (%2), saten (%20), kürk (%20), dokuma (%42) değil
#   (ör. benekli mavi tişört "kot" çıkıyor). Açıklamalar gürültülü olduğundan bu ölçümler yaklaşıktır.
UNRELIABLE_VALUES = {
    ("neckline", "v"), ("neckline", "turtleneck"), ("length", "midi"), ("leg", "straight"),
    ("pattern", "solid"), ("pattern", "dotted"),
    ("material", "woven"), ("material", "fur"), ("material", "denim"), ("material", "lace"), ("material", "satin"),
}
GATE_MIN = 0.50          # kullanıcının istediği özellik için katalog olasılığı alt sınırı (zorunlu filtre)
CHANGE_WEIGHT = 0.10     # değiştirilen özellik: yeni değer ödülü, eski değer cezası
KEEP_WEIGHT = 0.04       # korunan kaynak özelliği: yumuşak destek
KEEP_WEIGHTS = {"color": 0.10}  # renk en belirgin görsel özellik olduğu için daha güçlü desteklenir
SHAPE_GROUPS = {"sleeve", "neckline", "length", "fit", "leg", "heel", "shaft"}


def enabled():
    return os.environ.get("GIYBUL_FEATURE_QUERY", "1") != "0"


def usable(group):
    return group not in UNRELIABLE


def table_usable(group, value):
    """Katalog tablosu bu özellik değeri için filtre/puan olarak kullanılabilir mi?"""
    return usable(group) and (group, value) not in UNRELIABLE_VALUES


def values_for(group, kind):
    """Bir grubun bu ürün türü için geçerli değerleri."""
    return [value for value, (_, _, kinds) in VOCABULARY[group].items() if kind in kinds]


def applicable_groups(kind):
    return [group for group in GROUP_ORDER if kind and values_for(group, kind)]


def prompts_for(kind):
    """{grup: (değerler, cümleler)}: bu ürün türü için kullanılacak FashionCLIP cümleleri."""
    out = {}
    for group in applicable_groups(kind):
        values = values_for(group, kind)
        out[group] = (values, [f"a {VOCABULARY[group][v][0]} {kind}" for v in values])
    return out


# ------------------------------------------------------------------ kullanıcı metni
# Türkçe ifadeler (aksansız, küçük harf). Her biri bir grubun değerini açıkça ister.
USER_PATTERNS = (
    (re.compile(r"\buzun kol(?:lu|u)?\b"), "sleeve", "long"),
    (re.compile(r"\bkisa kol(?:lu|u)?\b"), "sleeve", "short"),
    (re.compile(r"\bkolsuz\b|\bsiz kol\b"), "sleeve", "sleeveless"),
    (re.compile(r"\bbisiklet yaka(?:li)?\b|\byuvarlak yaka(?:li)?\b"), "neckline", "crew"),
    (re.compile(r"\bv yaka(?:li)?\b"), "neckline", "v"),
    (re.compile(r"\bbogazli\b|\bbalikci yaka\b"), "neckline", "turtleneck"),
    (re.compile(r"\bgomlek yaka(?:li)?\b|\bpolo yaka(?:li)?\b|\byakali\b"), "neckline", "collar"),
    (re.compile(r"\bkapusonlu\b"), "neckline", "hooded"),
    (re.compile(r"\bcrop\b|\bkisa boy\b|\bbel boy\b"), "length", "cropped"),
    (re.compile(r"\bmini\b"), "length", "mini"),
    (re.compile(r"\bmidi\b|\borta boy\b"), "length", "midi"),
    (re.compile(r"\bmaxi\b|\bmaksi\b|\byerlere kadar\b"), "length", "maxi"),
    (re.compile(r"\buzun boy\b"), "length", "longline"),
    (re.compile(r"\boversize[d]?\b|\bbol (?:kesim|kalip)\b|\bbol\b|\brahat kesim\b"), "fit", "loose"),
    (re.compile(r"\bdar (?:kesim|kalip)\b|\bslim fit\b|\bvucuda\b|\bdar\b"), "fit", "fitted"),
    (re.compile(r"\bnormal kalip\b|\bregular fit\b"), "fit", "regular"),
    (re.compile(r"\bskinny\b|\bdar paca\b"), "leg", "skinny"),
    (re.compile(r"\bduz paca\b|\bstraight\b"), "leg", "straight"),
    (re.compile(r"\bgenis paca\b|\bbol paca\b|\bpalazzo\b"), "leg", "wide"),
    (re.compile(r"\bispanyol paca\b|\bflare[d]?\b"), "leg", "flared"),
    (re.compile(r"\btopuksuz\b|\bduz taban\b"), "heel", "flat"),
    (re.compile(r"\balcak topuklu\b|\bkisa topuklu\b|\byuksek topuklu\b|\btopuklu\b"), "heel", "heeled"),
    (re.compile(r"\bbilek boy\b|\bbilekte\b"), "shaft", "ankle"),
    (re.compile(r"\bdiz boyu\b|\bdiz hizasi\b|\bdiz ustu\b"), "shaft", "knee"),
    (re.compile(r"\borta boy konc\b|\bbaldira kadar\b"), "shaft", "mid"),
)
# query_intent ifadelerinin (modifier) özellik grubu karşılıkları
MODIFIER_GROUPS = {
    "turtleneck": ("neckline", "turtleneck"), "v-neck": ("neckline", "v"), "polo collar": ("neckline", "collar"),
    "hooded": ("neckline", "hooded"), "midi length": ("length", "midi"), "maxi length": ("length", "maxi"),
    "mini length": ("length", "mini"), "cropped fit": ("length", "cropped"), "oversized fit": ("fit", "loose"),
    "slim fit": ("fit", "fitted"), "straight leg": ("leg", "straight"), "flared leg": ("leg", "flared"),
    "flat heel": ("heel", "flat"), "heeled": ("heel", "heeled"),
}
# desen / malzeme: attributes.MODIFIER_VALUES ile aynı değer adları
PATTERN_MODIFIERS = {
    "striped pattern": "striped", "plaid pattern": "plaid", "gingham": "plaid", "floral print": "floral",
    "polka dots": "dotted", "solid color": "solid",
}
MATERIAL_MODIFIERS = {
    "leather": "leather", "denim": "denim", "satin": "satin", "knitted": "knit", "ribbed knit": "knit",
}
PATTERN_ENGLISH = {"solid": "plain", "striped": "striped", "plaid": "plaid checked", "floral": "floral print", "dotted": "polka dot"}
PATTERN_TURKISH = {"solid": "düz", "striped": "çizgili", "plaid": "ekose", "floral": "çiçekli", "dotted": "puantiyeli"}
MATERIAL_ENGLISH = {"woven": "woven", "knit": "knitted", "fur": "faux fur", "leather": "leather", "denim": "denim",
                    "lace": "lace", "satin": "satin"}
MATERIAL_TURKISH = {"woven": "dokuma", "knit": "triko", "fur": "kürklü", "leather": "deri", "denim": "kot",
                    "lace": "dantelli", "satin": "saten"}
# Varsayılan/bilgi vermeyen değerler sorguya yazılmaz (ama sıralamada korunan özellik olarak desteklenir).
NEUTRAL_VALUES = {("length", "regular"), ("fit", "regular")}
KIND_FALLBACK = "clothing or footwear"


def parse_user_changes(intent):
    """Kullanıcının açıkça yazdığı özellikler: ({grup: değer}, kalan metin, serbest ifadeler).

    color: renk listesi; kind: tür anahtarı; pattern/material/yeni gruplar: değer adı.
    Tanınmayan sözcükler `remainder` olarak (çeviri için) ve tanınmayan modifier'lar `free` olarak döner."""
    changes, free = {}, []
    if intent.colors:
        changes["color"] = tuple(intent.colors)
    if intent.kinds:
        changes["kind"] = intent.kinds[0]
    for modifier in intent.modifiers:
        if modifier in PATTERN_MODIFIERS:
            changes.setdefault("pattern", PATTERN_MODIFIERS[modifier])
        elif modifier in MATERIAL_MODIFIERS:
            changes.setdefault("material", MATERIAL_MODIFIERS[modifier])
        elif modifier in MODIFIER_GROUPS:
            group, value = MODIFIER_GROUPS[modifier]
            changes.setdefault(group, value)
        else:
            free.append(modifier)
    remainder = fold(intent.remainder or "")
    for pattern, group, value in USER_PATTERNS:
        if pattern.search(remainder):
            changes.setdefault(group, value)
            remainder = pattern.sub(" ", remainder)
    for pattern, value in (("kurklu|tuylu", "fur"), ("dantel", "lace")):
        if re.search(pattern, remainder):
            changes.setdefault("material", value)
            remainder = re.sub(pattern, " ", remainder)
    return changes, " ".join(remainder.split()), free


# ------------------------------------------------------------------ kaynak özellikleri
def reliable(group, value, probability):
    return usable(group) and (group, value) not in UNRELIABLE_VALUES and probability >= CONFIDENCE.get(group, 0.7)


def source_features(kind, detections, excluded_colors=()):
    """Tespitlerden güvenilir kaynak özellikleri seçer.

    detections: {grup: {değer: olasılık}} (color, pattern, material ve yeni gruplar).
    Döner: {grup: {"value", "probability", "reliable"}} (her gruptaki en olası değer; güvenilir olmayan reliable=False)."""
    out = {}
    for group, probabilities in detections.items():
        if not probabilities:
            continue
        value = max(probabilities, key=probabilities.get)
        out[group] = {"value": value, "probability": round(float(probabilities[value]), 3),
                      "reliable": reliable(group, value, probabilities[value])}
    color = out.get("color")
    if color and color["reliable"]:
        # Rengi baskın olan ama belirgin deseni (çizgili, çiçekli...) olan üründe desen kendi olasılığıyla karar verir.
        if color["value"] in excluded_colors:
            color["reliable"] = False
    return out


def valid_for(group, value, kind):
    """Değer, bu ürün türü için geçerli bir değer mi? (tür değişince uymayan özellikler düşer)"""
    if group in ("color", "pattern", "material"):
        return True
    return bool(kind) and value in values_for(group, kind)


def merge(kind, source, changes):
    """Nihai özellikler. Kullanıcının değiştirdikleri kaynağın aynı gruptaki değerini ezer; kaynağın güvenilir diğer
    özellikleri korunur; yeni türe uymayan özellikler (ör. pantolonda kol boyu) düşer.

    Döner: (kind, final, kept, replaced, dropped)"""
    final_kind = changes.get("kind") or kind
    final, kept, replaced, dropped = {}, [], {}, []
    for group, info in source.items():
        if group in changes:
            if info["reliable"]:
                replaced[group] = info["value"]
            continue
        if not info["reliable"]:
            continue
        if not valid_for(group, info["value"], final_kind):
            dropped.append(group)
            continue
        final[group] = info["value"]
        kept.append(group)
    for group, value in changes.items():
        if group == "kind":
            continue
        if group not in ("color", "pattern", "material") and not valid_for(group, value, final_kind) and final_kind:
            dropped.append(group)  # örn. tişört + "topuklu": bu türde anlamsız, sorguya eklenmez
            continue
        final[group] = value
    # Topuk istekleri türle çelişmesin: "topuksuz" + kaynak topuklu ayakkabı -> düz ayakkabı (ve tersi).
    if changes.get("heel") == "flat" and final_kind == "heels":
        final_kind = "flats"
    elif changes.get("heel") == "heeled" and final_kind == "flats":
        final_kind = "heels"
    return final_kind, final, kept, replaced, dropped


# ------------------------------------------------------------------ sorgu kurma
TURKISH_COLORS = {
    "black": "siyah", "white": "beyaz", "cream": "krem", "purple": "mor", "blue": "mavi", "navy": "lacivert",
    "red": "kırmızı", "burgundy": "bordo", "green": "yeşil", "yellow": "sarı", "orange": "turuncu", "pink": "pembe",
    "fuchsia": "fuşya", "gray": "gri", "brown": "kahverengi", "beige": "bej",
}


ENGLISH_COLORS = {"navy": "navy blue", "fuchsia": "fuchsia pink"}


def color_names(colors, language):
    if isinstance(colors, str):
        colors = (colors,)
    return [TURKISH_COLORS.get(color, color) if language == "tr" else ENGLISH_COLORS.get(color, color) for color in colors]


def build_query(final_kind, final, free_terms=(), remainder_english=""):
    """Nihai özelliklerden (İngilizce, Türkçe) sorgu metni. Sıra: renk, desen, malzeme, ayrıntılar, tür."""
    english, turkish = [], []
    colors = final.get("color")
    if colors:
        english += color_names(colors, "en")
        turkish += color_names(colors, "tr")
    if "pattern" in final:
        english.append(PATTERN_ENGLISH[final["pattern"]])
        turkish.append(PATTERN_TURKISH[final["pattern"]])
    if "material" in final:
        english.append(MATERIAL_ENGLISH[final["material"]])
        turkish.append(MATERIAL_TURKISH[final["material"]])
    for group in GROUP_ORDER:
        if group in final and (group, final[group]) not in NEUTRAL_VALUES:
            english.append(VOCABULARY[group][final[group]][0])
            turkish.append(VOCABULARY[group][final[group]][1])
    for term in free_terms:
        english.append(term)
        turkish.append(term)
    if remainder_english:
        english.append(remainder_english)
        turkish.append(remainder_english)
    if final_kind:
        english.append(final_kind)  # kind anahtarları İngilizce ürün adlarıdır
        turkish.append(QUERY_KINDS[final_kind][0].lower())
    return " ".join(english) or KIND_FALLBACK, " ".join(turkish)


def plan_summary(plan):
    """Geliştirme logu için okunur özet satırları."""
    lines = []
    lines.append(f"Kaynak ürün türü: {plan.get('kind') or 'belirsiz'}")
    for group, info in plan["source"].items():
        flag = "güvenilir" if info["reliable"] else "güvenilmez (kullanılmadı)"
        lines.append(f"  kaynak {group}: {info['value']} ({info['probability']:.2f}) - {flag}")
    lines.append(f"Kullanıcının değiştirdikleri: {plan['changes'] or 'yok'}")
    if plan["replaced"]:
        lines.append(f"Kaynağın üzerine yazılan: {plan['replaced']}")
    if plan["dropped"]:
        lines.append(f"Türe uymadığı için düşen: {plan['dropped']}")
    lines.append(f"Nihai özellikler: {plan['final']}")
    lines.append(f"Nihai sorgu (TR): {plan['query_tr']}")
    lines.append(f"Nihai sorgu (EN): {plan['query_en']}")
    return lines


def save_plan(plan, image_file):
    plan = {**plan, "image_sha256": sha256(image_file.read_bytes()).hexdigest()}
    PLAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    PLAN_PATH.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")


def clear_plan():
    PLAN_PATH.unlink(missing_ok=True)


def load_plan():
    """Bu sorgu görseli için yazılmış plan; yoksa, kapalıysa veya bayatsa None."""
    image_file = QUERY_OUTPUT_DIR / "query_vector.npy"
    if not enabled() or not PLAN_PATH.is_file() or not image_file.is_file():
        return None
    try:
        plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    except ValueError:
        return None
    if plan.get("image_sha256") != sha256(image_file.read_bytes()).hexdigest():
        return None
    return plan


# ------------------------------------------------------------------ katalog tablosu
def load_table():
    """{grup: (N, değer sayısı) olasılıklar}, katalog yolları; tablo yoksa veya yarımsa None."""
    return _load_table(TABLE_PATH)


_CACHE = {}


def _load_table(path):
    if path not in _CACHE:
        if not path.is_file():
            _CACHE[path] = None
        else:
            with np.load(path) as data:
                if "complete" not in data or not data["complete"]:
                    _CACHE[path] = None
                else:
                    _CACHE[path] = ({g: data[g].astype(np.float32) / 255 for g in VOCABULARY if g in data},
                                    data["paths"])
    return _CACHE[path]


def aligned_table(products):
    """Katalog satırlarıyla hizalı tablo; uyumsuzsa None."""
    table = load_table()
    if table is None:
        return None
    matrices, paths = table
    if len(paths) != len(products) or paths[0] != products[0]["image_path"] or paths[-1] != products[-1]["image_path"]:
        return None
    return matrices


# ------------------------------------------------------------------ arama aşaması (katalog tabloları)
def _matrix(products, group):
    """(katalog satırlarıyla hizalı olasılık matrisi, değer adları); tablo yoksa/uyumsuzsa (None, ())."""
    import attributes
    import color_check

    if group == "color":
        matrix = attributes.color_matrix(products)
        return matrix, tuple(color_check.COLORS)
    if group in ("pattern", "material"):
        table = attributes.load_table()
        if table is None:
            return None, ()
        tables, paths = table
        if len(paths) != len(products) or paths[0] != products[0]["image_path"] or paths[-1] != products[-1]["image_path"]:
            return None, ()
        return tables[group], tuple(attributes.VOCABULARY[group])
    matrices = aligned_table(products)
    if matrices is None or group not in matrices:
        return None, ()
    return matrices[group], TABLE_VALUES[group]


def _targets(group, value):
    return list(value) if isinstance(value, (list, tuple)) else [value]


def changed_groups(plan):
    """Kullanıcının değiştirdiği, katalog tablosuyla ölçülebilen özellikler: [(grup, yeni değer(ler), eski değer|None)]."""
    out = []
    for group, value in plan["changes"].items():
        if group == "kind" or not usable(group):
            continue
        if not all(table_usable(group, v) for v in _targets(group, value)):
            continue
        out.append((group, value, plan["replaced"].get(group)))
    return out


def conflicts_with_shape(plan):
    """Kullanıcı biçimi etkileyen bir özelliği (kol, boy, paça...) değiştirdiyse kaynağın siluet benzerliği çatışır."""
    return any(group in SHAPE_GROUPS for group in plan["changes"])


def gate_mask(products, plan):
    """Kullanıcının açıkça yazdığı yeni özellikler (kol, yaka, boy, paça, konç) için zorunlu filtre maskesi.

    Yalnız güvenilir tablosu olan gruplar kullanılır; tablo yoksa None (filtre yok). Güvenilir olmayanlar elenmez."""
    mask = None
    for group, value, _ in changed_groups(plan):
        if group not in SHAPE_GROUPS:
            continue  # renk, desen, malzeme için mevcut filtreler (color_check, attributes) geçerli
        matrix, names = _matrix(products, group)
        if matrix is None:
            continue
        columns = [names.index(v) for v in _targets(group, value)]
        passed = matrix[:, columns].max(axis=1) >= GATE_MIN
        mask = passed if mask is None else mask & passed
    return mask


def feature_bonus(products, plan):
    """Her katalog satırı için sıralama bonusu: değiştirilen özellikte yeni değer ödül, eski değer ceza;
    korunan güvenilir kaynak özelliklerinde yumuşak destek. Döner: (bonus dizisi, olası en büyük bonus); en büyük bonus,
    puanın 1'i aşmaması için (puan + bonus) / (1 + en büyük bonus) ölçeklemesinde kullanılır. Tablo yoksa 0."""
    bonus = np.zeros(len(products), np.float32)
    maximum = 0.0
    for group, value, old in changed_groups(plan):
        matrix, names = _matrix(products, group)
        if matrix is None:
            continue
        new_columns = [names.index(v) for v in _targets(group, value) if v in names]
        if not new_columns:
            continue
        gain = matrix[:, new_columns].max(axis=1)
        loss = matrix[:, names.index(old)] if old in names and old not in _targets(group, value) else 0.0
        bonus += CHANGE_WEIGHT * (gain - loss)
        maximum += CHANGE_WEIGHT
    for group in plan["kept"]:
        value = plan["final"].get(group)
        if value is None or not table_usable(group, value):
            continue
        matrix, names = _matrix(products, group)
        if matrix is None or value not in names:
            continue
        bonus += KEEP_WEIGHTS.get(group, KEEP_WEIGHT) * matrix[:, names.index(value)]
        maximum += KEEP_WEIGHTS.get(group, KEEP_WEIGHT)
    return bonus, maximum
