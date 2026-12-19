"""Eşleştirilmiş bootstrap güven aralıkları (aynı sorgular üzerinde varyant farkları).

Girdi: eval/results/retrieval_n200_seed42.json (evaluate_retrieval.py çıktısı, sorgu bazlı değerlerle).
Her fark = (A varyantı - B varyantı); sorgular 10.000 kez yerine koyarak yeniden örneklenir.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "eval" / "results" / "retrieval_n200_seed42.json"
N_BOOT = 10000

# (A, B, açıklama): A - B farkı ölçülür.
PAIRS = [
    ("sistem_tum_gorunum", "clip", "Mevcut sistem - yalnızca CLIP (filtresiz)"),
    ("siglip2_tum_gorunum", "sistem_tum_gorunum", "CLIP adayları+SigLIP2 - mevcut sistem (filtresiz)"),
    ("sistem+siglip2_tum_gorunum", "sistem_tum_gorunum", "Birleşik - mevcut sistem (filtresiz)"),
    ("siglip2", "sistem", "CLIP adayları+SigLIP2 - mevcut sistem (filtreli)"),
    ("sistem+siglip2", "sistem", "Birleşik - mevcut sistem (filtreli)"),
    ("sistem+siglip2", "siglip2", "Birleşik - yalnızca SigLIP2 yeniden sıralama (filtreli)"),
]
METRICS = ("hit_at_10", "recall_at_10", "mrr")


def paired_ci(a, b, rng):
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    diff = np.array([x - y for x, y in pairs], dtype=float)
    boot = diff[rng.integers(0, len(diff), (N_BOOT, len(diff)))].mean(axis=1)
    low, high = np.percentile(boot, [2.5, 97.5])
    return diff.mean(), low, high, len(diff)


def main(path=RESULTS):
    results = json.loads(Path(path).read_text())["results"]
    rng = np.random.default_rng(0)
    out = []
    print(f"Eşleştirilmiş bootstrap, {N_BOOT} yeniden örnekleme, %95 güven aralığı. '*' = aralık 0'ı içermiyor.\n")
    for prefix, title in (("", "A) Doğru cevap: aynı ürünün tüm görünümleri"),
                          ("gorunur_", "B) Doğru cevap: yalnızca gösterilebilir görünümler")):
        print(title)
        print(f"{'Karşılaştırma':62}{'Metrik':>13}{'Fark':>9}{'%95 aralık':>20}")
        for a, b, text in PAIRS:
            if a not in results or b not in results:
                continue
            for metric in METRICS:
                key = prefix + metric
                mean, low, high, n = paired_ci(results[a]["per_query"][key], results[b]["per_query"][key], rng)
                star = "*" if low > 0 or high < 0 else " "
                print(f"{text:62}{metric:>13}{mean:+9.3f}   [{low:+.3f}, {high:+.3f}] {star}  n={n}")
                out.append({"set": prefix or "tum", "a": a, "b": b, "metric": metric,
                            "diff": mean, "ci_low": low, "ci_high": high, "n": n})
        print()
    target = Path(path).with_name("bootstrap_ci.json")
    target.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("Kaydedildi:", target)


if __name__ == "__main__":
    main(*sys.argv[1:])
