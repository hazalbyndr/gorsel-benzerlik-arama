"""GEÇİCİ test arayüzü: aynı sorgu görseli için CLIP, SigLIP2 ve FashionCLIP sonuçları yan yana.

Çalıştırma (proje kökünden):
    .venv/bin/python -m streamlit run eval/compare_ui.py --server.port 8504

Ana uygulamaya (app.py), embeddinglere ve indekslere dokunmaz; yalnızca okur.
Mimari: PyTorch ve FAISS ayrı alt süreçlerde çalışır (segmentation fault riskine karşı).
  1) src/encode_query.py        -> CLIP sorgu vektörü (mevcut kod)
  2) eval/compare_candidates.py -> mevcut FAISS indeksinden ilk 100 aday
  3) eval/compare_rerank.py     -> SigLIP2 ve FashionCLIP ile aynı 100 adayı yeniden sıralama
"""
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from product_views import METADATA_PATH, prefer_front_views, view_of  # noqa: E402
from project_paths import CATALOG_PATH, catalog_image_path  # noqa: E402

UPLOAD_DIR = ROOT / "eval" / "cache" / "ui"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MODELS = (
    ("clip", "CLIP", "Mevcut indeks, ham sıra"),
    ("siglip2", "SigLIP2", "CLIP ilk 100 → yeniden sıralama"),
    ("fashionclip", "FashionCLIP", "CLIP ilk 100 → yeniden sıralama"),
)

st.set_page_config(page_title="Model karşılaştırma (geçici)", page_icon="🧪", layout="wide")
st.title("🧪 Model karşılaştırma · geçici test arayüzü")
st.warning(
    "Bu sayfa deneme amaçlıdır. Ana uygulamayı, embeddingleri ve indeksleri değiştirmez. "
    "SigLIP2 ve FashionCLIP, CLIP indeksinden gelen **aynı ilk 100 adayı** yeniden sıralar; "
    "tüm katalogda arama yapmaz. Skorlar modeller arasında karşılaştırılamaz, yalnızca sıra anlamlıdır."
)


@st.cache_data(show_spinner=False)
def load_catalog():
    with open(CATALOG_PATH, encoding="utf-8", newline="") as f:
        products = list(csv.DictReader(f))
    group_of = {}
    if METADATA_PATH.is_file():
        with open(METADATA_PATH, encoding="utf-8", newline="") as f:
            for position, row in enumerate(csv.DictReader(f)):
                group_of[position] = row["item_ID"].rsplit("_", 2)[0]
    return products, group_of


def run_step(script, *args, out_dir, timeout=600):
    env = {**os.environ, "GIYBUL_QUERY_OUTPUT_DIR": str(out_dir), "PYTHONIOENCODING": "utf-8", "HF_HUB_OFFLINE": "1"}
    started = time.time()
    result = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env=env, cwd=ROOT, timeout=timeout)
    return result, round(time.time() - started, 1)


def compare(image_path):
    with TemporaryDirectory(prefix="giybul-compare-") as tmp:
        timings = {}
        enc, timings["CLIP sorgu kodlama"] = run_step(ROOT / "src" / "encode_query.py", image_path, "--web",
                                                      "--allow-uncertain", out_dir=tmp)
        if enc.returncode == 2:
            return {"status": "unsupported"}
        if enc.returncode != 0:
            return {"status": "error", "message": enc.stderr or enc.stdout}
        cand, timings["FAISS ilk 100 aday"] = run_step(ROOT / "eval" / "compare_candidates.py", image_path,
                                                       Path(tmp) / "candidates.json", out_dir=tmp)
        if cand.returncode != 0:
            return {"status": "error", "message": cand.stderr or cand.stdout}
        rerank, timings["SigLIP2 + FashionCLIP"] = run_step(ROOT / "eval" / "compare_rerank.py", image_path,
                                                           Path(tmp) / "candidates.json", Path(tmp) / "ranked.json", out_dir=tmp)
        if rerank.returncode != 0:
            return {"status": "error", "message": rerank.stderr or rerank.stdout}
        data = json.loads((Path(tmp) / "ranked.json").read_text())
    return {"status": "ok", "data": data, "timings": timings}


def card_image(path):
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        return ImageOps.pad(image, (300, 360), color=(247, 245, 243))


# ---------------- Sorgu seçimi ----------------
products, group_of = load_catalog()
with st.sidebar:
    st.header("Sorgu")
    source = st.radio("Sorgu görseli", ["Görsel yükle", "Katalogdan seç (numara)"])
    top_n = st.select_slider("Gösterilecek sonuç sayısı", options=[5, 10, 15, 20], value=10)
    hide_views = st.checkbox("Arka/yan görünümleri gizle", value=False,
                             help="Ana uygulamadaki filtreyle aynı. Kapalıyken modellerin ham sıralaması görünür.")

