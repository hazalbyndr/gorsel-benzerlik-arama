"""Kullanıcının bildirdiği renk/tür hataları (16 Aralık 2026)."""
import ast
import sys
import unittest
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import binary_fill_holes

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from fashion_catalog import infer_kind  # noqa: E402
from query_intent import parse_query  # noqa: E402
from smart_search import query_weights  # noqa: E402


def clean_region_mask():
    """app.py'deki işlevi arayüzü çalıştırmadan yükler."""
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "clean_region_mask")
    space = {"np": np, "cv2": cv2, "binary_fill_holes": binary_fill_holes}
    exec(compile(ast.Module(body=[node], type_ignores=[]), "app", "exec"), space)
    return space["clean_region_mask"]


class CropBackgroundTest(unittest.TestCase):
    def test_large_gap_between_legs_stays_background(self):
        mask = np.zeros((200, 200), bool)
        mask[20:180, 40:160] = True
        mask[60:170, 85:115] = False  # bacak arası boşluk (bölgenin ~%20'si)
        self.assertFalse(clean_region_mask()(mask)[115, 100])

    def test_small_holes_are_still_filled(self):
        mask = np.zeros((200, 200), bool)
        mask[20:180, 40:160] = True
        mask[80:100, 90:110] = False  # baskı/düğme boyutunda delik (~%2)
        self.assertTrue(clean_region_mask()(mask)[90, 100])


class TypeOnlyQueryTest(unittest.TestCase):
    def test_type_word_alone_keeps_the_photo_color_important(self):
        weights = query_weights(parse_query("pantolon"), has_image=True)
        self.assertGreaterEqual(weights["color"] / sum(weights.values()), 0.22)
        self.assertGreater(weights["image"], weights["text"])

    def test_descriptive_text_keeps_previous_weights(self):
        self.assertEqual(query_weights(parse_query("oversize kazak"), has_image=True),
                         {"image": 0.30, "text": 0.49, "shape": 0.15, "color": 0.06})


class ShoeTypeTest(unittest.TestCase):
    def test_shoe_neighbours_with_unclear_subtype_mean_shoes(self):
        products = [{"category": "shoes", "subcategory": s} for s in ["Sneakers and Athletic Shoes", "Loafers", "Oxfords"] * 6]
        hits = [(i, 0.80 - i * 0.001) for i in range(16)]
        self.assertEqual(infer_kind(products, hits), "shoes")

    def test_clothing_neighbours_are_not_called_shoes(self):
        products = [{"category": "clothing", "subcategory": s} for s in ["tees", "dresses", "pants", "skirts"] * 4]
        hits = [(i, 0.80 - i * 0.001) for i in range(16)]
        self.assertEqual(infer_kind(products, hits), "")


if __name__ == "__main__":
    unittest.main()
