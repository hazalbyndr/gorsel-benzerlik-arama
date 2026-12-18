"""Katalog gorsellerinin urun bolgesindeki renk paylarini bir kez cikarir (embedding uretmez).

Kullanim (src/ yolu ile): python build_color_table_piksel.py   [YARIM KALAN PIKSEL DENEYI, uygulamada kullanilmiyor]
Cikti: data/color_table.npz. Yarida kalirsa kaldigi yerden devam eder.
Giyimde bolge mevcut SegFormer bolutleme modelinden, ayakkabida arka plan maskesinden gelir.
"""
import csv
import os
import sys
import time

os.environ.setdefault("HF_HUB_OFFLINE", "1")
import cv2
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

from color_check_piksel import CLASSES, TABLE_PATH, color_fractions, region_mask
from color_similarity import color_sample, read_rgb
from fashion_catalog import product_kind
from model_config import SEARCH
from project_paths import catalog_image_path
from segment_clothes import MODEL_NAME, assign_parts

SIDE = 256
MIN_REGION = 0.005
INPUT_SIZE = 320  # 512 ile renk karari ayni cikti (200 gorsel), suresi yaridan az
BATCH = 8


def shares_to_bytes(shares):
    return np.round(shares * 255).astype(np.uint8)


class Images(Dataset):
    def __init__(self, rows, processor):
        self.rows, self.processor = rows, processor

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        row = self.rows[i]
        try:
            rgb = read_rgb(catalog_image_path(row["image_path"]))
        except OSError:
            return row, None, None
        scale = SIDE / max(rgb.shape[:2])
        small = cv2.resize(rgb, (round(rgb.shape[1] * scale), round(rgb.shape[0] * scale)), interpolation=cv2.INTER_AREA)
        if row["category"] == "shoes":
            mask = color_sample(small, retry_mask=True)[1]
            if mask is None:
                return row, None, None
            small = cv2.resize(small, (mask.shape[1], mask.shape[0]))
            return row, shares_to_bytes(color_fractions(small, mask)), None
        return row, small, self.processor(images=rgb, return_tensors="pt")["pixel_values"][0]


def save(done, complete=False):
    temporary = TABLE_PATH.with_suffix(".tmp.npz")
    np.savez_compressed(temporary, paths=np.array(list(done)), shares=np.stack(list(done.values())), classes=np.array(CLASSES), complete=complete)
    temporary.replace(TABLE_PATH)


def main():
    from transformers import SegformerForSemanticSegmentation, SegformerImageProcessor

    with open(SEARCH.catalog_path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    done = {}
    if TABLE_PATH.is_file():
        with np.load(TABLE_PATH) as data:
            done = dict(zip(data["paths"].tolist(), data["shares"]))
    rows = [row for row in rows if row["image_path"] not in done]
    limit = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--limit=")), None)
    rows = rows[:limit]
    device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    processor = SegformerImageProcessor.from_pretrained(MODEL_NAME)
    model = SegformerForSemanticSegmentation.from_pretrained(MODEL_NAME).eval().to(device)
    loader = DataLoader(Images(rows, processor), batch_size=BATCH, num_workers=4, collate_fn=list)
    start, count = time.time(), 0
    for batch in loader:
        clothing = [item for item in batch if item[2] is not None]
        for row, shares, pixels in batch:
            if pixels is None and shares is not None:
                done[row["image_path"]] = shares
        if clothing:
            with torch.inference_mode():
                pixels = torch.nn.functional.interpolate(
                    torch.stack([item[2] for item in clothing]), size=(INPUT_SIZE, INPUT_SIZE),
                    mode="bilinear", antialias=True)
                logits = model(pixel_values=pixels.to(device)).logits.cpu()
            for (row, small, _), logit in zip(clothing, logits):
                up = torch.nn.functional.interpolate(logit[None], size=small.shape[:2], mode="bilinear", align_corners=False)
                labels = up.argmax(1)[0].numpy()
                assign_parts(labels)
                mask = region_mask(labels, product_kind(row))
                eroded = cv2.erode(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
                if eroded.sum() > 0.5 * mask.sum():
                    mask = eroded
                if mask.mean() < MIN_REGION:
                    mask = np.zeros_like(mask)  # urun bolgesi bulunamadi: hicbir renk dogrulanmaz
                done[row["image_path"]] = shares_to_bytes(color_fractions(small, mask))
        count += len(batch)
        if count % 4000 < BATCH:
            print(f"{count}/{len(rows)}  {time.time() - start:.0f} sn", flush=True)
            save(done)
    save(done, complete=limit is None)
    print("bitti", len(done), f"{time.time() - start:.0f} sn")


if __name__ == "__main__":
    main()
