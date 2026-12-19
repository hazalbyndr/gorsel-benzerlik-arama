"""Mevcut FAISS indekslerindeki vektorleri deney onbellegine okur (yalniz FAISS sureci)."""
from pathlib import Path
import faiss, numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; CACHE = Path(__file__).resolve().parent / "cache"
fc = faiss.read_index(str(ROOT / "data/embeddings/fashionclip/index.faiss"))
np.save(CACHE / "fc.npy", fc.reconstruct_n(0, fc.ntotal).astype(np.float32))
clip = faiss.read_index(str(ROOT / "data/embeddings/full_index.faiss"))
vectors = clip.reconstruct_n(0, clip.ntotal).astype(np.float32)
a = pd.read_csv(ROOT / "data/embeddings/fashionclip/catalog.csv"); b = pd.read_csv(ROOT / "data/embeddings/full_catalog.csv")
where = dict(zip(b.image_path, range(len(b))))
np.save(CACHE / "clip.npy", vectors[[where[p] for p in a.image_path]])
print("tamam", fc.ntotal)
