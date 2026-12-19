"""30 sabit sorguyu her aşamanın kod kopyasıyla çalıştırır (arama uygulamadaki gibi ayrı süreçlerde).

    .venv/bin/python eval/results/color_stages/calistir.py
Aşamalar: baslangic, A (renk sözlüğü), AB (+ kademeli puan), ABC (AB kodu + hibritte metin %50).
"""
import csv
import json
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from fashion_catalog import product_kind  # noqa: E402
from product_views import view_of  # noqa: E402

TEXT = [("kırmızı kazak", "sweater"), ("bordo kazak", "sweater"), ("kırmızı elbise", "dress"), ("bordo elbise", "dress"),
        ("beyaz pantolon", "trousers"), ("krem pantolon", "trousers"), ("mavi gömlek", "shirt"), ("lacivert gömlek", "shirt"),
        ("pembe etek", "skirt"), ("fuşya etek", "skirt"), ("bej ceket", "jacket"), ("gri ceket", "jacket"),
        ("kırmızı çizgili kazak", "sweater"), ("beyaz spor ayakkabı", "sneakers")]
HYBRID = [("kazak", "kırmızı"), ("kazak", "bordo"), ("pantolon", "krem"), ("pantolon", "beyaz"), ("gomlek", "lacivert"),
          ("gomlek", "mavi"), ("etek", "fuşya"), ("etek", "pembe"), ("ceket", "bej"), ("ceket", "gri"),
          ("ayakkabi", "beyaz"), ("ayakkabi", "kırmızı")]
IMAGE = ["elbise", "kazak", "etek", "ayakkabi"]
SOURCE_KINDS = {"kazak": "sweater", "pantolon": "trousers", "gomlek": "shirt", "etek": "skirt",
                "ceket": "jacket", "elbise": "dress", "ayakkabi": "sneakers"}


def queries():
    path = OUT / "sorgular.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    rows = list(csv.DictReader(open(ROOT / "data/embeddings/fashionclip/catalog.csv", encoding="utf-8")))
    rng = random.Random(7)
    sources = {}
    for name, kind in SOURCE_KINDS.items():
        pool = [r for r in rows if product_kind(r) == kind and view_of(r["image_path"]) not in ("back", "side")
                and (r["category"] == "shoes" or r["color"] in ("Black", "Olive"))]
        sources[name] = rng.choice(pool)["image_path"]
    found = [{"id": f"m{i:02}", "mode": "text", "text": t, "kind": k} for i, (t, k) in enumerate(TEXT, 1)]
    found += [{"id": f"h{i:02}", "mode": "hybrid", "text": t, "kind": SOURCE_KINDS[s], "image": sources[s]}
              for i, (s, t) in enumerate(HYBRID, 1)]
    found += [{"id": f"g{i:02}", "mode": "image", "text": "", "kind": SOURCE_KINDS[s], "image": sources[s]}
              for i, s in enumerate(IMAGE, 1)]
    path.write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
    return found


def run(query, stage):
    source = OUT / "kod" / ("AB" if stage == "ABC" else stage) / "src"
    image = str(ROOT / query["image"]) if "image" in query else None
    steps = {"text": [("encode_text.py", query["text"]), ("search_text.py", query["text"])],
             "image": [("encode_query.py", image, "--web", "--allow-uncertain"), ("search_faiss.py", image)],
             "hybrid": [("encode_query.py", image, "--web", "--allow-uncertain"), ("encode_text.py", query["text"]),
                        ("search_hybrid.py", image, query["text"],
                         *(["--text-weight=0.5"] if stage == "ABC" else []))]}[query["mode"]]
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": tmp, "GIYBUL_SHARED_ROOT": str(ROOT),
               "HF_HUB_OFFLINE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        start = time.perf_counter()
        for script, *args in steps:
            done = subprocess.run([sys.executable, str(source / script), *args], env=env, capture_output=True, text=True)
            assert done.returncode == 0, (query["id"], stage, script, done.stderr[-800:])
        seconds = time.perf_counter() - start
        name = {"text": "text_search_results", "image": "search_results", "hybrid": "hybrid_search_results"}[query["mode"]]
        results = json.loads((Path(tmp) / f"{name}.json").read_text(encoding="utf-8"))["results"]
    return {"seconds": seconds, "results": [r["image_path"] for r in results]}


def main():
    found = {}
    for number, query in enumerate(queries()):
        stages = ["baslangic", "A", "AB"] + (["ABC"] if query["mode"] == "hybrid" else [])
        turn = number % len(stages)
        done = {stage: run(query, stage) for stage in stages[turn:] + stages[:turn]}  # sıra her sorguda döner
        done.setdefault("ABC", done["AB"])  # C yalnız hibriti değiştirir
        found[query["id"]] = done
        (OUT / "sonuclar.json").write_text(json.dumps(found, ensure_ascii=False), encoding="utf-8")
        print(query["id"], query["text"], {s: round(done[s]["seconds"], 1) for s in stages}, flush=True)


if __name__ == "__main__":
    main()
