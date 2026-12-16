"""CLIP'in ilk N adayında doğru ürünlerin bulunma oranı (tüm katalog, FAISS).

Her sorgu için, aynı ürünün (item_ID grubu) diğer fotoğraflarından kaçı CLIP'in ilk N sonucunda?
 - hit: en az bir doğru fotoğraf ilk N içinde mi (sorguların yüzdesi)
 - kapsam: doğru fotoğrafların ilk N içinde bulunan oranı (sorgu ortalaması)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
import numpy as np

import evaluate_retrieval as ev
from product_views import HIDDEN_VIEWS, view_of

CUTOFFS = (10, 50, 100, 200, 500)


def main():
    ctx = ev.load_context()
    queries = ev.build_queries(ctx, 200, 42)
    maxn = max(CUTOFFS)
    stats = {n: {"hit": [], "cover": [], "vhit": [], "vcover": []} for n in CUTOFFS}
    for item in queries:
        q = item["query"]
        vector = ctx["index"].reconstruct(q).reshape(1, -1).astype(np.float32)
        _, indices = ctx["index"].search(vector, maxn + 1)
        ranked = [int(p) for p in indices[0] if p >= 0 and int(p) != q][:maxn]
        for n in CUTOFFS:
            top = set(ranked[:n])
            found = item["relevant"] & top
            stats[n]["hit"].append(bool(found))
            stats[n]["cover"].append(len(found) / len(item["relevant"]))
            if item["visible"]:
                stats[n]["vhit"].append(bool(item["visible"] & top))
                stats[n]["vcover"].append(len(item["visible"] & top) / len(item["visible"]))
    print("CLIP aday havuzu (tüm katalog, 102.615 görsel, 200 sorgu)")
    print(f"{'İlk N':>7}{'Hit (tüm)':>12}{'Kapsam (tüm)':>15}{'Hit (gösterilebilir)':>22}{'Kapsam (gösterilebilir)':>25}")
    rows = {}
    for n in CUTOFFS:
        r = {k: float(np.mean(v)) for k, v in stats[n].items()}
        rows[n] = r
        print(f"{n:7d}{r['hit']:12.3f}{r['cover']:15.3f}{r['vhit']:22.3f}{r['vcover']:25.3f}")
    out = ROOT / "eval" / "results" / "pool_recall_clip.json"
    out.write_text(json.dumps({str(k): v for k, v in rows.items()}, indent=2), encoding="utf-8")
    print("Kaydedildi:", out)


if __name__ == "__main__":
    main()
