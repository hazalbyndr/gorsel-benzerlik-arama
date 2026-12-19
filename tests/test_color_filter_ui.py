import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

SCRIPT = """
import ast, streamlit as st
from html import escape
from pathlib import Path
source = Path({app!r}).read_text(encoding="utf-8")
node = next(n for n in ast.parse(source).body if getattr(n, "name", "") == "render_results")
scope = dict(st=st, MODEL_LABEL="m", catalog_image_path=Path, prepare_product_image=lambda p, c=None: (_ for _ in ()).throw(OSError()),
             escape=escape, DETAIL_ROWS=())
exec(compile(ast.Module([node], []), "app", "exec"), scope)
results = [dict(image_path="x.jpg", score=0.5) for _ in range({count})]
scope["render_results"](dict(results=results, color_filter={color}), "hybrid")
"""


class ShortResultListTest(unittest.TestCase):
    def messages(self, count, color):
        app = str(Path(__file__).resolve().parents[1] / "app.py")
        page = AppTest.from_string(SCRIPT.format(app=app, count=count, color=color)).run()
        self.assertFalse(page.exception)
        return " ".join(item.value for item in [*page.info, *page.caption, *page.markdown])

    def test_zero_few_and_full_lists(self):
        self.assertIn("Aradığın renkte ürün bulunamadı", self.messages(0, True))
        self.assertIn("Benzer ürün bulunamadı", self.messages(0, False))
        self.assertIn("yalnızca 3 ürün", self.messages(3, True))
        self.assertIn("3 ürün · benzerliğe göre", self.messages(3, False))
        self.assertNotIn("yalnızca", self.messages(3, False))
        self.assertIn("10 ürün · benzerliğe göre", self.messages(10, True))
        self.assertNotIn("yalnızca", self.messages(10, True))


if __name__ == "__main__":
    unittest.main()
