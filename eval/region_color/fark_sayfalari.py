"""Adaylarin 'tam havuz' listesinden farkli urunlerini (cikanlar + eklenenler) kor numarali sayfalara dokar."""
import json, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
import sys; sys.path.insert(0, str(H))
from sorgular import SORGULAR
S = json.load(open(H / "sonuc.json"))
CFG = {"floor06": "liste_ana_floor_GIYBUL_REGION_FLOOR_MARGIN0.06.json", "balanced25": "liste_ana_balanced.json",
       "balanced40": "liste_ana_balanced_GIYBUL_REGION_BALANCED_IMAGE0.4.json",
       "floor06_bal30": "liste_ana_floor-balanced_GIYBUL_REGION_FLOOR_MARGIN0.06_GIYBUL_REGION_BALANCED_IMAGE0.3.json"}
L = {k: json.load(open(H / "cache" / v)) for k, v in CFG.items()}
ids = lambda res: [r["image_path"] for r in res]
rnd = random.Random(11); key = {}; rows = []
for name, region, word, _ in SORGULAR:
    lists = {"full": ids(S[name]["full"]["results"]), **{k: ids(v[name]) for k, v in L.items()}}
    common = set.intersection(*[set(x) for x in lists.values()])
    items = sorted(set().union(*[set(x) for x in lists.values()]) - common)
    rnd.shuffle(items)
    key[name] = {str(i + 1): {"path": p, "in": [k for k, x in lists.items() if p in x]} for i, p in enumerate(items)}
    rows.append((name, region, items))
(H / "fark_anahtar.json").write_text(json.dumps(key, indent=1, ensure_ascii=False))
(H / "gorseller_fark").mkdir(exist_ok=True)
W, Hh = 150, 180
def draw(chunk, idx):
    maxn = max(max(len(r[2]), 1) for r in chunk)
    canvas = Image.new("RGB", (170 + max(maxn, 1) * (W + 4), len(chunk) * (Hh + 40)), "white"); y = 0
    for name, region, items in chunk:
        folder, rid = region.rsplit("_", 1)
        src = Image.open(H / "cache" / folder / f"crop_{rid}.png").convert("RGB")
        canvas.paste(ImageOps.pad(src, (160, 190), color=(245, 245, 245)), (4, y + 20))
        d = ImageDraw.Draw(canvas); d.text((4, y + 2), f"{name}", fill="black")
        for k, p in enumerate(items):
            canvas.paste(ImageOps.pad(Image.open(ROOT / p).convert("RGB"), (W, Hh), color=(247, 245, 243)), (170 + k * (W + 4), y + 20))
            d.text((172 + k * (W + 4), y + 6), f"#{k + 1}", fill="red")
        y += Hh + 40
    canvas.crop((0, 0, canvas.width, y)).save(H / "gorseller_fark" / f"fark_{idx}.png")
for i in range(0, len(rows), 3): draw(rows[i:i + 3], i // 3)
print({n: len(i) for n, _, i in rows})
