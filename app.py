
import streamlit as st
from PIL import Image, ImageFilter, ImageOps
from pathlib import Path
import subprocess
import sys
import json
import hashlib
import os
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from scipy.ndimage import binary_fill_holes
from streamlit_image_coordinates import streamlit_image_coordinates

from src.query_intent import parse_query
from src.project_paths import ROOT, catalog_image_path

sys.path.insert(0, str(ROOT / "src"))
from model_config import SEARCH
from spell_fix import correct_text


APP_NAME = "GiyBul"
MODEL_LABEL = {"fashionclip": "FashionCLIP", "clip": "CLIP"}[SEARCH.name]

SRC = ROOT / "src"
UPLOAD_DIR = ROOT / "data" / "queries"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

from html import escape
from io import BytesIO
import base64

st.set_page_config(
    page_title=f"{APP_NAME} | Kıyafet ve Ayakkabı Keşfi",
    page_icon=str(ROOT / "static" / "giybul" / "favicon.png"),
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Arayuz gorunumu ui/giybul.css dosyasindadir; yazi tipleri ve gorseller static/giybul altindan sunulur.
STATIC = "/app/static/giybul"
# Ana sayfa kategori fotoğrafları: "urun" = mankensiz ürün görselleri (bkz. static/giybul/img/urun/KAYNAKLAR.md); "yedek-pexels-manken" ve "." (eski katalog) önceki sürümlerdir
TILE_DIR = "urun"
# Tarayıcı önbelleği eski karo görselini göstermesin diye dosya değişim zamanı adrese eklenir
_tile_dir = ROOT / "static" / "giybul" / "img" / TILE_DIR
TILE_V = int(max((p.stat().st_mtime for p in _tile_dir.glob("k?.jpg")), default=0))
st.markdown(
    f"<style>{(ROOT / 'ui' / 'giybul.css').read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True
)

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
            # Modeller yerel onbellekten yuklenir; ilk indirme icin HF_HUB_OFFLINE=0 verilir.
            "HF_HUB_OFFLINE": "1",
            **os.environ,
            "PYTHONIOENCODING": "utf-8",
            "GIYBUL_QUERY_OUTPUT_DIR": str(output_dir)
        }
    )


def log_feature_plan(stdout):
    """Hibrit aramada tespit edilen kaynak ozellikleri ve nihai sorguyu gelistirme loguna (terminale) yazar."""
    start, end = stdout.find("--- Ozellik bazli sorgu"), stdout.find("Vektör boyutu")
    if start >= 0:
        print(stdout[start:end if end > start else None].rstrip(), flush=True)


def error_response(result):

    return {
        "status": "error",
        "message": result.stderr or result.stdout
    }


def execute_search(
    mode,
    image_path=None,
    text="",
    allow_uncertain=False,
    text_weight=None,
    region_color=None
):

    with TemporaryDirectory(prefix="giybul-") as output_dir:
        return execute_search_steps(
            Path(output_dir), mode, image_path, text, allow_uncertain, text_weight, region_color
        )


def execute_search_steps(output_dir, mode, image_path, text, allow_uncertain, text_weight=None, region_color=None):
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
                output_dir, "encode_text.py", text, *(["--region-color"] if region_color else []),
                *(["--compose-kind"] if mode == "hybrid" else [])
            )

            if result.returncode == 4:
                return {"status": "unsupported_text"}

            if result.returncode != 0:
                return error_response(result)

            log_feature_plan(result.stdout)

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

            extra = [] if text_weight is None else [f"--text-weight={text_weight}"]
            if region_color:
                extra.append(f"--region-color={region_color}")
            result = run_script(output_dir, "search_hybrid.py", str(image_path), text, *extra)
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
# TIKLAYARAK URUN SECME
# ==========================================

# Tiklayarak secilen urunun renk uyumu: "full" = renk uyumu + renge duyarli genisletilmis havuz (src/region_color.py).
REGION_COLOR_MODE = "full"
REGION_PALETTE = [
    (107, 71, 125), (214, 120, 160), (60, 120, 190), (230, 140, 60),
    (50, 160, 110), (200, 70, 70), (90, 90, 200),
]


