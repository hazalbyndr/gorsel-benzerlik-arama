"""DeepFashion fotoğraflarının görünümünü (ön, arka, yan...) bulur.

`data/metadata.csv` içindeki `item_ID` alanı görünümü taşır, örneğin
`MEN_Denim_id_00000080_01_3_back`. Ayakkabı görselleri bu dosyada yoktur ve
tek görünüm sayılır.
"""
import csv
import re
from functools import lru_cache
from pathlib import PurePosixPath

from project_paths import SHARED_ROOT

METADATA_PATH = SHARED_ROOT / "data" / "metadata.csv"
HIDDEN_VIEWS = {"back", "side"}


@lru_cache(maxsize=1)
def _views():
    if not METADATA_PATH.is_file():
        return {}
    with open(METADATA_PATH, encoding="utf-8", newline="") as f:
        return {
            row["filename"]: re.sub(r".*_\d+_\d+_", "", row["item_ID"])
            for row in csv.DictReader(f)
        }


def view_of(image_path):
    """Katalog yolundan görünümü döndürür; bilinmiyorsa boş metin."""
    return _views().get(PurePosixPath(str(image_path).replace("\\", "/")).name, "")


def prefer_front_views(results, top_k):
    """Arka ve yan görünümleri, yeterli ön görünüm varsa listeden çıkarır.

    Sıralama korunur. Ön görünüm sayısı top_k'dan azsa arka/yan fotoğraflar
    listenin sonunda yer alır, böylece sonuç sayısı düşmez.
    """
    front = [r for r in results if view_of(r["image_path"]) not in HIDDEN_VIEWS]
    if len(front) >= top_k:
        return front
    hidden = [r for r in results if view_of(r["image_path"]) in HIDDEN_VIEWS]
    return front + hidden
