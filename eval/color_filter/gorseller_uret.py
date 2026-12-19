"""Onceki/sonraki sonuclari kor (A/B karisik) karsilastirma sayfalari olarak kaydeder."""
import json, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
ROOT = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(ROOT / "src"))
from project_paths import catalog_image_path
once, sonra = (json.load(open(H / f"{m}.json")) for m in ("once", "sonra"))
COLOR = {"kırmızı", "sarı", "mavi", "yeşil", "mor", "turuncu", "kırmızı ceket"}
queries = [i for i, q in enumerate(once) if q["text"] in COLOR]
rng = random.Random(4); key = {}
for page in range(0, len(queries), 3):
    chunk = queries[page:page + 3]
    sheet = Image.new("RGB", (1560, len(chunk) * 2 * 215 + 10), "white"); d = ImageDraw.Draw(sheet)
    for q, number in enumerate(chunk):
        order = [("once", once[number]), ("sonra", sonra[number])]; rng.shuffle(order)
        key[number] = [name for name, _ in order]
        for r, (name, item) in enumerate(order):
            y = (q * 2 + r) * 215
            d.text((4, y + 2), f"#{number} {item['image']} + {item['text']} | {'AB'[r]}", fill="black")
            for c, result in enumerate(item["results"][:10]):
                sheet.paste(ImageOps.contain(Image.open(catalog_image_path(result["image_path"])).convert("RGB"), (150, 196)), (c * 155, y + 16))
    sheet.save(H / f"gorseller/kor_{page // 3}.png")
json.dump(key, open(H / "cache/kor_anahtar.json", "w"))
print(len(queries), "sorgu,", (len(queries) + 2) // 3, "sayfa")
