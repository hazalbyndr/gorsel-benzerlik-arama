import cv2
import numpy as np
from PIL import Image, ImageOps

from product_segmentation import MASK_MAX_SIDE, product_mask


def read_rgb(image_path):
    with Image.open(image_path) as image:
        return np.asarray(ImageOps.exif_transpose(image).convert("RGB"))


def extract_color_histogram(image_path):
    rgb = read_rgb(image_path)
    sample, mask = color_sample(rgb)
    return color_histogram(rgb, sample, mask)


def color_sample(rgb, *, retry_mask=False):
    height, width = rgb.shape[:2]
    scale = min(1, MASK_MAX_SIDE / max(height, width))
    sample = cv2.resize(
        rgb, (max(1, round(width * scale)), max(1, round(height * scale))),
        interpolation=cv2.INTER_AREA,
    )
    return sample, product_mask(sample, retry=retry_mask)


def color_histogram(rgb, sample, mask):
    # A full-body photo can contain several garments. Keep the established
    # central focus when the product fills that area, but suppress background
    # wherever the central crop is only partially covered by the mask.
    if mask is None or central_crop(mask).mean() >= 0.97:
        pixels = central_lab_pixels(rgb)
    else:
        # Erode the boundary to limit mixed product/background pixels.
        interior = cv2.erode(mask.astype(np.uint8), np.ones((3, 3), dtype=np.uint8)).astype(bool)
        color_mask = interior if interior.sum() >= 0.5 * mask.sum() else mask
        central_mask = central_crop(color_mask)
        lab = cv2.cvtColor(sample.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
        pixels = central_crop(lab)[central_mask] if central_mask.mean() >= 0.65 else lab[color_mask]

    # K-Means ayarları
    criteria = (
        cv2.TERM_CRITERIA_EPS +
        cv2.TERM_CRITERIA_MAX_ITER,
        50,
        0.1
    )

    cv2.setRNGSeed(42)

    # En baskın 3 renk kümesini bul
    _, labels, centers = cv2.kmeans(
        pixels,
        3,
        None,
        criteria,
        5,
        cv2.KMEANS_PP_CENTERS
    )

    # Renklerin görüntüdeki oranlarını hesapla
    counts = np.bincount(
        labels.flatten(),
        minlength=3
    )

    weights = counts / counts.sum()

    return centers, weights


def central_crop(image):
    height, width = image.shape[:2]
    x1 = int(width * 0.30)
    x2 = max(x1 + 1, int(width * 0.70))
    y1 = int(height * 0.30)
    y2 = max(y1 + 1, int(height * 0.65))
    return image[y1:y2, x1:x2]


def central_lab_pixels(rgb):
    crop = cv2.resize(central_crop(rgb), (128, 128))
    return cv2.cvtColor(crop.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB).reshape(-1, 3)


def calculate_color_similarity(hist1, hist2):
    colors1, weights1 = hist1
    colors2, weights2 = hist2

    # Renkler arasındaki mesafeler
    distances = np.linalg.norm(
        colors1[:, None, :] - colors2[None, :, :],
        axis=2
    )

    # Her rengin karşı taraftaki en yakın rengini bul
    distance1 = np.sum(
        np.min(distances, axis=1) * weights1
    )

    distance2 = np.sum(
        np.min(distances, axis=0) * weights2
    )

    average_distance = (distance1 + distance2) / 2

    # Mesafeyi benzerlik skoruna dönüştür
    similarity = np.exp(-average_distance / 25.0)

    return float(similarity)