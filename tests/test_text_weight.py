import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import faiss
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from query_intent import parse_query
from smart_search import query_weights, rank_query


def text_share(weights, intent):
    names = {"text", "color"} if intent.colors else {"text"}
    return sum(v for k, v in weights.items() if k in names) / sum(weights.values())


class TextWeightTests(unittest.TestCase):
    def test_automatic_weights_are_unchanged_without_a_slider_value(self):
        intent = parse_query("beyaz ayakkabı")
        self.assertEqual(query_weights(intent, True, None),
                         {"image": 0.26, "text": 0.39, "shape": 0.12, "color": 0.23})

    def test_slider_sets_the_share_of_the_typed_text(self):
        for text in ("beyaz", "beyaz ayakkabı", "pantolon", "çizgili", "siyah olmasın"):
            intent = parse_query(text)
            for share in (0.0, 0.3, 1.0):
                with self.subTest(text=text, share=share):
                    self.assertAlmostEqual(text_share(query_weights(intent, True, share), intent), share)

    def test_slider_changes_which_product_wins(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / f"{i}.png" for i in range(3)]
            for path in paths:
                Image.new("RGB", (64, 64), (120, 120, 120)).save(path)
            products = [{"image_path": str(p), "category": "clothing", "subcategory": "dresses", "color": ""}
                        for p in paths[:2]]
            vectors = np.array([[0.9, 0.20], [0.5, 0.24]], dtype=np.float32)
            index = faiss.IndexFlatIP(2)
            index.add(vectors)
            text = np.array([[0.0, 1.0]], dtype=np.float32)
            image = np.array([[1.0, 0.0]], dtype=np.float32)
            winners = []
            with patch("smart_search.catalog_image_path", side_effect=Path):
                for share in (0.0, 0.8):
                    results, _ = rank_query(index, products, text, parse_query("çizgili"),
                                            image_path=paths[2].resolve(), visual_vector=image, text_weight=share)
                    winners.append(results[0]["image_path"])
            # Görsel-metin puanları birbirine çok yakın olsa da kaydırıcı sıralamayı değiştirebilmeli.
            self.assertEqual(winners, [str(paths[0]), str(paths[1])])


if __name__ == "__main__":
    unittest.main()
