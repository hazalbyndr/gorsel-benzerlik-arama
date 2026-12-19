from dataclasses import dataclass
import re


TURKISH_FOLD = str.maketrans("çğışöüÇĞİŞÖÜ", "cgisouCGISOU")

# Canonical values also match English catalog color labels.
COLORS = {
    "black": ("siyah", "black"),
    "white": ("beyaz", "white"),
    "cream": ("krem", "cream", "ekru", "ivory", "off white", "kirli beyaz"),
    "purple": ("mor", "lila", "lavanta", "purple", "lilac", "lavender", "violet", "plum", "mauve"),
    "blue": ("mavi", "gok mavisi", "blue", "indigo", "teal", "turkuaz", "aqua"),
    "navy": ("lacivert", "koyu mavi", "navy", "navy blue", "dark blue"),
    "red": ("kirmizi", "red", "scarlet"),
    "burgundy": ("bordo", "sarap rengi", "burgundy", "wine", "maroon"),
    "green": ("yesil", "haki", "green", "olive", "khaki", "mint", "emerald"),
    "yellow": ("sari", "hardal", "yellow", "mustard"),
    "orange": ("turuncu", "orange", "coral", "rust"),
    "pink": ("pembe", "pink", "blush"),
    "fuchsia": ("fusya", "fuchsia", "magenta", "hot pink", "neon pink"),
    "gray": ("gri", "fume", "gray", "grey", "charcoal"),
    "brown": ("kahverengi", "taba", "brown", "tan", "cognac"),
    "beige": ("bej", "kum rengi", "beige", "taupe", "nude", "sand"),
}

# Yakin tonlar: tam eslesme sayilmaz, kademeli puanda ve "olmayan" ifadelerinde kullanilir.
CLOSE_PAIRS = (("red", "burgundy"), ("white", "cream"), ("blue", "navy"), ("pink", "fuchsia"), ("beige", "cream"))
RELATED_COLORS = {
    name: {b if a == name else a for a, b in CLOSE_PAIRS if name in (a, b)} for name in COLORS
}

KINDS = {
    "dress": ("Elbise", ("elbise", "elbisesi", "dress")),
    "sweater": ("Kazak", ("kazak", "triko kazak", "sweater", "jumper")),
    "trousers": ("Pantolon", ("pantolon", "kot pantolon", "jean", "jeans", "trousers", "pant")),
    "boots": ("Bot", ("bot", "botlar", "cizme", "boot", "boots")),
    "t-shirt": ("Tişört", ("tisort", "t sort", "t shirt", "t-shirt", "tee")),
    "shirt": ("Gömlek", ("gomlek", "shirt")),
    "blouse": ("Bluz", ("bluz", "blouse")),
    "skirt": ("Etek", ("etek", "skirt")),
    "jacket": ("Ceket", ("ceket", "mont", "kaban", "paltolu", "palto", "trenc kot", "trenckot", "blazer", "jacket", "coat")),
    "sneakers": ("Spor ayakkabı", ("spor ayakkabi", "spor ayakkabisi", "sneaker", "sneakers")),
    "shoes": ("Ayakkabı", ("ayakkabi", "ayakkabilar", "shoe", "shoes")),
    "sandals": ("Sandalet", ("sandalet", "sandals")),
    "flats": ("Düz ayakkabı", ("babet", "babet ayakkabi", "flats", "topuksuz ayakkabi")),
    "heels": ("Topuklu ayakkabı", ("topuklu ayakkabi", "stiletto", "heels")),
    "loafers": ("Loafer", ("loafer", "mokasen", "loafers")),
    "shorts": ("Şort", ("sort", "shorts")),
    "cardigan": ("Hırka", ("hirka", "cardigan")),
    "sweatshirt": ("Sweatshirt", ("sweatshirt", "hoodie", "kapusonlu ust")),
    "jumpsuit": ("Tulum", ("tulum", "jumpsuit", "romper")),
    "leggings": ("Tayt", ("tayt", "leggings")),
}

MODIFIERS = {
    "oversized fit": ("oversize", "oversized", "bol kesim"),
    "cropped fit": ("crop", "kisa kesim", "crop top"),
    "slim fit": ("slim fit", "dar kesim"),
    "high waist": ("yuksek bel", "high waist"),
    "straight leg": ("duz paca", "straight leg"),
    "flared leg": ("ispanyol paca", "flared"),
    "ribbed knit": ("fitilli", "fitilli triko", "ribbed"),
    "knitted": ("triko", "orgu", "orme"),
    "plaid pattern": ("ekose", "kareli", "plaid"),
    "striped pattern": ("cizgili", "striped"),
    "floral print": ("cicekli", "cicek desenli", "floral"),
    "polka dots": ("puantiyeli", "polka dot"),
    "solid color": ("desensiz", "deseni olmayan", "baski olmayan", "baskisiz", "duz renk", "solid color"),
    "patterned": ("desenli", "patterned"),
    "multicolor": ("cok renkli", "multicolor", "multicolored"),
    "flat heel": ("topuksuz", "topugu olmayan", "topuk olmayan", "flat heel", "duz taban"),
    "heeled": ("topuklu", "yuksek topuklu", "heeled"),
    "faux leather": ("suni deri", "yapay deri"),
    "leather": ("deri", "leather"),
    "suede": ("suet", "suede"),
    "satin": ("saten", "satin"),
    "corduroy": ("kadife fitilli", "korduroy", "corduroy"),
    "denim": ("denim", "kot"),
    "midi length": ("midi", "orta boy"),
    "maxi length": ("maxi", "maksi"),
    "mini length": ("mini",),
    "turtleneck": ("bogazli", "balikci yaka"),
    "v-neck": ("v yaka",),
    "polo collar": ("polo yaka",),
    "hooded": ("kapusonlu",),
    "wrap": ("anvelop", "kruvaze kesim"),
    "gingham": ("potikare",),
    "pleated": ("pileli",),
    "puff sleeves": ("balon kol",),
    "wool coat fabric": ("kase kumas",),
    "button front": ("ondan dugmeli",),
}

