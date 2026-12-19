"""Alternatif havuz/siralama yontemlerini hizlica tarar (kodlama bir kez; yalniz arama adimi yeniden).
Kullanim: python ayar2.py [--yeni] "mod[:ENV=deger,ENV=deger]" ...    (--yeni: dogrulama sorgulari)"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
from shutil import copy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(H))
import sorgular
import olc_rapor as R

def sh(script, args, out, extra=None):
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "GIYBUL_QUERY_OUTPUT_DIR": str(out), **(extra or {})}
    t = time.perf_counter()
    subprocess.run([sys.executable, str(ROOT / "src" / script), *args], cwd=ROOT, env=env, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    return time.perf_counter() - t

def main():
    args = sys.argv[1:]; yeni = "--yeni" in args; args = [a for a in args if a != "--yeni"]
    queries = sorgular.YENI if yeni else sorgular.SORGULAR
    configs = []
    for a in args:
        mode, _, envs = a.partition(":")
        configs.append((a, mode, dict(kv.split("=") for kv in envs.split(",") if kv)))
    with tempfile.TemporaryDirectory() as tmp:
        prepared = {}
        for name, region, word, expected in queries:
            folder, rid = region.rsplit("_", 1)
            out = Path(tmp) / name; out.mkdir(); path = out / "query.png"
            copy(H / "cache" / folder / f"crop_{rid}.png", path)
            sh("encode_query.py", [str(path), "--web", "--allow-uncertain"], out)
            sh("encode_text.py", [word, "--region-color"], out)
            prepared[name] = (out, path, word, expected, folder, rid)
        for label, mode, envs in configs:
            agg = {k: [] for k in ("tur", "renk", "aile", "gorsel", "siluet", "doku", "sure")}
            lists = {}
            for name, (out, path, word, expected, folder, rid) in prepared.items():
                extra = [f"--region-color={mode}"] if mode != "once" else []
                t = sh("search_hybrid.py", [str(path), word, *extra], out, envs)
                res = json.loads((out / "hybrid_search_results.json").read_text(encoding="utf-8"))["results"]
                lists[name] = res
                q = np.asarray(json.loads((out / "region_color.json").read_text())["probabilities"], np.float32)
                ag = [float(R.rc.agreement(q, R.matrix[R.index[r["image_path"]]][None])[0]) for r in res]
                d, sl = R.texture_similarity(H / "cache" / folder / f"crop_{rid}.png", res)
                agg["tur"].append(sum(R.type_ok(r["image_path"], expected) for r in res)); agg["renk"].append(np.mean(ag))
                agg["aile"].append(sum(a < R.rc.FAMILY_LIMIT for a in ag)); agg["gorsel"].append(np.mean([r["image_score"] for r in res]))
                agg["siluet"].append(sl); agg["doku"].append(d); agg["sure"].append(t)
            print(f"{label:55s} tur {np.sum(agg['tur'])}/{10*len(agg['tur'])} renk {np.mean(agg['renk']):.3f} aile {np.sum(agg['aile'])} "
                  f"gorsel {np.mean(agg['gorsel']):.3f} siluet {np.nanmean(agg['siluet']):.3f} doku {np.nanmean(agg['doku']):.3f} arama {np.median(agg['sure']):.2f}s", flush=True)
            safe = label.replace(":", "_").replace("=", "").replace(",", "_").replace("+", "-")
            (H / "cache" / f"liste_{'yeni' if yeni else 'ana'}_{safe}.json").write_text(json.dumps(lists, ensure_ascii=False))
main()
