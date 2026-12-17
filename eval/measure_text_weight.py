"""Görsel + metin aramasında "metnin etkisi" değerlerini karşılaştırır (FashionCLIP ve SigLIP2).

Kullanım: .venv/bin/python eval/measure_text_weight.py
Sorgular: eval/cache/textcmp/queries.json içindeki "fotoğraf + renk adı" sorguları (hibrit_12, hibrit_60).
Ölçütler (ilk 10 sonuçta ortalama):
  tur      : beklenen ürün türü
  etiket   : tür + istenen renk, katalog etiketine göre
  piksel   : tür + istenen renk, görselin baskın renklerine göre
  benzerlik: sorgu fotoğrafı ile sonuç arasındaki CLIP kosinüsü (iki arama modelinden de bağımsız hakem)
İki model de aynı sıralama kurallarıyla (smart_search.rank_query) ve kendi indeksiyle çalışır.
Kodlama ayrı alt süreçlerde (PyTorch), arama ve puanlama bu süreçte (FAISS) yapılır.
"""
import csv
import json
import os
import subprocess
import sys
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("GIYBUL_SHARED_ROOT", str(ROOT))
os.environ["HF_HUB_OFFLINE"] = "1"
# Uygulamadaki CLIP ürün türü ipucu bu geçici klasörden okunur (bkz. fashion_catalog.infer_kind).
EVIDENCE_DIR = TemporaryDirectory(prefix="giybul-weight-")
os.environ["GIYBUL_QUERY_OUTPUT_DIR"] = EVIDENCE_DIR.name
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))

import faiss
import numpy as np

import scenarios_text_hybrid as sc
from image_ranking import read_features
from model_config import MODELS
from project_paths import SHARED_EMBEDDINGS, TYPE_EVIDENCE_PATH
from query_intent import parse_query
from smart_search import rank_query

OUT = ROOT / "eval" / "results" / "text_weight"
CACHE = ROOT / "eval" / "cache" / "text_weight"
WEIGHTS = (None, 0.4, 0.5, 0.6, 0.7, 1.0)
METRICS = ("tur", "etiket", "piksel", "benzerlik")


def name(weight):
    return "otomatik" if weight is None else f"%{round(weight * 100)}"


def encode(script, args, produced, target):
    if not target.is_file():
        with TemporaryDirectory() as folder:
            env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": folder, "PYTHONIOENCODING": "utf-8"}
            run = subprocess.run([sys.executable, str(ROOT / "src" / script), *args], env=env, cwd=ROOT,
                                 capture_output=True, text=True)
            if run.returncode:
                raise RuntimeError(f"{script} {args}: {run.stderr[-500:]}")
            np.save(target, np.load(Path(folder) / produced))
    vector = np.load(target).astype(np.float32).reshape(1, -1)
    faiss.normalize_L2(vector)
    return vector


def load(folder_index, folder_catalog):
    with open(folder_catalog, encoding="utf-8", newline="") as f:
        return faiss.read_index(str(folder_index)), list(csv.DictReader(f))


def type_scores(image, target):
    """encode_query.py'nin yazdığı CLIP ürün türü puanları (iki arama modeli için aynı)."""
    if not target.is_file():
        with TemporaryDirectory() as folder:
            env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": folder, "PYTHONIOENCODING": "utf-8"}
            subprocess.run([sys.executable, str(ROOT / "src" / "encode_query.py"), str(image), "--web",
                            "--allow-uncertain"], env=env, cwd=ROOT, check=True, capture_output=True)
            evidence = next(p for p in Path(folder).glob("*.json"))
            target.write_text(evidence.read_text(encoding="utf-8"), encoding="utf-8")
    return json.loads(target.read_text(encoding="utf-8"))["scores"]


def write_evidence(vector, scores):
    path = TYPE_EVIDENCE_PATH.with_name("query_vector.npy")
    np.save(path, vector)
    TYPE_EVIDENCE_PATH.write_text(json.dumps({"vector_sha256": sha256(path.read_bytes()).hexdigest(),
                                              "scores": scores}), encoding="utf-8")


