import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import attributes
from color_check import COLORS
from query_intent import parse_query


class RequestedTest(unittest.TestCase):
    def test_pattern_material_and_color_are_found(self):
        self.assertEqual(attributes.requested(parse_query("çizgili")), {"pattern": "striped"})
        self.assertEqual(attributes.requested(parse_query("kürklü")), {"material": "fur"})
        self.assertEqual(attributes.requested(parse_query("deri")), {"material": "leather"})
        self.assertEqual(attributes.requested(parse_query("siyah çizgili")), {"pattern": "striped", "color": ("black",)})

    def test_unknown_words_request_nothing(self):
        self.assertEqual(attributes.requested(parse_query("rahat")), {})


class GateTest(unittest.TestCase):
    products = [{"image_path": f"p{i}"} for i in range(3)]

    def tables(self):
        pattern = np.zeros((3, len(attributes.VOCABULARY["pattern"])), np.float32)
        material = np.zeros((3, len(attributes.VOCABULARY["material"])), np.float32)
        pattern[0, 1] = 0.9    # striped
        pattern[1, 0] = 0.9    # solid
        pattern[2, 1] = 0.3    # çizgili ama eşik altı
        return {"pattern": pattern, "material": material}, np.array(["p0", "p1", "p2"])

    def test_only_products_with_the_requested_attribute_pass(self):
        with patch.object(attributes, "load_table", return_value=self.tables()):
            mask = attributes.passing_rows(self.products, {"pattern": "striped"})
        self.assertEqual(mask.tolist(), [True, False, False])

    def test_color_uses_the_color_table(self):
        colors = np.zeros((3, len(COLORS)), np.float32)
        colors[0, COLORS.index("black")] = 0.9
        colors[1, COLORS.index("white")] = 0.9
        colors[2, COLORS.index("black")] = 0.4
        with patch.object(attributes, "load_table", return_value=self.tables()), \
                patch.object(attributes, "color_matrix", return_value=colors):
            mask = attributes.passing_rows(self.products, {"color": ("black",)})
        self.assertEqual(mask.tolist(), [True, False, False])

    def test_missing_table_means_no_gate(self):
        with patch.object(attributes, "load_table", return_value=None):
            self.assertIsNone(attributes.passing_rows(self.products, {"pattern": "striped"}))

    def test_switches(self):
        with patch.dict("os.environ", {"GIYBUL_ATTR_GATE": "0"}):
            self.assertFalse(attributes.gate_enabled())
        with patch.dict("os.environ", {}, clear=False):
            self.assertFalse(attributes.arithmetic_enabled())  # vektör aritmetiği varsayılan kapalı


if __name__ == "__main__":
    unittest.main()
