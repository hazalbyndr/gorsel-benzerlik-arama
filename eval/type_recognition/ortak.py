"""Deney icin ortak tanimlar: sinif listesi, urun kimligi, test kumesi, aciklamadan temiz etiket."""
import json, random, re, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = HERE / "cache"
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(HERE))
from fashion_catalog import product_kind
from etiketler import LABEL

UPPER = ["sweater", "cardigan", "sweatshirt", "t-shirt", "shirt"]
OTHER = ["jacket", "trousers", "dress", "skirt", "shorts", "jumpsuit", "leggings",
         "sneakers", "boots", "sandals", "flats", "heels", "loafers"]
KINDS = UPPER + OTHER
SHOES = {"sneakers", "boots", "sandals", "flats", "heels", "loafers", "shoes"}

def merge(kind):
    return "shirt" if kind == "blouse" else kind

# Gercek fotograflar: data/queries icindeki yuklemeler, el etiketiyle (ayni fotografin kopyalari alinmadi).
REAL = {
    "223dad0ebc38": "sweater", "52941c048c96": "sweater", "80b5f9960f3f:r3": "sweater", "ae41729e9528:r3": "sweater",
    "a68247661": "sweater", "2f6dec657153": "sweater", "093c38e3443a": "sweater", "4288a5ad9f30": "sweater",
    "0f08bae4ea9c": "sweater",
    "4cda3a4cc296": "shirt", "5a83c201b32a:r1": "shirt", "e74b9fc0754b:full": "shirt", "13aa09fe8407": "shirt",
    "fe84e42b7420:base": "jacket", "7abc91c62c78:r1": "jacket", "127520bb9502": "jacket", "b3701bf0b614": "jacket",
    "862585fecead:r8": "trousers", "d76850a3ad0a": "trousers", "f8e6fc077036": "trousers", "5486f9faf1ba:r3": "trousers",
    "983129ac1194": "dress",
    "01429aaa6213": "sneakers", "cf027c9b641f": "sneakers", "3e074cad920f": "sneakers", "6ab6ed1c1250": "sneakers",
    "175f89038892": "sneakers", "1918f6669061": "sneakers", "test.jpg": "boots", "67c37d41ca5b": "shoes",
}

def real_files():
    found = {}
    for key, kind in REAL.items():
        if key == "test.jpg":
            found[key] = (ROOT / "data/queries/test.jpg", kind); continue
        prefix, _, part = key.partition(":")
        names = sorted((ROOT / "data/queries").glob(prefix + "*.png"))
        if part == "base":
            names = [p for p in names if "_" not in p.stem]
        elif part:
            names = [p for p in names if p.stem.endswith("_" + part)]
        if not names:
            raise FileNotFoundError(key)
        found[key] = (names[0], kind)
    return found

def clean_label(subcategory, description, current):
    """DeepFashion ust giyim etiketini urun aciklamasindaki ilk urun adiyla duzeltir."""
    if subcategory not in {"sweaters", "sweatshirts", "cardigans", "tees", "graphic", "shirts"}:
        return current
    words = {"cardigan": r"cardigan", "sweatshirt": r"hoodie|sweatshirt|french terry|fleece",
             "shirt": r"button[- ](?:down|up|front)|collared shirt|dress shirt|woven shirt|flannel",
             "sweater": r"sweater|knit pullover|turtleneck",
             "t-shirt": r"\btee\b|t-shirt|\btank\b|\bcami\b|\bpolo\b"}
    first = {kind: match.start() for kind, pattern in words.items()
             if (match := re.search(pattern, description, re.I))}
    return min(first, key=first.get) if first else current

def load():
    catalog = pd.read_csv(ROOT / "data/embeddings/fashionclip/catalog.csv")
    meta = pd.read_csv(ROOT / "data/metadata.csv")
    item = dict(zip("data/images/" + meta.filename, meta.item_ID))
    records = catalog.to_dict("records")
    products, labels, cleaned, front = [], [], [], []
    for row in records:
        row = {k: ("" if isinstance(v, float) and v != v else v) for k, v in row.items()}
        name = item.get(row["image_path"])
        products.append(re.sub(r"_\d+_\d+_[a-z]+$", "", name) if name
                        else re.sub(r"\.\d+\.jpg$", "", row["image_path"]))
        front.append(name.endswith("front") if name else True)
        kind = merge(product_kind(row))
        labels.append(kind)
        cleaned.append(clean_label(row.get("subcategory", ""), str(row.get("description", "")), kind))
    catalog["product"] = products; catalog["kind"] = labels; catalog["clean"] = cleaned; catalog["front"] = front
    return catalog

def test_set(catalog):
    """Ust giyim: el etiketli 241 gorsel. Diger turler: katalog etiketiyle, tur basina 60 urun."""
    adaylar = json.loads((CACHE / "adaylar.json").read_text())
    rows = [(adaylar[i]["position"], kind, "el") for i, kind in sorted(LABEL.items())]
    rng = random.Random(5)
    used = {catalog["product"].iat[r[0]] for r in rows}
    for kind in OTHER:
        positions = catalog.index[(catalog.kind == kind) & catalog.front].tolist()
        rng.shuffle(positions)
        count = 0
        for position in positions:
            product = catalog["product"].iat[position]
            if product not in used and count < 60:
                used.add(product); count += 1
                rows.append((position, kind, "katalog"))
    return rows
