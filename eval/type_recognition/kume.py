"""Elle etiketlenecek ust giyim adaylarini secer ve karisik sirali sayfalar uretir."""
import json, random, re
from pathlib import Path
import pandas as pd
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "cache"
SOURCES = {"sweaters": 90, "sweatshirts": 75, "tees": 75, "cardigans": 40, "shirts": 40}

def product_id(item):
    return re.sub(r"_\d+_\d+_[a-z]+$", "", item)

catalog = pd.read_csv(ROOT / "data/embeddings/fashionclip/catalog.csv")
meta = pd.read_csv(ROOT / "data/metadata.csv")
item = dict(zip("data/images/" + meta.filename, meta.item_ID))
catalog["item"] = catalog.image_path.map(item)
front = catalog[catalog["item"].str.endswith("front", na=False)]
rng = random.Random(17)
picked, seen = [], set()
for source, count in SOURCES.items():
    rows = list(front[front.subcategory == source].itertuples())
    rng.shuffle(rows)
    taken = 0
    for row in rows:
        product = product_id(row.item)
        if product not in seen and taken < count:
            seen.add(product); taken += 1
            picked.append({"position": row.Index, "path": row.image_path, "product": product, "source": source})
rng.shuffle(picked)
(OUT / "adaylar.json").write_text(json.dumps(picked))
for page in range(0, len(picked), 40):
    sheet = Image.new("RGB", (1600, 1350), "white"); draw = ImageDraw.Draw(sheet)
    for offset, row in enumerate(picked[page:page + 40]):
        image = Image.open(ROOT / row["path"]).convert("RGB")
        image = image.crop((0, 0, image.width, int(image.height * 0.72)))  # ust govde
        x, y = offset % 8 * 200, offset // 8 * 270
        sheet.paste(ImageOps.contain(image, (196, 250)), (x + 2, y + 18))
        draw.text((x + 4, y + 4), str(page + offset), fill="black")
    sheet.save(OUT / f"sayfa_{page // 40}.png")
print(len(picked))
