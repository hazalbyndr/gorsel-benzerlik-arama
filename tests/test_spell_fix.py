"""Otomatik yazım düzeltme: yüksek güvenli hatalar düzelir; doğru, marka ve bilinmeyen sözcükler değişmez."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from spell_fix import correct_text  # noqa: E402


class SpellFixTest(unittest.TestCase):
    def test_typos_are_corrected_with_turkish_spelling(self):
        for typo, expected in (
            ("siyha kazak", "siyah kazak"), ("çizgli gömlek", "çizgili gömlek"), ("kırmzı elbise", "kırmızı elbise"),
            ("elbsie", "elbise"), ("gömlk beyaz", "gömlek beyaz"), ("lacivrt ceket", "lacivert ceket"),
            ("Siyha Kazak", "Siyah Kazak"),
        ):
            result = correct_text(typo)
            self.assertEqual(result.text, expected, typo)
            self.assertTrue(result.changed)
            self.assertEqual(result.original, typo)

    def test_correct_words_are_never_changed(self):
        for text in ("siyah kazak", "mavi kot pantolon", "çizgili gömlek", "kürklü mont", "bordo etek", "pantolonu",
                     "kazaklar", "uzun kollu kadın günlük elbise", "yünlü pamuklu ince kazak", "spor ayakkabı"):
            result = correct_text(text)
            self.assertEqual(result.text, text)
            self.assertFalse(result.changed)

    def test_brands_and_unknown_words_are_left_alone(self):
        for text in ("nike spor ayakkabı", "koton gömlek", "zara ceket", "adidas bot", "xyzabc elbise", "bershka kazak"):
            self.assertEqual(correct_text(text).text, text)

    def test_short_words_and_ties_are_not_guessed(self):
        self.assertFalse(correct_text("mor ve sar").changed)
        self.assertFalse(correct_text("kazk").changed)  # 4 harf: güven düşük

    def test_only_the_wrong_word_changes(self):
        result = correct_text("nike siyha kazak")
        self.assertEqual(result.text, "nike siyah kazak")
        self.assertEqual(result.changes, (("siyha", "siyah"),))


if __name__ == "__main__":
    unittest.main()
