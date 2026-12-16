"""Geçici test arayüzü, 2. adım (FAISS, PyTorch YOK): mevcut CLIP indeksinden ilk 100 adayı getirir.

Kullanım: compare_candidates.py <sorgu_gorseli> <cikti.json>
Girdi: GIYBUL_QUERY_OUTPUT_DIR içindeki query_vector.npy (encode_query.py çıktısı). Mevcut indeks yalnızca OKUNUR.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import faiss
import numpy as np

from project_paths import CATALOG_PATH, INDEX_PATH, QUERY_OUTPUT_DIR, catalog_image_path

K = 100
query_image = Path(sys.argv[1]).resolve()
vector = np.ascontiguousarray(np.load(QUERY_OUTPUT_DIR / "query_vector.npy").reshape(1, -1), dtype=np.float32)
faiss.normalize_L2(vector)
index = faiss.read_index(str(INDEX_PATH))
products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
scores, indices = index.search(vector, K + 25)
out = []
for score, position in zip(scores[0], indices[0]):
    if position < 0:
        continue
    path = catalog_image_path(products[int(position)]["image_path"])
    if not path.is_file() or path.resolve() == query_image:  # eksik dosya ve sorgunun kendisi atlanır
        continue
    out.append({"pos": int(position), "clip": float(score)})
    if len(out) == K:
        break
Path(sys.argv[2]).write_text(json.dumps(out))
