"""Iki renk yontemini karsilastirir: FashionCLIP sifir-ornek ve piksel tablosu. Kor degerlendirme sayfalari uretir."""
import csv, json, os, random, sys, time
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from pathlib import Path
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageOps
from transformers import CLIPModel, CLIPProcessor
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
from color_check import CLASSES, STRICT_COLORS, is_dominant
from fashion_catalog import product_kind
from query_intent import catalog_colors
OUT = Path(__file__).resolve().parent / "cache"
rows = list(csv.DictReader(open(ROOT / "data/embeddings/fashionclip/catalog.csv")))
with np.load(ROOT / "data/color_table.npz") as data:
    table = dict(zip(data["paths"].tolist(), data["shares"].astype(np.float32) / 255))
vectors = torch.from_numpy(np.load(ROOT / "eval/type_recognition/cache/fc.npy"))
done = [i for i, r in enumerate(rows) if r["image_path"] in table]
NAMES = ["red", "yellow", "green", "blue", "purple", "orange", "black", "white", "gray", "brown", "beige", "pink", "burgundy", "navy blue"]
model = CLIPModel.from_pretrained("patrickjohncyh/fashion-clip").eval(); proc = CLIPProcessor.from_pretrained("patrickjohncyh/fashion-clip")
kinds = sorted({product_kind(rows[i]) or "clothing item" for i in done})
start = time.perf_counter(); text = {}
for kind in kinds:
    inputs = proc(text=[f"a photo of a {c} {kind}" for c in NAMES], return_tensors="pt", padding=True)
    with torch.inference_mode():
        out = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
        text[kind] = F.normalize(model.text_projection(out.pooler_output), dim=-1)
text_time = (time.perf_counter() - start) / len(kinds)
model_says, model_score = {}, {}
for kind in kinds:
    group = [i for i in done if (product_kind(rows[i]) or "clothing item") == kind]
    probability = torch.softmax(100 * vectors[group] @ text[kind].T, 1)
    for i, p in zip(group, probability):
        model_says[i] = NAMES[int(p.argmax())]; model_score[i] = p.numpy()
rng = random.Random(9); pool = []
for color in sorted(STRICT_COLORS):
    sources = {"etiket": [i for i in done if color in catalog_colors(rows[i]["color"])],
               "model": [i for i in done if model_says[i] == color],
               "piksel": [i for i in done if is_dominant(table[rows[i]["image_path"]], (color,))]}
    chosen = []
    for name, items in sources.items():
        for i in rng.sample(items, min(len(items), 16)):
            if i not in chosen:
                chosen.append(i)
    rng.shuffle(chosen)
    pool += [(color, i) for i in chosen]
    print(color, {k: len(v) for k, v in sources.items()}, "secilen", len(chosen))
json.dump({"pool": pool, "text_time": text_time, "done": len(done),
           "model": {str(i): model_says[i] for _, i in pool}}, open(OUT / "havuz.json", "w"))
for color in sorted(STRICT_COLORS):
    items = [i for c, i in pool if c == color]
    sheet = Image.new("RGB", (1600, ((len(items) + 7) // 8) * 225), "white"); draw = ImageDraw.Draw(sheet)
    for n, i in enumerate(items):
        x, y = n % 8 * 200, n // 8 * 225
        sheet.paste(ImageOps.contain(Image.open(ROOT / rows[i]["image_path"]).convert("RGB"), (196, 208)), (x + 2, y + 15))
        draw.text((x + 4, y + 2), f"{n} {product_kind(rows[i])}", fill="black")
    sheet.save(OUT / f"renk_{color}.png")
print("metin kodlama sn/tur", round(text_time, 3), "tabloda", len(done))
