from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image, ImageOps

from product_segmentation import product_mask


TEXTURE_SIZE = 128
SILHOUETTE_SIZE = 64
GRAY_LEVELS = 16
MIN_TEXTURE_PIXELS = 48
NEIGHBORS = ((0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1))


@dataclass(frozen=True)
class TextureFeatures:
    lbp: np.ndarray
    glcm: np.ndarray


@dataclass(frozen=True)
class ShapeFeatures:
    silhouette: np.ndarray
    aspect_ratio: float


@dataclass(frozen=True)
class TextureSimilarity:
    lbp: float
    glcm: float

    @property
    def score(self):
        return (self.lbp + self.glcm) / 2


def analyze_product(image):
    """Produce texture and silhouette descriptors from the same product mask."""
    image = ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((512, 512))
    rgb = np.asarray(image)
    return describe_product(rgb, product_mask(rgb))


def describe_product(rgb, mask, *, include_texture=True):
    if mask is None:
        return None, None

    height, width = rgb.shape[:2]
    scale = min(1, 512 / max(height, width))
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    if size != (width, height):
        rgb = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
    mask = mask.astype(np.uint8)
    if mask.shape != rgb.shape[:2]:
        mask = cv2.resize(mask, size, interpolation=cv2.INTER_NEAREST)
    if not mask.any():
        return None, None

    x, y, width, height = cv2.boundingRect(mask)
    crop = (slice(y, y + height), slice(x, x + width))
    product = mask[crop].astype(bool)
    silhouette = cv2.resize(
        product.astype(np.float32), (SILHOUETTE_SIZE, SILHOUETTE_SIZE),
        interpolation=cv2.INTER_AREA,
    ) >= 0.5
    shape = ShapeFeatures(silhouette, width / height) if silhouette.any() else None
    if not include_texture:
        return None, shape

    gray = cv2.cvtColor(rgb[crop], cv2.COLOR_RGB2GRAY)
    return texture_features(gray, product), shape


def texture_features(gray, mask):
    if min(mask.shape) < 9 or mask.sum() < MIN_TEXTURE_PIXELS:
        return None

    # Normalize how large the product appears while excluding resampled background pixels.
    height, width = mask.shape
    scale = TEXTURE_SIZE / max(height, width)
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    weights = cv2.resize(mask.astype(np.float32), size, interpolation=interpolation)
    pixels = cv2.resize(np.where(mask, gray, 0).astype(np.float32), size, interpolation=interpolation)
    interior = weights >= 0.99
    if interior.sum() < MIN_TEXTURE_PIXELS:
        return None
    pixels[interior] /= weights[interior]

    # Remove a global brightness offset before GLCM quantization.
    median = np.median(pixels[interior])
    levels = np.clip((pixels - median + 128) // (256 // GRAY_LEVELS), 0, GRAY_LEVELS - 1).astype(np.uint8)
    lbp = [lbp_histogram(levels, interior, radius) for radius in (1, 2)]
    glcm = [
        [cooccurrence(levels, interior, dy * distance, dx * distance) for dy, dx in NEIGHBORS[:4]]
        for distance in (1, 3, 6)
    ]
    if any(hist is None for hist in lbp) or any(hist is None for row in glcm for hist in row):
        return None
    return TextureFeatures(np.stack(lbp), np.asarray(glcm))


def lbp_histogram(gray, mask, radius):
    height, width = gray.shape
    if min(gray.shape) <= 2 * radius:
        return None

    center = gray[radius:-radius, radius:-radius]
    valid = mask[radius:-radius, radius:-radius].copy()
    neighbors = []
    for dy, dx in NEIGHBORS:
        y, x = radius * (1 + dy), radius * (1 + dx)
        region = (slice(y, y + height - 2 * radius), slice(x, x + width - 2 * radius))
        valid &= mask[region]
        neighbors.append(gray[region] >= center)

    if valid.sum() < MIN_TEXTURE_PIXELS:
        return None
    bits = np.stack(neighbors)[:, valid]
    transitions = np.count_nonzero(bits != np.roll(bits, 1, axis=0), axis=0)
    codes = np.where(transitions <= 2, np.count_nonzero(bits, axis=0), 9)
    histogram = np.bincount(codes, minlength=10)
    return histogram / histogram.sum()


def cooccurrence(gray, mask, dy, dx):
    height, width = gray.shape
    if abs(dy) >= height or abs(dx) >= width:
        return None

    source = (slice(max(0, -dy), min(height, height - dy)), slice(max(0, -dx), min(width, width - dx)))
    target = (slice(max(0, dy), min(height, height + dy)), slice(max(0, dx), min(width, width + dx)))
    valid = mask[source] & mask[target]
    if valid.sum() < MIN_TEXTURE_PIXELS:
        return None

    a = gray[source][valid].astype(np.int32)
    b = gray[target][valid].astype(np.int32)
    matrix = np.bincount(a * GRAY_LEVELS + b, minlength=GRAY_LEVELS**2).reshape(GRAY_LEVELS, GRAY_LEVELS)
    symmetric = matrix + matrix.T
    return symmetric.ravel() / symmetric.sum()


def compare_textures(first, second):
    if first is None or second is None:
        return None

    lbp = np.sqrt(first.lbp * second.lbp).sum(axis=-1).mean()
    # Match fabric in upright and 90-degree views without averaging out direction.
    glcm = max(
        np.sqrt(first.glcm * np.roll(second.glcm, shift, axis=1)).sum(axis=-1).mean()
        for shift in (0, 2)
    )
    return TextureSimilarity(float(np.clip(lbp, 0, 1)), float(np.clip(glcm, 0, 1)))


def compare_shapes(first, second):
    if first is None or second is None:
        return None

    overlap = max(
        np.count_nonzero(first.silhouette & other) / np.count_nonzero(first.silhouette | other)
        for other in (second.silhouette, np.fliplr(second.silhouette))
    )
    proportion = min(first.aspect_ratio, second.aspect_ratio) / max(first.aspect_ratio, second.aspect_ratio)
    return float(0.65 * overlap + 0.35 * proportion)
