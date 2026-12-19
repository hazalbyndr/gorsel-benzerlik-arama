"""Tam katalogda FashionCLIP indeksinin doğrulanması ve mevcut CLIP sistemiyle karşılaştırılması
(FAISS; PyTorch yok). Önce build_fashionclip_index.py ve check_fashionclip_vectors.py çalışmalı.

Sorgular eval/evaluate_retrieval.py ile aynıdır (200 sorgu, seed 42). "sistem" = adaylar + mevcut
renk/doku/şekil sıralaması (src/image_ranking.py, DEĞİŞTİRİLMEDEN) + arka/yan filtresi.
CLIP tarafında diskte bulunmayan 3 görsel sonuçlardan çıkarılır; iki model aynı ürün kümesini arar.
"""
import csv
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
import cv2
import faiss
import numpy as np
from PIL import Image, ImageDraw

import evaluate_retrieval as ev
from fashion_catalog import matches_kind
from fashionclip_regions import REGION_KINDS
from image_ranking import rerank_images
from product_views import prefer_front_views, view_of
from project_paths import INDEX_PATH, SHARED_EMBEDDINGS, catalog_image_path

FC = SHARED_EMBEDDINGS / "fashionclip"
OUT = ROOT / "eval" / "results" / "fashionclip_full"
KEYS = ("hit_at_1", "hit_at_10", "recall_at_10", "mrr")
TOP_K = 10


class Mapped:
    """İndeksi full_catalog konumlarıyla konuşturur ve eksik görselleri dışarıda bırakır."""

    def __init__(self, index, ids, missing):
        self.index, self.ids, self.missing = index, np.asarray(ids), set(missing)
        self.row = {int(p): i for i, p in enumerate(ids)}

    def reconstruct(self, position):
        return self.index.reconstruct(self.row[position])

    def search(self, vector, k):
        scores, rows = self.index.search(vector, k + len(self.missing))
        kept = [(s, self.ids[r]) for s, r in zip(scores[0], rows[0]) if int(self.ids[r]) not in self.missing][:k]
        return np.array([[s for s, _ in kept]]), np.array([[p for _, p in kept]])


def verify(ctx, index, catalog, manifest):
    products, missing = ctx["products"], set(manifest["missing_positions"])
    checks = {}
    checks["indeks_katalog_sayisi_esit"] = index.ntotal == len(catalog) == len(products) - len(missing)
    expected = [p for i, p in enumerate(products) if i not in missing]
    checks["katalog_satirlari_ayni_sirada"] = [{k: v for k, v in r.items() if k != "full_position"} for r in catalog] == expected
    checks["full_position_dogru"] = all(products[int(r["full_position"])]["image_path"] == r["image_path"] for r in catalog)
    checks["tum_dosyalar_diskte"] = all(catalog_image_path(r["image_path"]).is_file() for r in catalog)
    vectors = index.reconstruct_n(0, index.ntotal)
    norms = np.linalg.norm(vectors, axis=1)
    checks["vektorler_sonlu_ve_birim"] = bool(np.isfinite(vectors).all() and np.abs(norms - 1).max() < 1e-4)

    data = np.load(ROOT / "eval" / "cache" / "fashionclip_check.npz")
    row_of = {int(r["full_position"]): i for i, r in enumerate(catalog)}
    rows = [row_of[int(p)] for p in data["sample"]]
    cosine = (vectors[rows] * data["sample_vectors"]).sum(axis=1)
    checks["bagimsiz_200_ornek_min_kosinus"] = float(cosine.min())
    found_scores, found = index.search(data["sample_vectors"].astype(np.float32), 1)
    # Aynı fotoğraf katalogda birden fazla kez bulunabilir; "aynı skor" da doğru eşleşme sayılır.
    checks["kendini_ilk_sirada_bulma"] = float(np.mean(
        [(f == r) or s <= c + 1e-5 for f, r, s, c in zip(found[:, 0], rows, found_scores[:, 0], cosine)]))
    return checks


def ranked(ctx, query, name):
    if name in ("clip", "fc"):
        return [c for c in ev.candidates_from_faiss(ctx, query)[:TOP_K]]
    if name.endswith("_filtreli"):
        return prefer_front_views(ev.candidates_from_faiss(ctx, query), TOP_K)[:TOP_K]
    results = ev.reranked(ctx, query)
    if name.endswith("tum_gorunum"):
        return results[:TOP_K]
    return prefer_front_views(results, TOP_K)[:TOP_K]


