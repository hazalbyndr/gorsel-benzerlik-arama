"""Uygulamanın KENDİ arama fonksiyonu (app.py: execute_search) ile uçtan uca ölçüm.

Kullanım: .venv/bin/python eval/e2e_app.py <kod_klasörü> <çıktı.json>
  kod_klasörü: app.py ve src/ içeren klasör (entegrasyon öncesi kopya ya da proje kökü)
  Model seçimi ortam değişkeniyle: GIYBUL_SEARCH_MODEL (yoksa koddaki varsayılan)
Sorgu kümesi ilk çalıştırmada eval/results/integration/queries.json olarak sabitlenir.
"""
import csv
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
QUERIES = ROOT / "eval" / "results" / "integration" / "queries.json"
os.environ.setdefault("GIYBUL_SHARED_ROOT", str(ROOT))
os.environ["HF_HUB_OFFLINE"] = "1"


def build_queries():
    products = list(csv.DictReader(open(ROOT / "data/embeddings/full_catalog.csv", encoding="utf-8", newline="")))
    meta = list(csv.DictReader(open(ROOT / "data/metadata.csv", encoding="utf-8", newline="")))
    groups = {}
    for position, row in enumerate(meta):
        groups.setdefault(row["item_ID"].rsplit("_", 2)[0], []).append(position)
    front = lambda p: re.search(r"_front\b", meta[p]["item_ID"]) is not None
    keys = sorted(g for g, m in groups.items() if len(m) >= 2)
    random.Random(42).shuffle(keys)
    queries = []
    for key in keys[:40]:
        members = groups[key]
        query = next((p for p in members if front(p)), members[0])
        visible = [products[p]["image_path"] for p in members
                   if p != query and not re.search(r"_(back|side)\b", meta[p]["item_ID"])
                   and (ROOT / products[p]["image_path"]).is_file()]
        queries.append({"set": "gorsel_katalog", "mode": "image", "image": str(ROOT / products[query]["image_path"]), "relevant": visible})
    for job in json.loads((ROOT / "eval/cache/real/candidates.json").read_text()):
        queries.append({"set": "gorsel_gercek", "mode": "image", "image": job["crop"], "region": job["region"]})
    data = json.loads((ROOT / "eval/cache/textcmp/queries.json").read_text())["queries"]
    for q in data:
        if q["set"] == "metin_24":
            queries.append({"set": "metin", "mode": "text", "text": q["text"], "kind": q["kind"], "color": q["color"], "negative": q["negative"]})
    hybrid = [q for q in data if q["set"] == "hibrit_12"] + [q for q in data if q["set"] == "hibrit_60"][::5]
    for q in hybrid:
        queries.append({"set": "hibrit", "mode": "hybrid", "text": q["text"], "image": str(ROOT / q["image"]),
                        "kind": q["kind"], "color": q["color"], "negative": q["negative"]})
    QUERIES.write_text(json.dumps(queries, ensure_ascii=False, indent=1), encoding="utf-8")


def load_app(code):
    """app.py'nin arama bölümünü arayüzü çalıştırmadan yükler; alt süreçlerin tepe belleğini de kaydeder."""
    source = (code / "app.py").read_text(encoding="utf-8")
    block = source[source.index("def run_script("):source.index("# TIKLAYARAK URUN SECME")]
    peaks = []

    def run(command, **kwargs):
        result = subprocess.run(["/usr/bin/time", "-l", *command], **kwargs)
        found = re.search(r"(\d+)\s+peak memory footprint", result.stderr or "")
        if found:
            peaks.append(int(found[1]) / 1e9)
        return result

    class Shim:
        DEVNULL = subprocess.DEVNULL

    Shim.run = staticmethod(run)
    sys.path.insert(0, str(code / "src"))
    from query_intent import parse_query
    space = {"subprocess": Shim, "sys": sys, "os": os, "json": json, "Path": Path, "TemporaryDirectory": TemporaryDirectory,
             "parse_query": parse_query, "ROOT": code, "SRC": code / "src"}
    exec(block, space)
    return space["execute_search"], peaks


def main():
    code, output = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    if not QUERIES.is_file():
        build_queries()
    execute_search, peaks = load_app(code)
    rows = []
    for i, q in enumerate(json.loads(QUERIES.read_text())):
        peaks.clear()
        start = time.perf_counter()
        response = execute_search(q["mode"], image_path=q.get("image"), text=q.get("text", ""))
        first = response["status"]
        if first == "uncertain":  # kullanıcı "Aramaya devam et" derse
            response = execute_search(q["mode"], image_path=q.get("image"), text=q.get("text", ""), allow_uncertain=True)
        data = response.get("data", {})
        rows.append({"i": i, "set": q["set"], "ilk_durum": first, "durum": response["status"],
                     "saniye": time.perf_counter() - start, "tepe_GB": max(peaks, default=None),
                     "uyari": data.get("low_similarity"), "skor": data.get("best_clip_score"),
                     "sonuclar": [r["image_path"] for r in data.get("results", [])],
                     "hata": response.get("message", "")[-400:]})
        if i % 20 == 19:
            print(f"{i + 1} sorgu", flush=True)
    output.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    errors = [r for r in rows if r["durum"] == "error"]
    print("BİTTİ:", len(rows), "sorgu,", len(errors), "hata", errors[0]["hata"] if errors else "")


if __name__ == "__main__":
    main()
