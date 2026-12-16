"""Ana arama modelinin yapılandırması.

Varsayılan FashionCLIP'tir. Eski CLIP sistemine dönmek için uygulamayı şu ortam değişkeniyle başlat:
    GIYBUL_SEARCH_MODEL=clip
ya da DEFAULT_MODEL değerini "clip" yap.

Her model yalnız kendi indeksi ve kataloğuyla kullanılır. Kıyafet/ayakkabı doğrulaması ve ürün türü
tahmini bu ayardan bağımsız olarak hep CLIP ile yapılır (image_validator.py, encode_query.py).
"""
import os
from dataclasses import dataclass
from pathlib import Path

from project_paths import CATALOG_PATH, INDEX_PATH, SHARED_EMBEDDINGS

DEFAULT_MODEL = "fashionclip"
VALIDATION_MODEL_NAME = "openai/clip-vit-base-patch32"


@dataclass(frozen=True)
class SearchModel:
    name: str
    model_name: str
    index_path: Path
    catalog_path: Path
    # En yüksek ham kosinüs bunun altındaysa "düşük benzerlik" uyarısı gösterilir (deneysel).
    low_similarity_threshold: float


MODELS = {
    "fashionclip": SearchModel(
        "fashionclip", "patrickjohncyh/fashion-clip",
        SHARED_EMBEDDINGS / "fashionclip" / "index.faiss", SHARED_EMBEDDINGS / "fashionclip" / "catalog.csv",
        0.60,
    ),
    "clip": SearchModel("clip", VALIDATION_MODEL_NAME, INDEX_PATH, CATALOG_PATH, 0.65),
}


def get_search_config(name=None):
    name = name or os.environ.get("GIYBUL_SEARCH_MODEL") or DEFAULT_MODEL
    if name not in MODELS:
        raise ValueError(f"Bilinmeyen arama modeli: {name!r}. Seçenekler: {', '.join(MODELS)}")
    config = MODELS[name]
    if not config.index_path.is_file() or not config.catalog_path.is_file():
        raise FileNotFoundError(
            f"{name} indeksi bulunamadı: {config.index_path.parent}. "
            "İndeksi oluşturun ya da GIYBUL_SEARCH_MODEL=clip ile başlatın."
        )
    return config


SEARCH = get_search_config()
