"""SigLIP2 test sayfasi icin tiklayarak urun secme.

Ana uygulamadaki mantigin (app.py: segment_image, overlay_regions, region_at_click, crop_region) kopyasidir;
ayni SegFormer bolutlemesi ayri surecte calisir. Ana uygulamaya dokunmaz.
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageFilter
from scipy.ndimage import binary_fill_holes
from streamlit_image_coordinates import streamlit_image_coordinates

ROOT = Path(__file__).resolve().parent.parent
VIEW_WIDTH = 480
PALETTE = [(107, 71, 125), (214, 120, 160), (60, 120, 190), (230, 140, 60), (50, 160, 110), (200, 70, 70), (90, 90, 200)]


def segment_image(image_path):
    with TemporaryDirectory(prefix="giybul-siglip2-seg-") as folder:
        env = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "GIYBUL_QUERY_OUTPUT_DIR": folder}
        result = subprocess.run([sys.executable, str(ROOT / "src" / "segment_clothes.py"), str(image_path)],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, cwd=ROOT,
                                stdin=subprocess.DEVNULL)
        if result.returncode != 0:
            return None
        info = json.loads((Path(folder) / "segments.json").read_text(encoding="utf-8"))
        with Image.open(Path(folder) / "segment_labels.png") as labels:
            info["labels"] = np.array(labels)
    return info


def overlay_regions(image, info, selected):
    labels = info["labels"]
    base = np.array(image.resize((labels.shape[1], labels.shape[0]))).astype(np.float32)
    for region in info["regions"]:
        color = np.array(PALETTE[region["id"] % len(PALETTE)], dtype=np.float32)
        mask = labels == region["id"]
        alpha = 0.65 if region["id"] == selected else 0.3
        base[mask] = base[mask] * (1 - alpha) + color * alpha
    return Image.fromarray(base.astype(np.uint8))


def region_at_click(click, info):
    labels = info["labels"]
    x = min(labels.shape[1] - 1, int(click["x"] / click["width"] * labels.shape[1]))
    y = min(labels.shape[0] - 1, int(click["y"] / click["height"] * labels.shape[0]))
    return int(labels[y, x])


def clean_region_mask(mask):
    ys, xs = np.nonzero(mask)
    size = max(3, int(0.05 * max(xs.max() - xs.min(), ys.max() - ys.min())) | 1)
    closed = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((size, size), np.uint8))
    holes = (binary_fill_holes(closed) & ~closed.astype(bool)).astype(np.uint8)
    _, hole_ids, hole_stats, _ = cv2.connectedComponentsWithStats(holes)
    small = np.flatnonzero(hole_stats[:, cv2.CC_STAT_AREA] < 0.03 * mask.sum())
    closed[np.isin(hole_ids, small[small > 0])] = 1
    count, components, stats, _ = cv2.connectedComponentsWithStats(closed)
    keep = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] >= 0.1 * stats[1:, cv2.CC_STAT_AREA].max()]
    return np.isin(components, keep)


def crop_region(image, info, region_id):
    labels = info["labels"]
    ys, xs = np.nonzero(labels == region_id)
    scale_x, scale_y = image.width / labels.shape[1], image.height / labels.shape[0]
    pad_x, pad_y = 0.06 * (xs.max() - xs.min() + 1), 0.06 * (ys.max() - ys.min() + 1)
    box = (max(0, int((xs.min() - pad_x) * scale_x)), max(0, int((ys.min() - pad_y) * scale_y)),
           min(image.width, int((xs.max() + 1 + pad_x) * scale_x)), min(image.height, int((ys.max() + 1 + pad_y) * scale_y)))
    crop = image.crop(box)
    mask = Image.fromarray((clean_region_mask(labels == region_id) * 255).astype(np.uint8))
    mask = mask.resize(image.size, Image.Resampling.NEAREST).crop(box).filter(ImageFilter.MaxFilter(5))
    return Image.composite(crop, Image.new("RGB", crop.size, (245, 245, 245)), mask)


def product_selector(upload, key):
    """Yuklenen fotografta kullanici bir urune tiklar; secilen urunun kirpigini (PIL) dondurur, secilmediyse None."""
    from PIL import ImageOps

    image = ImageOps.exif_transpose(Image.open(upload)).convert("RGB")
    segments = st.session_state.setdefault("siglip2_segments", {})
    cache_key = f"{key}:{upload.name}:{upload.size}"
    if cache_key not in segments:
        with st.spinner("Fotoğraftaki ürünler algılanıyor..."):
            with TemporaryDirectory(prefix="giybul-siglip2-up-") as folder:
                path = Path(folder) / "photo.png"
                image.save(path)
                segments[cache_key] = segment_image(path)
    info = segments[cache_key]
    if info is None or not info["regions"]:
        st.info("Fotoğrafta seçilebilecek bir ürün algılanamadı. Tüm fotoğraf aranacak.")
        return None
    selected = st.session_state.get(f"siglip2_sel_{cache_key}")
    st.caption("Aramak istediğin ürünün üzerine tıkla. Renkli bölgeler algılanan ürünlerdir.")
    click = streamlit_image_coordinates(overlay_regions(image, info, selected), width=VIEW_WIDTH, key=f"siglip2_click_{cache_key}")
    if click:
        region = region_at_click(click, info)
        if region:
            selected = st.session_state[f"siglip2_sel_{cache_key}"] = region
    names = {r["id"]: r["name"] for r in info["regions"]}
    if selected not in names:
        st.info("Henüz ürün seçmedin. Seçmezsen tüm fotoğraf aranır.")
        return None
    crop = crop_region(image, info, selected)
    st.image(crop, caption=f"Aranacak ürün · {names[selected]}", width=200)
    return crop
