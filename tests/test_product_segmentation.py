import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from color_similarity import calculate_color_similarity, extract_color_histogram
from product_segmentation import grabcut_foreground, product_mask


BLUE = (26, 60, 145)
BEIGE = (198, 152, 112)
SKIN = (201, 141, 107)


def background(color):
    image = np.empty((128, 128, 3), dtype=np.uint8)
    image[:] = color
    return image


class ProductSegmentationTests(unittest.TestCase):
    def palette(self, pixels, *, baseline=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "image.png"
            Image.fromarray(pixels).save(path)
            if baseline:
                with patch("color_similarity.product_mask", return_value=None):
                    return extract_color_histogram(path)
            return extract_color_histogram(path)

    def test_mask_separates_shoe_from_different_backgrounds(self):
        dark = background((21, 29, 30))
        light = background((234, 239, 233))
        for image in (dark, light):
            image[58:86, 26:102] = BLUE
            image[45:69, 35:63] = BLUE
            mask = product_mask(image)
            self.assertIsNotNone(mask)
            np.testing.assert_array_equal(mask, np.all(image == BLUE, axis=2))

        masked = calculate_color_similarity(self.palette(dark), self.palette(light))
        baseline = calculate_color_similarity(
            self.palette(dark, baseline=True), self.palette(light, baseline=True)
        )
        self.assertGreater(masked, 0.98)
        self.assertGreater(masked, baseline + 0.25)

    def test_gradient_background_uses_grabcut(self):
        gray = np.linspace(110, 235, 128, dtype=np.uint8)
        image = np.broadcast_to(gray[None, :, None], (128, 128, 3)).copy()
        image[26:105, 43:85] = BLUE
        with patch("product_segmentation.grabcut_foreground", wraps=grabcut_foreground) as grabcut:
            mask = product_mask(image)
        grabcut.assert_called_once()
        reference = np.all(image == BLUE, axis=2)
        self.assertGreater((mask & reference).sum() / (mask | reference).sum(), 0.95)

    def test_peripheral_skin_excluded_while_beige_product_preserved(self):
        blue = background((241, 238, 232))
        blue[24:107, 44:84] = BLUE
        blue[45:83, 32:44] = SKIN
        blue[45:83, 84:96] = SKIN

        mask = product_mask(blue)
        np.testing.assert_array_equal(mask, np.all(blue == BLUE, axis=2))
        clean = blue.copy()
        clean[np.all(blue == SKIN, axis=2)] = (241, 238, 232)
        masked = calculate_color_similarity(self.palette(blue), self.palette(clean))
        baseline = calculate_color_similarity(
            self.palette(blue, baseline=True), self.palette(clean, baseline=True)
        )
        self.assertGreater(masked, baseline + 0.03)
        self.assertGreater(masked, 0.98)

        beige = background((36, 39, 51))
        beige[24:107, 44:84] = BEIGE
        np.testing.assert_array_equal(product_mask(beige), np.all(beige == BEIGE, axis=2))
        self.assertGreater(calculate_color_similarity(self.palette(beige), self.palette(background(BEIGE))), 0.98)

    def test_centered_product_color_is_stable_with_another_garment_below(self):
        plain = background((237, 239, 235))
        plain[18:92, 36:92] = BLUE
        layered = plain.copy()
        layered[92:114, 36:92] = (200, 30, 64)
        self.assertIsNotNone(product_mask(layered))
        self.assertGreater(
            calculate_color_similarity(self.palette(plain), self.palette(layered)), 0.98
        )

    def test_ambiguous_images_use_the_center_palette(self):
        for image in (background(BEIGE), np.full((4, 4, 3), 25, dtype=np.uint8)):
            self.assertIsNone(product_mask(image))
            current = self.palette(image)
            baseline = self.palette(image, baseline=True)
            np.testing.assert_allclose(current[0], baseline[0])
            np.testing.assert_allclose(current[1], baseline[1])


if __name__ == "__main__":
    unittest.main()
