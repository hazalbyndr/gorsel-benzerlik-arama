import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import faiss
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import region_color
import smart_search
from color_check import COLORS
from query_intent import parse_query


def distribution(**shares):
    values = np.zeros(len(COLORS), np.float32)
    for color, share in shares.items():
        values[COLORS.index(color)] = share
    return values


class AgreementTest(unittest.TestCase):
    def test_same_and_close_colors_agree_and_other_families_do_not(self):
        query = distribution(beige=0.7, cream=0.3)
        rows = np.stack([distribution(beige=1), distribution(cream=1), distribution(white=1),
                         distribution(black=1), distribution(red=1)])
        values = region_color.agreement(query, rows)
        self.assertGreater(values[0], values[1])
        self.assertGreater(values[1], values[2])
        self.assertGreater(values[2], region_color.FAMILY_LIMIT)
        self.assertLess(values[3], region_color.FAMILY_LIMIT)
        self.assertLess(values[4], region_color.FAMILY_LIMIT)

    def test_clearly_different_family_is_penalised_only_below_the_limit(self):
        self.assertEqual(region_color.adjusted(0.6, 0.9), 0.6)
        self.assertAlmostEqual(region_color.adjusted(0.6, 0.1), 0.6 - region_color.FAMILY_PENALTY)

    def test_missing_query_colors_file_means_old_behaviour(self):
        self.assertIsNone(region_color.load_query_colors(Path("/nonexistent/region_color.json")))

    def test_closeness_matrix_is_symmetric(self):
        self.assertTrue(np.allclose(region_color.CLOSENESS, region_color.CLOSENESS.T))


class PlausibleKindTest(unittest.TestCase):
    def test_description_naming_another_top_overrides_the_catalog_label(self):
        shirt = {"description": "['This slim fit shirt is tailored with all the classic details of an oxford.']"}
        sweater = {"description": "['This cowl neck sweater is the coziest piece on the rack.']"}
        self.assertFalse(region_color.plausible_kind(shirt, ("sweater",)))
        self.assertTrue(region_color.plausible_kind(sweater, ("sweater",)))
        self.assertFalse(region_color.plausible_kind(sweater, ("shirt",)))
        self.assertTrue(region_color.plausible_kind(shirt, ("shirt",)))

    def test_tshirt_is_not_mistaken_for_a_shirt(self):
        tee = {"description": "A soft cotton t-shirt with a crew neck."}
        self.assertFalse(region_color.plausible_kind(tee, ("shirt",)))
        self.assertTrue(region_color.plausible_kind(tee, ("t-shirt",)))

    def test_unclear_or_non_top_targets_are_left_alone(self):
        self.assertTrue(region_color.plausible_kind({"description": ""}, ("sweater",)))
        self.assertTrue(region_color.plausible_kind({"description": "a shirt dress"}, ("trousers",)))
        self.assertTrue(region_color.plausible_kind({"description": "leather boots"}, ("shoes",)))


