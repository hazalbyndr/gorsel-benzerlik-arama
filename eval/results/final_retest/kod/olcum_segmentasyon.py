"""Segmentasyon süresi: uygulamanın kullandığı segment_clothes.py alt süreci (her çağrıda model yeniden yüklenir); 5 görsel × 2 tekrar."""
import json, statistics, tempfile, time
from pathlib import Path
from app_boru import run, DATA_ROOT, FINAL
imgs = sorted((DATA_ROOT / "data/images").glob("0*.jpg"))[3000:3005:1]
rows = []
for img in imgs:
    for rep in range(2):
        with tempfile.TemporaryDirectory() as d:
            r, t = run(Path(d), "segment_clothes.py", str(img)); rows.append({"gorsel": img.name, "tekrar": rep, "sn": t, "kod": r.returncode})
ok = [r["sn"] for r in rows if r["kod"] == 0]
res = {"n": len(ok), "ortanca_sn": statistics.median(ok), "min_sn": min(ok), "maks_sn": max(ok), "ilk_cagri_sn": rows[0]["sn"], "ham": rows}
json.dump(res, open(FINAL / "eval/results/final_retest/ham/asama5_segmentasyon.json", "w"), indent=1); print({k: v for k, v in res.items() if k != "ham"})
