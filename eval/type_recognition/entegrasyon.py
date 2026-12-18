"""Entegrasyon onceki/sonrasi: yalniz oznitelik yazilan hibrit aramada sonuclarin urun turu (GIYBUL_FC_KIND=0/1).
Calistir: ../../.venv/bin/python entegrasyon.py"""
import json, os, random, subprocess, sys, tempfile, time
from pathlib import Path
from collections import Counter
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(H))
from ortak import real_files, SHOES, merge
from etiketler import LABEL

def sh(script, args, out, extra=None):
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "GIYBUL_QUERY_OUTPUT_DIR": str(out), **(extra or {})}
    t = time.perf_counter()
    subprocess.run([sys.executable, str(ROOT / "src" / script), *args], cwd=ROOT, env=env, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    return time.perf_counter() - t

queries = [(f"gercek:{k}", str(p), kind) for k, (p, kind) in real_files().items()]
adaylar = json.load(open(H / "cache" / "adaylar.json")); rnd = random.Random(21)
new = {"t-shirt": [], "sweatshirt": [], "cardigan": []}
for i, kind in LABEL.items():
    if kind in new: new[kind].append(adaylar[i])
for kind, items in new.items():
    for a in rnd.sample(items, 4): queries.append((f"yeni:{kind}:{a['position']}", str(ROOT / a["path"]), kind))
queries.append(("yeni:test_tshirt.jpg", str(ROOT / "test_tshirt.jpg"), "t-shirt"))

def ok(result_kind, truth):
    result_kind = merge(result_kind or "")
    return result_kind in SHOES if truth in SHOES else result_kind == truth

rows = []; times = {"0": [], "1": []}; enc = []
with tempfile.TemporaryDirectory() as tmp:
    for name, path, truth in queries:
        out = Path(tmp) / name.replace(":", "_").replace("/", "_"); out.mkdir()
        try:
            enc.append(sh("encode_query.py", [path, "--web", "--allow-uncertain"], out)); sh("encode_text.py", ["desenli"], out)
        except subprocess.CalledProcessError:
            print("atlandi", name); continue
        ev = json.load(open(out / "image_kind.json")); fc = ev.get("fc_probs", {})
        top = max(fc, key=fc.get) if fc else ""
        row = {"ad": name, "gercek": truth, "fc_tahmin": top, "fc_olasilik": round(fc.get(top, 0), 2)}
        for flag in ("0", "1"):
            t = sh("search_hybrid.py", [path, "desenli"], out, {"GIYBUL_FC_KIND": flag}); times[flag].append(t)
            res = json.load(open(out / "hybrid_search_results.json")); res = res.get("results", res)[:10]
            row[f"tur_dogru_{flag}"] = sum(ok(r["product_kind"], truth) for r in res)
            row[f"turler_{flag}"] = dict(Counter(r["product_kind"] for r in res))
        rows.append(row)
json.dump(rows, open(H / "entegrasyon.json", "w"), ensure_ascii=False, indent=1)
for r in rows: print(r["ad"][:28].ljust(28), r["gercek"].ljust(10), f"FC {r['fc_tahmin']}({r['fc_olasilik']})".ljust(22), "once", r["tur_dogru_0"], "sonra", r["tur_dogru_1"])
for grup, sel in (("gercek", lambda r: r["ad"].startswith("gercek")), ("yeni", lambda r: r["ad"].startswith("yeni"))):
    g = [r for r in rows if sel(r)]; n = 10 * len(g)
    print(grup, len(g), "sorgu: ilk10'da dogru tur once", sum(r["tur_dogru_0"] for r in g) / n, "sonra", sum(r["tur_dogru_1"] for r in g) / n)
print("arama adimi medyan sn once/sonra", sorted(times["0"])[len(times["0"]) // 2], sorted(times["1"])[len(times["1"]) // 2], "encode_query medyan", sorted(enc)[len(enc) // 2])
