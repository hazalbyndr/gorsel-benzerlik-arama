"""GEÇİCİ test ekranı: yalnız SigLIP2 ile tam katalogda arama.

Çalıştırma (proje kökünden):
    .venv/bin/python -m streamlit run eval/siglip2_ui.py --server.port 8502

Ana uygulamaya ve indekslere dokunmaz. Ürün türü ve görünüş filtreleri yoktur. Görsel aramada renk/şekil sıralaması
kapatılırsa sonuçlar modelin ham sıralamasıdır.
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import io

import streamlit as st
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from project_paths import catalog_image_path  # noqa: E402

sys.path.insert(0, str(ROOT / "eval"))
from siglip2_secim import product_selector  # noqa: E402


def run_step(script, *args):
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run([sys.executable, str(ROOT / "eval" / script), *map(str, args)], capture_output=True,
                            text=True, encoding="utf-8", errors="replace", env=env, cwd=ROOT, timeout=600)
    if result.returncode != 0:
        st.error("Arama sırasında hata oluştu.")
        st.code(result.stderr or result.stdout)
        st.stop()


def search(kind, value, count, by_color=False, text="", weight=0.5):
    with TemporaryDirectory(prefix="giybul-siglip2-") as tmp:
        if kind != "text":
            path = Path(tmp) / "query.png"
            Image.open(value).convert("RGB").save(path)
            value = path
        vector, out = Path(tmp) / "query.npy", Path(tmp) / "results.json"
        run_step("siglip2_encode.py", "text" if kind == "text" else "image", value, vector)
        extra = [value] if by_color else []
        if kind == "hybrid":
            text_vector = Path(tmp) / "text.npy"
            run_step("siglip2_encode.py", "text", text, text_vector)
            extra = ["--text", text_vector, weight]
        run_step("siglip2_search.py", vector, out, count, *extra)
        return json.loads(out.read_text(encoding="utf-8"))


st.set_page_config(page_title="SigLIP2 test araması", layout="wide")
st.title("SigLIP2 test araması")
st.caption("Deneme sayfası · tüm katalog · ürün türü ve görünüş filtresi yok. Skorlar doğruluk oranı değildir.")

mode = st.radio("Arama türü", ["Görsel", "Metin", "Görsel + Metin"], horizontal=True)
count = st.slider("Sonuç sayısı", 5, 30, 10, step=5)
by_color, text, weight = False, "", 0.5
if mode == "Metin":
    query = st.text_input("Metin (Türkçe veya İngilizce)").strip()
    ready = bool(query)
else:
    if mode == "Görsel":
        by_color = st.checkbox("Ana uygulamadaki renk ve şekil sıralamasını uygula", value=True)
    query = st.file_uploader("Kıyafet veya ayakkabı görseli", type=["jpg", "jpeg", "png", "webp"])
    if query is not None:
        if st.toggle("Fotoğrafta birden fazla ürün var, tıklayarak seçmek istiyorum", key="siglip2_select"):
            crop = product_selector(query, mode)
            if crop is not None:
                buffer = io.BytesIO()
                crop.save(buffer, format="PNG")
                buffer.seek(0)
                query = buffer
        else:
            st.image(query, width=220)
    ready = query is not None
    if mode == "Görsel + Metin":
        text = st.text_input("Metin (örn. beyaz, kırmızı kazak)").strip()
        weight = st.slider("Metnin etkisi", 0.0, 1.0, 0.5, step=0.1, help="0: yalnız görsel · 1: yalnız metin")
        ready = ready and bool(text)

if st.button("Ara", type="primary", disabled=not ready):
    kind = {"Görsel": "image", "Metin": "text", "Görsel + Metin": "hybrid"}[mode]
    with st.spinner("SigLIP2 ile aranıyor…"):
        results = search(kind, query, count, by_color, text, weight)
    columns = st.columns(5)
    for rank, item in enumerate(results, 1):
        with columns[(rank - 1) % 5]:
            path = catalog_image_path(item["image_path"])
            if path.is_file():
                with Image.open(path) as image:
                    st.image(ImageOps.pad(image.convert("RGB"), (300, 360), color=(247, 245, 243)), width="stretch")
            st.caption(f"#{rank} · {item['subcategory']} · {item['color'] or 'renk etiketi yok'} · {item['score']:.3f}")
