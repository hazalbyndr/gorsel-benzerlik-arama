"""Uc varyant: once (mevcut), score (FashionCLIP renk uyumu), full (renk uyumu + genisletilmis havuz).
Her varyant uygulamadaki gercek adimlarla (encode_query, encode_text, search_hybrid) ayri surecte calistirilir.
Kullanim: python eval/region_color/olc.py   -> sonuc.json"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
from shutil import copy

ROOT = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
from sorgular import SORGULAR

VARIANTS = {"once": None, "score": "score", "full": "full"}

def run(script, args, out):
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "GIYBUL_QUERY_OUTPUT_DIR": str(out)}
    t = time.perf_counter()
    r = subprocess.run([sys.executable, str(ROOT / "src" / script), *args], cwd=ROOT, env=env, capture_output=True,
                       text=True, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"{script} {r.returncode}: {r.stderr[-500:]}")
    return time.perf_counter() - t

def main():
    sonuc = json.loads((H / "sonuc.json").read_text()) if (H / "sonuc.json").exists() else {}
    for name, region, word, _ in SORGULAR:
        folder, rid = region.rsplit("_", 1)
        crop = H / "cache" / folder / f"crop_{rid}.png"
        for variant, mode in VARIANTS.items():
            if variant in sonuc.get(name, {}): continue
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp); path = out / "query.png"; copy(crop, path)
                times = {}
                times["encode_query"] = run("encode_query.py", [str(path), "--web", "--allow-uncertain"], out)
                times["encode_text"] = run("encode_text.py", [word] + (["--region-color"] if mode else []), out)
                times["search"] = run("search_hybrid.py", [str(path), word] + ([f"--region-color={mode}"] if mode else []), out)
                data = json.loads((out / "hybrid_search_results.json").read_text(encoding="utf-8"))
                query_colors = json.loads((out / "region_color.json").read_text()) if (out / "region_color.json").exists() else None
            sonuc.setdefault(name, {})[variant] = {"results": data["results"], "detected_kind": data.get("detected_kind"),
                                                   "times": times, "total": sum(times.values()), "query_colors": query_colors}
            (H / "sonuc.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1))
            print(name, variant, round(sum(times.values()), 1), "s", flush=True)

main()
