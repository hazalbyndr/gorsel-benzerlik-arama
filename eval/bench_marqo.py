"""Sorgu süresi, tepe RAM ve indeks boyutu: her ölçüm ayrı süreçte (uygulamadaki gibi CPU).

Çalıştırma: .venv/bin/python eval/bench_marqo.py
"encode": model yükle + 1 görsel + 1 metin kodla. "search": indeks+katalog yükle + 100 sorgu.
CLIP doğrulama süreci iki seçenekte de aynı olduğu için dahil değildir.
"""
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EMB = ROOT / "data" / "embeddings"
INDEXES = {"fashionclip": EMB / "fashionclip", "marqo": EMB / "marqo_fashionsiglip"}


def child(step, model):
    start = time.perf_counter()
    if step == "encode":
        import torch
        from PIL import Image
        image = Image.open(ROOT / "data/images/000000.jpg").convert("RGB")
        if model == "marqo":
            import open_clip
            local = "local-dir:" + (ROOT / "eval/cache/marqo_path.txt").read_text()
            net, _, preprocess = open_clip.create_model_and_transforms(local)
            net.eval()
            tokens = open_clip.get_tokenizer(local)(["white clothing or footwear"])
            loaded = time.perf_counter()
            with torch.inference_mode():
                net.encode_image(preprocess(image)[None])
                net.encode_text(tokens)
        else:
            from transformers import CLIPModel, CLIPProcessor
            name = "patrickjohncyh/fashion-clip"
            net, processor = CLIPModel.from_pretrained(name).eval(), CLIPProcessor.from_pretrained(name)
            loaded = time.perf_counter()
            with torch.inference_mode():
                net.get_image_features(**processor(images=image, return_tensors="pt"))
                net.get_text_features(**processor(text=["white clothing or footwear"], return_tensors="pt"))
        result = {"yukleme": loaded - start, "kodlama": time.perf_counter() - loaded}
    else:
        import csv
        import faiss
        index = faiss.read_index(str(INDEXES[model] / "index.faiss"))
        list(csv.DictReader(open(INDEXES[model] / "catalog.csv", encoding="utf-8", newline="")))
        queries = index.reconstruct_batch(__import__("numpy").arange(0, 100000, 1000))
        loaded = time.perf_counter()
        for q in queries:
            index.search(q[None], 100)
        result = {"yukleme": loaded - start, "arama_ms": (time.perf_counter() - loaded) / len(queries) * 1000}
    print("SONUC " + json.dumps(result))


def main():
    report = {}
    env = {**os.environ, "HF_HUB_OFFLINE": "1"}
    for model, folder in INDEXES.items():
        report[model] = {"indeks_MB": (folder / "index.faiss").stat().st_size / 1e6}
        for step in ("encode", "search"):
            runs = []
            for _ in range(5):
                extra = {"PYTHONPATH": str(ROOT / "eval/cache/marqo_deps")} if model == "marqo" else {}
                start = time.perf_counter()
                run = subprocess.run(["/usr/bin/time", "-l", sys.executable, __file__, step, model],
                                     capture_output=True, text=True, env={**env, **extra}, cwd=ROOT, check=True)
                values = json.loads(re.search(r"SONUC (.*)", run.stdout)[1])
                values["surec_sn"] = time.perf_counter() - start
                values["tepe_RAM_GB"] = int(re.search(r"(\d+)\s+peak memory footprint", run.stderr)[1]) / 1e9
                runs.append(values)
            report[model][step] = {k: statistics.median(r[k] for r in runs) for k in runs[0]}
        print(model, json.dumps(report[model]))
    (ROOT / "eval/results/marqo_full/bench.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    child(*sys.argv[1:3]) if len(sys.argv) > 2 else main()