def boot(a, b, rng):
    d = np.array(a) - np.array(b)
    means = d[rng.integers(0, len(d), (10000, len(d)))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return {"diff": float(d.mean()), "low": float(low), "high": float(high), "significant": bool(low > 0 or high < 0)}


def main():
    cv2.setNumThreads(1)
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = ev.load_context()
    products = ctx["products"]
    manifest = json.loads((FC / "manifest.json").read_text())
    missing = manifest["missing_positions"]
    fc_index = faiss.read_index(str(FC / "index.faiss"))
    fc_catalog = list(csv.DictReader(open(FC / "catalog.csv", encoding="utf-8", newline="")))
    report = {"dogrulama": verify(ctx, fc_index, fc_catalog, manifest)}
    print("DOĞRULAMA:", json.dumps(report["dogrulama"], ensure_ascii=False, indent=1))
    bad = [k for k, v in report["dogrulama"].items() if v is False or (not isinstance(v, bool) and v < 0.999)]
    if bad:
        raise SystemExit(f"Doğrulama BAŞARISIZ: {bad}")

    contexts = {
        "clip": {**ctx, "index": Mapped(ctx["index"], range(len(products)), missing)},
        "fc": {**ctx, "index": Mapped(fc_index, [int(r["full_position"]) for r in fc_catalog], missing=[])},
    }
    queries = ev.build_queries(ctx, 200, 42)
    for q in queries:
        assert q["query"] not in missing
        q["relevant"] -= set(missing)
        q["visible"] -= set(missing)

    # 1) Aynı ürün
    names = [m + s for m in ("clip", "fc") for s in ("", "_filtreli", "_sistem_tum_gorunum", "_sistem")]
    per = {n: defaultdict(list) for n in names}
    for done, item in enumerate(queries, 1):
        for name in names:
            found = [ctx["path_to_position"][r["image_path"]] for r in ranked(contexts[name.split("_")[0]], item["query"], name)]
            for k, v in ev.relevance_metrics(found, item["relevant"]).items():
                per[name]["tum_" + k].append(v)
            if item["visible"]:
                for k, v in ev.relevance_metrics(found, item["visible"]).items():
                    per[name]["gor_" + k].append(v)
        if done % 50 == 0:
            print(f"  aynı ürün: {done}/200", flush=True)
    rng = np.random.default_rng(0)
    for prefix, key, title in (("tum_", "ayni_urun_tum", "A) tüm görünümler"), ("gor_", "ayni_urun_gorunur", "B) gösterilebilir görünümler")):
        report[key] = {n: {k: float(np.mean(per[n][prefix + k])) for k in KEYS} for n in names}
        print(f"\n{title}\n{'':26}" + "".join(f"{k:>14}" for k in KEYS))
        for n in names:
            print(f"{n:26}" + "".join(f"{report[key][n][k]:14.3f}" for k in KEYS))
        report["bootstrap_" + key] = {}
        for a, b in (("fc", "clip"), ("fc_filtreli", "clip_filtreli"), ("fc_sistem", "clip_sistem"),
                     ("fc_filtreli", "clip_sistem"), ("fc_sistem", "fc_filtreli"),
                     ("fc_sistem_tum_gorunum", "clip_sistem_tum_gorunum"), ("fc_sistem_tum_gorunum", "fc")):
            result = {k: boot(per[a][prefix + k], per[b][prefix + k], rng) for k in KEYS}
            report["bootstrap_" + key][f"{a}-{b}"] = result
            print(f"  {a} - {b}: " + "  ".join(f"{k} {v['diff']:+.3f}{'*' if v['significant'] else ''}" for k, v in result.items()))

    # 2) Aday havuzu
    report["aday_havuzu"] = {}
    for model, c in contexts.items():
        hit, cover = defaultdict(list), defaultdict(list)
        for item in queries:
            vector = c["index"].reconstruct(item["query"]).reshape(1, -1)
            found = [int(p) for p in c["index"].search(vector, 501)[1][0] if int(p) != item["query"]]
            for n in (50, 100, 200, 500):
                top = set(found[:n])
                hit[n].append(bool(item["relevant"] & top))
                cover[n].append(len(item["relevant"] & top) / len(item["relevant"]))
        report["aday_havuzu"][model] = {n: {"hit": float(np.mean(hit[n])), "cover": float(np.mean(cover[n]))} for n in hit}
    print("\nAday havuzu:", json.dumps(report["aday_havuzu"]))

    # 3) Kategori (her kategoride 200 sorgu, ham model, ilk 10)
    rng_q = random.Random(11)
    report["kategori"] = {}
    for category in ("clothing", "shoes"):
        pool = [i for i, p in enumerate(products) if p["category"] == category and i not in set(missing)]
        values = {m: {"p10": [], "leak": []} for m in contexts}
        for q in rng_q.sample(pool, 200):
            for m, c in contexts.items():
                found = ev.candidates_from_faiss(c, q)[:TOP_K]
                values[m]["p10"].append(np.mean([r["subcategory"] == products[q]["subcategory"] for r in found]))
                values[m]["leak"].append(np.mean([r["category"] != category for r in found]))
        report["kategori"][category] = {m: {k: float(np.mean(v)) for k, v in d.items()} for m, d in values.items()}
        report["kategori"][category]["fc-clip"] = boot(values["fc"]["p10"], values["clip"]["p10"], rng)
    print("Kategori:", json.dumps(report["kategori"]))

    # 4) Görünüş uyumu
    report["gorunus"] = {}
    groups = sorted({q["group"] for q in queries})
    for m, c in contexts.items():
        for qv in ("front", "side", "back"):
            hits = {t: [] for t in ("front", "side", "back") if t != qv}
            for g in groups:
                members = [p for p in ctx["groups"][g] if p not in set(missing)]
                qs = sorted(p for p in members if view_of(products[p]["image_path"]) == qv)
                if not qs:
                    continue
                found = {ctx["path_to_position"][r["image_path"]] for r in ev.candidates_from_faiss(c, qs[0])[:TOP_K]}
                for t in hits:
                    targets = {p for p in members if p != qs[0] and view_of(products[p]["image_path"]) == t}
                    if targets:
                        hits[t].append(bool(targets & found))
            report["gorunus"][f"{m}:{qv}"] = {t: float(np.mean(v)) for t, v in hits.items()}
    print("Görünüş:", json.dumps(report["gorunus"]))

    # 5) Gerçek fotoğraf kırpıkları: her model KENDİ tam indeksinde bağımsız arar
    data = np.load(ROOT / "eval" / "cache" / "fashionclip_check.npz")
    jobs = json.loads((ROOT / "eval" / "cache" / "real" / "candidates.json").read_text())
    current = json.loads((ROOT / "eval" / "cache" / "real" / "systems_ab.json").read_text())
    by_path = {p["image_path"]: p for p in products}
    sheets = OUT / "real_photos"
    sheets.mkdir(exist_ok=True)
    scores = defaultdict(list)
    for i, job in enumerate(jobs):
        assert data["jobs"][i] == job["id"]
        lists = {"mevcut_sistem": current[job["id"]]["A"]}
        for m, c in contexts.items():
            found_scores, found = c["index"].search(data[f"crops_{m}"][i:i + 1].astype(np.float32), 100)
            cands = [{"image_path": products[int(p)]["image_path"], "score": float(s)} for s, p in zip(found_scores[0], found[0])]
            lists[f"{m}_filtreli"] = [r["image_path"] for r in prefer_front_views(cands, TOP_K)[:TOP_K]]
            if m == "fc":
                lists["fc_sistem"] = [r["image_path"] for r in prefer_front_views(rerank_images(job["crop"], cands), TOP_K)[:TOP_K]]
        sheet = Image.new("RGB", (110 * 11 + 90, 150 * len(lists)), "white")
        draw = ImageDraw.Draw(sheet)
        for r, (name, paths) in enumerate(lists.items()):
            scores[name].append(float(np.mean([matches_kind(by_path[p], REGION_KINDS[job["region"]]) for p in paths])))
            draw.text((4, r * 150 + 70), name, fill="black")
            for k, item in enumerate([job["crop"]] + [str(catalog_image_path(p)) for p in paths]):
                image = Image.open(item).convert("RGB")
                image.thumbnail((110, 150))
                sheet.paste(image, (90 + k * 110, r * 150))
        sheet.save(sheets / f"{job['id']}.png")
    report["gercek_foto"] = {n: float(np.mean(v)) for n, v in scores.items()}
    report["gercek_foto_bootstrap"] = {f"{a}-{b}": boot(scores[a], scores[b], rng) for a, b in
                                       (("fc_filtreli", "clip_filtreli"), ("fc_filtreli", "mevcut_sistem"),
                                        ("fc_sistem", "fc_filtreli"), ("fc_sistem", "mevcut_sistem"))}
    print("Gerçek foto:", json.dumps(report["gercek_foto"]), "\n", json.dumps(report["gercek_foto_bootstrap"]))

    # 6) Boyut ve saf FAISS arama süresi
    size = {}
    for m, path, index in (("clip", INDEX_PATH, ctx["index"]), ("fc", FC / "index.faiss", fc_index)):
        times = []
        for item in queries[:50]:
            vector = contexts[m]["index"].reconstruct(item["query"]).reshape(1, -1)
            start = time.perf_counter()
            index.search(vector, 101)
            times.append(time.perf_counter() - start)
        size[m] = {"indeks_MB": round(path.stat().st_size / 1e6, 1), "vektor": index.ntotal,
                   "faiss_arama_ms": round(float(np.median(times)) * 1000, 1)}
    report["indeks"] = size
    print("İndeks:", json.dumps(size))
    (OUT / "full_comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Kaydedildi:", OUT / "full_comparison.json")


if __name__ == "__main__":
    main()
