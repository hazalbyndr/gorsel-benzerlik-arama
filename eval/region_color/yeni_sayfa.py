"""YENI (ayar disi) 7 sorgunun once/full/floor06 ilk 10 listelerini kor sirali sayfalara dokar."""
import json, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
import sys; sys.path.insert(0, str(H))
from sorgular import YENI
F = {"once": "liste_yeni_once.json", "full": "liste_yeni_full.json", "floor06": "liste_yeni_floor_GIYBUL_REGION_FLOOR_MARGIN0.06.json"}
L = {k: json.load(open(H / "cache" / v)) for k, v in F.items()}
ids = lambda r: [x["image_path"] for x in r]
rnd = random.Random(5); key = {}; rows = []
for name, region, word, _ in YENI:
    lists = {k: ids(v[name]) for k, v in L.items()}
    items = sorted(set().union(*map(set, lists.values()))); rnd.shuffle(items)
    key[name] = {str(i+1): {"path": p, "in": [k for k, x in lists.items() if p in x]} for i, p in enumerate(items)}
    rows.append((name, region, items))
(H / "yeni_anahtar.json").write_text(json.dumps(key, indent=1))
(H / "gorseller_yeni").mkdir(exist_ok=True)
W, Hh = 120, 150
for idx, (name, region, items) in enumerate(rows):
    cols = 12; nr = (len(items) + cols - 1) // cols
    c = Image.new("RGB", (170 + cols*(W+4), max(nr*(Hh+16), 200)), "white"); d = ImageDraw.Draw(c)
    folder, rid = region.rsplit("_", 1)
    c.paste(ImageOps.pad(Image.open(H/"cache"/folder/f"crop_{rid}.png").convert("RGB"), (160,190), color=(245,245,245)), (4,4))
    d.text((4,196), name, fill="black")
    for k, p in enumerate(items):
        x = 170 + (k % cols)*(W+4); y = (k//cols)*(Hh+16)
        c.paste(ImageOps.pad(Image.open(ROOT/p).convert("RGB"), (W,Hh), color=(247,245,243)), (x, y+14))
        d.text((x+2, y+1), f"#{k+1}", fill="red")
    c.save(H/"gorseller_yeni"/f"yeni_{idx}.png"); print(idx, name, len(items))
