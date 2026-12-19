"""Katalog urun turu yanlis olunca renk karari degisiyor mu? (241 elle etiketli ust giyim)"""
import os, sys, json
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from pathlib import Path
import numpy as np, torch, torch.nn.functional as F
from transformers import CLIPModel, CLIPProcessor
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "eval/type_recognition"))
from color_check import COLORS, PROMPT_NAMES, STRICT_COLORS, TEMPERATURE
from ortak import load, test_set
from PIL import Image, ImageDraw, ImageOps
catalog = load(); tests = [t for t in test_set(catalog) if t[2] == "el"]
vectors = torch.from_numpy(np.load(ROOT / "eval/type_recognition/cache/fc.npy"))
model = CLIPModel.from_pretrained("patrickjohncyh/fashion-clip").eval(); proc = CLIPProcessor.from_pretrained("patrickjohncyh/fashion-clip")
cache = {}
def text(kind):
    if kind not in cache:
        inputs = proc(text=[f"a photo of a {PROMPT_NAMES.get(c, c)} {kind}" for c in COLORS], return_tensors="pt", padding=True)
        with torch.inference_mode():
            out = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
            cache[kind] = F.normalize(model.text_projection(out.pooler_output), dim=-1)
    return cache[kind]
def decide(i, kind):
    p = torch.softmax(TEMPERATURE * vectors[i] @ text(kind).T, 0).numpy()
    return int(p.argmax()), float(p.max())
agree = {"gercek": [], "tursuz": []}; wrong_kind = []; flips = []
for position, truth, _ in tests:
    catalog_kind = catalog.kind.iat[position] or "clothing item"
    a = decide(position, catalog_kind); b = decide(position, truth); c = decide(position, "clothing item")
    mismatch = catalog_kind != truth
    wrong_kind.append(mismatch)
    agree["gercek"].append(a[0] == b[0]); agree["tursuz"].append(a[0] == c[0])
    if a[0] != b[0]:
        flips.append((position, catalog_kind, truth, COLORS[a[0]], COLORS[b[0]]))
wrong = np.array(wrong_kind)
for key, values in agree.items():
    v = np.array(values)
    print(f"katalog turu ile {key} cumle: renk karari ayni  tumu {v.mean():.2f} | katalog turu dogruysa {v[~wrong].mean():.2f} ({(~wrong).sum()}) | yanlissa {v[wrong].mean():.2f} ({wrong.sum()})")
print("katalog turu yanlis ve renk karari degisen:", len(flips), "gorsel")
json.dump(flips, open(Path(__file__).parent / "cache/tur_hatasi_degisenler.json", "w"))
sheet = Image.new("RGB", (1600, ((len(flips) + 7) // 8) * 225), "white"); d = ImageDraw.Draw(sheet)
for n, (position, ck, tk, ca, cb) in enumerate(flips[:48]):
    x, y = n % 8 * 200, n // 8 * 225
    sheet.paste(ImageOps.contain(Image.open(ROOT / catalog.image_path.iat[position]).convert("RGB"), (196, 208)), (x + 2, y + 15))
    d.text((x + 4, y + 2), f"{n} {ck[:6]}>{ca} | {tk[:6]}>{cb}", fill="black")
sheet.save(Path(__file__).parent / "cache/tur_hatasi_degisenler.png")
