"""Test/egitim gorsellerini boluter; el yapimi ozellikler ve kirpik gorsel vektorleri uretir."""
import os, random, sys, time, pickle
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import cv2, numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageOps
from transformers import CLIPModel, CLIPProcessor, SegformerForSemanticSegmentation, SegformerImageProcessor
from ortak import *
from segment_clothes import CLASS_TO_REGION, assign_parts, MAX_SIDE, MODEL_NAME

DEVICE = "mps"
UPPER_CLASSES = [1, 2, 3, 4, 5, 6, 10]
PARTS = [28, 29, 30, 31, 32, 33, 34, 36]

def handcrafted(rgb, raw, mask):
    """Kol uzunlugu, yaka, siluet ve doku olculeri."""
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    h, w = y1 - y0, x1 - x0
    area = mask.sum()
    out = [float((raw[mask] == c).sum() / area) for c in PARTS]
    ycc = cv2.cvtColor(rgb, cv2.COLOR_RGB2YCrCb)
    skin = (ycc[..., 1] > 135) & (ycc[..., 1] < 175) & (ycc[..., 2] > 80) & (ycc[..., 2] < 128) & ~mask
    sleeve = raw == 32
    sleeve &= np.pad(mask[y0:y1, x0:x1], ((y0, mask.shape[0] - y1), (x0, mask.shape[1] - x1)))
    out += [float((np.nonzero(sleeve)[0].max() - y0) / h) if sleeve.any() else 0.0]
    pad = int(0.15 * w)
    for lo, hi in ((0.2, 0.5), (0.5, 0.8), (0.8, 1.1)):
        band = skin[int(y0 + lo * h):int(y0 + hi * h), max(0, x0 - pad):x1 + pad]
        out.append(float(band.mean()) if band.size else 0.0)
    # yaka: ust bolgenin ortasinda ten orani ve ust konturun cukurlugu
    top = skin[y0:y0 + max(1, h // 5), x0 + w // 3:x1 - w // 3]
    out.append(float(top.mean()) if top.size else 0.0)
    m = cv2.resize(mask[y0:y1, x0:x1].astype(np.uint8), (64, 64), interpolation=cv2.INTER_NEAREST)
    contour = np.where(m.any(axis=0), m.argmax(axis=0), 63) / 64
    out += [float(contour[24:40].mean() - contour[12:24].mean()), float(contour[24:40].mean() - contour[40:52].mean())]
    out += [float(np.log(h / w)), float(area / (h * w))]
    out += [float(m[int(k * 8):int(k * 8) + 8].mean()) for k in range(8)]
    hu = cv2.HuMoments(cv2.moments(m, True)).ravel()
    out += [float(-np.sign(v) * np.log10(abs(v) + 1e-12)) for v in hu[:4]]
    gray = cv2.resize(cv2.cvtColor(rgb[y0:y1, x0:x1], cv2.COLOR_RGB2GRAY), (256, 256)).astype(np.float32)
    inner = cv2.erode(cv2.resize(m, (256, 256), interpolation=cv2.INTER_NEAREST), np.ones((7, 7))).astype(bool)
    if inner.sum() < 200:
        inner = np.ones((256, 256), bool)
    code = np.zeros((256, 256), np.int32); bits = []
    for dy, dx in ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)):
        bits.append((np.roll(np.roll(gray, dy, 0), dx, 1) >= gray + 2).astype(np.int32))
    bits = np.stack(bits); changes = np.abs(bits - np.roll(bits, 1, 0)).sum(0)
    code = np.where(changes <= 2, bits.sum(0), 9)
    out += (np.bincount(code[inner], minlength=10) / inner.sum()).tolist()
    gx, gy = cv2.Sobel(gray, cv2.CV_32F, 1, 0), cv2.Sobel(gray, cv2.CV_32F, 0, 1)
    mag, ang = cv2.cartToPolar(gx, gy)
    hist = np.histogram(ang[inner] % np.pi, bins=8, range=(0, np.pi), weights=mag[inner])[0]
    out += (hist / (hist.sum() + 1e-6)).tolist() + [float(mag[inner].mean() / 100)]
    norm = (gray - gray[inner].mean()) / (gray[inner].std() + 1e-6)
    for lam in (4, 10):
        for theta in (0, np.pi / 4, np.pi / 2, 3 * np.pi / 4):
            kernel = cv2.getGaborKernel((15, 15), lam / 2, theta, lam, 0.6, 0, cv2.CV_32F)
            kernel -= kernel.mean()
            out.append(float(np.abs(cv2.filter2D(norm, cv2.CV_32F, kernel))[inner].mean() / np.abs(kernel).sum()))
    return out

