"""Düşük benzerlik uyarısı eşiği için deneysel kalibrasyon. İki adım ayrı süreçte: embed (PyTorch), report (FAISS).

Kümeler (hepsi yerel dosya):
  kapsam_ici  : Myntra giyim/ayakkabı küçük görselleri (60x80), rastgele 300
  kapsam_disi : Myntra çanta/saat/gözlük/takı/cüzdan/kemer/parfüm, rastgele 300 (kataloğumuzda yok)
  gercek      : 36 gerçek fotoğraf kırpığı (kapsam içi)
  katalog     : katalogdan rastgele 200 görsel (kendisi hariç arama)
"""
import csv
import json
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import CATALOG_PATH, catalog_image_path

MYNTRA = Path.home() / "Downloads" / "archive" / "myntradataset"
CACHE = ROOT / "eval" / "cache" / "threshold.npz"
OUT = ROOT / "eval" / "results" / "integration"
products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))

if sys.argv[1] == "embed":
    import os
    os.environ["HF_HUB_OFFLINE"] = "1"
    from fashionclip_text_real import Encoder, Image
    styles = list(csv.DictReader(open(MYNTRA / "styles.csv", encoding="utf-8", errors="ignore")))
    exists = lambda r: (MYNTRA / "images" / f"{r['id']}.jpg").is_file()
    inside = [r for r in styles if exists(r) and (r["masterCategory"] == "Footwear" or r["subCategory"] in ("Topwear", "Bottomwear", "Dress"))]
    outside = [r for r in styles if exists(r) and r["subCategory"] in ("Bags", "Watches", "Eyewear", "Jewellery", "Wallets", "Belts", "Fragrance")]
    rng = random.Random(21)
    catalog = [p for p in random.Random(22).sample(range(len(products)), 205) if catalog_image_path(products[p]["image_path"]).is_file()][:200]
    sets = {
        "kapsam_ici": [MYNTRA / "images" / f"{r['id']}.jpg" for r in rng.sample(inside, 300)],
        "kapsam_disi": [MYNTRA / "images" / f"{r['id']}.jpg" for r in rng.sample(outside, 300)],
        "gercek": [j["crop"] for j in json.loads((ROOT / "eval/cache/real/candidates.json").read_text())],
        "katalog": [catalog_image_path(products[p]["image_path"]) for p in catalog],
    }
    data = {"catalog_positions": np.array(catalog)}
    for key in ("clip", "fashionclip"):
        encoder = Encoder(key)
        for name, paths in sets.items():
            data[f"{key}:{name}"] = encoder.images([Image.open(p).convert("RGB") for p in paths])
        print(key, "hazır", flush=True)
    np.savez(CACHE, **data)
else:
    import faiss
    from model_config import get_search_config
    data = np.load(CACHE)
    names = ("kapsam_ici", "kapsam_disi", "gercek", "katalog")
    best, report = {}, {}
    for key in ("clip", "fashionclip"):
        config = get_search_config(key)
        index = faiss.read_index(str(config.index_path))
        rows = list(csv.DictReader(open(config.catalog_path, encoding="utf-8", newline="")))
        row_path = [r["image_path"] for r in rows]
        for name in names:
            scores, found = index.search(data[f"{key}:{name}"].astype(np.float32), 5)
            if name == "katalog":
                own = [products[p]["image_path"] for p in data["catalog_positions"]]
                best[key, name] = np.array([next(float(s) for s, i in zip(sc, fd) if row_path[i] != o) for sc, fd, o in zip(scores, found, own)])
            else:
                best[key, name] = scores[:, 0].astype(float)
        report[key] = {"ortanca": {n: round(float(np.median(best[key, n])), 3) for n in names},
                       "yuzde5": {n: round(float(np.percentile(best[key, n], 5)), 3) for n in names}}
    for key, grid in (("clip", [0.65]), ("fashionclip", [round(x, 2) for x in np.arange(0.40, 0.701, 0.01)])):
        for t in grid:
            rates = {n: float(np.mean(best[key, n] < t)) for n in names}
            report[key].setdefault("esik", {})[f"{t:.2f}"] = rates
    # Kural: kapsam içi (Myntra) ve kapsam dışını en iyi ayıran eşik (dengeli doğruluk)
    balanced = {t: (1 - r["kapsam_ici"] + r["kapsam_disi"]) / 2 for t, r in report["fashionclip"]["esik"].items()}
    report["en_iyi_ayrim"] = max(balanced, key=balanced.get)
    report["dengeli_dogruluk"] = {"fashionclip": balanced,
                                  "clip_0.65": (1 - report["clip"]["esik"]["0.65"]["kapsam_ici"] + report["clip"]["esik"]["0.65"]["kapsam_disi"]) / 2}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "threshold.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("clip", "en_iyi_ayrim")} | {"fc_ozet": {k: report["fashionclip"][k] for k in ("ortanca", "yuzde5")}}, ensure_ascii=False))
    for t, r in report["fashionclip"]["esik"].items():
        print(t, {n: round(v, 3) for n, v in r.items()}, round(balanced[t], 3))
    print("CLIP 0.65 dengeli:", round(report["dengeli_dogruluk"]["clip_0.65"], 3))
