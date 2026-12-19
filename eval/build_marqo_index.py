"""Marqo parçalarından ayrı FAISS indeksi ve katalog (PyTorch yok). Mevcut indekslere dokunmaz."""
import json
import shutil
from pathlib import Path

import faiss
import numpy as np

EMB = Path(__file__).resolve().parent.parent / "data" / "embeddings"
OUT = EMB / "marqo_fashionsiglip"

manifest = json.loads((OUT / "manifest.json").read_text())
vectors = np.concatenate([np.load(p)["vectors"] for p in sorted((OUT / "parts").glob("part_??????.npz"))])
reference = faiss.read_index(str(EMB / "fashionclip" / "index.faiss"))
assert len(vectors) == manifest["catalog_rows"] == reference.ntotal, "Satır sayıları uyuşmuyor"
assert np.isfinite(vectors).all() and np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4), "Bozuk vektör"
assert reference.metric_type == faiss.METRIC_INNER_PRODUCT
index = faiss.IndexFlatIP(vectors.shape[1])
index.add(vectors)
faiss.write_index(index, str(OUT / "index.faiss"))
shutil.copyfile(EMB / "fashionclip" / "catalog.csv", OUT / "catalog.csv")
print(f"İndeks: {index.ntotal} vektör, {index.d} boyut")