def segment_image(image_path):
    """Fotograftaki giysi bolgelerini ayri surecte bulur; basarisizsa None doner."""
    with TemporaryDirectory(prefix="giybul-seg-") as output_dir:
        result = run_script(output_dir, "segment_clothes.py", str(image_path))
        if result.returncode != 0:
            return None
        with open(Path(output_dir) / "segments.json", encoding="utf-8") as f:
            info = json.load(f)
        with Image.open(Path(output_dir) / "segment_labels.png") as labels:
            info["labels"] = np.array(labels)
    return info


def overlay_regions(image, info, selected):
    labels = info["labels"]
    base = np.array(image.resize((labels.shape[1], labels.shape[0]))).astype(np.float32)
    for region in info["regions"]:
        color = np.array(REGION_PALETTE[region["id"] % len(REGION_PALETTE)], dtype=np.float32)
        mask = labels == region["id"]
        alpha = 0.65 if region["id"] == selected else 0.3
        base[mask] = base[mask] * (1 - alpha) + color * alpha
    return Image.fromarray(base.astype(np.uint8))


def region_at_click(click, info):
    labels = info["labels"]
    x = min(labels.shape[1] - 1, int(click["x"] / click["width"] * labels.shape[1]))
    y = min(labels.shape[0] - 1, int(click["y"] / click["height"] * labels.shape[0]))
    return int(labels[y, x])


def clean_region_mask(mask):
    """Bolge maskesindeki kucuk bosluklari kapatir ve dagnik kucuk parcalari atar."""
    height, width = mask.shape
    ys, xs = np.nonzero(mask)
    size = max(3, int(0.05 * max(xs.max() - xs.min(), ys.max() - ys.min())) | 1)
    closed = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((size, size), np.uint8))
    # Yalniz kucuk delikler doldurulur; bacak arasi gibi buyuk bosluklar arka plandir.
    holes = (binary_fill_holes(closed) & ~closed.astype(bool)).astype(np.uint8)
    _, hole_ids, hole_stats, _ = cv2.connectedComponentsWithStats(holes)
    small = np.flatnonzero(hole_stats[:, cv2.CC_STAT_AREA] < 0.03 * mask.sum())
    closed[np.isin(hole_ids, small[small > 0])] = 1
    count, components, stats, _ = cv2.connectedComponentsWithStats(closed)
    keep = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] >= 0.1 * stats[1:, cv2.CC_STAT_AREA].max()]
    return np.isin(components, keep)


def crop_region(image, info, region_id):
    labels = info["labels"]
    ys, xs = np.nonzero(labels == region_id)
    scale_x = image.width / labels.shape[1]
    scale_y = image.height / labels.shape[0]
    pad_x = 0.06 * (xs.max() - xs.min() + 1)
    pad_y = 0.06 * (ys.max() - ys.min() + 1)
    box = (
        max(0, int((xs.min() - pad_x) * scale_x)),
        max(0, int((ys.min() - pad_y) * scale_y)),
        min(image.width, int((xs.max() + 1 + pad_x) * scale_x)),
        min(image.height, int((ys.max() + 1 + pad_y) * scale_y)),
    )
    crop = image.crop(box)

    # Secilmeyen giysileri (ornegin tisortun ustundeki ceket) duz arka planla ort.
    mask = clean_region_mask(labels == region_id)
    mask = Image.fromarray((mask * 255).astype(np.uint8))
    mask = mask.resize(image.size, Image.Resampling.NEAREST).crop(box)
    mask = mask.filter(ImageFilter.MaxFilter(5))
    background = Image.new("RGB", crop.size, (245, 245, 245))
    return Image.composite(crop, background, mask)


REGION_TYPE_WORDS = {
    "Gömlek / Bluz": "gömlek", "Tişört / Üst": "tişört", "Kazak": "kazak", "Hırka": "hırka",
    "Ceket": "ceket", "Yelek": "yelek", "Mont / Palto": "mont", "Pantolon": "pantolon",
    "Şort": "şort", "Etek": "etek", "Elbise": "elbise", "Tulum": "tulum", "Ayakkabı": "ayakkabı",
}


