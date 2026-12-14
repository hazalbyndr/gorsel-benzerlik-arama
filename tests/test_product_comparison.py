import sys
import unittest
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from product_comparison import analyze_product, compare_shapes, compare_textures, texture_features


def fabric(kind, phase=0):
    y, x = np.indices((112, 112))
    x = x + phase
    y = y + phase
    if kind == "plain":
        values = np.full(x.shape, 100)
    elif kind == "stripes":
        values = 45 + 98 * ((x // 6) % 2)
    elif kind == "plaid":
        values = 38 + 58 * ((x // 7) % 2) + 70 * ((y // 9) % 2)
    elif kind == "knit":
        values = 94 + 45 * np.sin(x * np.pi / 2.5) * np.sin(y * np.pi / 4.5)
    else:
        spots = ((x % 13 - 6)**2 + (y % 11 - 5)**2) <= 9
        values = np.where(spots, 62, 155)
    return values.astype(np.uint8)


def photo(polygon, scale=1, dx=0, mirrored=False):
    coords = (np.array(polygon) * scale + (dx, 0)).astype(np.int32)
    mask = np.zeros((160, 160), dtype=np.uint8)
    cv2.fillPoly(mask, [coords], 1)
    image = np.full((160, 160), 243, dtype=np.uint8)
    image[mask != 0] = 78
    return Image.fromarray(np.fliplr(image) if mirrored else image)


class ProductComparisonTests(unittest.TestCase):
    def test_five_fabrics_remain_closer_to_their_own_pattern(self):
        kinds = ("plain", "stripes", "plaid", "knit", "spots")
        mask = np.ones((112, 112), dtype=bool)
        bases = {kind: texture_features(fabric(kind), mask) for kind in kinds}
        for kind, features in bases.items():
            with self.subTest(fabric=kind):
                shifted = texture_features(fabric(kind, phase=2) + 12, mask)
                positive = compare_textures(features, shifted)
                self.assertGreater(positive.score, 0.8)
                others = [compare_textures(features, other).score for name, other in bases.items() if name != kind]
                self.assertGreater(positive.score, max(others))

    def test_background_does_not_contribute_lbp_or_glcm_pixels(self):
        pattern = fabric("plaid")
        mask = np.zeros_like(pattern, dtype=bool)
        mask[16:98, 18:95] = True
        dark = np.where(mask, pattern, 20).astype(np.uint8)
        light = np.where(mask, pattern, 240).astype(np.uint8)
        score = compare_textures(texture_features(dark, mask), texture_features(light, mask))
        self.assertAlmostEqual(score.lbp, 1)
        self.assertAlmostEqual(score.glcm, 1)

    def test_rotating_stripes_preserves_texture_similarity(self):
        stripes = fabric("stripes")
        mask = np.ones_like(stripes, dtype=bool)
        score = compare_textures(texture_features(stripes, mask), texture_features(np.rot90(stripes), mask))
        self.assertGreater(score.score, 0.98)

    def test_shape_compares_silhouette_proportion_and_relative_length(self):
        top = [(55, 34), (45, 37), (27, 57), (44, 73), (53, 62), (53, 108),
               (100, 108), (100, 62), (108, 71), (130, 56), (105, 35), (93, 34)]
        dress = [(65, 23), (94, 23), (103, 55), (96, 72), (120, 139), (40, 139),
                 (64, 72), (57, 55)]
        _, first = analyze_product(photo(top))
        _, repeat = analyze_product(photo(top, scale=0.87, dx=10, mirrored=True))
        _, different = analyze_product(photo(dress))
        self.assertIsNotNone(first)
        self.assertIsNotNone(repeat)
        self.assertIsNotNone(different)
        self.assertGreater(first.aspect_ratio, different.aspect_ratio)
        self.assertGreater(compare_shapes(first, repeat), 0.93)
        self.assertLess(compare_shapes(first, different), 0.70)

    def test_weak_mask_produces_no_score(self):
        texture, shape = analyze_product(Image.new("RGB", (128, 128), (140, 140, 140)))
        self.assertIsNone(texture)
        self.assertIsNone(shape)
        self.assertIsNone(compare_textures(texture, texture))
        self.assertIsNone(compare_shapes(shape, shape))


if __name__ == "__main__":
    unittest.main()
