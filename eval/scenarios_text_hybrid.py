"""Türkçe metin ve hibrit (görsel + metin) arama senaryoları; gerçek arama hattıyla (alt süreçler).

Her senaryo için ilk 10 sonuç şu ölçütlerle değerlendirilir:
  tur      : sonucun ürün türü beklenen türle uyuşuyor mu (katalog alt kategorisi)
  etiket   : tür + renk, katalog renk etiketiyle uyuşuyor mu
  piksel   : tür + renk, görselin gerçek baskın renk paletiyle (CIELAB) uyuşuyor mu
Katalog renk etiketleri bazı görsellerde yanlış olduğu için 'etiket' ile 'piksel' birlikte raporlanır.
Olumsuz renk senaryolarında (örn. "siyah olmayan") renk koşulu "bu renk OLMASIN" olarak ölçülür.
Her senaryo iki kez çalıştırılır: varsayılan sistem ve GIYBUL_PIXEL_COLOR=1 deneme bayrağı.

Çalıştırma: .venv/bin/python eval/scenarios_text_hybrid.py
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
import numpy as np

from fashion_catalog import catalog_colors, matches_kind, palette_colors
from image_ranking import read_features
from product_views import view_of
from project_paths import CATALOG_PATH, catalog_image_path

PY = str(ROOT / ".venv" / "bin" / "python")

# (metin, beklenen tür anahtarı, istenen renk, renk olumsuz mu)
TEXT_SCENARIOS = [
    ("kırmızı kazak", "sweater", "red", False), ("siyah elbise", "dress", "black", False),
    ("mavi kot pantolon", "trousers", "blue", False), ("beyaz tişört", "t-shirt", "white", False),
    ("yeşil ceket", "jacket", "green", False), ("siyah deri bot", "boots", "black", False),
    ("beyaz spor ayakkabı", "sneakers", "white", False), ("kahverengi loafer", "loafers", "brown", False),
    ("siyah topuklu ayakkabı", "heels", "black", False), ("pembe etek", "skirt", "pink", False),
    ("gri hırka", "cardigan", "gray", False), ("mor bluz", "blouse", "purple", False),
    ("lacivert gömlek", "shirt", "blue", False), ("siyah sandalet", "sandals", "black", False),
    ("bej pantolon", "trousers", "beige", False), ("kırmızı elbise", "dress", "red", False),
    ("sarı etek", "skirt", "yellow", False), ("turuncu kazak", "sweater", "orange", False),
    ("mavi gömlek", "shirt", "blue", False), ("gri sweatshirt", "sweatshirt", "gray", False),
    ("siyah olmayan elbise", "dress", "black", True), ("beyaz olmayan tişört", "t-shirt", "white", True),
    ("topuksuz ayakkabı", "flats", None, False), ("çiçek desenli elbise", "dress", None, False),
]
# (sorgu görselinin alt kategorisi ve etiketi, metin, beklenen tür, istenen renk)
HYBRID_SCENARIOS = [
    (("sweaters", "Olive"), "kırmızı", "sweater", "red"), (("dresses", "White"), "mor", "dress", "purple"),
    (("pants", "Black"), "mavi", "trousers", "blue"), (("tees", "White"), "siyah", "t-shirt", "black"),
    (("jackets", "Black"), "kahverengi", "jacket", "brown"), (("skirts", "Black"), "kırmızı", "skirt", "red"),
    (("sweaters", "Navy"), "gri", "sweater", "gray"), (("dresses", "Black"), "yeşil", "dress", "green"),
    (("tees", "Black"), "beyaz", "t-shirt", "white"), (("cardigans", "Cream"), "siyah", "cardigan", "black"),
    (("blouses", "White"), "pembe", "blouse", "pink"), (("pants", "Navy"), "bej", "trousers", "beige"),
]


def run(args, out_dir, flag):
    env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": out_dir, "GIYBUL_PIXEL_COLOR": flag, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([PY, str(ROOT / "src" / args[0]), *args[1:]], capture_output=True, text=True, env=env, cwd=ROOT)


def judge(results, kind, color, negative):
    tur = etiket = piksel = 0
    for item in results:
        product = ITEM[item["image_path"]]
        ok_kind = matches_kind(product, (kind,))
        tur += ok_kind
        if color is None:
            etiket += ok_kind
            piksel += ok_kind
            continue
        labels = catalog_colors(product.get("color"))
        etiket += ok_kind and ((color not in labels) if negative else (color in labels))
        if ok_kind:
            try:
                palette = palette_colors(read_features(catalog_image_path(item["image_path"]), describe=False,
                                                       include_texture=False)[0])
            except Exception:
                palette = set()
            piksel += (color not in palette) if negative else (color in palette)
    n = max(len(results), 1)
    return {"tur": tur / n, "etiket": etiket / n, "piksel": piksel / n, "n": len(results)}


def pick_query_image(subcategory, color):
    """Etiketi ve gerçek paleti uyumlu, ön görünümlü bir katalog görseli seçer."""
    for i, row in enumerate(CATALOG):
        if row["subcategory"] == subcategory and row["color"] == color and view_of(row["image_path"]) == "front":
            wanted = next(iter(catalog_colors(color)), None)
            try:
                palette = palette_colors(read_features(catalog_image_path(row["image_path"]), describe=False,
                                                       include_texture=False)[0])
            except Exception:
                continue
            if wanted in palette:
                return row["image_path"]
    return None


def main():
    global CATALOG, ITEM
    with open(CATALOG_PATH, encoding="utf-8", newline="") as f:
        CATALOG = list(csv.DictReader(f))
    ITEM = {row["image_path"]: row for row in CATALOG}
    rows = []
    for flag_name, flag in (("varsayilan", "0"), ("piksel_bayragi", "1")):
        rows.append((flag_name, flag))

    report = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (text, kind, color, negative) in enumerate(TEXT_SCENARIOS):
            out = f"{tmp}/t{i}"
            os.makedirs(out)
            enc = run(["encode_text.py", text], out, "0")
            for flag_name, flag in rows:
                if enc.returncode != 0:
                    res = {"hata": f"encode_text kodu {enc.returncode}"}
                else:
                    r = run(["search_text.py", text], out, flag)
                    path = Path(out) / "text_search_results.json"
                    res = judge(json.loads(path.read_text())["results"], kind, color, negative) if r.returncode == 0 else {"hata": r.stderr[-200:]}
                report.append({"tip": "metin", "sorgu": text, "sistem": flag_name, **res})
            print(f"metin: {text:28} {report[-2].get('tur', report[-2])}", flush=True)

        for i, ((subcat, label), text, kind, color) in enumerate(HYBRID_SCENARIOS):
            image = pick_query_image(subcat, label)
            if image is None:
                print("hibrit: uygun sorgu görseli bulunamadı:", subcat, label)
                continue
            out = f"{tmp}/h{i}"
            os.makedirs(out)
            e1 = run(["encode_query.py", image, "--web", "--allow-uncertain"], out, "0")
            e2 = run(["encode_text.py", text], out, "0")
            for flag_name, flag in rows:
                if e1.returncode or e2.returncode:
                    res = {"hata": f"encode kodları {e1.returncode},{e2.returncode}"}
                else:
                    r = run(["search_hybrid.py", image, text], out, flag)
                    path = Path(out) / "hybrid_search_results.json"
                    res = judge(json.loads(path.read_text())["results"], kind, color, False) if r.returncode == 0 else {"hata": r.stderr[-200:]}
                report.append({"tip": "hibrit", "sorgu": f"{subcat}/{label} + '{text}'", "sistem": flag_name, **res})
            print(f"hibrit: {subcat}/{label} + {text:12} {report[-2].get('tur', report[-2])}", flush=True)

    out_path = ROOT / "eval" / "results" / "scenarios_text_hybrid.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nÖZET (ilk 10 sonuçta ortalama oran)")
    print(f"{'Tip':8}{'Sistem':16}{'Senaryo':>8}{'Tür':>8}{'Etiket':>9}{'Piksel':>9}")
    for tip in ("metin", "hibrit"):
        for flag_name, _ in rows:
            sel = [r for r in report if r["tip"] == tip and r["sistem"] == flag_name and "hata" not in r]
            if sel:
                print(f"{tip:8}{flag_name:16}{len(sel):8d}{np.mean([r['tur'] for r in sel]):8.3f}"
                      f"{np.mean([r['etiket'] for r in sel]):9.3f}{np.mean([r['piksel'] for r in sel]):9.3f}")
    errors = [r for r in report if "hata" in r]
    if errors:
        print("\nHatalı senaryolar:", len(errors))
        for r in errors[:5]:
            print(" ", r["tip"], r["sorgu"], r["hata"])
    print("Kaydedildi:", out_path)


if __name__ == "__main__":
    main()
