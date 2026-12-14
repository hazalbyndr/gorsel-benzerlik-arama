import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from image_ranking import image_similarity, rerank_images


class ImageRankingTests(unittest.TestCase):
    def test_uses_clip_color_texture_and_shape(self):
        score = image_similarity(0.8, 0.4, texture=0.9, shape=0.5)
        self.assertAlmostEqual(score, 0.675 * 0.8 + 0.225 * 0.4 + 0.05 * 0.9 + 0.05 * 0.5)
        self.assertGreater(image_similarity(0.8, 0.4, 0.8, 0.8), image_similarity(0.8, 0.4, 0.2, 0.2))

    def test_missing_signals_use_baseline_and_zero_is_available(self):
        baseline = 0.75 * 0.8 + 0.25 * 0.4
        self.assertAlmostEqual(image_similarity(0.8, 0.4), baseline)
        self.assertAlmostEqual(image_similarity(0.8, 0.4, shape=1.0), 0.95 * baseline + 0.05)
        self.assertAlmostEqual(image_similarity(0.8, 0.4, texture=0.0), 0.95 * baseline)

    def test_unavailable_descriptors_keep_order_and_invalid_candidate_is_skipped(self):
        with tempfile.TemporaryDirectory() as folder:
            solid = Path(folder) / "solid.png"
            corrupt = Path(folder) / "corrupt.png"
            Image.new("RGB", (64, 64), (120, 120, 120)).save(solid)
            corrupt.write_text("not an image", encoding="utf-8")
            candidates = [
                {"image_path": str(solid), "score": 0.50},
                {"image_path": str(corrupt), "score": 0.95},
                {"image_path": str(solid), "score": 0.80},
            ]
            with patch("image_ranking.catalog_image_path", side_effect=Path):
                ranked = rerank_images(solid, candidates)
        self.assertEqual([item["clip_score"] for item in ranked], [0.80, 0.50])
        for item in ranked:
            self.assertIsNone(item["shape_score"])
            self.assertIsNone(item["texture_score"])
            self.assertAlmostEqual(item["score"], image_similarity(item["clip_score"], item["color_score"]))


if __name__ == "__main__":
    unittest.main()
