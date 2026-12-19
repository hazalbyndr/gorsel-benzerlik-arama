"""sonuc.json -> otomatik olcutler + onceki/sonraki gorseller + elle yargi icin kor sayfalar."""
import json, random, statistics, sys, csv
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(H))
import region_color as rc
from fashion_catalog import product_kind
from sorgular import SORGULAR

from image_ranking import read_features
from product_comparison import compare_textures, compare_shapes
from project_paths import catalog_image_path
import cv2
cv2.setNumThreads(1)

def texture_similarity(query_path, results):
    """Kirpik ile sonuclarin doku (LBP/GLCM) ve siluet benzerligi; siralamadan bagimsiz olcut."""
    _, qt, qs = read_features(query_path, describe=True, include_texture=True, retry_mask=True)
    tex, sil = [], []
    for r in results:
        try:
            _, t, s = read_features(catalog_image_path(r["image_path"]), describe=True, include_texture=True, retry_mask=True)
        except Exception:
            continue
        m = compare_textures(qt, t)
        if m is not None: tex.append(m.score)
        c = compare_shapes(qs, s)
        if c is not None: sil.append(c)
    return (float(np.mean(tex)) if tex else float("nan"), float(np.mean(sil)) if sil else float("nan"))

sonuc = json.loads((H / "sonuc.json").read_text())
rows = list(csv.DictReader(open(ROOT / "data/embeddings/fashionclip/catalog.csv", encoding="utf-8")))
by_path = {r["image_path"]: r for r in rows}
index = {r["image_path"]: i for i, r in enumerate(rows)}
matrix = rc.aligned_probabilities(rows)
NAMES = {"once": "Mevcut", "score": "Renk uyumu", "full": "Renk uyumu + havuz"}

def folder_of(name): return [q for q in SORGULAR if q[0] == name][0][1].rsplit("_", 1)[0]
def rid_of(name): return [q for q in SORGULAR if q[0] == name][0][1].rsplit("_", 1)[1]

def type_ok(path, expected):
    r = by_path[path]; kind = product_kind(r)
    return kind in expected or ("shoes" in expected and r.get("category") == "shoes")

def metrics():
    out = {}
    for name, _, _, expected in SORGULAR:
        if name not in sonuc: continue
        for v, d in sonuc[name].items():
            res = d["results"]
            q = np.asarray(d["query_colors"]["probabilities"], np.float32) if d.get("query_colors") else None
            if q is None:  # mevcut varyant icin ayni kirpigin dagilimini score kosusundan al
                q = np.asarray(sonuc[name]["score"]["query_colors"]["probabilities"], np.float32)
            ag = [float(rc.agreement(q, matrix[index[r["image_path"]]][None])[0]) for r in res]
            out.setdefault(name, {})[v] = {
                "sayi": len(res), "tur_uyumu": sum(type_ok(r["image_path"], expected) for r in res),
                "renk_uyumu": float(np.mean(ag)) if ag else None, "farkli_aile": sum(a < rc.FAMILY_LIMIT for a in ag),
                "gorsel": float(np.mean([r["image_score"] for r in res])), "sekil": float(np.mean([r["shape_score"] for r in res if r.get("shape_score") is not None] or [np.nan])),
                "sure": d["total"], "arama_suresi": d["times"]["search"],
                "doku": texture_similarity(H / "cache" / folder_of(name) / f"crop_{rid_of(name)}.png", res)[0],
                "siluet": texture_similarity(H / "cache" / folder_of(name) / f"crop_{rid_of(name)}.png", res)[1],
            }
    return out

def thumb(path, w=150, h=180):
    im = Image.open(ROOT / path).convert("RGB"); return ImageOps.pad(im, (w, h), color=(247, 245, 243))

def row(draw_img, y, title, res, expected, w=150, h=180, mark=True):
    d = ImageDraw.Draw(draw_img); d.text((172, y + 2), title, fill="black")
    for k, r in enumerate(res[:10]):
        draw_img.paste(thumb(r["image_path"]), (170 + k * (w + 4), y + 16))
        if mark and not type_ok(r["image_path"], expected):
            d.rectangle((170 + k * (w + 4), y + 16, 170 + k * (w + 4) + w, y + 16 + h), outline="red", width=3)

def sheets(blind):
    rnd = random.Random(7); key = {}
    out_dir = H / "gorseller"; out_dir.mkdir(exist_ok=True)
    order = [q for q in SORGULAR if q[0] in sonuc and len(sonuc[q[0]]) == 3]
    groups = [order[i:i + (2 if blind else 1)] for i in range(0, len(order), 2 if blind else 1)]
    for gi, group in enumerate(groups):
        canvas = Image.new("RGB", (170 + 10 * 154, len(group) * (4 * 200 + 10)), "white"); y = 0
        for name, region, word, expected in group:
            folder, rid = region.rsplit("_", 1)
            src = Image.open(H / "cache" / folder / f"crop_{rid}.png").convert("RGB")
            canvas.paste(ImageOps.pad(src, (160, 190), color=(245, 245, 245)), (4, y + 20))
            ImageDraw.Draw(canvas).text((4, y + 2), f"{name} ({word})", fill="black")
            variants = ["once", "score", "full"]
            if blind: rnd.shuffle(variants); key[name] = variants[:]
            for vi, v in enumerate(variants):
                title = f"{'ABC'[vi]}" if blind else NAMES[v]
                row(canvas, y + vi * 200 + (0 if vi else 0), f"{title}" if blind else title, sonuc[name][v]["results"], expected, mark=not blind)
            y += 4 * 200 + 10
        canvas = canvas.crop((0, 0, canvas.width, y))
        canvas.save(out_dir / (f"kor_{gi}.png" if blind else f"{group[0][0]}.png"))
    if blind: (H / "kor_anahtar.json").write_text(json.dumps(key, indent=1))

if __name__ == "__main__":
    m = metrics(); (H / "metrikler.json").write_text(json.dumps(m, indent=1))
    for name, vs in m.items():
        print(name)
        for v, x in vs.items():
            print(f"  {v:6s} sayi={x['sayi']} tur={x['tur_uyumu']}/10 renk_uyumu={x['renk_uyumu']:.2f} farkli_aile={x['farkli_aile']} gorsel={x['gorsel']:.3f} sekil={x['sekil']:.3f} doku={x['doku']:.3f} siluet={x['siluet']:.3f} sure={x['sure']:.1f}s arama={x['arama_suresi']:.1f}s")
    sheets(blind=True); sheets(blind=False)
