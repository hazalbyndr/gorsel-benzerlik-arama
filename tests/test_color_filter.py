import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import faiss
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import color_check
from color_check import COLORS, is_dominant, strict_colors
from query_intent import parse_query
import smart_search


def probabilities(color, share=0.9):
    values = np.full(len(COLORS), (1 - share) / (len(COLORS) - 1), np.float32)
    values[COLORS.index(color)] = share
    return values


class ColorDecisionTest(unittest.TestCase):
    def test_target_must_be_the_most_likely_color_and_confident(self):
        self.assertTrue(is_dominant(probabilities("red"), ("red",)))
        self.assertFalse(is_dominant(probabilities("burgundy"), ("red",)))
        self.assertFalse(is_dominant(probabilities("yellow"), ("red",)))
        self.assertFalse(is_dominant(probabilities("red", 0.5), ("red",)))

    def test_filter_applies_only_to_requested_vivid_colors(self):
        self.assertEqual(strict_colors(parse_query("kırmızı")), ("red",))
        self.assertEqual(strict_colors(parse_query("mavi kazak")), ("blue",))
        for text in ("beyaz", "siyah", "bej", "krem", "pembe", "bordo", "kürklü", "deri", "desenli kırmızı"):
            with self.subTest(text=text):
                self.assertEqual(strict_colors(parse_query(text)), ())

    def test_incomplete_or_missing_table_keeps_old_behaviour(self):
        with patch.object(color_check, "load_table", return_value=None):
            self.assertEqual(color_check.active_colors(parse_query("kırmızı")), ())


class StrictRankingTest(unittest.TestCase):
    def setUp(self):
        self.visual = np.array([[1.0, 0.0]], np.float32)

    def rank(self, text, colors, visual=None):
        """colors: her urunun renk tablosundaki kararı; hepsinin katalog etiketi "Black" (istenen renk etikette yok)."""
        products = [{"image_path": f"p{i}.jpg", "category": "clothing", "subcategory": "jackets", "color": "Black"}
                    for i in range(len(colors))]
        angle = np.linspace(0, 1.2, len(colors))
        index = faiss.IndexFlatIP(2)
        index.add(np.stack([np.cos(angle), np.sin(angle)], axis=1).astype(np.float32))
        table = {p["image_path"]: probabilities(c) for p, c in zip(products, colors)}
        with patch.object(smart_search, "load_table", return_value=table), \
                patch.object(color_check, "load_table", return_value=table), \
                patch.object(smart_search, "catalog_image_path", return_value=Path(__file__)):
            return smart_search.rank_query(
                index, products, np.array([[0.0, 1.0]], np.float32), parse_query(text), visual_vector=visual,
            )[0]

    def test_wrong_colors_are_dropped_and_list_is_not_padded(self):
        results = self.rank("kırmızı", ["red", "yellow", "red", "white"] + ["gray"] * 20, visual=self.visual)
        self.assertEqual(sorted(r["image_path"] for r in results), ["p0.jpg", "p2.jpg"])

    def test_verified_products_are_ordered_by_similarity_to_the_photo(self):
        results = self.rank("kırmızı", ["red"] * 5, visual=np.array([[0.0, 1.0]], np.float32))
        self.assertEqual([r["image_path"] for r in results], [f"p{i}.jpg" for i in (4, 3, 2, 1, 0)])
        self.assertTrue(all(r["color_score"] is None for r in results))

    def test_pool_is_widened_for_correct_colors_beyond_the_catalog_labels(self):
        # Etiketi 'Red' olmayan ama tabloda kirmizi cikan urun de bulunur; ilk 10'u dolduran yanlis renkler elenir.
        results = self.rank("kırmızı", ["gray"] * 30 + ["red"], visual=self.visual)
        self.assertEqual([r["image_path"] for r in results], ["p30.jpg"])

    def test_widening_finds_correct_colors_far_from_the_query(self):
        # 3000 urunden yalniz ortadakisi kirmizi; ne fotografa ne metne yakin, yine de bulunur.
        results = self.rank("kırmızı", ["gray"] * 1500 + ["red"] + ["gray"] * 1499, visual=self.visual)
        self.assertEqual([r["image_path"] for r in results], ["p1500.jpg"])

    def test_widening_adds_at_most_300_candidates(self):
        results = self.rank("kırmızı", ["gray"] * 100 + ["red"] * 600, visual=self.visual)
        self.assertEqual(len(results), 10)
        self.assertTrue(all(int(r["image_path"][1:-4]) < 100 + 300 + 400 for r in results))

    def test_no_match_returns_empty_list(self):
        self.assertEqual(self.rank("mavi", ["red"] * 4), [])

    def test_non_color_queries_are_untouched(self):
        for text in ("kürklü", "beyaz", "deri ceket"):
            with self.subTest(text=text):
                results = self.rank(text, ["gray"] * 12, visual=self.visual)
                self.assertEqual(len(results), 10)


if __name__ == "__main__":
    unittest.main()
