"""Gerçek (kullanıcı yüklemesi, insan üzerinde) fotoğraflarla mevcut sistem ve SigLIP2 yeniden sıralamanın karşılaştırması.

Fotoğraflar: proje kökündeki insan fotoğrafları + data/queries içindeki özgün yüklemeler.
Her fotoğraf tıkla-seç bölütleme modeliyle ürün bölgelerine ayrılır; her bölge ayrı bir sorgudur.
DOĞRU CEVAP BİLİNMEDİĞİNDEN ölçüt: sonuçların ürün türü, bölgenin türüyle uyuşuyor mu (tür uyumu)
ve görsel inceleme için kontak sayfaları (eval/results/real_photos/).
  A: mevcut görsel arama (tür tercihi yok)
  B: mevcut uygulama akışı (seçilen ürünün türü hibrit aramaya eklenir; tür kaynağı bölütleme modeli olduğundan A/C ile
     doğrudan karşılaştırılamaz, referans olarak verilir)
  C: CLIP ilk 100 adayı + SigLIP2 yeniden sıralama (arka/yan görünüm filtreli, tür tercihi yok)
Çalıştırma: .venv/bin/python eval/real_photos.py
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import cv2
import faiss
import numpy as np
from PIL import Image, ImageFilter, ImageOps
from scipy.ndimage import binary_fill_holes
from tempfile import TemporaryDirectory

from fashion_catalog import matches_kind
from product_views import HIDDEN_VIEWS, view_of
from project_paths import CATALOG_PATH, INDEX_PATH, catalog_image_path

PY = str(ROOT / ".venv" / "bin" / "python")
REAL = ROOT / "eval" / "cache" / "real"
OUT = ROOT / "eval" / "results" / "real_photos"
REGION_KINDS = {
    "Gömlek / Bluz": ("shirt", "blouse"), "Tişört / Üst": ("t-shirt",), "Kazak": ("sweater",), "Hırka": ("cardigan",),
    "Ceket": ("jacket",), "Mont / Palto": ("jacket",), "Pantolon": ("trousers",), "Şort": ("shorts",),
    "Etek": ("skirt",), "Elbise": ("dress",), "Tulum": ("jumpsuit",),
    "Ayakkabı": ("shoes", "sneakers", "boots", "sandals", "flats", "heels", "loafers"),
}
TYPE_WORDS = {"Gömlek / Bluz": "gömlek", "Tişört / Üst": "tişört", "Kazak": "kazak", "Hırka": "hırka", "Ceket": "ceket",
              "Mont / Palto": "mont", "Pantolon": "pantolon", "Şort": "şort", "Etek": "etek", "Elbise": "elbise",
              "Tulum": "tulum", "Ayakkabı": "ayakkabı"}


def run(script, *args, out_dir, flag="0"):
    env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": str(out_dir), "GIYBUL_PIXEL_COLOR": flag, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([PY, str(ROOT / "src" / script), *map(str, args)], capture_output=True, text=True, env=env, cwd=ROOT)


def load_app_helpers():
    """app.py'deki bölge/kırpma fonksiyonlarını arayüzü çalıştırmadan yükler."""
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    block = src[src.index("SELECT_VIEW_WIDTH"):src.index("# ==========================================\n# URUN KARTLARI")]
    namespace = dict(np=np, cv2=cv2, binary_fill_holes=binary_fill_holes, Image=Image, ImageFilter=ImageFilter, json=json,
                     Path=Path, TemporaryDirectory=TemporaryDirectory, UPLOAD_DIR=REAL,
                     run_script=lambda out_dir, name, *a: run(name, *a, out_dir=out_dir))
    exec(block, namespace)
    return namespace


def photo_list():
    photos = [p for p in sorted(ROOT.glob("*.jp*g")) if p.name != "test_tshirt.jpg"] + [ROOT / "test_tshirt.jpg"]
    photos += [p for p in sorted((ROOT / "data" / "queries").glob("*.png")) if "_full" not in p.name and "_r" not in p.stem]
    return [p for p in photos if p.is_file()]


