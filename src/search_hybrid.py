import sys
from pathlib import Path

import numpy as np

from search_text import search_text


from project_paths import QUERY_OUTPUT_DIR

IMAGE_VECTOR_PATH = QUERY_OUTPUT_DIR / "query_vector.npy"
TEXT_VECTOR_PATH = QUERY_OUTPUT_DIR / "text_query_vector.npy"

HYBRID_VECTOR_PATH = (
    QUERY_OUTPUT_DIR / "hybrid_query_vector.npy"
)

RESULTS_PATH = (
    QUERY_OUTPUT_DIR / "hybrid_search_results.json"
)

IMAGE_WEIGHT = 0.35
TEXT_WEIGHT = 0.65


COMPOSED_VECTOR_PATH = QUERY_OUTPUT_DIR / "query_vector_composed.npz"


def load_composed_vector():
    """encode_text'in yazdigi, ozelligi degistirilmis sorgu vektoru; bayat veya kapaliysa None."""
    from hashlib import sha256

    import attributes

    if not attributes.arithmetic_enabled() or not COMPOSED_VECTOR_PATH.is_file():
        return None
    with np.load(COMPOSED_VECTOR_PATH) as data:
        if str(data["source_sha256"]) != sha256(IMAGE_VECTOR_PATH.read_bytes()).hexdigest():
            return None
        return data["vector"].astype(np.float32).reshape(1, -1)


def normalize(vector):

    norm = np.linalg.norm(vector)

    if not np.isfinite(norm) or norm == 0:
        raise ValueError("Gecersiz embedding.")

    return vector / norm


def create_hybrid_vector():

    # Gorsel embedding
    image_vector = np.load(IMAGE_VECTOR_PATH)
    image_vector = image_vector.astype(np.float32)
    image_vector = image_vector.reshape(1, -1)

    # Metin embedding
    text_vector = np.load(TEXT_VECTOR_PATH)
    text_vector = text_vector.astype(np.float32)
    text_vector = text_vector.reshape(1, -1)

    # Boyut kontrolu
    if image_vector.shape != (1, 512):
        raise ValueError("Gorsel embedding boyutu hatali.")

    if text_vector.shape != (1, 512):
        raise ValueError("Metin embedding boyutu hatali.")

    image_vector = normalize(image_vector)
    text_vector = normalize(text_vector)

    # Agirlikli vektor birlestirme
    hybrid_vector = (
        IMAGE_WEIGHT * image_vector
        + TEXT_WEIGHT * text_vector
    )

    # L2 normalizasyonu
    hybrid_vector = normalize(hybrid_vector)

    hybrid_vector = hybrid_vector.astype(np.float32)

    np.save(HYBRID_VECTOR_PATH, hybrid_vector)

    print("Gorsel agirligi:", IMAGE_WEIGHT)
    print("Metin agirligi:", TEXT_WEIGHT)
    print("Vektor boyutu:", hybrid_vector.shape)
    print("Vektor normu:", np.linalg.norm(hybrid_vector))

    return hybrid_vector


if __name__ == "__main__":
    # Istege bagli: --text-weight=0.6 (yoksa agirliklar metne gore otomatik secilir).
    text_weight = next((float(a.split("=", 1)[1]) for a in sys.argv if a.startswith("--text-weight=")), None)
    # Istege bagli: --region-color=score|full (yalniz tiklayarak urun secme akisi).
    region_color = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--region-color=")), None)
    sys.argv = [a for a in sys.argv if not a.startswith(("--text-weight=", "--region-color="))]

    if len(sys.argv) >= 3:
        visual = normalize(np.load(IMAGE_VECTOR_PATH).astype(np.float32)).reshape(1, -1)
        source = visual
        composed = load_composed_vector()
        if composed is not None:
            visual = composed  # ozelligi degistirilmis sorgu vektoru (deneysel; GIYBUL_ATTR_ARITH=1)
        search_text(
            query_path=TEXT_VECTOR_PATH,
            results_path=RESULTS_PATH,
            search_mode="hybrid",
            text=" ".join(sys.argv[2:]),
            image_path=Path(sys.argv[1]).resolve(),
            visual_vector=visual,
            source_vector=source,
            text_weight=text_weight,
            region_color=region_color,
        )
        sys.exit(0)

    create_hybrid_vector()

    search_text(
        query_path=HYBRID_VECTOR_PATH,
        results_path=RESULTS_PATH,
        search_mode="hybrid"
    )