def product_selector(image, image_id):
    """Kullanici fotografta bir urune tiklar; secilen urunun kirpilmis halini ve yeni kimligini dondurur."""
    segments = st.session_state.setdefault("segments", {})
    if image_id not in segments:
        with st.spinner("Fotoğraftaki ürünler algılanıyor..."):
            segments[image_id] = segment_image(image_path_for_segmentation(image, image_id))
    info = segments[image_id]

    if info is None or not info["regions"]:
        st.info("Fotoğrafta seçilebilecek bir ürün algılanamadı. Tüm fotoğraf aranacak.")
        return None, image_id, ""

    selected_key = f"selected_region_{image_id}"
    selected = st.session_state.get(selected_key)
    names = {r["id"]: r["name"] for r in info["regions"]}

    # Renkli fotograf panelin tam genisligini kullanir (goruntulenen boyuta gore olceklenir).
    click = streamlit_image_coordinates(
        overlay_regions(image, info, selected),
        width="stretch",
        key=f"click_{image_id}",
    )
    if click:
        region = region_at_click(click, info)
        if region:
            selected = st.session_state[selected_key] = region

    if selected not in names:
        st.caption("Aramak istediğin ürüne tıkla. Seçmezsen tüm fotoğraf aranır.")
        return None, image_id, ""

    # Secilen urun karti her zaman ana fotografin hemen altindadir (yerlesim fotografa veya aramaya baglanmaz).
    crop = crop_region(image, info, selected)
    thumb = crop.copy()
    thumb.thumbnail((300, 300))
    buffer = BytesIO()
    thumb.save(buffer, format="PNG")
    card = (
        f'<div class="gb-selcard"><img src="data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}" alt="">'
        f'<div><b>{escape(names[selected])}</b><span>Seçilen ürün</span></div></div>'
    )
    with st.container(key="selcard_below"):
        st.markdown(card, unsafe_allow_html=True)

    type_word = REGION_TYPE_WORDS.get(names[selected], "")
    if type_word and not st.checkbox(
        f"Ürün türünü aramaya kat ({type_word})",
        value=True,
        key=f"use_type_{image_id}_{selected}",
        help="Seçtiğin ürünün türü, sonuçların aynı türden olmasını sağlar. Kapatırsan yalnızca görsel benzerliğe bakılır."
    ):
        type_word = ""
    return crop, f"{image_id}_r{selected}", type_word


def image_path_for_segmentation(image, image_id):
    path = UPLOAD_DIR / f"{image_id}_full.png"
    if not path.exists():
        image.save(path)
    return path



# ==========================================
# URUN KARTLARI
# ==========================================

def prepare_product_image(path, category=None):
    """Gorseli 3:4 kartina getirir; kiyafetler ortadan kirpilir, ayakkabilar kesilmeden bosluklu yerlestirilir."""

    with Image.open(path) as image:

        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        if category == "shoes":
            return ImageOps.pad(
                image,
                (360, 480),
                method=Image.Resampling.LANCZOS,
                color=image.getpixel((2, 2))
            )

        return ImageOps.fit(
            image,
            (360, 480),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.38)
        )


DETAIL_ROWS = (
    ("clip_score", MODEL_LABEL, "modelin ölçtüğü genel benzerlik"),
    ("image_score", "Görsel", "referans fotoğrafa benzerlik"),
    ("text_score", "Metin", "yazdığın tarife uyum"),
    ("color_score", "Renk", "renk uyumu"),
    ("texture_score", "Doku", "doku benzerliği"),
    ("shape_score", "Şekil", "biçim benzerliği"),
)


