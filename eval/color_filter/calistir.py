"""Ayni sorgulari eski (once_src) veya yeni (src) kodla calistirir; sonuc ve sureleri kaydeder.

Kullanim: python eval/color_filter/calistir.py once|sonra
"""
import json, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODE = sys.argv[1]
SRC = HERE / "once_src" if MODE == "once" else ROOT / "src"
UP = ROOT / "data/queries"
IMAGES = {key: next(UP.glob(prefix + "*.png")) for key, prefix in
          (("ceket", "8fc5fcb180a9"), ("kazak", "0f08bae4ea9c"), ("pantolon", "f8e6fc077036"), ("ayakkabi", "1918f6669061"))}
QUERIES = [("ceket", t) for t in ("kırmızı", "sarı", "mavi", "yeşil", "mor", "turuncu", "kırmızı ceket", "kürklü", "deri", "beyaz")]
QUERIES += [("kazak", t) for t in ("kırmızı", "mavi", "yeşil", "sarı", "uzun kollu")]
QUERIES += [("pantolon", t) for t in ("kırmızı", "mavi", "yeşil", "deri")]
QUERIES += [("ayakkabi", t) for t in ("kırmızı", "mavi", "sarı", "turuncu", "deri")]

env = {**os.environ, "HF_HUB_OFFLINE": "1", "GIYBUL_SHARED_ROOT": str(ROOT)}
results = []
for number, (name, text) in enumerate(QUERIES):
    out = HERE / "cache" / MODE / str(number); out.mkdir(parents=True, exist_ok=True)
    env["GIYBUL_QUERY_OUTPUT_DIR"] = str(out)
    image = str(IMAGES[name])
    times = {}
    for script, args in (("encode_query.py", [image, "--web", "--allow-uncertain"]), ("encode_text.py", [text]),
                         ("search_hybrid.py", [image, text, "--text-weight=0.5"])):
        start = time.perf_counter()
        run = subprocess.run([sys.executable, str(SRC / script), *args], env=env, cwd=ROOT, capture_output=True, text=True)
        times[script] = round(time.perf_counter() - start, 2)
        if run.returncode:
            raise SystemExit(f"{name} {text}: {run.stderr[-1500:]}")
    data = json.loads((out / "hybrid_search_results.json").read_text(encoding="utf-8"))
    results.append({"image": name, "text": text, "kind": data["detected_kind"], "color_filter": data.get("color_filter", False),
                    "results": data["results"], "times": times})
    print(name, text, len(data["results"]), sum(times.values()), flush=True)
(HERE / f"{MODE}.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
