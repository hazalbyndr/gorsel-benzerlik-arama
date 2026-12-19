"""FashionCLIP parçalarından ayrı FAISS indeksi ve eşleşme kataloğu kurar (FAISS; PyTorch yok).

Çıktı: data/embeddings/fashionclip/index.faiss + catalog.csv
İndeksin i. vektörü catalog.csv'nin i. satırıdır. catalog.csv, full_catalog.csv'den diskte bulunmayan
görseller çıkarılmış halidir; asıl konum 'full_position' sütununda tutulur.
"""
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import faiss
import numpy as np

from project_paths import CATALOG_PATH, SHARED_EMBEDDINGS, catalog_image_path

OUT = SHARED_EMBEDDINGS / "fashionclip"


def main():
    products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
    positions, vectors, missing = [], [], []
    for part in sorted((OUT / "parts").glob("part_??????.npz")):
        data = np.load(part)
        positions += data["positions"].tolist()
        missing += data["missing"].tolist()
        vectors.append(data["vectors"])
    matrix = np.concatenate(vectors).astype(np.float32)

    absent = [i for i, p in enumerate(products) if not catalog_image_path(p["image_path"]).is_file()]
    assert sorted(missing) == absent, f"Eksik listesi uyuşmuyor: parçalar={missing} disk={absent}"
    assert positions == [i for i in range(len(products)) if i not in set(absent)], "Konumlar eksik/tekrarlı/sırasız"
    assert len(positions) == len(matrix)

    index = faiss.IndexFlatIP(matrix.shape[1])
    index.add(matrix)
    faiss.write_index(index, str(OUT / "index.faiss.tmp"))
    with open(OUT / "catalog.csv.tmp", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[*products[0], "full_position"])
        writer.writeheader()
        writer.writerows({**products[p], "full_position": p} for p in positions)
    os.replace(OUT / "index.faiss.tmp", OUT / "index.faiss")
    os.replace(OUT / "catalog.csv.tmp", OUT / "catalog.csv")

    manifest = json.loads((OUT / "manifest.json").read_text())
    manifest.update({"vectors": index.ntotal, "dim": index.d, "missing_positions": absent,
                     "missing_paths": [products[i]["image_path"] for i in absent]})
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(f"İndeks: {index.ntotal} vektör, boyut {index.d}; eksik {len(absent)}: {manifest['missing_paths']}")


if __name__ == "__main__":
    main()
