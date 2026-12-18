"""3. adim: 3 surum karsilastirmasi (%50 metin, hibrit): V0 = b22b2eb davranisi (ozellik kapisi kapali),
V1 = ozellik kapisi, V2 = kapi + vektor aritmetigi. Calistir: ../../.venv/bin/python ozellik_deneme.py"""
import csv, json, os, subprocess, sys, tempfile, time
from collections import Counter
from pathlib import Path
import faiss, numpy as np
from PIL import Image, ImageDraw, ImageOps
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(ROOT / "src"))
import kind_table, attributes
OUT = H / "gorseller_ozellik"; OUT.mkdir(exist_ok=True)
Q = ROOT / "data" / "queries"; R = ROOT / "eval" / "region_color" / "cache"
def one(prefix, part=None):
    return str([p for p in sorted(Q.glob(prefix + "*.png")) if part is None or p.stem.endswith(part)][0])
CASES = [
    ("siyah gömlek + çizgili (desen)", str(R / "fd2164" / "crop_1.png"), "çizgili"),
    ("beyaz kazak + çizgili (desen)", one("093c38e3443a"), "çizgili"),
    ("lacivert pantolon + beyaz (renk)", str(R / "1164de" / "crop_8.png"), "beyaz"),
    ("mavi kazak + kırmızı (renk)", str(R / "e9cfd1" / "crop_3.png"), "kırmızı"),
    ("siyah ceket + kürklü (malzeme)", one("127520bb9502"), "kürklü"),
    ("gri ceket + deri (malzeme)", str(R / "3af1bb" / "crop_5.png"), "deri"),
    ("krem gömlek + siyah (renk)", str(R / "f0a2c5" / "crop_1.png"), "siyah"),
]
VERSIONS = {"V0 mevcut": {"GIYBUL_ATTR_GATE": "0", "GIYBUL_ATTR_ARITH": "0"},
            "V1 kapı": {"GIYBUL_ATTR_GATE": "1", "GIYBUL_ATTR_ARITH": "0"},
            "V2 kapı+aritmetik": {"GIYBUL_ATTR_GATE": "1", "GIYBUL_ATTR_ARITH": "1"}}
def sh(script, args, out, extra):
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8", "GIYBUL_QUERY_OUTPUT_DIR": str(out), **extra}
    t = time.perf_counter()
    subprocess.run([sys.executable, str(ROOT / "src" / script), *args], cwd=ROOT, env=env, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    return time.perf_counter() - t
index = faiss.read_index(str(ROOT / "data/embeddings/fashionclip/index.faiss"))
catalog = list(csv.DictReader(open(ROOT / "data/embeddings/fashionclip/catalog.csv", encoding="utf-8", newline="")))
pos = {c["image_path"]: i for i, c in enumerate(catalog)}
kinds, kprobs = kind_table.load_table()
tables, _ = attributes.load_table()
report = []
only = sys.argv[1:]
for n, (name, path, word) in enumerate(CASES):
    if only and str(n) not in only: continue
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp); sh("encode_query.py", [path, "--web", "--allow-uncertain"], out, {})
        ev = json.load(open(out / "image_kind.json"))["fc_probs"]; target = kind_table.source_target(ev)
        source = np.load(out / "query_vector.npy").reshape(-1); source /= np.linalg.norm(source)
        row = {"sorgu": name, "kaynak_hedef": target}; imgs = {}
        for label, env in VERSIONS.items():
            t1 = sh("encode_text.py", [word, "--compose-kind"], out, env)
            t2 = sh("search_hybrid.py", [path, word, "--text-weight=0.5"], out, env)
            res = json.load(open(out / "hybrid_search_results.json")); res = res.get("results", res)
            ids = [pos[r["image_path"]] for r in res]
            tk = [kind_table.KINDS[int(np.argmax(kprobs[kinds[r["image_path"]]]))] for r in res]
            ok = [(k == target[1]) if target and target[0] == "kind" else (kind_table.group_of(k) == target[1]) if target else True for k in tk]
            sim = [float(index.reconstruct(i) @ source) for i in ids]
            row[label] = {"sonuc_sayisi": len(res), "tur_uyumu": sum(ok), "kaynak_benzerlik": round(float(np.mean(sim)), 3) if sim else None,
                          "sure_sn": round(t1 + t2, 2)}
            imgs[label] = [r["image_path"] for r in res]
        report.append(row)
        canvas = Image.new("RGB", (170 + 10 * 112, 3 * 150 + 20), "white"); d = ImageDraw.Draw(canvas)
        canvas.paste(ImageOps.pad(Image.open(path).convert("RGB"), (160, 190), color=(245, 245, 245)), (4, 4))
        d.text((4, 196), name, fill="black")
        for r_i, label in enumerate(VERSIONS):
            d.text((172, 2 + r_i * 150), label, fill="red")
            for k, p in enumerate(imgs[label]):
                canvas.paste(ImageOps.pad(Image.open(ROOT / p).convert("RGB"), (108, 128), color=(247, 245, 243)), (172 + k * 112, 16 + r_i * 150))
        canvas.save(OUT / f"ozellik_{n}.png")
        print(json.dumps(row, ensure_ascii=False), flush=True)
json.dump(report, open(H / "ozellik_deneme.json", "w"), ensure_ascii=False, indent=1)
