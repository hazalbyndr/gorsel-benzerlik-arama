"""Kıyafet/ayakkabı kapsam kontrolü (pencere açmaz)."""
import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

import image_validator
from project_paths import CATALOG_PATH, catalog_image_path


def first_image(category):
    with open(CATALOG_PATH, encoding="utf-8", newline="") as f:
        return next(path for row in csv.DictReader(f) if row["category"] == category
                    and (path := catalog_image_path(row["image_path"])).is_file())


class ImageValidatorTest(unittest.TestCase):
    def test_unsupported_label_is_rejected(self):
        labels = image_validator.SUPPORTED_LABELS + image_validator.UNSUPPORTED_LABELS
        logits = torch.zeros(1, len(labels))
        logits[0, labels.index("a photo of a car or vehicle")] = 20
        model = lambda **inputs: type("Out", (), {"logits_per_image": logits})()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.png"
            Image.new("RGB", (8, 8)).save(path)
            result = image_validator.validate_image(path, model, lambda **kwargs: {})
        self.assertFalse(result["is_supported"])
        self.assertGreater(result["confidence"], 0.99)

    @unittest.skipUnless(CATALOG_PATH.is_file(), "katalog yok")
    def test_catalog_clothing_and_shoe_are_accepted(self):
        model = CLIPModel.from_pretrained(image_validator.MODEL_NAME).eval()
        processor = CLIPProcessor.from_pretrained(image_validator.MODEL_NAME)
        for category in ("clothing", "shoes"):
            result = image_validator.validate_image(first_image(category), model, processor)
            self.assertTrue(result["is_supported"], (category, result))


if __name__ == "__main__":
    unittest.main()