def siglip_text(word):
    target = CACHE / f"siglip2_text_{word}.npy"
    if not target.is_file():
        subprocess.run([sys.executable, str(ROOT / "eval" / "siglip2_encode.py"), "text", word, str(target)],
                       cwd=ROOT, check=True, capture_output=True)
    return np.load(target).astype(np.float32).reshape(1, -1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    queries = [q for q in json.loads((ROOT / "eval/cache/textcmp/queries.json").read_text())["queries"]
               if q["set"] in ("hibrit_12", "hibrit_60")]
    siglip = SHARED_EMBEDDINGS / "siglip2"
    searchers = {
        "fashionclip": load(MODELS["fashionclip"].index_path, MODELS["fashionclip"].catalog_path),
        "siglip2": load(siglip / "index.faiss", siglip / "catalog.csv"),
    }
    judge_index, judge_products = load(MODELS["clip"].index_path, MODELS["clip"].catalog_path)
    judge_row = {p["image_path"]: i for i, p in enumerate(judge_products)}
    sc.CATALOG, sc.ITEM = judge_products, {p["image_path"]: p for p in judge_products}
    sc.read_features = lru_cache(maxsize=None)(read_features)
    siglip_row = {p["image_path"]: i for i, p in enumerate(searchers["siglip2"][1])}

    rows = []
    for number, q in enumerate(queries):
        image = (ROOT / q["image"]).resolve()
        vectors = {
            "fashionclip": (
                encode("encode_query.py", [str(image), "--web", "--allow-uncertain"], "query_vector.npy",
                       CACHE / f"image_{number:03d}.npy"),
                encode("encode_text.py", [q["text"]], "text_query_vector.npy", CACHE / f"text_{q['text']}.npy"),
            ),
            # Sorgu görselleri katalogdan olduğu için SigLIP2 görsel vektörü indeksten alınır.
            "siglip2": (searchers["siglip2"][0].reconstruct(siglip_row[q["image"]]).reshape(1, -1),
                        siglip_text(q["text"])),
        }
        kinds = type_scores(image, CACHE / f"kinds_{number:03d}.json")
        query_judge = judge_index.reconstruct(judge_row[q["image"]])
        row = {"set": q["set"], "image": q["image"], "text": q["text"], "kind": q["kind"]}
        for model, (index, products) in searchers.items():
            visual, text = vectors[model]
            write_evidence(visual, kinds)
            row[model] = {}
            for weight in WEIGHTS:
                results, _ = rank_query(index, products, text, parse_query(q["text"]), image_path=image,
                                        visual_vector=visual, text_weight=weight)
                scores = sc.judge(results, q["kind"], q["color"], q["negative"])
                similar = [float(judge_index.reconstruct(judge_row[r["image_path"]]) @ query_judge) for r in results]
                row[model][name(weight)] = {**scores, "benzerlik": float(np.mean(similar)) if similar else 0.0,
                                            "sonuclar": [r["image_path"] for r in results]}
        rows.append(row)
        if number % 10 == 9:
            print(f"{number + 1}/{len(queries)} sorgu", flush=True)

    (OUT / "rows.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    picks = np.random.default_rng(0).integers(0, len(rows), (10000, len(rows)))

    def compare(model, label, base_model, base_label, metric):
        values = np.array([r[model][label][metric] for r in rows])
        delta = values - np.array([r[base_model][base_label][metric] for r in rows])
        low, high = np.percentile(delta[picks].mean(axis=1), [2.5, 97.5])
        return float(values.mean()), {"fark": float(delta.mean()), "low": float(low), "high": float(high)}

    summary = {"sorgu": len(rows)}
    for model in searchers:
        summary[model] = {}
        print(f"\n{model}\n{'ağırlık':10}" + "".join(f"{m:>16}" for m in METRICS))
        for weight in WEIGHTS:
            label = name(weight)
            summary[model][label] = {}
            cells = []
            for metric in METRICS:
                mean, diff = compare(model, label, model, "otomatik", metric)
                summary[model][label][metric] = {"ortalama": mean, "otomatikten": diff}
                cells.append(f"{mean:>15.3f}" + ("*" if diff["low"] > 0 or diff["high"] < 0 else " "))
            print(f"{label:10}" + "".join(cells))
    summary["siglip2_eksi_fashionclip"] = {
        name(w): {m: compare("siglip2", name(w), "fashionclip", name(w), m)[1] for m in METRICS} for w in WEIGHTS
    }
    print("\nSigLIP2 - FashionCLIP (aynı ağırlıkta; * anlamlı fark)")
    for label, metrics in summary["siglip2_eksi_fashionclip"].items():
        print(f"{label:10}" + "".join(
            f"{d['fark']:>+15.3f}" + ("*" if d["low"] > 0 or d["high"] < 0 else " ") for d in metrics.values()))
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("BİTTİ:", len(rows), "sorgu")


if __name__ == "__main__":
    main()
