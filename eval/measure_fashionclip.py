"""Model başına süre ve bellek (her model AYRI süreçte; /usr/bin/time -l ile tepe bellek).

Çalıştırma: /usr/bin/time -l .venv/bin/python eval/measure_fashionclip.py <clip|fashionclip|siglip2>
Ölçülen: yükleme, 640 görsel (32'lik gruplar, dosya okuma dahil), tek görsel ve tek metin gecikmesi (ortanca).
"""
import csv
import json
import random
import statistics
import sys
import time

from fashionclip_text_real import CATALOG_PATH, DEVICE, OUT, Encoder, Image, catalog_image_path, torch

key = sys.argv[1]
catalog = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
paths = [catalog_image_path(r["image_path"]) for r in random.Random(3).sample(catalog, 660)]
paths = [p for p in paths if p.is_file()][:640]
load = lambda p: Image.open(p).convert("RGB")

start = time.perf_counter()
encoder = Encoder(key)
load_s = time.perf_counter() - start
encoder.images([load(p) for p in paths[:32]])  # ısınma
encoder.texts(["red sweater"])

start = time.perf_counter()
for i in range(0, len(paths), 32):
    encoder.images([load(p) for p in paths[i:i + 32]])
throughput = len(paths) / (time.perf_counter() - start)


def latency(fn):
    times = []
    for i in range(20):
        start = time.perf_counter()
        out = fn(i)
        times.append(time.perf_counter() - start)
    return statistics.median(times) * 1000, out


image_ms, vector = latency(lambda i: encoder.images([load(paths[i])]))
text_ms, _ = latency(lambda i: encoder.texts(["black leather boots"]))
result = {
    "model": key, "aygit": DEVICE, "vektor_boyutu": int(vector.shape[1]),
    "parametre_milyon": round(sum(p.numel() for p in encoder.model.parameters()) / 1e6, 1),
    "yukleme_s": round(load_s, 2), "gorsel_saniye": round(throughput, 1),
    "tek_gorsel_ms": round(image_ms, 1), "tek_metin_ms": round(text_ms, 1),
    "tam_katalog_vektorleme_dk": round(102615 / throughput / 60, 1),
    "tam_indeks_MB": round(102612 * vector.shape[1] * 4 / 1e6, 1),
    "mps_bellek_MB": round(torch.mps.driver_allocated_memory() / 1e6) if DEVICE == "mps" else None,
}
(OUT / f"olcum_{key}.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result))
