"""Önce/sonra sayfaları (gorseller/) ve aşama bilgisi gizli renk puanlama sayfaları.

    .venv/bin/python eval/results/color_stages/sayfalar.py <puanlama_klasörü>
"""
import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
FONT = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 15)
LABEL = {"baslangic": "Başlangıç", "A": "A: sözlük", "AB": "A+B", "ABC": "A+B+C (%50)"}
queries = json.loads((OUT / "sorgular.json").read_text(encoding="utf-8"))
found = json.loads((OUT / "sonuclar.json").read_text(encoding="utf-8"))


def tile(path, size=(130, 170)):
    with Image.open(ROOT / path) as image:
        return ImageOps.pad(image.convert("RGB"), size, color="white")


(OUT / "gorseller").mkdir(exist_ok=True)
for q in queries:
    stages = ["baslangic", "A", "AB"] + (["ABC"] if q["mode"] == "hybrid" else [])
    top = 200 if "image" in q else 34  # kaynak görsel başlığın altında ayrı satırda
    page = Image.new("RGB", (150 + 10 * 134, top + len(stages) * 176), "white")
    draw = ImageDraw.Draw(page)
    title = {"text": "Metin", "hybrid": "Görsel + metin", "image": "Görsel"}[q["mode"]]
    draw.text((8, 8), f"{q['id']} · {title}" + (f" · “{q['text']}”" if q["text"] else ""), fill="black", font=FONT)
    if "image" in q:
        page.paste(tile(q["image"], (115, 155)), (150, 34))
        draw.text((8, 100), "Kaynak görsel", fill="black", font=FONT)
    for row, stage in enumerate(stages):
        y = top + row * 176
        draw.text((8, y + 75), LABEL[stage], fill="black", font=FONT)
        for i, path in enumerate(found[q["id"]][stage]["results"]):
            page.paste(tile(path), (150 + i * 134, y))
    page.save(OUT / "gorseller" / f"{q['id']}.jpg", quality=85)

judge = Path(sys.argv[1])
judge.mkdir(parents=True, exist_ok=True)
rng = random.Random(21)
keys, rows = {}, []
for q in queries:
    if q["mode"] == "image":
        continue
    unique = sorted({p for stage in found[q["id"]].values() for p in stage["results"]})
    rng.shuffle(unique)
    keys[q["id"]] = unique
    for start in range(0, len(unique), 12):
        rows.append((q, start, unique[start:start + 12]))
for number, at in enumerate(range(0, len(rows), 6)):
    page = Image.new("RGB", (120 + 12 * 122, 6 * 186), "white")
    draw = ImageDraw.Draw(page)
    for r, (q, start, paths) in enumerate(rows[at:at + 6]):
        draw.text((6, r * 186 + 60), f"{q['id']}\n{q['text']}", fill="black", font=FONT)
        for i, path in enumerate(paths):
            page.paste(tile(path, (118, 164)), (120 + i * 122, r * 186))
            draw.text((120 + i * 122 + 50, r * 186 + 166), str(start + i), fill="black", font=FONT)
    page.save(judge / f"p{number:02}.jpg", quality=88)
(judge / "anahtar.json").write_text(json.dumps(keys), encoding="utf-8")
print("puanlanacak benzersiz sonuç:", sum(map(len, keys.values())), "sayfa:", len(range(0, len(rows), 6)))
