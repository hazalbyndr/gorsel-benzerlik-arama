import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import product_views
from product_views import prefer_front_views, view_of

VIEWS = {"a.jpg": "front", "b.jpg": "back", "c.jpg": "side", "d.jpg": "full", "e.jpg": "flat"}


def item(name):
    return {"image_path": f"data/images/{name}"}


class ProductViewTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(product_views, "_views", return_value=VIEWS)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_view_lookup_handles_unknown_and_windows_paths(self):
        self.assertEqual(view_of("data/images/b.jpg"), "back")
        self.assertEqual(view_of("data\\images\\a.jpg"), "front")
        self.assertEqual(view_of("data/shoes/x.jpg"), "")

    def test_drops_back_and_side_when_enough_front_views(self):
        results = [item(n) for n in ("b.jpg", "a.jpg", "c.jpg", "d.jpg", "e.jpg")]
        kept = prefer_front_views(results, top_k=3)
        self.assertEqual([r["image_path"][-5:] for r in kept], ["a.jpg", "d.jpg", "e.jpg"])

    def test_keeps_back_views_at_the_end_when_front_is_short(self):
        results = [item(n) for n in ("b.jpg", "a.jpg", "c.jpg")]
        kept = prefer_front_views(results, top_k=3)
        self.assertEqual([r["image_path"][-5:] for r in kept], ["a.jpg", "b.jpg", "c.jpg"])


if __name__ == "__main__":
    unittest.main()
