import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Veri proje klasorunun icindedir; baska bir kopyadaki veriyi kullanmak icin GIYBUL_SHARED_ROOT verilir.
SHARED_ROOT = Path(os.environ.get("GIYBUL_SHARED_ROOT") or ROOT).expanduser().resolve()
SHARED_EMBEDDINGS = SHARED_ROOT / "data" / "embeddings"
INDEX_PATH = SHARED_EMBEDDINGS / "full_index.faiss"
CATALOG_PATH = SHARED_EMBEDDINGS / "full_catalog.csv"
QUERY_OUTPUT_DIR = Path(os.environ.get("GIYBUL_QUERY_OUTPUT_DIR") or ROOT / "data" / "embeddings")

TYPE_EVIDENCE_PATH = QUERY_OUTPUT_DIR / "image_kind.json"


def catalog_image_path(path):
    return SHARED_ROOT / path
