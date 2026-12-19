import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import kind_table as kt


def table(**rows):
    """{yol: {tür: olasılık}} -> kind_table.load_table() biçimi."""
    probabilities = np.zeros((len(rows), len(kt.KINDS)), np.float32)
    for i, probs in enumerate(rows.values()):
        for kind, value in probs.items():
            probabilities[i, kt.KINDS.index(kind)] = value
    return {path: i for i, path in enumerate(rows)}, probabilities


def product(path, subcategory, category="clothing"):
    return {"image_path": path, "subcategory": subcategory, "category": category}


class SourceTargetTest(unittest.TestCase):
    def test_confident_kind(self):
        self.assertEqual(kt.source_target({"sweater": 0.9, "cardigan": 0.1}), ("kind", "sweater"))

    def test_uncertain_kind_falls_back_to_the_group(self):
        self.assertEqual(kt.source_target({"sweatshirt": 0.35, "jacket": 0.30, "cardigan": 0.25, "boots": 0.1}),
                         ("group", "upper"))

    def test_nothing_reliable_gives_no_target(self):
        self.assertIsNone(kt.source_target({"sweater": 0.4, "trousers": 0.3, "boots": 0.3}))
        self.assertIsNone(kt.source_target({}))


class GateTest(unittest.TestCase):
    products = [
        product("a", "sweaters"),                       # gerçekten kazak
        product("b", "sweaters"),                       # etiket kazak ama görsel gömlek
        product("c", "shirts"),                         # etiket gömlek, görsel kazak
        product("d", "sneakers and athletic shoes", "shoes"),
    ]
    probs = table(a={"sweater": 0.9}, b={"shirt": 0.95}, c={"sweater": 0.6, "shirt": 0.4}, d={"sneakers": 0.99})

    def keep(self, target):
        with patch.object(kt, "load_table", return_value=self.probs):
            return kt.gate(self.products, [0, 1, 2, 3], target)

    def test_kind_gate_uses_the_image_not_only_the_label(self):
        self.assertEqual(self.keep(("kind", "sweater")), [0, 2])

    def test_group_gate_keeps_the_upper_group_and_drops_shoes(self):
        self.assertEqual(self.keep(("group", "upper")), [0, 1, 2])

    def test_no_target_keeps_everything(self):
        self.assertEqual(self.keep(None), [0, 1, 2, 3])

    def test_missing_table_keeps_everything(self):
        with patch.object(kt, "load_table", return_value=None):
            self.assertEqual(kt.gate(self.products, [0, 1], ("kind", "sweater")), [0, 1])

    def test_switch_turns_the_gate_off(self):
        with patch.dict("os.environ", {"GIYBUL_KIND_GATE": "0"}):
            self.assertEqual(self.keep(("kind", "sweater")), [0, 1, 2, 3])


if __name__ == "__main__":
    unittest.main()
