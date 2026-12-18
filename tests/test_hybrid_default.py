"""Hibrit aramada varsayılan metin ağırlığı %50; kullanıcı değiştirebilir."""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app.py"


class HybridDefaultTest(unittest.TestCase):
    def test_slider_is_on_at_half_and_can_be_changed_or_turned_off(self):
        app = AppTest.from_file(str(APP), default_timeout=120).run()
        app.radio[0].set_value("Görsel + Metin").run()
        self.assertTrue(app.toggle(key="manual_text_weight").value)
        self.assertEqual(app.slider(key="text_weight").value, 50)
        app.slider(key="text_weight").set_value(70).run()
        self.assertEqual(app.slider(key="text_weight").value, 70)
        app.toggle(key="manual_text_weight").set_value(False).run()
        self.assertEqual(len(app.slider), 0)


if __name__ == "__main__":
    unittest.main()
