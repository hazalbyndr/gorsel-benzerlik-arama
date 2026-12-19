"""Canlı sorgu süresi ve bellek: uygulamanın gerçek betikleri (encode_query.py, search_faiss.py) ayrı
süreçlerde çalıştırılır. Dosyalar DEĞİŞTİRİLMEZ; FashionCLIP için model adı ve indeks/katalog yolu
yalnızca bu test sürecinin belleğinde yönlendirilir.

Çalıştırma: .venv/bin/python eval/live_fashionclip.py
"""
import json
import os
import re
import runpy
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIP_NAME, FC_NAME = "openai/clip-vit-base-patch32", "patrickjohncyh/fashion-clip"


def child(model, script, args):
    sys.path.insert(0, str(ROOT / "src"))
    if model == "fashionclip":
        if script == "encode_query.py":
            import transformers
            for cls in (transformers.CLIPModel, transformers.CLIPProcessor):
                original = cls.from_pretrained
                cls.from_pretrained = lambda name, *a, _o=original, **k: _o(FC_NAME if name == CLIP_NAME else name, *a, **k)
        else:
            import project_paths
            project_paths.INDEX_PATH = project_paths.SHARED_EMBEDDINGS / "fashionclip" / "index.faiss"
            project_paths.CATALOG_PATH = project_paths.SHARED_EMBEDDINGS / "fashionclip" / "catalog.csv"
    sys.argv = [str(ROOT / "src" / script), *args]
    runpy.run_path(sys.argv[0], run_name="__main__")


def timed(model, script, args, out_dir):
    env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": out_dir, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8"}
    start = time.perf_counter()
    res = subprocess.run(["/usr/bin/time", "-l", sys.executable, __file__, "--child", model, script, *args],
                         capture_output=True, text=True, env=env, cwd=ROOT)
    seconds = time.perf_counter() - start
    peak = re.search(r"(\d+)\s+peak memory footprint", res.stderr)
    return res.returncode, seconds, int(peak.group(1)) / 1e9 if peak else None, res.stderr


def main():
    jobs = json.loads((ROOT / "eval" / "cache" / "real" / "candidates.json").read_text())
    crops = [j["crop"] for j in jobs[::6]]
    rows = []
    for repeat in range(2):
        for crop in crops:
            for model in ("clip", "fashionclip"):
                with tempfile.TemporaryDirectory() as tmp:
                    code, enc_s, enc_gb, err = timed(model, "encode_query.py", [crop, "--web", "--allow-uncertain"], tmp)
                    row = {"model": model, "tekrar": repeat, "sorgu": Path(crop).name, "encode_kodu": code,
                           "encode_s": enc_s, "encode_GB": enc_gb}
                    if code == 0:
                        code2, search_s, search_gb, err = timed(model, "search_faiss.py", [crop], tmp)
                        row.update(arama_kodu=code2, arama_s=search_s, arama_GB=search_gb, toplam_s=enc_s + search_s)
                        if code2 == 0:
                            out = json.loads((Path(tmp) / "search_results.json").read_text())
                            row.update(sonuc=len(out["results"]), en_iyi_skor=out["best_clip_score"],
                                       dusuk_benzerlik_uyarisi=out["low_similarity"])
                        else:
                            print(err[-800:])
                    rows.append(row)
                    print(model, repeat, row["sorgu"], row["encode_kodu"], f"{row.get('toplam_s', 0):.1f} sn",
                          row.get("en_iyi_skor"), flush=True)
    summary = {}
    for model in ("clip", "fashionclip"):
        sel = [r for r in rows if r["model"] == model and r.get("arama_kodu") == 0]
        summary[model] = {
            "basarili": len(sel), "reddedilen": sum(r["encode_kodu"] != 0 for r in rows if r["model"] == model),
            **{k: round(statistics.median(r[k] for r in sel), 2) for k in ("encode_s", "arama_s", "toplam_s")},
            **{k: round(max(r[k] for r in sel), 2) for k in ("encode_GB", "arama_GB")},
            "uyari_sayisi": sum(r["dusuk_benzerlik_uyarisi"] for r in sel),
            "skor_ortanca": round(statistics.median(r["en_iyi_skor"] for r in sel), 3),
        }
    print(json.dumps(summary, indent=2))
    target = ROOT / "eval" / "results" / "fashionclip_full" / "live.json"
    target.write_text(json.dumps({"ozet": summary, "satirlar": rows}, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        child(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        main()