def render_results(data, mode, query="", selected_kind=None):

    results = data.get("results", [])
    # Kullanici fotografta bir urun sectiyse baslikta onun turu gosterilir (yalniz gosterim).
    kind = selected_kind or data.get("detected_kind")

    if mode == "text":
        title = escape(query) or "Sonuçlar"
    elif kind and query:
        title = f"{escape(kind)}, <em>{escape(query)}</em>"
    elif kind:
        title = escape(kind)
    else:
        title = "Benzer ürünler"

    st.markdown(
        f'<div class="gb-title"><h2>{title}</h2>'
        f'<p>{len(results)} ürün · benzerliğe göre</p></div>',
        unsafe_allow_html=True
    )

    if data.get("low_similarity", False):

        st.warning(
            "Aradığın ürüne yüksek benzerlik gösteren "
            "bir ürün bulunamadı. Kataloğumuzdaki en yakın "
            "ürünler aşağıda listelenmiştir."
        )

    color_filter = data.get("color_filter", False)
    attribute_filter = data.get("attribute_filter", False)

    if not results:

        st.info(
            "Aradığın özelliklerde (renk, desen veya malzeme) bu ürüne uygun ürün bulunamadı. "
            "Başka bir özellik deneyebilirsin."
            if attribute_filter else
            "Aradığın renkte ürün bulunamadı. Başka bir renk deneyebilirsin."
            if color_filter else "Benzer ürün bulunamadı."
        )
        return

    if attribute_filter and len(results) < 10:

        st.info(
            f"Aradığın özelliklerde yalnızca {len(results)} ürün bulundu. "
            "Liste alakasız ürünlerle tamamlanmadı."
        )

    elif color_filter and len(results) < 10:

        st.info(
            f"Aradığın renkte yalnızca {len(results)} ürün bulundu. "
            "Liste başka renklerle tamamlanmadı."
        )

    with st.container(key="scorehelp"):
        st.markdown(
            "Benzerlik skoru nedir?",
            help="0 ile 1 arası; yüksek değer aramana daha yakın demektir. Doğruluk oranı değildir."
    )

    # Her satirda 4 urun
    for start in range(0, len(results), 4):

        columns = st.columns(4, gap="medium")

        for j, product in enumerate(results[start:start + 4]):

            rank = start + j + 1

            with columns[j]:

                try:

                    st.image(
                        prepare_product_image(
                            catalog_image_path(product["image_path"]),
                            product.get("category")
                        ),
                        use_container_width=True
                    )

                except Exception:

                    st.info("Görsel bulunamadı.")

                st.markdown(
                    f'<div class="gb-cap"><span class="gb-no">{rank:02d}</span>'
                    f'<span class="sc">Skor {float(product["score"]):.3f}</span></div>',
                    unsafe_allow_html=True
                )

                if mode in {"image", "hybrid"}:

                    with st.popover("Benzerlik detayı", use_container_width=True):

                        st.markdown(
                            '<div class="gb-det-h">Değerler 0 ile 1 arasındadır; '
                            'yüksek değer daha yakın demektir.</div>',
                            unsafe_allow_html=True
                        )

                        catalog_color = product.get("catalog_color")

                        if catalog_color:

                            st.markdown(
                                f'<div class="gb-det"><span>Katalog etiketi<br><small style="color:#6e6e73;'
                                f'font-weight:400">katalogdaki renk adı; ürünün gerçek rengi olmayabilir</small></span>'
                                f'<span>{escape(str(catalog_color))}</span></div>',
                                unsafe_allow_html=True
                            )

                        for key, label, hint in DETAIL_ROWS:
                            value = product.get(key)
                            if value is not None:
                                st.markdown(
                                    f'<div class="gb-det"><span>{label}'
                                    f'<br><small style="color:#6e6e73;font-weight:400">{hint}</small>'
                                    f'</span><span>{value:.3f}</span></div>',
                                    unsafe_allow_html=True
                                )


# ==========================================
# ORNEK ARAMALAR
# ==========================================

SAMPLE_QUERIES = {
    "text": ["siyah deri bot", "çizgili kazak", "beyaz elbise", "kürklü mont"],
    "hybrid": ["çizgili", "beyaz", "kürklü", "deri"],
}


def use_sample(mode, sample):
    st.session_state[f"query_{mode}"] = sample
    if mode == "text":
        # Yalniz metinle aramada ornek secilince arama dogrudan baslar.
        st.session_state["sample_go"] = True


# ==========================================
# SAYFA
# ==========================================

searched = bool(st.session_state.get("searched"))

# Fotograf yuklendigi anda sonuc ekranindaki iki sutunlu yerlesim kullanilir; boylece sol panelin
# genisligi ve gorsel boyutlari aramanin sonuclanip sonuclanmamasina bagli olmaz.
pre_mode = {"Görsel": "image", "Metin": "text", "Görsel + Metin": "hybrid"}.get(
    st.session_state.get("search_mode") or "Görsel", "image"
)
has_upload = pre_mode in ("image", "hybrid") and st.session_state.get(f"upload_{pre_mode}") is not None
work = searched or has_upload

st.markdown(f"""
<div class="gb-nav">
<a class="gb-logo" href="/" target="_self">Giy<span>Bul</span></a>
<ul>
<li class="on"><a href="#calisma">Arama Motoru</a></li>
</ul>
<div class="sp"></div>
</div>
""", unsafe_allow_html=True)