def prepare():
    REAL.mkdir(parents=True, exist_ok=True)
    helpers = load_app_helpers()
    products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
    index = faiss.read_index(str(INDEX_PATH))
    jobs, systems = [], {}
    for photo in photo_list():
        image = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
        full = REAL / f"{photo.stem[:12]}_full.png"
        image.save(full)
        info = helpers["segment_image"](full)
        if not info or not info["regions"]:
            print("bölge yok:", photo.name)
            continue
        for region in info["regions"]:
            crop = helpers["crop_region"](image, info, region["id"])
            rid = f"{photo.stem[:12]}_{region['id']}"
            crop_path = REAL / f"{rid}.png"
            crop.save(crop_path)
            with tempfile.TemporaryDirectory() as tmp:
                enc = run("encode_query.py", crop_path, "--web", "--allow-uncertain", out_dir=tmp)
                if enc.returncode != 0:
                    print("encode hatası:", rid, enc.returncode)
                    continue
                run("search_faiss.py", crop_path, out_dir=tmp)
                a = json.loads((Path(tmp) / "search_results.json").read_text())["results"]
                run("encode_text.py", TYPE_WORDS[region["name"]], out_dir=tmp)
                run("search_hybrid.py", crop_path, TYPE_WORDS[region["name"]], out_dir=tmp)
                b = json.loads((Path(tmp) / "hybrid_search_results.json").read_text())["results"]
                vector = np.load(Path(tmp) / "query_vector.npy").reshape(1, -1).astype(np.float32)
                faiss.normalize_L2(vector)
                _, found = index.search(vector, 100)
            jobs.append({"id": rid, "crop": str(crop_path), "region": region["name"], "photo": photo.name,
                         "candidates": [int(p) for p in found[0] if p >= 0]})
            systems[rid] = {"A": [r["image_path"] for r in a], "B": [r["image_path"] for r in b]}
            print("hazır:", rid, region["name"], flush=True)
    (REAL / "candidates.json").write_text(json.dumps(jobs))
    (REAL / "systems_ab.json").write_text(json.dumps(systems))
    return products


def report():
    products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
    jobs = json.loads((REAL / "candidates.json").read_text())
    ab = json.loads((REAL / "systems_ab.json").read_text())
    siglip = json.loads((REAL / "siglip_ranked.json").read_text())
    by_path = {p["image_path"]: p for p in products}
    OUT.mkdir(parents=True, exist_ok=True)
    scores = {"A": [], "B": [], "C": []}
    per_region = {}
    for job in jobs:
        kinds = REGION_KINDS.get(job["region"])
        ranked = [p for p in siglip[job["id"]]]
        shown = [p for p in ranked if view_of(products[p]["image_path"]) not in HIDDEN_VIEWS]
        c = [products[p]["image_path"] for p in (shown if len(shown) >= 10 else ranked)[:10]]
        lists = {"A": ab[job["id"]], "B": ab[job["id"]] and ab[job["id"]]["B"] if False else None}
        lists = {"A": ab[job["id"]]["A"], "B": ab[job["id"]]["B"], "C": c}
        row = {}
        for name, paths in lists.items():
            agree = float(np.mean([matches_kind(by_path[p], kinds) for p in paths])) if kinds and paths else None
            row[name] = agree
            if agree is not None:
                scores[name].append(agree)
        per_region[job["id"]] = {"bolge": job["region"], "foto": job["photo"], **row}
        # kontak sayfası: sorgu + A/B/C satırları
        sheet = Image.new("RGB", (110 * 11, 150 * 3), "white")
        for r, (name, paths) in enumerate(lists.items()):
            q = Image.open(job["crop"]).convert("RGB")
            q.thumbnail((110, 150))
            sheet.paste(q, (0, r * 150))
            for i, p in enumerate(paths):
                im = Image.open(catalog_image_path(p)).convert("RGB")
                im.thumbnail((110, 150))
                sheet.paste(im, ((i + 1) * 110, r * 150))
        sheet.save(OUT / f"{job['id']}.png")
    print(f"\n{len(jobs)} sorgu (bölge) / {len({j['photo'] for j in jobs})} fotoğraf")
    print("Tür uyumu (ilk 10 sonucun bölge türüyle uyuşma oranı), ortalama:")
    for name, label in (("A", "mevcut görsel arama"), ("B", "uygulama akışı (tür bölütlemeden)"), ("C", "CLIP adayları + SigLIP2")):
        if scores[name]:
            print(f"  {name} {label:36} {np.mean(scores[name]):.3f}  (n={len(scores[name])})")
    wins = sum(per_region[k]["C"] is not None and per_region[k]["A"] is not None and per_region[k]["C"] > per_region[k]["A"] for k in per_region)
    ties = sum(per_region[k]["C"] is not None and per_region[k]["A"] is not None and per_region[k]["C"] == per_region[k]["A"] for k in per_region)
    print(f"  C > A: {wins} sorgu, eşit: {ties}, C < A: {len(per_region) - wins - ties}")
    (ROOT / "eval" / "results" / "real_photos.json").write_text(json.dumps(per_region, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Kontak sayfaları:", OUT)


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("prepare", "all"):
        prepare()
    if step in ("siglip", "all"):
        subprocess.run([PY, str(ROOT / "eval" / "real_photos_siglip.py")], check=True)
    if step in ("report", "all"):
        report()
