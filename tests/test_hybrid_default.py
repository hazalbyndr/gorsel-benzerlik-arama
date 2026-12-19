"""Hibrit aramada varsayılan metin ağırlığı %50; kullanıcı değiştirebilir."""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app.py"

# AppTest dosya yükleyemez; yükleme alanı sahte bir PNG döndürür.
SCRIPT = """
import io
import streamlit as st
from PIL import Image

buffer = io.BytesIO()
Image.new("RGB", (64, 64), "red").save(buffer, "PNG")


class Upload(io.BytesIO):
    name = "kirmizi.png"


st.file_uploader = lambda *args, **kwargs: Upload(buffer.getvalue())
exec(compile(open({app!r}, encoding="utf-8").read(), {app!r}, "exec"), {{"__name__": "__main__"}})
"""


class HybridDefaultTest(unittest.TestCase):
    def test_slider_is_on_at_half_and_can_be_changed_or_turned_off(self):
        app = AppTest.from_string(SCRIPT.format(app=str(APP)), default_timeout=120).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.segmented_control[0].value, "Görsel")
        self.assertEqual(len(app.slider), 0)
        app.segmented_control[0].set_value("Görsel + Metin").run()
        self.assertEqual(app.segmented_control[0].value, "Görsel + Metin")
        app.run()
        self.assertEqual(app.segmented_control[0].value, "Görsel + Metin")
        self.assertTrue(app.toggle(key="manual_text_weight").value)
        self.assertEqual(app.slider(key="text_weight").value, 50)
        app.slider(key="text_weight").set_value(70).run()
        self.assertEqual(app.slider(key="text_weight").value, 70)
        app.toggle(key="manual_text_weight").set_value(False).run()
        self.assertEqual(len(app.slider), 0)


if __name__ == "__main__":
    unittest.main()