if not work:

    st.markdown("""
<div class="gb-intro">
<div class="gb-eyebrow">Görsel moda araması</div>
<h1>Gördüğünü bul.</h1>
<div class="gb-sub">Bir fotoğraf yükle veya aradığın ürünü tarif et.</div>
</div>
""", unsafe_allow_html=True)

else:

    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

st.markdown('<div id="calisma"></div>', unsafe_allow_html=True)

# Ana sayfadaki kategori gorselleri (?kategori=...): Metin modunda o kategoride arama baslatir.
CATEGORY_SEARCHES = {"kazak": "kazak", "hırka": "hırka", "ayakkabı": "ayakkabı", "elbise": "elbise", "gömlek": "gömlek", "bot": "bot"}
category = st.query_params.get("kategori")
if category:
    del st.query_params["kategori"]
    if category in CATEGORY_SEARCHES:
        st.session_state["search_mode"] = "Metin"
        st.session_state["query_text"] = CATEGORY_SEARCHES[category]
        st.session_state["sample_go"] = True

# ==========================================
# ARAMA YONTEMI
# ==========================================

with st.container(key="seg"):

    search_choice = st.segmented_control(
        "Arama yöntemi",
        ["Görsel", "Metin", "Görsel + Metin"],
        default="Görsel",
        key="search_mode",
        label_visibility="collapsed"
    ) or "Görsel"

mode = {
    "Görsel": "image",
    "Metin": "text",
    "Görsel + Metin": "hybrid"
}[search_choice]

image = None
image_path = None
image_id = None
query = ""
upload_error = False
uploaded_file = None

# ==========================================
# BIRLESIK ARAMA CUBUGU
# ==========================================

with st.container(key="composer"):

    if mode == "hybrid":
        upload_col, text_col, button_col = st.columns([1.5, 3.2, 1], vertical_alignment="center")
    elif mode == "image":
        (upload_col, button_col), text_col = st.columns([4, 1], vertical_alignment="center"), None
    else:
        (text_col, button_col), upload_col = st.columns([4, 1], vertical_alignment="center"), None

    if upload_col is not None:

        with upload_col:

            uploaded_file = st.file_uploader(
                "Ürün görselini yükle",
                type=["jpg", "jpeg", "png", "webp"],
                key=f"upload_{mode}",
                label_visibility="collapsed"
            )

    if text_col is not None:

        with text_col:

            query = st.text_input(
                "Ürün açıklaması",
                placeholder=(
                    "Ne değişsin?  örn. çizgili, bordo, kürklü"
                    if mode == "hybrid"
                    else "Tarif et  örn. siyah deri bot"
                ),
                key=f"query_{mode}",
                label_visibility="collapsed"
            ).strip()

    if uploaded_file is not None:

        try:

            image = Image.open(uploaded_file).convert("RGB")

            image_id = hashlib.sha256(
                uploaded_file.getvalue()
            ).hexdigest()

            image_path = UPLOAD_DIR / f"{image_id}.png"

        except Exception:

            image = None
            image_id = None
            image_path = None
            upload_error = True

    ready = (
        (mode == "image" and image is not None)
        or (mode == "text" and bool(query))
        or (mode == "hybrid" and image is not None and bool(query))
    )

    with button_col:

        search_clicked = st.button(
            "Keşfet",
            type="primary",
            use_container_width=True,
            disabled=not ready,
            key="search_button"
        )

def toggle_spell():
    """Duzeltilmis metin ile yazilan (orijinal) metin arasinda gecer ve aramayi yeniden calistirir."""
    note = st.session_state["spell_note"]
    note["applied"] = not note["applied"]
    st.session_state["spell_rerun"] = True


# Yazim duzeltmesi yapildiysa arama cubugunun altinda sade bir bildirim gosterilir.
spell_note = st.session_state.get("spell_note")

if spell_note and mode != "image" and spell_note["for_query"] == query and st.session_state.get("response"):

    with st.container(key="spellnote"):

        if spell_note["applied"]:
            st.markdown(f"**{escape(spell_note['corrected'])}** için sonuçlar gösteriliyor")
            toggle_label = f"Bunun yerine “{query}” ile ara"
        else:
            st.markdown(f"**{escape(query)}** için sonuçlar gösteriliyor")
            toggle_label = f"Düzeltilmiş metinle ara: {spell_note['corrected']}"

        st.button(toggle_label, key="spell_toggle", on_click=toggle_spell)

