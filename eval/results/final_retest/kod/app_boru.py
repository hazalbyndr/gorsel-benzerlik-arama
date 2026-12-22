"""Uygulamanın gerçek alt süreç zincirini (app.py: execute_search_steps) aynı sırayla çalıştırır ve her adımın süresini ölçer."""
import json, os, subprocess, sys, time
from pathlib import Path
from tempfile import TemporaryDirectory
FINAL = Path("/Users/hazal/Projeler/FindSimilar-final"); DATA_ROOT = Path("/Users/hazal/Projeler/FindSimilar")
PY = str(DATA_ROOT / ".venv/bin/python")

def run(out, script, *args):
    t = time.perf_counter()
    r = subprocess.run([PY, str(FINAL / "src" / script), *args], cwd=FINAL, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", stdin=subprocess.DEVNULL,
                       env={**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "GIYBUL_SHARED_ROOT": str(DATA_ROOT),
                            "GIYBUL_QUERY_OUTPUT_DIR": str(out)})
    return r, time.perf_counter() - t

def search(mode, image=None, text=""):
    steps = {}
    with TemporaryDirectory(prefix="giybul-retest-") as d:
        d = Path(d); t0 = time.perf_counter()
        if mode in ("image", "hybrid"):
            r, steps["gorsel_kodlama"] = run(d, "encode_query.py", str(image), "--web")
            if r.returncode: return {"status": f"encode_query:{r.returncode}", "hata": r.stderr[-300:], "adim": steps}
        if mode in ("text", "hybrid"):
            r, steps["metin_kodlama"] = run(d, "encode_text.py", text, *(["--compose-kind"] if mode == "hybrid" else []))
            if r.returncode: return {"status": f"encode_text:{r.returncode}", "hata": r.stderr[-300:], "adim": steps}
        if mode == "image": r, steps["arama"] = run(d, "search_faiss.py", str(image)); fn = "search_results.json"
        elif mode == "text": r, steps["arama"] = run(d, "search_text.py", text); fn = "text_search_results.json"
        else: r, steps["arama"] = run(d, "search_hybrid.py", str(image), text); fn = "hybrid_search_results.json"
        if r.returncode: return {"status": f"search:{r.returncode}", "hata": r.stderr[-300:], "adim": steps}
        data = json.load(open(d / fn, encoding="utf-8"))
        feature_plan = None
        if (d / "feature_query.json").is_file(): feature_plan = json.load(open(d / "feature_query.json", encoding="utf-8"))
    return {"status": "ok", "sonuc": [x["image_path"] for x in data["results"]][:10], "adim": steps,
            "toplam": time.perf_counter() - t0, "plan": feature_plan}