OUTSIDE = (
    "araba", "otomobil", "arac", "kamyon", "bisiklet", "motosiklet", "ucak", "gemi",
    "telefon", "cep telefonu", "tablet", "laptop", "bilgisayar", "monitor", "televizyon",
    "kulaklik", "sarj cihazi", "kahve makinesi", "bilgisayar faresi", "klavye", "akilli saat", "kamera", "telefon kilifi", "masa", "sandalye", "koltuk",
    "buzdolabi", "camasir makinesi", "supurge", "elbise askisi", "kitap", "oyuncak", "elma", "muz", "gitar", "piyano", "masa ortusu", "perde", "hali", "robot", "kedi",
    "kopek", "canta", "sirt cantasi", "saat", "parfum", "ruj", "makyaj", "merhaba", "futbol topu",
    "car", "truck", "phone", "computer", "bicycle", "handbag", "furniture",
)
FASHION_FILLER = r"\b(?:bir|veya|ya da|ve|istiyorum|bul|goster|ara|olsun|renk|renkli|ve olan)\b"
NEGATION = re.compile(r"\s+(?:renk(?:li)?\s+)?(?:olmayan|olmasin|degil|haric)(?!\w)")


def fold(text):
    return text.translate(TURKISH_FOLD).lower()


def aliases(groups):
    return {name: canonical for canonical, names in groups.items() for name in names}


def matcher(terms):
    return re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(terms, key=len, reverse=True))) + r")(?!\w)")


COLOR_TERMS = aliases(COLORS)
KIND_TERMS = aliases({kind: names for kind, (_, names) in KINDS.items()})
MODIFIER_TERMS = aliases(MODIFIERS)
TOKEN_PATTERN = matcher(COLOR_TERMS | KIND_TERMS | MODIFIER_TERMS)
OUTSIDE_PATTERN = re.compile(
    r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(OUTSIDE, key=len, reverse=True)))
    + r")(?:lar|ler|lari|leri|nin|nun|si|su|yu|yi)?(?!\w)"
)
CATALOG_COLOR_PATTERN = matcher(COLOR_TERMS)


@dataclass(frozen=True)
class QueryIntent:
    colors: tuple = ()
    excluded_colors: tuple = ()
    kinds: tuple = ()
    modifiers: tuple = ()
    remainder: str = ""
    unsupported: str = ""

    @property
    def only_color(self):
        return bool(self.colors) and not (self.kinds or self.modifiers or self.remainder)

    @property
    def plain(self):
        return "solid color" in self.modifiers

    @property
    def flat(self):
        return "flat heel" in self.modifiers

    @property
    def english_terms(self):
        return (*self.colors, *self.modifiers, *self.kinds)


def parse_query(text):
    normalized = fold(text)
    colors, excluded, kinds, modifiers = [], [], [], []
    remaining = list(text)
    for match in TOKEN_PATTERN.finditer(normalized):
        start, end = match.span()
        token = match.group()
        if token in COLOR_TERMS:
            negative = NEGATION.match(normalized, end)
            if negative:
                excluded.append(COLOR_TERMS[token])
                end = negative.end()
            else:
                colors.append(COLOR_TERMS[token])
        elif token in KIND_TERMS:
            kinds.append(KIND_TERMS[token])
            if token == "topuksuz ayakkabi":
                modifiers.append("flat heel")
        else:
            modifiers.append(MODIFIER_TERMS[token])
        remaining[start:end] = " " * (end - start)

    scope_text = normalized
    if kinds:
        scope_text = re.sub(r"\b(?:telefon\s+(?:cepli|cebi olan)|saat\s+desenli)\b", "", scope_text)
    outside = OUTSIDE_PATTERN.search(scope_text)
    for filler in re.finditer(FASHION_FILLER, fold("".join(remaining))):
        start, end = filler.span()
        remaining[start:end] = " " * (end - start)
    remainder = " ".join("".join(remaining).split()).strip(" ,.;!?")
    return QueryIntent(
        tuple(dict.fromkeys(colors)), tuple(dict.fromkeys(excluded)), tuple(dict.fromkeys(kinds)),
        tuple(dict.fromkeys(modifiers)), remainder, outside.group() if outside else "",
    )


def catalog_colors(label):
    return {COLOR_TERMS[match.group()] for match in CATALOG_COLOR_PATTERN.finditer(fold(label or ""))}