MODE_HELP = {
    "image": "Bir kıyafet veya ayakkabı fotoğrafı yükle. Görsel olarak benzer ürünleri bulur.",
    "text": "Renk, desen, kumaş veya ürün türünü Türkçe yazabilirsin. Örn. siyah deri bot.",
    "hybrid": "Referans fotoğrafı yükle ve yalnızca değiştirmek istediğin özelliği yaz. Örn. çizgili.",
}

if not work:
    with st.container(key="modehint"):
        st.markdown("Bu yöntem nasıl çalışır?", help=MODE_HELP[mode])

# Yalniz metinle aramada ornek secimi aramayi dogrudan baslatir.
search_clicked = st.session_state.pop("sample_go", False) and ready or search_clicked

if not work and mode != "image":

    with st.container(key="chips"):

        samples = SAMPLE_QUERIES[mode]
        chip_cols = st.columns(len(samples) + 1)
        chip_cols[0].markdown('<div class="gb-dene" style="margin-top:6px">Dene</div>', unsafe_allow_html=True)

        for chip_col, sample in zip(chip_cols[1:], samples):

            chip_col.button(
                sample,
                key=f"sample_{mode}_{sample}",
                on_click=use_sample,
                args=(mode, sample)
            )

# ==========================================
# ONIZLEME VE SECENEKLER
# ==========================================

response = st.session_state.get("response")

if work and mode in ("image", "hybrid"):
    panel, main = st.columns([1.2, 3], gap="large")
else:
    panel, main = st.container(key="opts"), st.container()

type_hint = ""
text_weight = None
selected_kind = None

with panel:

    if upload_error:

        st.error("Geçerli bir görsel yükle.")

    if mode in ["image", "hybrid"] and image is not None:

        original_image_id = image_id

        # Fotograf yeri: ozellik kapaliyken orijinal, aciksa tiklanabilir renkli fotograf (tek kopya).
        gallery = st.container(key="refimg")

        # Tur etiketi, secim sonradan yapilsa da guncel kalsin diye yer tutucuya yazilir.
        kind_slot = st.empty()

        if mode == "hybrid" and image is not None and st.toggle(
            "Metnin etkisini kendim ayarlayayım", value=True, key="manual_text_weight",
            help="Kapatırsan ağırlık yazdığın metne göre otomatik seçilir."
        ):
            text_weight = st.slider(
                "Metnin etkisi", 0, 100, 50, step=10, format="%d%%", key="text_weight",
                help="%0: yalnız fotoğrafa benzerlik · %100: yalnız yazdığın metin",
            ) / 100

        if st.toggle(
            "Fotoğraftan ürün seç",
            key=f"select_toggle_{mode}",
            help="Fotoğrafta birden fazla ürün varsa aramak istediğine tıklayarak seçebilirsin."
        ):

            with gallery:
                crop, crop_id, type_hint = product_selector(image, image_id)

            if crop is not None:

                image = crop
                image_id = crop_id
                image_path = UPLOAD_DIR / f"{image_id}.png"

        else:

            with gallery:
                st.image(image, use_container_width=True)

        # Kullanici bir bolge sectiyse etiket sectigi urunun turunu gosterir;
        # secmediyse aramanin tahmin ettigi tur gosterilir (yalniz arayuz etiketi).
        label, kind = None, None
        info = st.session_state.get("segments", {}).get(original_image_id)
        selected_region = st.session_state.get(f"selected_region_{original_image_id}")

        if st.session_state.get(f"select_toggle_{mode}") and info and selected_region:

            kind = {r["id"]: r["name"] for r in info["regions"]}.get(selected_region)
            label = "Seçilen ürün türü"
            selected_kind = kind

        elif work and response and response.get("status") == "success":

            kind = response["data"].get("detected_kind")
            label = "Tahmin edilen ürün türü"

        # Secilen urunun turu onizlemenin altinda yazildigi icin burada tekrar edilmez.
        if kind and not (st.session_state.get(f"select_toggle_{mode}") and selected_region):

            kind_slot.markdown(
                f'<div class="gb-reflabel"><b>{escape(kind)}</b><span>{label}</span></div>',
                unsafe_allow_html=True
            )


