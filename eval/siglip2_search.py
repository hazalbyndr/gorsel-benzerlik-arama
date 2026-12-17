"""Test ekranı için SigLIP2 tam katalog araması (FAISS süreci; PyTorch burada yok).

Kullanım: python eval/siglip2_search.py <sorgu.npy> <sonuç.json> [adet] [sorgu görseli]
Sorgu görseli verilirse ilk 100 aday ana uygulamanın renk/şekil sıralamasıyla yeniden dizilir.

Görsel + metin: python eval/siglip2_search.py <görsel.npy> <sonuç.json> <adet> --text <metin.npy> <metin ağırlığı 0-1>
"""
import csv
import json
import sys
from pathlib import Path

import faiss
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from image_ranking import rerank_images  # noqa: E402
from project_paths import SHARED_EMBEDDINGS, catalog_image_path  # noqa: E402

FOLDER = SHARED_EMBEDDINGS / "siglip2"


def scaled(values):
    """Puanları 0-1 aralığına çeker: görsel-görsel ve görsel-metin kosinüsleri farklı ölçektedir."""
    return (values - values.min()) / max(float(values.max() - values.min()), 1e-9)


def hybrid(index, image_vector, text_vector, weight, count):
    """Görsele ve metne en yakın 1000'er adayın birleşimini iki puanın ağırlıklı toplamıyla dizer."""
    pool = np.unique(np.concatenate([index.search(v, 1000)[1][0] for v in (image_vector, text_vector)]))
    pool = pool[pool >= 0].astype(np.int64)
    vectors = index.reconstruct_batch(pool)
    scores = (1 - weight) * scaled(vectors @ image_vector[0]) + weight * scaled(vectors @ text_vector[0])
    order = np.argsort(-scores)[:count]
    return scores[order], pool[order]


def main():
    vector, out = np.load(sys.argv[1]), sys.argv[2]
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    text = sys.argv[5:7] if sys.argv[4:5] == ["--text"] else None
    query_image = sys.argv[4] if len(sys.argv) > 4 and not text else None
    index = faiss.read_index(str(FOLDER / "index.faiss"))
    with open(FOLDER / "catalog.csv", encoding="utf-8", newline="") as f:
        products = list(csv.DictReader(f))
    assert index.ntotal == len(products), "İndeks ve katalog satır sayısı uyuşmuyor"
    if text:
        scores, positions = hybrid(index, vector, np.load(text[0]), float(text[1]), count)
    else:
        scores, positions = (x[0] for x in index.search(vector, 100 if query_image else count))
    results = [{**products[p], "score": float(s)} for s, p in zip(scores, positions) if p >= 0]
    if query_image:
        results = [r for r in results if catalog_image_path(r["image_path"]).is_file()]
        results = rerank_images(query_image, results)[:count]
    Path(out).write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
