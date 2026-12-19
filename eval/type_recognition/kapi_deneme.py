"""Tur kapisi + metne tur ekleme: once/sonra (%50 metin agirligi, hibrit). Az sayida renk/desen/malzeme sorgusu.
Once: GIYBUL_KIND_GATE=0 ; Sonra: varsayilan (kapi + --compose-kind). Calistir: ../../.venv/bin/python kapi_deneme.py"""
import json, os, subprocess, sys, tempfile, time
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(ROOT / "src"))
import kind_table
OUT = H / "gorseller_kapi"; OUT.mkdir(exist_ok=True)
Q = ROOT / "data" / "queries"; R = ROOT / "eval" / "region_color" / "cache"
def one(prefix, part=None):
    names = sorted(Q.glob(prefix + "*.png")); names = [p for p in names if part is None or p.stem.endswith(part)]
    return str(names[0])
CASES = [
    ("siyah gomlek + cizgili (desen)", str(R / "fd2164" / "crop_1.png"), "çizgili"),
    ("karisik ust + cizgili (ayakkabi sizintisi)", one("1f824be0e8ba1f5e", "_r5"), "çizgili"),
    ("lacivert pantolon + beyaz (renk)", str(R / "1164de" / "crop_8.png"), "beyaz"),
    ("kazak + cizgili (desen)", one("093c38e3443a"), "çizgili"),
    ("ceket + kurklu (malzeme)", one("127520bb9502"), "kürklü"),
    ("krem gomlek + siyah (renk)", str(next(R.glob("*/crop_*.png"))), "siyah"),
]
def sh(script, args, out, extra=None):
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "GIYBUL_QUERY_OUTPUT_DIR": str(out), **(extra or {})}
    t = time.perf_counter()
    subprocess.run([sys.executable, str(ROOT / "src" / script), *args], cwd=ROOT, env=env, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    return time.perf_counter() - t
table = kind_table.load_table(); rows_idx, probs = table
import csv
catalog = list(csv.DictReader(open(ROOT / "data/embeddings/fashionclip/catalog.csv", encoding="utf-8", newline="")))
def table_kind(path):
    return kind_table.KINDS[int(np.argmax(probs[rows_idx[path]]))]
report = []
for n, (name, path, word) in enumerate(CASES):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp); sh("encode_query.py", [path, "--web", "--allow-uncertain"], out)
        src = kind_table.source_target(json.load(open(out / "image_kind.json"))["fc_probs"])
        row = {"sorgu": name, "kaynak_hedef": src}; imgs = {}
        for label, env, flags in (("once", {"GIYBUL_KIND_GATE": "0"}, []), ("sonra", {}, ["--compose-kind"])):
            t1 = sh("encode_text.py", [word, *flags], out, env)
            t2 = sh("search_hybrid.py", [path, word, "--text-weight=0.5"], out, env)
            res = json.load(open(out / "hybrid_search_results.json")); res = res.get("results", res)
            kinds = [table_kind(r["image_path"]) for r in res]
            grp = Counter(kind_table.group_of(k) for k in kinds)
            row[label] = {"sonuc_sayisi": len(res), "tablo_turleri": dict(Counter(kinds)), "gruplar": dict(grp),
                          "ayakkabi": sum(r["category"] == "shoes" for r in res), "sure_sn": round(t1 + t2, 2)}
            imgs[label] = [r["image_path"] for r in res]
        report.append(row)
        canvas = Image.new("RGB", (170 + 10 * 112, 2 * 150 + 20), "white"); d = ImageDraw.Draw(canvas)
        canvas.paste(ImageOps.pad(Image.open(path).convert("RGB"), (160, 190), color=(245, 245, 245)), (4, 4))
        d.text((4, 196), f"{name}", fill="black")
        for r_i, label in enumerate(("once", "sonra")):
            d.text((172, 4 + r_i * 160), label, fill="red")
            for k, p in enumerate(imgs[label]):
                canvas.paste(ImageOps.pad(Image.open(ROOT / p).convert("RGB"), (108, 136), color=(247, 245, 243)), (172 + k * 112, 18 + r_i * 160))
        canvas.save(OUT / f"kapi_{n}.png")
        print(json.dumps(row, ensure_ascii=False), flush=True)
json.dump(report, open(H / "kapi_deneme.json", "w"), ensure_ascii=False, indent=1)
