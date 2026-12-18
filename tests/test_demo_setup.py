"""Demo kurulumu: çevrim dışı çalışma, klasör adı, bağımlılıklar ve model etiketi."""
import ast
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGES = {"PIL": "pillow", "cv2": "opencv-python", "faiss": "faiss-cpu",
            "streamlit_image_coordinates": "streamlit-image-coordinates"}


def in_app(code, **env):
    """app.py'yi ayrı süreçte (Streamlit'siz) içe aktarıp kodu çalıştırır."""
    clean = {k: v for k, v in os.environ.items() if k != "HF_HUB_OFFLINE"}
    result = subprocess.run([sys.executable, "-c", "import app\n" + code], cwd=ROOT,
                            env={**clean, **env}, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result.stdout


CAPTURE_ENV = """
seen = {}
app.subprocess.run = lambda *a, **k: seen.update(k["env"])
app.run_script("cikti", "encode_text.py")
print(seen.get("HF_HUB_OFFLINE"))
"""


class DemoSetupTest(unittest.TestCase):
    def test_searches_run_offline_by_default(self):
        self.assertEqual(in_app(CAPTURE_ENV).split()[-1], "1")

    def test_offline_can_be_switched_off_for_first_download(self):
        self.assertEqual(in_app(CAPTURE_ENV, HF_HUB_OFFLINE="0").split()[-1], "0")

    def test_data_is_found_when_project_folder_is_renamed(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp).resolve() / "baska-ad"
            (project / "src").mkdir(parents=True)
            shutil.copy(ROOT / "src" / "project_paths.py", project / "src")
            env = {k: v for k, v in os.environ.items() if k != "GIYBUL_SHARED_ROOT"}
            out = subprocess.run([sys.executable, "-c", "import project_paths as p; print(p.SHARED_ROOT)"],
                                 cwd=project / "src", env=env, capture_output=True, text=True, check=True).stdout
            self.assertEqual(out.strip(), str(project))

    def test_requirements_list_every_third_party_import(self):
        local = {p.stem for p in (ROOT / "src").glob("*.py")} | {"src"}
        imported = set()
        for path in [ROOT / "app.py", *(ROOT / "src").glob("*.py")]:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    imported.update(a.name.split(".")[0] for a in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split(".")[0])
        needed = {PACKAGES.get(name, name) for name in imported - local - set(sys.stdlib_module_names)}
        listed = set((ROOT / "requirements.txt").read_text().split())
        self.assertEqual(needed - listed, set())

    def test_image_score_is_labelled_with_the_search_model(self):
        code = """
written = []
app.st.markdown = lambda text, **k: written.append(text)
app.render_results({"results": [{"image_path": "yok.jpg", "score": 0.5, "clip_score": 0.9}]}, "image")
print(written)
"""
        fashionclip = in_app(code)
        self.assertIn("<span>FashionCLIP<br>", fashionclip)
        self.assertIn("0.900", fashionclip)
        clip = in_app(code, GIYBUL_SEARCH_MODEL="clip")
        self.assertIn("<span>CLIP<br>", clip)
        self.assertIn("0.900", clip)

    def test_terminal_flow_loads_without_tkinter(self):
        code = "import sys; sys.modules['tkinter'] = None; sys.path.insert(0, 'src'); import run_search"
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
