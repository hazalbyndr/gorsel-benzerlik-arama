import cv2
import numpy as np
from PIL import Image


def extract_color_histogram(image_path):
    with Image.open(image_path) as image:
        image = np.array(image.convert("RGB"))

    height, width = image.shape[:2]

    # Merkezi bölgeyi seç
    x1 = int(width * 0.30)
    x2 = max(x1 + 1, int(width * 0.70))
    y1 = int(height * 0.30)
    y2 = max(y1 + 1, int(height * 0.65))

    image = image[y1:y2, x1:x2]
    image = cv2.resize(image, (128, 128))

    # RGB değerlerini normalize et
    image = image.astype(np.float32) / 255.0

    # CIELAB renk uzayına dönüştür
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)

    pixels = lab.reshape(-1, 3)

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