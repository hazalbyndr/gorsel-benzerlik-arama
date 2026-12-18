"""Ayrı renk adları, yakın ton ilişkileri ve modele giden İngilizce metin."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from fashion_catalog import SWATCH_LAB, color_affinity, matches_constraints
from query_intent import COLORS, RELATED_COLORS, catalog_colors, parse_query

PAIRS = {"red": ("kırmızı", "red"), "burgundy": ("bordo", "burgundy"), "white": ("beyaz", "white"),
         "cream": ("krem", "cream"), "blue": ("mavi", "blue"), "navy": ("lacivert", "navy"),
         "pink": ("pembe", "pink"), "fuchsia": ("fuşya", "fuchsia"), "beige": ("bej", "beige"),
         "gray": ("gri", "grey")}


class ColorVocabularyTest(unittest.TestCase):
    def test_turkish_and_english_give_the_same_colour_and_model_text(self):
        for canonical, words in PAIRS.items():
            for word in words:
                intent = parse_query(f"{word} elbise")
                self.assertEqual(intent.colors, (canonical,), word)
                self.assertEqual(intent.english_terms, (canonical, "dress"), word)

    def test_catalog_labels_are_not_merged(self):
        self.assertEqual(catalog_colors("Burgundy"), {"burgundy"})
        self.assertEqual(catalog_colors("Wine"), {"burgundy"})
        self.assertEqual(catalog_colors("Navy-cream"), {"navy", "cream"})
        self.assertEqual(catalog_colors("Hot pink"), {"fuchsia"})
        self.assertEqual(catalog_colors("Off white"), {"cream"})
        # DeepFashion'da "Indigo" açık kot mavileri için de kullanılmış; lacivert sayılmaz.
        self.assertEqual(catalog_colors("Indigo"), {"blue"})

    def test_close_tones_are_related_both_ways(self):
        for a, b in (("red", "burgundy"), ("white", "cream"), ("blue", "navy"), ("pink", "fuchsia"), ("beige", "cream")):
            self.assertIn(b, RELATED_COLORS[a])
            self.assertIn(a, RELATED_COLORS[b])

    def test_every_colour_has_a_pixel_swatch(self):
        self.assertEqual(set(SWATCH_LAB), set(COLORS))
        for name, lab in SWATCH_LAB.items():
            palette = (lab[:1], __import__("numpy").ones(1))
            self.assertGreater(color_affinity(palette, (name,)), 0.99)

    def test_excluding_a_colour_still_excludes_its_close_tone(self):
        intent = parse_query("kırmızı olmayan elbise")
        self.assertFalse(matches_constraints({"color": "Burgundy"}, intent))
        self.assertFalse(matches_constraints({"color": "Red"}, intent))
        self.assertTrue(matches_constraints({"color": "Black"}, intent))


if __name__ == "__main__":
    unittest.main()
