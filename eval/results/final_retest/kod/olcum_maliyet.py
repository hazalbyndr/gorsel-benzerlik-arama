"""Dört model için aynı koşulda maliyet ölçümü. Kullanım (proje kökünden):
    ana klasörün .venv Python'u ile; çıktı final_retest/ham/asama5_maliyet.json (final_comparison/maliyet.json'a dokunmaz)
encode : ayrı süreçte CPU'da model yükle + 1 görsel + 1 metin (uygulamadaki sorgu kodlama gibi), 5 tekrar ortanca.
search : ayrı süreçte indeks + katalog yükle + 100 FAISS sorgusu, 5 tekrar ortanca.
hiz    : aynı 2.000 görsel (seed 42), MPS, 32'lik grup, 6 okuma iş parçacığı; model yükleme hariç.
"""
import csv
import json
import os
import random
import re
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path("/Users/hazal/Projeler/FindSimilar")  # veri ve önbellek (salt okunur)
OUT = Path("/Users/hazal/Projeler/FindSimilar-final/eval/results/final_retest/ham")
EMB = ROOT / "data" / "embeddings"
INDEXES = {"clip": (EMB / "full_index.faiss", EMB / "full_catalog.csv"),
           **{m: (EMB / d / "index.faiss", EMB / d / "catalog.csv") for m, d in
              (("fashionclip", "fashionclip"), ("siglip2", "siglip2"), ("marqo", "marqo_fashionsiglip"))}}
REPOS = {"clip": "openai/clip-vit-base-patch32", "fashionclip": "patrickjohncyh/fashion-clip",
         "siglip2": "google/siglip2-base-patch16-224"}


def load(model, device):
    """(görsel kodlayıcı, metin kodlayıcı, ön işleme, parametre sayısı)"""
    import torch
    if model == "marqo":
        import open_clip
        local = "local-dir:" + (ROOT / "eval/cache/marqo_path.txt").read_text()
        net, _, preprocess = open_clip.create_model_and_transforms(local)
        net.to(device).eval()
        tokenizer = open_clip.get_tokenizer(local)
        return (lambda images: net.encode_image(torch.stack([preprocess(i) for i in images]).to(device)),
                lambda text: net.encode_text(tokenizer([text]).to(device)), sum(p.numel() for p in net.parameters()))
    from transformers import AutoModel, AutoProcessor
    net = AutoModel.from_pretrained(REPOS[model]).to(device).eval()
    processor = AutoProcessor.from_pretrained(REPOS[model])
    padding = {"padding": "max_length", "max_length": 64} if model == "siglip2" else {}
    tensor = lambda out: out if torch.is_tensor(out) else out.pooler_output
    return (lambda images: tensor(net.get_image_features(**processor(images=images, return_tensors="pt").to(device))),
            lambda text: tensor(net.get_text_features(**processor(text=[text], return_tensors="pt", **padding).to(device))),
            sum(p.numel() for p in net.parameters()))


def child(step, model):
    from PIL import Image
    start = time.perf_counter()
    if step == "search":
        import faiss
        import numpy as np
        index_path, catalog = INDEXES[model]
        index = faiss.read_index(str(index_path))
        list(csv.DictReader(open(catalog, encoding="utf-8", newline="")))
        queries = index.reconstruct_batch(np.arange(0, 100000, 1000))
        loaded = time.perf_counter()
        for q in queries:
            index.search(q[None], 100)
        result = {"yukleme_sn": loaded - start, "arama_ms": (time.perf_counter() - loaded) * 10,
                  "boyut": index.d, "vektor": index.ntotal}
    else:
        import torch
        products = list(csv.DictReader(open(EMB / "fashionclip" / "catalog.csv", encoding="utf-8", newline="")))
        device = "cpu" if step == "encode" else "mps"
        images_of, text_of, parameters = load(model, device)
        loaded = time.perf_counter()

        def read(path):
            with Image.open(ROOT / path) as image:
                return image.convert("RGB")

        if step == "encode":
            with torch.inference_mode():
                images_of([read(products[0]["image_path"])])
                text_of("white clothing or footwear")
            result = {"yukleme_sn": loaded - start, "kodlama_sn": time.perf_counter() - loaded,
                      "parametre_milyon": parameters / 1e6}
        else:
            paths = [p["image_path"] for p in random.Random(42).sample(products, 2000)]
            with torch.inference_mode(), ThreadPoolExecutor(6) as pool:
                images_of([read(p) for p in paths[:32]])  # ısınma
                torch.mps.synchronize()
                begin = time.perf_counter()
                for i in range(0, len(paths), 32):
                    images_of(list(pool.map(read, paths[i:i + 32]))).cpu()
                result = {"gorsel_sn": len(paths) / (time.perf_counter() - begin)}
    print("SONUC " + json.dumps(result))


def main():
    report = {}
    for model, (index_path, _) in INDEXES.items():
        report[model] = {"indeks_MB": index_path.stat().st_size / 1e6}
        env = {**os.environ, "HF_HUB_OFFLINE": "1"}
        if model == "marqo":
            env["PYTHONPATH"] = str(ROOT / "eval/cache/marqo_deps")
        for step, repeats in (("encode", 5), ("search", 5), ("hiz", 3)):
            runs = []
            for _ in range(repeats):
                begin = time.perf_counter()
                run = subprocess.run(["/usr/bin/time", "-l", sys.executable, __file__, step, model],
                                     capture_output=True, text=True, env=env, cwd=ROOT)
                if run.returncode:
                    raise SystemExit(run.stderr[-1500:])
                values = json.loads(re.search(r"SONUC (.*)", run.stdout)[1])
                values["surec_sn"] = time.perf_counter() - begin
                values["tepe_RAM_GB"] = int(re.search(r"(\d+)\s+peak memory footprint", run.stderr)[1]) / 1e9
                runs.append(values)
            report[model][step] = {k: statistics.median(r[k] for r in runs) for k in runs[0]}
        print(model, json.dumps(report[model]), flush=True)
    (OUT / "asama5_maliyet.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    child(*sys.argv[1:3]) if len(sys.argv) > 2 else main()
