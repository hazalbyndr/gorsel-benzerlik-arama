import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import faiss
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fashion_catalog import is_flat, is_plain, matches_constraints, predict_kind, resolve_kind
from query_intent import catalog_colors, parse_query
from product_segmentation import product_mask
from smart_search import combine, query_weights, rank_query


class SmartSearchTests(unittest.TestCase):
    def test_recognizes_turkish_colors_types_and_fashion_terms(self):
        intent = parse_query("LİLA OVERSIZE FİTİLLİ kazak")
        self.assertEqual(intent.colors, ("purple",))
        self.assertEqual(intent.kinds, ("sweater",))
        self.assertEqual(intent.modifiers, ("oversized fit", "ribbed knit"))
        self.assertFalse(intent.remainder)
        self.assertTrue(parse_query("mor renkli").only_color)
        self.assertEqual(parse_query("deri bot").english_terms, ("leather", "boots"))

    def test_out_of_scope_validation_respects_fashion_context(self):
        for phrase in ("mor araba", "cep telefonu", "mavi buzdolabı", "elbise askısı", "çanta"):
            self.assertTrue(parse_query(phrase).unsupported, phrase)
        for phrase in ("mor", "deri bot", "telefon cepli pantolon", "saat desenli elbise"):
            with self.subTest(phrase=phrase):
                self.assertFalse(parse_query(phrase).unsupported)

    def test_color_negation_is_not_sent_as_a_positive_clip_term(self):
        intent = parse_query("Siyah olmayan mor elbise")
        self.assertEqual(intent.excluded_colors, ("black",))
        self.assertEqual(intent.english_terms, ("purple", "dress"))
        self.assertFalse(intent.remainder)
        self.assertEqual(catalog_colors("Black-Ivory"), {"black", "white"})
        self.assertFalse(matches_constraints({"color": "Black-Ivory"}, intent))
        self.assertTrue(matches_constraints({"color": "Purple"}, intent))

    def test_plain_and_flat_require_catalog_evidence(self):
        plain = parse_query("deseni olmayan elbise")
        self.assertTrue(plain.plain)
        self.assertTrue(matches_constraints({"description": "Solid-color fabric"}, plain))
        self.assertFalse(is_plain({"description": "Solid with printed stripes"}))
        self.assertFalse(matches_constraints({"description": "A soft dress"}, plain))
        flat = parse_query("topuksuz ayakkabı")
        self.assertTrue(flat.flat)
        self.assertTrue(matches_constraints({"category": "shoes", "subcategory": "Flats"}, flat))
        self.assertFalse(is_flat({"category": "shoes", "subcategory": "Ankle"}))
        self.assertFalse(matches_constraints({"category": "shoes", "subcategory": "Heels"}, flat))

    def test_text_only_excluded_color_can_check_images_with_no_catalog_color(self):
        with tempfile.TemporaryDirectory() as folder:
            purple = Path(folder) / "purple.png"
            black = Path(folder) / "black.png"
            Image.new("RGB", (64, 64), (108, 42, 150)).save(purple)
            Image.new("RGB", (64, 64), (13, 13, 17)).save(black)
            products = [
                {"image_path": str(p), "category": "clothing", "subcategory": "dresses", "color": ""}
                for p in (purple, black)
            ]
            index = faiss.IndexFlatIP(2)
            index.add(np.array([[1.0, 0.0], [1.0, 0.0]], dtype=np.float32))
            with patch("smart_search.catalog_image_path", side_effect=Path):
                results, _ = rank_query(
                    index, products, np.array([[1.0, 0.0]], dtype=np.float32), parse_query("siyah olmayan elbise")
                )
        self.assertEqual([item["image_path"] for item in results], [str(purple)])

    def test_kind_detection_abstains_when_nearest_products_disagree(self):
        products = [{"category": "clothing", "subcategory": item} for item in ("dresses", "dresses", "dresses", "pants")]
        self.assertEqual(predict_kind(products, [(0, 0.85), (1, 0.83), (2, 0.82), (3, 0.80)]), "dress")
        self.assertEqual(predict_kind(products, [(0, 0.85), (1, 0.83), (3, 0.82)]), "")
        self.assertEqual(predict_kind(products, [(0, 0.40), (1, 0.38), (2, 0.37)]), "")

    def test_fine_kind_evidence_can_override_neighbors_or_abstain(self):
        self.assertEqual(resolve_kind("t-shirt", {"sweater": 0.291, "blouse": 0.276}), "sweater")
        self.assertEqual(resolve_kind("sneakers", {"sneakers": 0.269, "flats": 0.260}), "")
        self.assertEqual(resolve_kind("trousers", {"leggings": 0.335, "trousers": 0.301}), "trousers")

    def test_shape_can_retry_when_studio_background_path_returns_an_empty_mask(self):
        image = np.full((128, 128, 3), 220, dtype=np.uint8)
        image[25:105, 42:86] = (85, 55, 110)
        with patch("product_segmentation.flat_background_foreground", return_value=np.zeros(image.shape[:2], np.uint8)):
            self.assertIsNone(product_mask(image))
            recovered = product_mask(image, retry=True)
        self.assertIsNotNone(recovered)
        self.assertGreater(recovered[26:104, 43:85].mean(), 0.95)

    def test_color_only_query_prioritizes_color_and_shape_over_generic_text(self):
        color = query_weights(parse_query("mor"), True)
        generic = query_weights(parse_query("oversize deri elbise"), True)
        negative = query_weights(parse_query("siyah olmayan"), True)
        self.assertGreater(color["image"], color["text"])
        self.assertGreater(color["color"], generic["color"])
        self.assertGreater(color["shape"], generic["shape"])
        self.assertNotIn("color", negative)
        white = combine({"text": 0.22, "image": 0.92, "shape": 0.92, "color": 0.0}, color, True)
        purple = combine({"text": 0.25, "image": 0.73, "shape": 0.88, "color": 1.0}, color, True)
        wrong_kind = combine({"text": 0.25, "image": 0.73, "shape": 0.88, "color": 1.0}, color, False)
        self.assertGreater(purple, white)
        wrong_shape = combine({"text": 0.25, "image": 0.73, "shape": 0.30, "color": 1.0}, color, True)
        self.assertGreater(purple, wrong_kind)
        self.assertGreater(purple, wrong_shape)


if __name__ == "__main__":
    unittest.main()
