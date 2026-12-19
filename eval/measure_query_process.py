"""Uygulamadaki gibi: her sorgu yeni süreç, CPU. Model yükleme + bir görsel + bir metin kodlama (yalnız model adımı).

Çalıştırma: .venv/bin/python eval/measure_query_process.py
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
MODELS = ("clip", "fashionclip", "siglip2")

if len(sys.argv) > 1:
    import fashionclip_text_real as f
    f.DEVICE = "cpu"
    encoder = f.Encoder(sys.argv[1])
    encoder.images([f.Image.open(ROOT / "test_tshirt.jpg").convert("RGB")])
    encoder.texts(["red sweater"])
else:
    result = {}
    for model in MODELS * 5:
        start = time.perf_counter()
        res = subprocess.run(["/usr/bin/time", "-l", sys.executable, __file__, model], capture_output=True, text=True,
                             env={**os.environ, "HF_HUB_OFFLINE": "1"}, check=True)
        peak = int(re.search(r"(\d+)\s+peak memory footprint", res.stderr)[1]) / 1e9
        result.setdefault(model, []).append((time.perf_counter() - start, peak))
    summary = {m: {"sure_s_ortanca": round(statistics.median(s for s, _ in v), 2), "tepe_GB": round(max(g for _, g in v), 2)}
               for m, v in result.items()}
    print(json.dumps(summary, indent=1))
    (ROOT / "eval/results/siglip2_full/query_process.json").write_text(json.dumps(summary, indent=2))
