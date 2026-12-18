"""Bolge modu agirlik taramasi: kodlama bir kez, yalniz arama adimi her ayar icin yeniden (mod=full)."""
import json, os, subprocess, sys, tempfile, itertools
from pathlib import Path
from shutil import copy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(H))
from sorgular import SORGULAR
import olc_rapor as R   # ayni olcutler

def env(out, extra=None):
    return {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "GIYBUL_QUERY_OUTPUT_DIR": str(out), **(extra or {})}

def sh(script, args, out, extra=None):
    subprocess.run([sys.executable, str(ROOT / "src" / script), *args], cwd=ROOT, env=env(out, extra), check=True,
                   capture_output=True, stdin=subprocess.DEVNULL)

grid = [tuple(map(float, a.split(","))) for a in sys.argv[1:]] or [(0.15, 0.15, 0.08)]
with tempfile.TemporaryDirectory() as tmp:
    prepared = {}
    for name, region, word, expected in SORGULAR:
        folder, rid = region.rsplit("_", 1)
        out = Path(tmp) / name; out.mkdir(); path = out / "query.png"
        copy(H / "cache" / folder / f"crop_{rid}.png", path)
        sh("encode_query.py", [str(path), "--web", "--allow-uncertain"], out)
        sh("encode_text.py", [word, "--region-color"], out)
        prepared[name] = (out, path, word, expected)
    for cw, tp, tw in grid:
        agg = {"tur": [], "renk": [], "aile": [], "gorsel": [], "sekil": [], "doku": [], "siluet": []}
        for name, (out, path, word, expected) in prepared.items():
            sh("search_hybrid.py", [str(path), word, "--region-color=full"], out,
               {"GIYBUL_REGION_COLOR_WEIGHT": str(cw), "GIYBUL_REGION_TYPE_PENALTY": str(tp), "GIYBUL_REGION_TEXTURE_WEIGHT": str(tw)})
            res = json.loads((out / "hybrid_search_results.json").read_text(encoding="utf-8"))["results"]
            q = np.asarray(json.loads((out / "region_color.json").read_text())["probabilities"], np.float32)
            ag = [float(R.rc.agreement(q, R.matrix[R.index[r["image_path"]]][None])[0]) for r in res]
            folder, rid = [q for q in SORGULAR if q[0] == name][0][1].rsplit("_", 1)
            d, sl = R.texture_similarity(H / "cache" / folder / f"crop_{rid}.png", res); agg["doku"].append(d); agg["siluet"].append(sl)
            agg["tur"].append(sum(R.type_ok(r["image_path"], expected) for r in res)); agg["renk"].append(np.mean(ag))
            agg["aile"].append(sum(a < R.rc.FAMILY_LIMIT for a in ag)); agg["gorsel"].append(np.mean([r["image_score"] for r in res]))
            agg["sekil"].append(np.nanmean([r["shape_score"] if r.get("shape_score") is not None else np.nan for r in res]))
        print(f"renk={cw} tur_cezasi={tp} doku_agirlik={tw} | tur {np.sum(agg['tur'])}/{10*len(agg['tur'])} renk_uyumu {np.mean(agg['renk']):.3f} "
              f"farkli_aile {np.sum(agg['aile'])} doku {np.nanmean(agg['doku']):.3f} siluet {np.nanmean(agg['siluet']):.3f} gorsel {np.mean(agg['gorsel']):.3f} sekil {np.nanmean(agg['sekil']):.3f}", flush=True)
