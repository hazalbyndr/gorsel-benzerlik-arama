
import streamlit as st
from PIL import Image, ImageOps
from pathlib import Path
import subprocess
import sys
import json
import hashlib
import os
from tempfile import TemporaryDirectory

from src.query_intent import parse_query
from src.project_paths import ROOT, catalog_image_path


APP_NAME = "GiyBul"

SRC = ROOT / "src"
UPLOAD_DIR = ROOT / "data" / "queries"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(
    page_title=f"{APP_NAME} | Kıyafet ve Ayakkabı Keşfi",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ==========================================
# ARAYUZ TASARIMI
# ==========================================

st.markdown("""
<style>

    .block-container {
        max-width: 1400px;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    [data-testid="stAppDeployButton"] {
        display: none;
    }

    .hero {
        background: linear-gradient(
            125deg, #27232e, #51365e, #765387
        );
        color: white;
        border-radius: 24px;
        padding: 40px;
        margin-bottom: 24px;
    }

    .brand {
        font-size: 38px;
        font-weight: 800;
        letter-spacing: -2px;
        margin-bottom: 22px;
    }

    .brand span {
        color: #d9b5ed;
    }

    .hero-title {
        font-size: clamp(28px, 4vw, 42px);
        font-weight: 700;
        line-height: 1.2;
        margin-bottom: 14px;
    }

    .hero-description {
        color: #e9dfee;
        font-size: 16px;
        max-width: 750px;
        line-height: 1.7;
    }

    .statistics {
        display: flex;
        flex-wrap: wrap;
        gap: 45px;
        margin-top: 28px;
        border-top: 1px solid #ffffff30;
        padding-top: 24px;
    }

    .stat-number {
        font-size: 27px;
        font-weight: 700;
    }

    .stat-label {
        font-size: 13px;
        color: #e5d6eb;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 18px;
    }

    div.stButton > button {
        border-radius: 12px;
        min-height: 46px;
        font-weight: 600;
    }

    div.stButton > button[kind="primary"] {
        background-color: #6b477d;
        color: white;
        border: 1px solid #6b477d;
    }

    div.stButton > button[kind="primary"]:hover {
        background-color: #51345f;
        color: white;
        border-color: #51345f;
    }

    [data-testid="stFileUploaderDropzone"] {
        border: 1px dashed #ab92bc;
        border-radius: 15px;
        padding: 20px;
    }

    [data-testid="stImage"] img {
        border-radius: 12px;
    }

    [data-testid="stTextInput"] input {
        min-height: 44px;
    }

    .section-label {
        color: #9272a4;
        font-size: 12px;
        letter-spacing: 2px;
        font-weight: 700;
        margin-top: 18px;
        margin-bottom: 8px;
    }

    .footer-custom {
        text-align: center;
        padding: 25px 10px;
        color: #99929f;
        font-size: 13px;
        line-height: 1.8;
    }

    @media (max-width: 600px) {
        .hero {
            padding: 24px;
        }

        .statistics {
            gap: 20px;
        }
    }

</style>
""", unsafe_allow_html=True)


# ==========================================
# ARAMA MOTORU
# ==========================================

def run_script(output_dir, filename, *args):

    return subprocess.run(
        [sys.executable, str(SRC / filename), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.DEVNULL,
        env={
            **os.environ,
            "PYTHONIOENCODING": "utf-8",
            "GIYBUL_QUERY_OUTPUT_DIR": str(output_dir)
        }
    )


def error_response(result):

    return {
        "status": "error",
        "message": result.stderr or result.stdout
    }


def execute_search(
    mode,
    image_path=None,
    text="",
    allow_uncertain=False
):

    with TemporaryDirectory(prefix="giybul-") as output_dir:
        return execute_search_steps(
            Path(output_dir), mode, image_path, text, allow_uncertain
        )


def execute_search_steps(output_dir, mode, image_path, text, allow_uncertain):
    if mode in {"text", "hybrid"} and parse_query(text).unsupported:
        return {"status": "unsupported_text"}

    try:

        # Gorsel embedding
        if mode in ["image", "hybrid"]:

            args = [str(image_path), "--web"]

            if allow_uncertain:
                args.append("--allow-uncertain")

            result = run_script(
                output_dir, "encode_query.py", *args
            )

            if result.returncode == 2:
                return {"status": "unsupported"}

            if result.returncode == 3:
                return {"status": "uncertain"}

            if result.returncode != 0:
                return error_response(result)

        # Metin embedding
        if mode in ["text", "hybrid"]:

            result = run_script(
                output_dir, "encode_text.py", text
            )

            if result.returncode == 4:
                return {"status": "unsupported_text"}

            if result.returncode != 0:
                return error_response(result)

        # Arama yontemine gore script secimi
        if mode == "image":

            result = run_script(
                output_dir, "search_faiss.py",
                str(image_path)
            )

            filename = "search_results.json"

        elif mode == "text":

            result = run_script(output_dir, "search_text.py", text)
            filename = "text_search_results.json"

        else:

            result = run_script(output_dir, "search_hybrid.py", str(image_path), text)
            filename = "hybrid_search_results.json"

        if result.returncode != 0:
            return error_response(result)

        with open(
            output_dir / filename,
            "r",
            encoding="utf-8"
        ) as f:

            data = json.load(f)

        return {
            "status": "success",
            "data": data
        }

    except Exception as error:

        return {
            "status": "error",
            "message": str(error)
        }


# ==========================================
# URUN KARTLARI
# ==========================================

def prepare_product_image(path):

    with Image.open(path) as image:

        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        # Gorselleri kesmeden esit boyuta getir
        return ImageOps.pad(
            image,
            (360, 440),
            method=Image.Resampling.LANCZOS,
            color=(247, 245, 243)
        )


def render_results(data, mode):

    results = data.get("results", [])

    st.markdown(
        '<div class="section-label">ÜRÜN KEŞFİ</div>',
        unsafe_allow_html=True
    )

    st.header("Senin için seçtiklerimiz")
    if data.get("detected_kind"):
        st.caption(f"Görselden tahmin edilen ürün türü · {data['detected_kind']}")

    if data.get("low_similarity", False):

        st.warning(
            "Aradığın ürüne yüksek benzerlik gösteren "
            "bir ürün bulunamadı. Kataloğumuzdaki en yakın "
            "ürünler aşağıda listelenmiştir."
        )

    if not results:

        st.info("Benzer ürün bulunamadı.")
        return

    st.caption(
        f"Aramana en yakın {len(results)} ürün listeleniyor."
    )

    # Her satirda 5 urun
    for start in range(0, len(results), 5):

        columns = st.columns(5)

        for j, product in enumerate(
            results[start:start + 5]
        ):

            rank = start + j + 1

            with columns[j]:

                with st.container(border=True):

                    product_path = (
                        catalog_image_path(product["image_path"])
                    )

                    try:

                        product_image = (
                            prepare_product_image(product_path)
                        )

                        st.image(
                            product_image,
                            use_container_width=True
                        )

                    except Exception:

                        st.info("Görsel bulunamadı.")

                    st.markdown(
                        f"**Öneri {rank:02d}**"
                    )

                    score = float(product["score"])

                    st.caption(
                        f"Benzerlik skoru: {score:.3f}"
                    )

                    if mode in {"image", "hybrid"}:

                        with st.expander("Benzerlik detayları"):

                            for key, label in (
                                ("clip_score", "CLIP"),
                                ("text_score", "Metin"),
                                ("image_score", "Görsel"),
                                ("color_score", "Renk"),
                                ("texture_score", "Doku"),
                                ("shape_score", "Şekil"),
                            ):
                                value = product.get(key)
                                if value is not None:
                                    st.write(f"{label} {value:.3f}")


# ==========================================
# UST BASLIK
# ==========================================

st.markdown(f"""
<div class="hero">
<div class="brand">{APP_NAME}<span>.</span></div>
<div class="hero-title">Aradığın tarz, bir arama uzağında.</div>
<div class="hero-description">
Görsel ve metin tabanlı kıyafet ve ayakkabı keşfi.
Beğendiğin ürünü yükle veya hayalindeki ürünü
Türkçe tarif et. Sana en yakın seçenekleri keşfet.
</div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# ARAMA YONTEMI
# ==========================================

st.markdown(
    '<div class="section-label">TARZINI KEŞFET</div>',
    unsafe_allow_html=True
)

st.subheader("Nasıl aramak istersin?")

search_mode = st.radio(
    "Arama yöntemi",
    [
        "Görselle Ara",
        "Metinle Ara",
        "Görsel + Metin"
    ],
    horizontal=True,
    label_visibility="collapsed"
)

mode = {
    "Görselle Ara": "image",
    "Metinle Ara": "text",
    "Görsel + Metin": "hybrid"
}[search_mode]

image = None
image_path = None
image_id = None
query = ""


# ==========================================
# ARAMA FORMU
# ==========================================

with st.container(border=True):

    if mode == "image":

        st.subheader("Beğendiğin ürünü yükle")

        st.caption(
            "Bir kıyafet veya ayakkabı görseli yükle. "
            "Görsel olarak benzer ürünleri senin için bulalım."
        )

    elif mode == "text":

        st.subheader("Hayalindeki ürünü tarif et")

        st.caption(
            "Renk, desen, kumaş veya ürün türünü "
            "Türkçe olarak yazabilirsin."
        )

    else:

        st.subheader("İlham al, kendi tarzını oluştur")

        st.caption(
            "Bir referans görsel yükle ve değiştirmek "
            "istediğin özellikleri Türkçe belirt."
        )

    if mode in ["image", "hybrid"]:

        left, right = st.columns([2, 1])

        with left:

            uploaded_file = st.file_uploader(
                "Ürün görselini yükle",
                type=["jpg", "jpeg", "png", "webp"],
                key=f"upload_{mode}"
            )

        with right:

            if uploaded_file is not None:

                try:

                    image = Image.open(
                        uploaded_file
                    ).convert("RGB")

                    image_id = hashlib.sha256(
                        uploaded_file.getvalue()
                    ).hexdigest()

                    image_path = (
                        UPLOAD_DIR / f"{image_id}.png"
                    )

                    st.image(
                        image,
                        caption="Referans görsel",
                        width=230
                    )

                except Exception:

                    image = None
                    image_id = None
                    image_path = None

                    st.error("Geçerli bir görsel yükle.")

            else:

                st.info(
                    "Yüklediğin ürünün ön izlemesi "
                    "burada görünecek."
                )

    if mode in ["text", "hybrid"]:

        query = st.text_input(
            "Ürün açıklaması",
            placeholder=(
                "Örn: Mor renkli"
                if mode == "hybrid"
                else "Örn: Siyah deri bot"
            ),
            key=f"query_{mode}"
        ).strip()

    search_key = (mode, image_id, query)

    if st.session_state.get("active_search") != search_key:

        st.session_state["active_search"] = search_key
        st.session_state["response"] = None

    ready = (
        (mode == "image" and image is not None)
        or (mode == "text" and bool(query))
        or (
            mode == "hybrid"
            and image is not None
            and bool(query)
        )
    )

    if st.button(
        "🔍 Ürünleri keşfet",
        type="primary",
        use_container_width=True,
        disabled=not ready
    ):

        if image is not None:
            image.save(image_path)

        with st.spinner(
            "Kataloğumuz taranıyor, sana en uygun "
            "ürünler aranıyor..."
        ):

            st.session_state["response"] = (
                execute_search(
                    mode,
                    image_path=image_path,
                    text=query
                )
            )


# ==========================================
# UYARILAR VE SONUCLAR
# ==========================================

response = st.session_state.get("response")

if response:

    status = response["status"]

    if status == "unsupported_text":
        st.warning("GiyBul yalnızca giyim ve ayakkabı sorgularını destekler. Bir ürün türü, renk veya stil yazabilirsin.")

    elif status == "unsupported":


        st.error(
            f"{APP_NAME} yalnızca kıyafet ve ayakkabı "
            "görsellerini destekler. "
            "Lütfen farklı bir ürün görseli yükle."
        )

    elif status == "uncertain":

        st.warning(
            "Yüklediğin görselin kategorisi kesin "
            "olarak belirlenemedi. "
            "Yine de devam etmek ister misin?"
        )

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "Aramaya devam et",
                use_container_width=True
            ):

                with st.spinner("Ürünler aranıyor..."):

                    st.session_state["response"] = (
                        execute_search(
                            mode,
                            image_path=image_path,
                            text=query,
                            allow_uncertain=True
                        )
                    )

                st.rerun()

        with col2:

            if st.button(
                "İptal",
                use_container_width=True
            ):

                st.session_state["response"] = None
                st.rerun()

    elif status == "error":

        st.error(
            "Arama sırasında bir hata oluştu."
        )

        with st.expander("Teknik hata detayları"):

            st.code(response["message"])

    elif status == "success":

        render_results(
            response["data"],
            mode
        )


# ==========================================
# ALT BILGI
# ==========================================

st.divider()

st.markdown(f"""
<div class="footer-custom">
    <strong>{APP_NAME}.</strong><br>
    Görsel ve metin tabanlı kıyafet ve ayakkabı keşfi<br>
    CLIP · FAISS · Computer Vision<br>
    © 2026
</div>
""", unsafe_allow_html=True)
