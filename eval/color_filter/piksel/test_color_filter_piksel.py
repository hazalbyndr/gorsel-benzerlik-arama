import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import faiss
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from color_check_piksel import color_fractions, is_dominant, region_mask, strict_colors
from query_intent import parse_query
import color_check_piksel as color_check
import smart_search


def fractions(*blocks):
    """(renk, oran) dilimlerinden olusan bir urunun renk paylari."""
    image = np.zeros((100, 100, 3), np.uint8)
    start = 0
    for rgb, share in blocks:
        image[start:start + round(share * 100)] = rgb
        start += round(share * 100)
    return color_fractions(image, np.ones((100, 100), bool))


RED, BURGUNDY, WHITE, GRAY, YELLOW, BLUE = (200, 30, 40), (100, 28, 48), (245, 245, 245), (135, 135, 138), (235, 200, 50), (40, 90, 180)


class PixelColorTest(unittest.TestCase):
    def test_dominant_color_is_recognised_including_shaded_parts(self):
        self.assertTrue(is_dominant(fractions((RED, 0.7), ((150, 20, 30), 0.3)), ("red",)))
        self.assertTrue(is_dominant(fractions((YELLOW, 1.0)), ("yellow",)))
        self.assertTrue(is_dominant(fractions((BLUE, 1.0)), ("blue",)))

    def test_small_accent_or_other_hue_is_not_enough(self):
        self.assertFalse(is_dominant(fractions((GRAY, 0.8), (RED, 0.2)), ("red",)))
        self.assertFalse(is_dominant(fractions((WHITE, 0.6), (RED, 0.4)), ("red",)))
        self.assertFalse(is_dominant(fractions((BURGUNDY, 1.0)), ("red",)))
        self.assertFalse(is_dominant(fractions((YELLOW, 1.0)), ("red",)))

    def test_only_the_product_region_counts(self):
        labels = np.zeros((10, 10), np.uint8)
        labels[:8] = 5          # ceket
        labels[8:] = 2          # icteki ust
        self.assertEqual(int(region_mask(labels, "jacket").sum()), 80)
        self.assertEqual(int(region_mask(labels, "trousers").sum()), 0)

    def test_falls_back_to_largest_garment_of_the_same_body_part(self):
        labels = np.zeros((10, 10), np.uint8)
        labels[:6] = 2          # model ceketi "ust" sandi
        labels[6:] = 7          # pantolon asla ceket sayilmaz
        self.assertEqual(int(region_mask(labels, "jacket").sum()), 60)

    def test_filter_applies_only_to_requested_vivid_colors(self):
        self.assertEqual(strict_colors(parse_query("kırmızı")), ("red",))
        self.assertEqual(strict_colors(parse_query("mavi kazak")), ("blue",))
        for text in ("beyaz", "siyah", "bej", "krem", "pembe", "bordo", "kürklü", "deri", "desenli kırmızı"):
            with self.subTest(text=text):
                self.assertEqual(strict_colors(parse_query(text)), ())


class StrictRankingTest(unittest.TestCase):
    def rank(self, text, colors, table_colors=None, visual=None):
        """colors: her urunun piksel rengi; hepsinin katalog etiketi 'Red'."""
        products = [{"image_path": f"p{i}.jpg", "category": "clothing", "subcategory": "jackets", "color": "Red"}
                    for i in range(len(colors))]
        angle = np.linspace(0, 1.2, len(colors))
        vectors = np.stack([np.cos(angle), np.sin(angle)], axis=1).astype(np.float32)
        index = faiss.IndexFlatIP(2)
        index.add(vectors)
        table = {p["image_path"]: fractions((c, 1.0)) for p, c in zip(products, colors)}
        with patch.object(smart_search, "load_table", return_value=table), \
                patch.object(color_check, "load_table", return_value=table), \
                patch.object(smart_search, "catalog_image_path", return_value=Path(__file__)), \
                patch.object(smart_search, "read_features", side_effect=OSError):
            return smart_search.rank_query(
                index, products, np.array([[0.0, 1.0]], np.float32), parse_query(text),
                visual_vector=visual,
            )[0]

    def setUp(self):
        self.visual = np.array([[1.0, 0.0]], np.float32)

    def test_wrong_colors_are_dropped_and_list_is_not_padded(self):
        results = self.rank("kırmızı", [RED, YELLOW, RED, WHITE] + [GRAY] * 20, visual=self.visual)
        self.assertEqual([r["image_path"] for r in results], ["p0.jpg", "p2.jpg"])

    def test_color_only_query_is_ordered_by_image_similarity(self):
        results = self.rank("kırmızı", [RED] * 5, visual=self.visual)
        self.assertEqual([r["image_path"] for r in results], [f"p{i}.jpg" for i in range(5)])

    def test_no_match_returns_empty_list(self):
        self.assertEqual(self.rank("mavi", [RED] * 4), [])


if __name__ == "__main__":
    unittest.main()
