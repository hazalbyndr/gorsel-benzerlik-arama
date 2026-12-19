import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import segment_clothes as seg


class MinAreaTest(unittest.TestCase):
    def test_shoe_has_a_lower_threshold_than_other_garments(self):
        self.assertEqual(seg.MIN_AREA_BY_REGION[13], 0.001)
        self.assertEqual(seg.CLASS_TO_REGION[24], (13, "Ayakkabı"))

    def test_other_regions_keep_the_two_percent_threshold(self):
        self.assertEqual(seg.MIN_AREA_RATIO, 0.02)
        self.assertEqual(set(seg.MIN_AREA_BY_REGION), {13})


if __name__ == "__main__":
    unittest.main()