# Yazim duzeltmesi: arama oncesinde, ceviri ve metin analizinden once yapilir (src/spell_fix.py).
spell_rerun = st.session_state.pop("spell_rerun", False)

if search_clicked and ready:

    fix = correct_text(query) if mode in ("text", "hybrid") and query else None
    st.session_state["spell_note"] = (
        {"for_query": query, "corrected": fix.text, "applied": True} if fix and fix.changed else None
    )

spell_note = st.session_state.get("spell_note")
effective_query = query

if spell_note and mode in ("text", "hybrid") and spell_note["for_query"] == query:

    effective_query = spell_note["corrected"] if spell_note["applied"] else query
    search_clicked = search_clicked or spell_rerun

# Secilen urunun turu varsa, mevcut hibrit aramanin tur tercihi kullanilir.
search_mode = mode
search_text = effective_query
if type_hint:
    search_mode = "hybrid"
    search_text = f"{type_hint} {effective_query}".strip()

search_key = (mode, image_id, query, type_hint, text_weight)

if st.session_state.get("active_search") != search_key:

    st.session_state["active_search"] = search_key
    st.session_state["response"] = None
    response = None

if search_clicked and ready:

    if image is not None:
        image.save(image_path)

    # Yukleniyor gostergesi sag panelde (sonuclarin gelecegi alanda) gorunur.
    with main, st.spinner(
        "Kataloğumuz taranıyor, sana en uygun "
        "ürünler aranıyor..."
    ):

        st.session_state["response"] = (
            execute_search(
                search_mode,
                image_path=image_path,
                text=search_text,
                text_weight=text_weight,
                region_color=REGION_COLOR_MODE if type_hint else None
            )
        )

    st.session_state["searched"] = True
    st.session_state["last_query"] = query
    st.rerun()

# ==========================================
# UYARILAR VE SONUCLAR
# ==========================================

with main:

    if not response and searched:

        st.markdown(
            '<div class="gb-note">Arama ayarlarını değiştirdin. '
            'Yeni sonuçlar için <b>Keşfet</b> düğmesine bas.</div>',
            unsafe_allow_html=True
        )

    elif not response and work and mode in ("image", "hybrid"):

        st.markdown(
            '<div class="gb-note">Fotoğraf hazır. Benzer ürünleri görmek için '
            '<b>Keşfet</b> düğmesine bas.</div>',
            unsafe_allow_html=True
        )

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
                                search_mode,
                                image_path=image_path,
                                text=search_text,
                                allow_uncertain=True,
                                text_weight=text_weight,
                                region_color=REGION_COLOR_MODE if type_hint else None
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
                mode,
                effective_query,
                selected_kind
            )


# ==========================================
# FOTOGRAF DIZISI VE ALT BILGI
# ==========================================

if not work:

    st.markdown(f"""
<div class="gb-sky">
<a class="gb-tile gb-k1" href="?kategori=kazak" target="_self"><img src="{STATIC}/img/{TILE_DIR}/k1.jpg?v={TILE_V}" alt=""><span>Kazak</span></a>
<a class="gb-tile gb-k2" href="?kategori=hırka" target="_self"><img src="{STATIC}/img/{TILE_DIR}/k2.jpg?v={TILE_V}" alt=""><span>Hırka</span></a>
<a class="gb-tile gb-k3" href="?kategori=ayakkabı" target="_self"><img src="{STATIC}/img/{TILE_DIR}/k3.jpg?v={TILE_V}" alt=""><span>Ayakkabı</span></a>
<a class="gb-tile gb-k4" href="?kategori=elbise" target="_self"><img src="{STATIC}/img/{TILE_DIR}/k4.jpg?v={TILE_V}" alt=""><span>Elbise</span></a>
<a class="gb-tile gb-k5" href="?kategori=gömlek" target="_self"><img src="{STATIC}/img/{TILE_DIR}/k5.jpg?v={TILE_V}" alt=""><span>Gömlek</span></a>
<a class="gb-tile gb-k6" href="?kategori=bot" target="_self"><img src="{STATIC}/img/{TILE_DIR}/k6.jpg?v={TILE_V}" alt=""><span>Bot</span></a>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="gb-foot"><span>{APP_NAME} · 2026</span><span>{MODEL_LABEL} · FAISS</span></div>
""", unsafe_allow_html=True)