def main():
    catalog = load()
    tests = test_set(catalog)
    test_products = {catalog["product"].iat[p] for p, _, _ in tests}
    rng = random.Random(11); train = []
    for kind in UPPER:
        pool = [i for i in catalog.index[(catalog.clean == kind) & catalog.front] if catalog["product"].iat[i] not in test_products]
        rng.shuffle(pool); train += pool[:220]
    real = real_files()
    jobs = [("test", p, ROOT / catalog.image_path.iat[p]) for p, _, _ in tests]
    jobs += [("real", k, path) for k, (path, _) in real.items()]
    jobs += [("train", int(p), ROOT / catalog.image_path.iat[p]) for p in train]
    seg_p = SegformerImageProcessor.from_pretrained(MODEL_NAME)
    seg = SegformerForSemanticSegmentation.from_pretrained(MODEL_NAME).eval().to(DEVICE)
    encoders = {}
    for name, repo in (("clip", "openai/clip-vit-base-patch32"), ("fc", "patrickjohncyh/fashion-clip")):
        encoders[name] = (CLIPModel.from_pretrained(repo).eval(), CLIPProcessor.from_pretrained(repo))
    def embed(name, image):
        model, proc = encoders[name]
        with torch.inference_mode():
            pooled = model.vision_model(**proc(images=image, return_tensors="pt")).pooler_output
            return F.normalize(model.visual_projection(pooled), dim=-1)[0].numpy()
    result = {}
    for count, (split, key, path) in enumerate(jobs):
        image = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        scale = min(1, MAX_SIDE / max(image.size))
        if scale < 1:
            image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
        start = time.perf_counter()
        with torch.inference_mode():
            logits = seg(**seg_p(images=image, return_tensors="pt").to(DEVICE)).logits
            logits = F.interpolate(logits, size=(image.height, image.width), mode="bilinear", align_corners=False)
            raw = logits.argmax(1)[0].cpu().numpy()
        seg_time = time.perf_counter() - start
        classes = raw.copy(); assign_parts(classes)
        areas = {c: float((classes == c).mean()) for c in CLASS_TO_REGION}
        upper = sum(areas[c] for c in UPPER_CLASSES)
        best = max(areas, key=areas.get)
        chosen = UPPER_CLASSES if upper >= 0.05 else [best]
        mask = np.isin(classes, chosen) if areas[best] > 0 else np.ones(classes.shape, bool)
        rgb = np.array(image)
        start = time.perf_counter()
        features = handcrafted(rgb, raw, mask)
        feature_time = time.perf_counter() - start
        total = max(upper, 1e-9)
        shares = [areas[c] / total if upper else 0.0 for c in UPPER_CLASSES]
        record = {"seg_best": best if areas[best] >= 0.02 else 0, "shares": shares, "upper": upper,
                  "areas": areas, "features": features, "seg_time": seg_time, "feature_time": feature_time}
        if split != "train":
            # kirpik: en buyuk giysi bolgesi beyaz zeminde
            region = classes == best if areas[best] >= 0.02 else np.ones(classes.shape, bool)
            white = np.where(region[..., None], rgb, 255).astype(np.uint8)
            ys, xs = np.nonzero(region)
            crop = Image.fromarray(white[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
            record["crop_fc"] = embed("fc", crop); record["crop_clip"] = embed("clip", crop)
        if split == "real":
            record["fc"] = embed("fc", image); record["clip"] = embed("clip", image)
        result[(split, key)] = record
        if count % 200 == 0:
            print(count, "/", len(jobs), flush=True)
    (CACHE / "cikti.pkl").write_bytes(pickle.dumps(result))
    print("bitti", len(result))

if __name__ == "__main__":
    main()
