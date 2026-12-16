"""SigLIP2 indeksinin doğrulanması. İki adım ayrı süreçte: 'embed' (PyTorch) ve 'verify' (FAISS)."""
import csv
import json
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import CATALOG_PATH, SHARED_EMBEDDINGS, catalog_image_path

OUT = SHARED_EMBEDDINGS / "siglip2"
CHECK = ROOT / "eval" / "cache" / "siglip2_check.npz"
products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))

if sys.argv[1] == "embed":
    from embed_full_siglip2 import embed, load_image, load_model
    sample = [p for p in random.Random(5).sample(range(len(products)), 205)
              if catalog_image_path(products[p]["image_path"]).is_file()][:200]
    model, processor = load_model()
    np.savez(CHECK, sample=np.array(sample), vectors=np.concatenate(
        [embed(model, processor, [load_image(catalog_image_path(products[p]["image_path"])) for p in sample[i:i + 32]])
         for i in range(0, len(sample), 32)]))
    print("hazır")
else:
    import faiss
    index = faiss.read_index(str(OUT / "index.faiss"))
    catalog = list(csv.DictReader(open(OUT / "catalog.csv", encoding="utf-8", newline="")))
    missing = set(json.loads((OUT / "manifest.json").read_text())["missing_positions"])
    vectors = index.reconstruct_n(0, index.ntotal)
    data = np.load(CHECK)
    row_of = {int(r["full_position"]): i for i, r in enumerate(catalog)}
    rows = [row_of[int(p)] for p in data["sample"]]
    cosine = (vectors[rows] * data["vectors"]).sum(axis=1)
    scores, found = index.search(data["vectors"].astype(np.float32), 1)
    result = {
        "vektor": index.ntotal, "boyut": index.d, "eksik": len(missing),
        "sayilar_esit": index.ntotal == len(catalog) == len(products) - len(missing),
        "katalog_sirasi_dogru": [{k: v for k, v in r.items() if k != "full_position"} for r in catalog]
                                == [p for i, p in enumerate(products) if i not in missing],
        "tum_dosyalar_diskte": all(catalog_image_path(r["image_path"]).is_file() for r in catalog),
        "vektorler_sonlu_ve_birim": bool(np.isfinite(vectors).all() and np.abs(np.linalg.norm(vectors, axis=1) - 1).max() < 1e-4),
        "bagimsiz_200_ornek_min_kosinus": float(cosine.min()),
        "kendini_ilk_sirada_bulma": float(np.mean([(f == r) or s <= c + 1e-5 for f, r, s, c in zip(found[:, 0], rows, scores[:, 0], cosine)])),
    }
    print(json.dumps(result, ensure_ascii=False, indent=1))
    (ROOT / "eval" / "results" / "siglip2_full" / "index_check.json").write_text(json.dumps(result, indent=2))
    if not all(v is not False for v in result.values()) or cosine.min() < 0.999:
        raise SystemExit("Doğrulama BAŞARISIZ")
