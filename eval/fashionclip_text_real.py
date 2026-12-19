"""Metin, hibrit ve gerçek fotoğraf senaryoları: CLIP / SigLIP2 / FashionCLIP (PyTorch; FAISS yok).

Bunlar MODEL karşılaştırmasıdır; ana sistemin kuralları (tür tercihi, renk analizi) UYGULANMAZ.
 - Metin: 24 Türkçe senaryo, mevcut sistemin aynı İngilizce çevirisi (src/encode_text.py) üç modele verilir;
   ek olarak SigLIP2'ye Türkçe metin doğrudan verilir. Arama alt katalogda, ilk 10.
 - Hibrit: 12 senaryo; her modelde 0.35*görsel + 0.65*metin vektörü (src/search_hybrid.py ağırlıkları).
 - Gerçek fotoğraf: eval/real_photos.py ile aynı 36 bölge ve aynı CLIP ilk 100 adayı yeniden sıralanır.
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageOps
from transformers import AutoModel, AutoProcessor, CLIPModel, CLIPProcessor

import scenarios_text_hybrid as sc
from fashion_catalog import matches_kind
from product_views import HIDDEN_VIEWS, view_of
from project_paths import CATALOG_PATH, catalog_image_path

OUT = ROOT / "eval" / "results" / "fashionclip"
REAL = ROOT / "eval" / "cache" / "real"
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
NAMES = {"clip": "openai/clip-vit-base-patch32", "fashionclip": "patrickjohncyh/fashion-clip",
         "siglip2": "google/siglip2-base-patch16-224"}
REGION_KINDS = {
    "Gömlek / Bluz": ("shirt", "blouse"), "Tişört / Üst": ("t-shirt",), "Kazak": ("sweater",), "Hırka": ("cardigan",),
    "Ceket": ("jacket",), "Mont / Palto": ("jacket",), "Pantolon": ("trousers",), "Şort": ("shorts",),
    "Etek": ("skirt",), "Elbise": ("dress",), "Tulum": ("jumpsuit",),
    "Ayakkabı": ("shoes", "sneakers", "boots", "sandals", "flats", "heels", "loafers"),
}


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


class Encoder:
    def __init__(self, key):
        self.key = key
        if key == "siglip2":
            self.model = AutoModel.from_pretrained(NAMES[key], local_files_only=True).to(DEVICE).eval()
            self.processor = AutoProcessor.from_pretrained(NAMES[key], local_files_only=True)
        else:
            self.model = CLIPModel.from_pretrained(NAMES[key], local_files_only=True).to(DEVICE).eval()
            self.processor = CLIPProcessor.from_pretrained(NAMES[key], local_files_only=True)

    def images(self, images):
        out = []
        for start in range(0, len(images), 32):
            with torch.inference_mode():
                pixel = self.processor(images=images[start:start + 32], return_tensors="pt").to(DEVICE)
                if self.key == "siglip2":
                    f = self.model.get_image_features(**pixel)
                    f = f if torch.is_tensor(f) else f.pooler_output
                else:
                    f = self.model.visual_projection(self.model.vision_model(pixel_values=pixel["pixel_values"]).pooler_output)
                out.append(f.cpu().numpy())
        return unit(np.concatenate(out).astype(np.float32))

    def texts(self, texts):
        with torch.inference_mode():
            if self.key == "siglip2":  # SigLIP2 eğitimindeki gibi sabit 64 belirteç
                inputs = self.processor(text=texts, padding="max_length", max_length=64, truncation=True,
                                        return_tensors="pt").to(DEVICE)
                f = self.model.get_text_features(**inputs)
                f = f if torch.is_tensor(f) else f.pooler_output
            else:
                inputs = self.processor(text=texts, padding=True, truncation=True, max_length=77,
                                        return_tensors="pt").to(DEVICE)
                pooled = self.model.text_model(**inputs).pooler_output
                f = self.model.text_projection(pooled)
        return unit(f.cpu().numpy().astype(np.float32))


def translate(text):
    """Mevcut sistemin Türkçe->İngilizce sorgusu (aynı kod), tüm modellere aynı metin verilsin diye."""
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": tmp, "PYTHONIOENCODING": "utf-8"}
        res = subprocess.run([sys.executable, str(ROOT / "src" / "encode_text.py"), text], capture_output=True,
                             text=True, env=env, cwd=ROOT)
    for line in res.stdout.splitlines():
        if line.startswith("İngilizce sorgu:"):
            return line.split(":", 1)[1].strip()
    raise RuntimeError(f"Çeviri alınamadı: {text}\n{res.stderr[-300:]}")


def fused(score_f, score_s, method, pool=100):
    top_f, top_s = np.argsort(-score_f, kind="stable")[:pool], np.argsort(-score_s, kind="stable")[:pool]
    union = np.array(sorted(set(top_f.tolist()) | set(top_s.tolist())))
    if method == "rrf":
        score = defaultdict(float)
        for ranking in (top_f, top_s):
            for rank, row in enumerate(ranking):
                score[int(row)] += 1.0 / (60 + rank + 1)
        values = np.array([score[int(r)] for r in union])
    else:
        z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
        values = z(score_f[union]) + z(score_s[union])
    return union[np.argsort(-values, kind="stable")]


def bootstrap(a, b, rng):
    d = np.array(a) - np.array(b)
    means = d[rng.integers(0, len(d), (10000, len(d)))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return {"diff": float(d.mean()), "low": float(low), "high": float(high), "significant": bool(low > 0 or high < 0)}


METHODS = ("clip", "fashionclip", "siglip2", "rrf", "normskor")


def clip_vectors(positions, catalog):
    """CLIP vektörleri, FAISS'e dokunmadan 103 embedding parçasından okunur; sıra katalogla doğrulanır."""
    parts = ROOT / "data" / "embeddings" / "full"
    vectors, paths = [], []
    for part in sorted(parts.glob("catalog_*.csv")):
        rows = list(csv.DictReader(open(part, encoding="utf-8", newline="")))
        matrix = np.load(parts / part.name.replace("catalog_", "vectors_").replace(".csv", ".npy"))
        assert len(rows) == len(matrix), part.name
        paths += [r["image_path"] for r in rows]
        vectors.append(matrix)
    assert paths == [r["image_path"] for r in catalog], "Parça sırası katalogla uyuşmuyor"
    return unit(np.concatenate(vectors)[positions].astype(np.float32))


