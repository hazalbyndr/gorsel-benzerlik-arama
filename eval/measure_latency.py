"""Canlı arama sürelerini ve bellek tepe değerlerini ölçer (/usr/bin/time -l, macOS).

Her adım 3 kez çalışır; medyan süre ve en yüksek bellek raporlanır.
İlk çalıştırma disk önbelleğini ısıtır, bu yüzden ayrıca 'ilk' değeri de verilir.
"""
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv" / "bin" / "python")
SRC = ROOT / "src"
IMAGE = str(ROOT / "test_tshirt.jpg")
RUNS = 3


def timed(cmd, env_dir):
    import os
    env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": env_dir, "PYTHONIOENCODING": "utf-8"}
    res = subprocess.run(["/usr/bin/time", "-l", *cmd], capture_output=True, text=True, env=env, cwd=ROOT)
    rss = re.search(r"(\d+)\s+maximum resident set size", res.stderr)
    real = re.search(r"([\d.]+)\s+real", res.stderr)
    return res.returncode, float(real.group(1)), int(rss.group(1)) / 1e6 if rss else float("nan")


def chain(name, steps, tmp):
    rows = []
    for _ in range(RUNS):
        total, peak, codes = 0.0, 0.0, []
        per_step = []
        for step in steps:
            code, sec, mb = timed([PY, *step], tmp)
            codes.append(code)
            total += sec
            peak = max(peak, mb)
            per_step.append(sec)
        rows.append((total, peak, per_step, codes))
    totals = [r[0] for r in rows]
    print(f"{name:28} ilk={totals[0]:5.1f}sn  medyan={statistics.median(totals):5.1f}sn  "
          f"en_yuksek_bellek={max(r[1] for r in rows):6.0f}MB  adimlar(sn)={[round(x, 1) for x in rows[-1][2]]}  kodlar={rows[-1][3]}")
    return {"ilk_sn": totals[0], "medyan_sn": statistics.median(totals), "bellek_mb": max(r[1] for r in rows),
            "adimlar_sn": rows[-1][2]}


def main():
    import tempfile
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        s = lambda f: str(SRC / f)
        out["gorsel (encode+faiss+yeniden siralama)"] = chain("görsel arama", [[s("encode_query.py"), IMAGE, "--web", "--allow-uncertain"], [s("search_faiss.py"), IMAGE]], tmp)
        out["metin"] = chain("metin arama", [[s("encode_text.py"), "kırmızı kazak"], [s("search_text.py"), "kırmızı kazak"]], tmp)
        out["hibrit"] = chain("hibrit arama", [[s("encode_query.py"), IMAGE, "--web", "--allow-uncertain"], [s("encode_text.py"), "mavi"], [s("search_hybrid.py"), IMAGE, "mavi"]], tmp)
        out["segmentasyon"] = chain("ürün bölütleme (tıkla-seç)", [[s("segment_clothes.py"), IMAGE]], tmp)
        for device in ("mps", "cpu"):
            out[f"siglip2_{device}"] = chain(f"SigLIP2 100 aday ({device})", [[str(ROOT / "eval" / "measure_siglip2.py"), device, "100"]], tmp)
    index = ROOT.parent / "FindSimilar" / "data" / "embeddings" / "full_index.faiss"
    for path in (ROOT / "data" / "embeddings" / "full_index.faiss", index):
        if path.is_file():
            clip_mb = path.stat().st_size / 1e6
            print(f"\nCLIP FAISS indeksi: {clip_mb:.0f} MB; SigLIP2 (768 boyut) tam indeks tahmini: {clip_mb * 768 / 512:.0f} MB")
            out["indeks_mb"] = {"clip": clip_mb, "siglip2_tahmin": clip_mb * 768 / 512}
            break
    target = ROOT / "eval" / "results" / "latency_memory.json"
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Kaydedildi:", target)


if __name__ == "__main__":
    main()
