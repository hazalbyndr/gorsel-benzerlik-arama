"""Arama modeli yapılandırması: varsayılan FashionCLIP, tek ayarla CLIP'e dönüş, doğrulama hep CLIP."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from project_paths import CATALOG_PATH, INDEX_PATH, SHARED_EMBEDDINGS, SHARED_ROOT  # noqa: E402

CLIP = "openai/clip-vit-base-patch32"
FASHION = "patrickjohncyh/fashion-clip"


def run(code_or_script, *args, model=None, out_dir=None):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "HF_HUB_OFFLINE": "1"}
    env.pop("GIYBUL_SEARCH_MODEL", None)
    if model:
        env["GIYBUL_SEARCH_MODEL"] = model
    if out_dir:
        env["GIYBUL_QUERY_OUTPUT_DIR"] = str(out_dir)
    command = [sys.executable, "-c", code_or_script] if "\n" in code_or_script or " " in code_or_script \
        else [sys.executable, str(SRC / code_or_script), *map(str, args)]
    return subprocess.run(command, capture_output=True, text=True, env=env, cwd=SRC)


class ConfigTest(unittest.TestCase):
    def test_default_is_fashionclip_with_its_own_index(self):
        from model_config import get_search_config
        os.environ.pop("GIYBUL_SEARCH_MODEL", None)
        config = get_search_config()
        self.assertEqual(config.model_name, FASHION)
        self.assertEqual(config.index_path, SHARED_EMBEDDINGS / "fashionclip" / "index.faiss")
        self.assertEqual(config.catalog_path, SHARED_EMBEDDINGS / "fashionclip" / "catalog.csv")
        self.assertTrue(0.4 < config.low_similarity_threshold < 0.65)

    def test_clip_restores_the_previous_system(self):
        from model_config import get_search_config
        config = get_search_config("clip")
        self.assertEqual((config.model_name, config.index_path, config.catalog_path, config.low_similarity_threshold),
                         (CLIP, INDEX_PATH, CATALOG_PATH, 0.65))

    def test_unknown_model_is_rejected(self):
        from model_config import get_search_config
        with self.assertRaises(ValueError):
            get_search_config("siglip")

    def test_environment_variable_selects_model(self):
        result = run("from model_config import SEARCH; print(SEARCH.model_name)", model="clip")
        self.assertEqual(result.stdout.strip(), CLIP, result.stderr)

    def test_validation_stays_on_clip(self):
        import image_validator
        self.assertEqual(image_validator.MODEL_NAME, CLIP)


def sample_tshirt():
    """Kataloğdan bir tişört görseli; kişisel dosyaya bağlı kalmamak için."""
    import csv
    with open(CATALOG_PATH, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            path = SHARED_ROOT / row["image_path"]
            if row.get("subcategory") == "tees" and path.exists():
                return path
    raise FileNotFoundError("Katalogda tişört görseli bulunamadı")


class EncodingTest(unittest.TestCase):
    """Gerçek modellerle: arama vektörü seçilen modelden, ürün türü kanıtı hep CLIP'ten."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.outputs = {}
        for model in ("clip", None):
            out = Path(cls.tmp.name) / (model or "default")
            out.mkdir()
            for script, args in (("encode_query.py", [sample_tshirt(), "--web", "--allow-uncertain"]),
                                 ("encode_text.py", ["kırmızı kazak"])):
                result = run(script, *args, model=model, out_dir=out)
                assert result.returncode == 0, result.stderr[-800:]
            cls.outputs[model or "default"] = out

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def vector(self, model, name):
        import numpy as np
        return np.load(self.outputs[model] / name)[0]

    def test_image_and_text_vectors_come_from_the_search_model(self):
        for name in ("query_vector.npy", "text_query_vector.npy"):
            self.assertLess(float(self.vector("default", name) @ self.vector("clip", name)), 0.99, name)

    def test_type_evidence_is_still_computed_with_clip(self):
        scores = {m: json.loads((self.outputs[m] / "image_kind.json").read_text())["scores"] for m in self.outputs}
        self.assertEqual(scores["default"], scores["clip"])


if __name__ == "__main__":
    unittest.main()