def rank(scores, method):
    """scores: model -> aday skorları. Aday satır numaralarını en iyiden başlayarak döndürür."""
    if method in ("rrf", "normskor"):
        return fused(scores["fashionclip"], scores["siglip2"], method)
    return np.argsort(-scores[method], kind="stable")


def shown_first(rows, paths, k=10):
    """Arka/yan görünümleri, yeterli başka sonuç varsa eler (tüm yöntemlere aynı)."""
    shown = [r for r in rows if view_of(paths[r]) not in HIDDEN_VIEWS]
    return (shown if len(shown) >= k else list(rows))[:k]


def summarize(title, rows, keys, report, name):
    rng = np.random.default_rng(0)
    print(f"\n{title}")
    report[name] = {"senaryo": rows, "ozet": {}, "bootstrap": {}}
    methods = [m for m in rows[0]["sonuc"]]
    for m in methods:
        values = {k: float(np.mean([r["sonuc"][m][k] for r in rows])) for k in keys}
        report[name]["ozet"][m] = values
        print(f"  {m:22}" + "".join(f"  {k}={v:.3f}" for k, v in values.items()) + f"  n={len(rows)}")
    for a, b in (("fashionclip", "clip"), ("siglip2_en", "clip"), ("fashionclip", "siglip2_en"), ("fashionclip", "siglip2"),
                 ("siglip2", "clip"), ("rrf", "fashionclip"), ("normskor", "fashionclip"), ("normskor", "siglip2"),
                 ("normskor", "siglip2_en"), ("siglip2_tr", "siglip2_en")):
        if a in methods and b in methods:
            result = {k: bootstrap([r["sonuc"][a][k] for r in rows], [r["sonuc"][b][k] for r in rows], rng) for k in keys}
            report[name]["bootstrap"][f"{a}-{b}"] = result
            print(f"    {a} - {b}: " + "  ".join(f"{k} {v['diff']:+.3f} [{v['low']:+.3f},{v['high']:+.3f}]{'*' if v['significant'] else ''}"
                                             for k, v in result.items()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    catalog = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
    sc.CATALOG, sc.ITEM = catalog, {r["image_path"]: r for r in catalog}
    fc = np.load(ROOT / "eval" / "cache" / "fashionclip_subcatalog.npz")
    sig = np.load(ROOT / "eval" / "cache" / "siglip2_base.npz")
    sig = dict(zip(sig["positions"].tolist(), sig["vectors"]))
    positions = [p for p in fc["positions"].tolist() if p in sig]
    fc = dict(zip(fc["positions"].tolist(), fc["vectors"]))
    vectors = {"clip": clip_vectors(positions, catalog),
               "fashionclip": np.stack([fc[p] for p in positions]).astype(np.float32),
               "siglip2": np.stack([sig[p] for p in positions]).astype(np.float32)}
    paths = [catalog[p]["image_path"] for p in positions]
    print(f"Alt katalog: {len(paths)} görsel, aygıt: {DEVICE}")
    encoders = {key: Encoder(key) for key in NAMES}
    report = {"alt_katalog": len(paths)}
    keys = ("tur", "etiket", "piksel")

    def top10(scores, method, exclude=None):
        rows = [int(r) for r in rank(scores, method) if paths[r] != exclude]
        return [{"image_path": paths[r]} for r in shown_first(rows, paths)]

    # 1) Metin
    english = [translate(t) for t, *_ in sc.TEXT_SCENARIOS]
    turkish = [t for t, *_ in sc.TEXT_SCENARIOS]
    text_en = {key: encoders[key].texts(english) for key in NAMES}
    text_tr = encoders["siglip2"].texts(turkish)
    rows = []
    for i, (text, kind, color, negative) in enumerate(sc.TEXT_SCENARIOS):
        scores = {key: vectors[key] @ text_en[key][i] for key in NAMES}
        tr = {**scores, "siglip2": vectors["siglip2"] @ text_tr[i]}
        lists = {"clip": top10(scores, "clip"), "fashionclip": top10(scores, "fashionclip"),
                 "siglip2_en": top10(scores, "siglip2"), "siglip2_tr": top10(tr, "siglip2"),
                 "rrf": top10(scores, "rrf"), "normskor": top10(scores, "normskor")}
        rows.append({"sorgu": text, "ingilizce": english[i],
                     "sonuc": {m: sc.judge(v, kind, color, negative) for m, v in lists.items()}})
        print("metin:", text, "->", english[i], flush=True)
    summarize("METİN (ilk 10, oran)", rows, keys, report, "metin")

    # 2) Hibrit
    rows = []
    for (subcat, label), text, kind, color in sc.HYBRID_SCENARIOS:
        image_path = sc.pick_query_image(subcat, label)
        if image_path is None:
            print("hibrit: sorgu görseli yok:", subcat, label)
            continue
        image = ImageOps.exif_transpose(Image.open(catalog_image_path(image_path))).convert("RGB")
        en = translate(text)
        scores = {key: vectors[key] @ unit(0.35 * encoders[key].images([image])[0] + 0.65 * encoders[key].texts([en])[0])
                  for key in NAMES}
        lists = {m: top10(scores, "siglip2" if m == "siglip2_en" else m, exclude=image_path)
                 for m in ("clip", "fashionclip", "siglip2_en", "rrf", "normskor")}
        rows.append({"sorgu": f"{subcat}/{label} + '{text}'", "gorsel": image_path,
                     "sonuc": {m: sc.judge(v, kind, color, False) for m, v in lists.items()}})
        print("hibrit:", rows[-1]["sorgu"], flush=True)
    summarize("HİBRİT (0.35 görsel + 0.65 metin, ilk 10, oran)", rows, keys, report, "hibrit")

    # 3) Gerçek fotoğraf
    jobs = json.loads((REAL / "candidates.json").read_text())
    ab = json.loads((REAL / "systems_ab.json").read_text())
    needed = sorted({p for job in jobs for p in job["candidates"]})
    cand = {}
    for key in NAMES:
        found, images = [], []
        matrix = []
        for p in needed:
            try:
                images.append(Image.open(catalog_image_path(catalog[p]["image_path"])).convert("RGB"))
                found.append(p)
            except OSError:
                continue
            if len(images) == 256:
                matrix.append(encoders[key].images(images))
                images = []
        if images:
            matrix.append(encoders[key].images(images))
        cand[key] = dict(zip(found, np.concatenate(matrix)))
        print(f"{key}: {len(found)} aday vektörlendi", flush=True)
    sheets = OUT / "real_photos"
    sheets.mkdir(exist_ok=True)
    rows = []
    for job in jobs:
        kinds = REGION_KINDS.get(job["region"])
        positions_job = [p for p in job["candidates"] if all(p in cand[k] for k in NAMES)]
        job_paths = [catalog[p]["image_path"] for p in positions_job]
        crop = Image.open(job["crop"]).convert("RGB")
        scores = {key: np.stack([cand[key][p] for p in positions_job]) @ encoders[key].images([crop])[0] for key in NAMES}
        lists = {m: [job_paths[r] for r in shown_first([int(r) for r in rank(scores, m)], job_paths)] for m in METHODS}
        lists = {"mevcut_sistem": ab[job["id"]]["A"], **lists}
        rows.append({"sorgu": job["id"], "bolge": job["region"], "foto": job["photo"], "sonuclar": lists,
                     "sonuc": {m: {"tur": float(np.mean([matches_kind(sc.ITEM[p], kinds) for p in v]))}
                               for m, v in lists.items()}})
        sheet = Image.new("RGB", (110 * 11 + 90, 150 * len(lists)), "white")
        draw = ImageDraw.Draw(sheet)
        for r, (name, found) in enumerate(lists.items()):
            draw.text((4, r * 150 + 70), name, fill="black")
            for i, item in enumerate([job["crop"]] + [str(catalog_image_path(p)) for p in found]):
                im = Image.open(item).convert("RGB")
                im.thumbnail((110, 150))
                sheet.paste(im, (90 + i * 110, r * 150))
        sheet.save(sheets / f"{job['id']}.png")
    summarize("GERÇEK FOTOĞRAF (36 bölge, tür uyumu)", rows, ("tur",), report, "gercek_foto")

    (OUT / "text_hybrid_real.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nKaydedildi:", OUT / "text_hybrid_real.json")


if __name__ == "__main__":
    main()
