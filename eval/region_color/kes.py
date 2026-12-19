"""Uygulamadaki crop_region mantiginin kopyasi (app.py'yi import etmeden). Salt okunur analiz."""
import sys, json, subprocess, os
import numpy as np, cv2
from PIL import Image, ImageFilter, ImageOps
from scipy.ndimage import binary_fill_holes
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
src = str(ROOT / "src")
out = sys.argv[2]; os.makedirs(out, exist_ok=True)
env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": out, "HF_HUB_OFFLINE": "1"}
subprocess.run([sys.executable, f"{src}/segment_clothes.py", sys.argv[1]], check=True, env=env, cwd=str(ROOT))
info = json.load(open(f"{out}/segments.json")); labels = np.array(Image.open(f"{out}/segment_labels.png"))
print([(r["id"], r["name"], r["area"]) for r in info["regions"]])
def clean(mask):
    ys, xs = np.nonzero(mask)
    size = max(3, int(0.05 * max(xs.max() - xs.min(), ys.max() - ys.min())) | 1)
    closed = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((size, size), np.uint8))
    holes = (binary_fill_holes(closed) & ~closed.astype(bool)).astype(np.uint8)
    _, hid, hs, _ = cv2.connectedComponentsWithStats(holes)
    small = np.flatnonzero(hs[:, cv2.CC_STAT_AREA] < 0.03 * mask.sum())
    closed[np.isin(hid, small[small > 0])] = 1
    n, comp, st, _ = cv2.connectedComponentsWithStats(closed)
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 0.1 * st[1:, cv2.CC_STAT_AREA].max()]
    return np.isin(comp, keep)
image = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert("RGB")
for r in info["regions"]:
    rid = r["id"]; ys, xs = np.nonzero(labels == rid)
    sx, sy = image.width / labels.shape[1], image.height / labels.shape[0]
    px, py = 0.06 * (xs.max() - xs.min() + 1), 0.06 * (ys.max() - ys.min() + 1)
    box = (max(0,int((xs.min()-px)*sx)), max(0,int((ys.min()-py)*sy)), min(image.width,int((xs.max()+1+px)*sx)), min(image.height,int((ys.max()+1+py)*sy)))
    crop = image.crop(box)
    m = Image.fromarray((clean(labels == rid) * 255).astype(np.uint8)).resize(image.size, Image.Resampling.NEAREST).crop(box).filter(ImageFilter.MaxFilter(5))
    comp = Image.composite(crop, Image.new("RGB", crop.size, (245,245,245)), m)
    comp.save(f"{out}/crop_{rid}.png"); crop.save(f"{out}/rect_{rid}.png")
    print(rid, r["name"], "kutu", box, "kirpik boyut", comp.size)
