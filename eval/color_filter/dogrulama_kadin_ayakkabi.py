"""Kadin giyim ve ayakkabida FashionCLIP renk kararini 12 renk icin kor degerlendirmeye hazirlar."""
import csv, json, random, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
ROOT = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from color_check import COLORS, load_table
from fashion_catalog import product_kind
rows = list(csv.DictReader(open(ROOT / "data/embeddings/fashionclip/catalog.csv")))
meta = {"data/images/" + r["filename"]: r["item_ID"] for r in csv.DictReader(open(ROOT / "data/metadata.csv"))}
table = load_table()
domains = {"kadin": [i for i, r in enumerate(rows) if r["category"] == "clothing" and r["gender"] == "women" and meta.get(r["image_path"], "").endswith("front")],
           "ayakkabi": [i for i, r in enumerate(rows) if r["category"] == "shoes"]}
rng = random.Random(21); pool = []
TEST = ["black", "white", "beige", "cream", "burgundy", "pink", "red", "yellow", "green", "blue", "purple", "orange"]
for color in TEST:
    c = COLORS.index(color); items = []
    for domain, ids in domains.items():
        probs = np.stack([table[rows[i]["image_path"]] for i in ids])
        order = np.argsort(-probs, 1)
        positive = [ids[k] for k in np.flatnonzero((order[:, 0] == c) & (probs[:, c] >= 0.5))]
        near = [ids[k] for k in np.flatnonzero(order[:, 1] == c)]
        picked = [(i, "evet") for i in rng.sample(positive, min(8, len(positive)))] + [(i, "yakin") for i in rng.sample(near, min(3, len(near)))]
        items += [(color, domain, i, group) for i, group in picked]
        print(color, domain, "tabloda evet", len(positive), "ikinci sirada", len(near))
    rng.shuffle(items); pool += items
json.dump(pool, open(H / "cache/havuz_kadin_ayakkabi.json", "w"))
for s in range(6):
    chunk = [p for p in pool if p[0] in TEST[s * 2:s * 2 + 2]]
    sheet = Image.new("RGB", (1600, ((len(chunk) + 7) // 8) * 225), "white"); d = ImageDraw.Draw(sheet)
    for n, (color, domain, i, _) in enumerate(chunk):
        x, y = n % 8 * 200, n // 8 * 225
        sheet.paste(ImageOps.contain(Image.open(ROOT / rows[i]["image_path"]).convert("RGB"), (196, 208)), (x + 2, y + 15))
        d.text((x + 4, y + 2), f"{n} {color} {domain[:3]} {product_kind(rows[i])}", fill="black")
    sheet.save(H / f"cache/kadin_ayakkabi_{s}.png")
