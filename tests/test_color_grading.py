"""Kademeli renk puanı: tam > çok renkli üründe baskın > yakın ton > ikincil."""
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import faiss
import numpy as np

from fashion_catalog import label_score
from query_intent import parse_query
import smart_search


def score(label, query):
    return label_score(label, parse_query(query))


class ColorGradingTest(unittest.TestCase):
    def setUp(self):
        # Bu testler katalog etiketi puanlamasini olcer; gercek renk tablosu devre disi.
        patcher = patch("color_check.load_table", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_order_for_plain_colour_request(self):
        exact, primary, close, second, none = (score(label, "kırmızı kazak") for label in
                                              ("Red", "Red-cream", "Burgundy", "Cream-red", "Black"))
        self.assertEqual(exact, 1.0)
        self.assertTrue(exact > primary > close > second > none == 0.0, (exact, primary, close, second, none))

    def test_patterned_and_multicolour_requests_are_not_penalised(self):
        for query in ("kırmızı çizgili kazak", "kırmızı desenli kazak", "kırmızı çok renkli kazak", "kırmızı krem kazak"):
            self.assertEqual(score("Cream-red", query), 1.0, query)

    def test_unknown_label_stays_unscored_so_pixels_can_decide(self):
        self.assertIsNone(score("", "kırmızı kazak"))
        self.assertIsNone(score("Oatmeal", "kırmızı kazak"))

    def test_plain_match_ranks_above_patterned_and_close_tone_with_better_text_similarity(self):
        labels = ["Burgundy", "Cream-red", "Red-cream", "Red"]
        # Daha yanlış renkli ürünlerin metin benzerliği bilerek biraz daha yüksek.
        vectors = np.array([[c, np.sqrt(1 - c * c)] for c in (0.32, 0.31, 0.30, 0.29)], dtype=np.float32)
        index = faiss.IndexFlatIP(2)
        index.add(vectors)
        products = [{"image_path": f"data/images/{i}.jpg", "category": "clothing", "subcategory": "sweaters",
                     "color": label, "description": ""} for i, label in enumerate(labels)]
        original = smart_search.catalog_image_path
        smart_search.catalog_image_path = lambda path: Path(__file__)
        try:
            results, _ = smart_search.rank_query(index, products, np.array([[1, 0]], dtype=np.float32),
                                                 parse_query("kırmızı kazak"))
        finally:
            smart_search.catalog_image_path = original
        self.assertEqual([r["catalog_color"] for r in results][:2], ["Red", "Red-cream"])


if __name__ == "__main__":
    unittest.main()