class RegionRankingTest(unittest.TestCase):
    TEXT = np.array([[0.0, 1.0]], np.float32)

    def rank(self, colors, mode, *, query=None, text="gömlek", kinds=None, visual=None):
        count = len(colors)
        kinds = kinds or ["shirts"] * count
        products = [{"image_path": f"p{i}.jpg", "category": "clothing", "subcategory": kinds[i], "color": "Black"}
                    for i in range(count)]
        angle = np.linspace(0, 1.2, count)
        index = faiss.IndexFlatIP(2)
        index.add(np.stack([np.cos(angle), np.sin(angle)], axis=1).astype(np.float32))
        matrix = np.stack([distribution(**{c: 1.0}) for c in colors]).astype(np.float32)
        query = distribution(beige=1.0) if query is None else query
        with patch.object(region_color, "load_query_colors", return_value=query), \
                patch.object(region_color, "aligned_probabilities", return_value=matrix), \
                patch.object(smart_search, "catalog_image_path", return_value=Path(__file__)):
            return smart_search.rank_query(
                index, products, self.TEXT, parse_query(text),
                visual_vector=np.array([[1.0, 0.0]], np.float32) if visual is None else visual, region_color=mode,
            )[0]

    def test_without_the_flag_nothing_changes(self):
        colors = ["black"] * 3 + ["beige"] * 3
        plain = self.rank(colors, None)
        self.assertEqual([r["image_path"] for r in plain], [r["image_path"] for r in self.rank(colors, "kapali")])
        self.assertTrue(all(r["color_score"] is None for r in plain))

    def test_matching_color_beats_a_slightly_more_similar_wrong_color(self):
        # p0 en benzer ama siyah; p1 biraz daha az benzer ama bej.
        results = self.rank(["black", "beige", "black", "black"], "score")
        self.assertEqual(results[0]["image_path"], "p1.jpg")

    def test_wrong_family_products_are_not_dropped_just_ranked_lower(self):
        results = self.rank(["black", "beige"], "score")
        self.assertEqual({r["image_path"] for r in results}, {"p0.jpg", "p1.jpg"})

    def test_widening_finds_a_matching_product_far_outside_the_initial_pool(self):
        colors = ["black"] * 1500 + ["beige"] + ["black"] * 1499
        near = self.rank(colors, "score")
        wide = self.rank(colors, "full")
        self.assertNotIn("p1500.jpg", [r["image_path"] for r in near])
        self.assertIn("p1500.jpg", [r["image_path"] for r in wide])

    def test_widening_adds_only_the_same_kind(self):
        colors = ["black"] * 1500 + ["beige"] + ["black"] * 1499
        kinds = ["shirts"] * 3000
        kinds[1500] = "trousers"
        wide = self.rank(colors, "full", kinds=kinds)
        self.assertNotIn("p1500.jpg", [r["image_path"] for r in wide])

    def test_widening_adds_at_most_300_candidates(self):
        colors = ["black"] * 1500 + ["beige"] * 600 + ["black"] * 900
        positions = []
        original = smart_search.widen_for_color

        def spy(index, products, pool, vector, target, fit, mode="full"):
            result = original(index, products, pool, vector, target, fit, mode)
            positions.append(len(set(result) - set(pool)))
            return result

        with patch.object(smart_search, "widen_for_color", side_effect=spy):
            self.rank(colors, "full")
        self.assertLessEqual(positions[0], region_color.EXTRA_LIMIT)
        self.assertGreater(positions[0], 0)

    def test_floor_mode_skips_extra_products_that_are_visually_far(self):
        # Ortadaki bej urun gorsel olarak uzak: "full" ekler, "floor" eklemez.
        colors = ["black"] * 1500 + ["beige"] + ["black"] * 1499
        self.assertIn("p1500.jpg", [r["image_path"] for r in self.rank(colors, "full")])
        self.assertNotIn("p1500.jpg", [r["image_path"] for r in self.rank(colors, "floor")])

    def test_floor_mode_adds_a_matching_product_that_is_as_close_as_the_pool(self):
        count = 3000
        products = [{"image_path": f"p{i}.jpg", "category": "clothing", "subcategory": "shirts"} for i in range(count)]
        angle = np.linspace(0, 1.2, count)
        index = faiss.IndexFlatIP(2)
        index.add(np.stack([np.cos(angle), np.sin(angle)], axis=1).astype(np.float32))
        agreement = np.zeros(count, np.float32)
        agreement[[5, 2900]] = 1.0
        pool = list(range(2000, 2040))  # gorsel olarak uzak baslangic havuzu
        vector = np.array([[1.0, 0.0]], np.float32)
        added = set(smart_search.widen_for_color(index, products, pool, vector, ("shirt",), agreement, "floor")) - set(pool)
        self.assertIn(5, added)       # havuzun 30. urunundan daha benzer
        self.assertEqual(added & {2900}, set())  # alt sinirin altinda
        self.assertEqual(len(set(smart_search.widen_for_color(index, products, pool, vector, ("shirt",), agreement, "full")) - set(pool)), 2)

    def test_lazy_mode_does_not_widen_when_the_pool_already_has_enough(self):
        colors = ["beige"] * 60 + ["black"] * 1440 + ["beige"] + ["black"] * 1499
        lazy = self.rank(colors, "lazy")
        self.assertNotIn("p1500.jpg", [r["image_path"] for r in lazy])
        self.assertTrue(all(r["color_score"] > 0.9 for r in lazy))

    def test_lazy_mode_widens_when_the_pool_is_short_of_matches(self):
        colors = ["black"] * 1500 + ["beige"] + ["black"] * 1499
        self.assertIn("p1500.jpg", [r["image_path"] for r in self.rank(colors, "lazy")])

    def test_balanced_mode_ranks_a_visually_closer_product_above_a_slightly_better_color(self):
        # p0 gorsel olarak en yakin ama renk uyumu orta; p3 rengi tam ama gorsel olarak daha uzak.
        colors = ["cream", "black", "black", "beige"]
        balanced = self.rank(colors, "balanced")
        self.assertEqual(balanced[0]["image_path"], "p0.jpg")

    def test_unknown_mode_names_are_ignored(self):
        agreement = smart_search.region_agreement([{"image_path": "x"}], parse_query("gömlek"),
                                                  np.array([[1.0, 0.0]], np.float32), "full+bogus")
        self.assertIsNone(agreement)

    def test_a_color_written_by_the_user_takes_over(self):
        products = [{"image_path": "x"}]
        visual = np.array([[1.0, 0.0]], np.float32)
        with patch.object(region_color, "load_query_colors", return_value=distribution(beige=1.0)), \
                patch.object(region_color, "aligned_probabilities", return_value=np.zeros((1, len(COLORS)), np.float32)):
            self.assertIsNone(smart_search.region_agreement(products, parse_query("siyah gömlek"), visual, "full"))
            self.assertIsNotNone(smart_search.region_agreement(products, parse_query("gömlek"), visual, "full"))

    def test_missing_visual_vector_keeps_old_behaviour(self):
        agreement = smart_search.region_agreement([{"image_path": "x"}], parse_query("gömlek"), None, "full")
        self.assertIsNone(agreement)


if __name__ == "__main__":
    unittest.main()