query_path, query_position = None, None
if source == "Görsel yükle":
    upload = st.file_uploader("Kıyafet veya ayakkabı görseli", type=["jpg", "jpeg", "png", "webp"])
    if upload is not None:
        digest = hashlib.sha256(upload.getvalue()).hexdigest()[:16]
        query_path = UPLOAD_DIR / f"{digest}.png"
        Image.open(upload).convert("RGB").save(query_path)
else:
    query_position = st.number_input("Katalog numarası", min_value=0, max_value=len(products) - 1, value=39393, step=1,
                                     help="0–52590 giyim, sonrası ayakkabı. Giyimde 'aynı ürün' işaretlenir.")
    row = products[int(query_position)]
    query_path = catalog_image_path(row["image_path"])
    if not query_path.is_file():
        st.error("Bu katalog görseli diskte yok.")
        query_path = None

if query_path is None:
    st.info("Soldan bir sorgu seç.")
    st.stop()

left, right = st.columns([1, 4])
with left:
    st.image(card_image(query_path), caption="Sorgu görseli")
    run = st.button("Karşılaştır", type="primary", width="stretch")

key = str(query_path)
if run:
    with right, st.spinner("CLIP adayları getiriliyor, SigLIP2 ve FashionCLIP yeniden sıralıyor… (ilk sorguda ~20–40 sn)"):
        st.session_state["compare"] = {"key": key, "result": compare(query_path)}

state = st.session_state.get("compare")
if not state or state["key"] != key:
    with right:
        st.info("'Karşılaştır' düğmesine bas.")
    st.stop()

result = state["result"]
if result["status"] == "unsupported":
    st.error("Görsel kıyafet veya ayakkabı olarak algılanmadı.")
    st.stop()
if result["status"] == "error":
    st.error("Karşılaştırma sırasında hata oluştu.")
    st.code(result["message"])
    st.stop()

data = result["data"]
same_group = None
if source != "Görsel yükle" and int(query_position) in group_of:
    same_group = group_of[int(query_position)]

# Her model için gösterilecek liste
columns_data = {}
for name, _, _ in MODELS:
    rows = []
    for rank_item in data[name]:
        product = products[rank_item["pos"]]
        rows.append({"image_path": product["image_path"], "pos": rank_item["pos"],
                     "score": rank_item.get("score", rank_item.get("clip"))})
    shown = prefer_front_views(rows, top_n)[:top_n] if hide_views else rows[:top_n]
    columns_data[name] = shown
appearances = Counter(item["pos"] for shown in columns_data.values() for item in shown)

with right:
    overlap = {a + "∩" + b: len({i["pos"] for i in columns_data[a]} & {i["pos"] for i in columns_data[b]})
               for a, b in (("clip", "siglip2"), ("clip", "fashionclip"), ("siglip2", "fashionclip"))}
    st.caption(f"İlk {top_n} sonuçta ortak ürün sayısı · CLIP∩SigLIP2: {overlap['clip∩siglip2']} · "
               f"CLIP∩FashionCLIP: {overlap['clip∩fashionclip']} · SigLIP2∩FashionCLIP: {overlap['siglip2∩fashionclip']}")
    if same_group:
        mark = {name: sum(group_of.get(i["pos"]) == same_group for i in columns_data[name]) for name, _, _ in MODELS}
        st.caption("Aynı ürünün diğer fotoğrafları (ilk %d içinde) · CLIP: %d · SigLIP2: %d · FashionCLIP: %d"
                   % (top_n, mark["clip"], mark["siglip2"], mark["fashionclip"]))
    with st.expander("Süreler ve model yükleme"):
        st.write(result["timings"])
        st.write(data["timing"])

grid = st.columns(3)
for column, (name, title, subtitle) in zip(grid, MODELS):
    with column:
        st.subheader(title)
        st.caption(subtitle)
        for rank, item in enumerate(columns_data[name], 1):
            product = products[item["pos"]]
            with st.container(border=True):
                try:
                    st.image(card_image(catalog_image_path(product["image_path"])), width="stretch")
                except Exception:
                    st.info("Görsel bulunamadı.")
                st.markdown(f"**#{rank}** · skor {item['score']:.3f}")
                view = view_of(product["image_path"])
                st.caption(f"{product['subcategory']} · {product['color'] or 'renk etiketi yok'}" + (f" · {view}" if view else ""))
                if same_group and group_of.get(item["pos"]) == same_group:
                    st.markdown(":green[✔ aynı ürün]")
                if appearances[item["pos"]] == 3:
                    st.caption("🔁 üç modelde de var")
