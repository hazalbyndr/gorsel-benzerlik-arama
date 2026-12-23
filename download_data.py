#!/usr/bin/env python3
"""GiyBul veri dosyalarını kurar. Veri GitHub'da yoktur; iki ayrı kaynaktan edinilir.

1) Görseller, ORİJİNAL kaynaklardan indirilir (her kullanıcı kendi adına, kaynağın koşullarıyla):
       python download_data.py --images
   DeepFashion In-Shop: Hugging Face `Marqo/deepfashion-inshop` (52.591 satır, WebP) → data/images/NNNNNN.jpg
   UT Zappos50K: UT Austin `ut-zap50k-images.zip` → data/shoes/images/...
   Ayrıca data/metadata.csv üretilir. Dönüşümler, geliştiricinin yerel dosyalarıyla bayt bayt aynıdır.

2) FashionCLIP indeksi, katalog ve özellik tabloları hazır bir pakettir (giybul-index.zip):
       python download_data.py --from-zip YOL/giybul-index.zip
       python download_data.py --url https://... --sha256 <hash>
   Görselleri de içeren tam arşiv (giybul-data.zip) için Google Drive kullanılabilir (gdown gerekir):
       GIYBUL_DRIVE_FILE_ID=<kimlik> python download_data.py        # ya da --file-id
   Drive bağlantısı ve dosya kimliği bu depoda YAYIMLANMAZ (yeniden dağıtım izni doğrulanmadı).

Seçenekler:
    --images          Görselleri orijinal kaynaklardan indirip kur (paket kurulumunu yapmaz).
    --from-zip YOL    Var olan bir paket ZIP'ini kullan (bu dosya ASLA silinmez).
    --url URL         Paketi bir HTTP(S) bağlantısından indir (--sha256 ile doğrulanması önerilir).
    --file-id KIMLIK  Drive dosya kimliği ya da paylaşım bağlantısı (varsayılan: GIYBUL_DRIVE_FILE_ID).
    --keep-zip        Kendi indirdiği ZIP'i başarıdan sonra silme.
    --root KLASOR     data/ klasörünün oluşturulacağı kök (varsayılan: GIYBUL_SHARED_ROOT veya proje kökü).
    --force           Veri tam görünse de çalış ve var olan dosyaların üzerine yaz.
    --sha256 DEGER    Paket ZIP'i için beklenen SHA-256 (uyuşmazsa durur).
    --skip-sha256     Drive'dan inen ZIP için sabit SHA-256 denetimini atla.

Güvenlik: her şey önce geçici bir klasöre açılır/yazılır, doğrulanır, sonra data/ içine taşınır. Var olan
dosyalara (--force verilmedikçe) dokunulmaz. Hata olursa data/ değişmez; geçici dosyalar silinir.
Paketin iç klasör yapısı varsayılmaz: kök, index.faiss dosyasının yerinden bulunur.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import os
import re
import shutil
import stat
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

DRIVE_FILE_ID_ENV = "GIYBUL_DRIVE_FILE_ID"  # kimlik kodda/README'de tutulmaz (bkz. dosya başı)
ZIP_NAME = "giybul-data.zip"
# Drive'daki tam arşivin (giybul-data.zip) SHA-256 değeri. 23 Aralık 2026'da Drive'dan indirilen kopya ile yerel
# giybul-data.zip'in aynı olduğu doğrulandı. ZIP yeniden üretilirse bu değer de güncellenmelidir.
EXPECTED_SHA256 = "84ccdec1c4c38cd9188df52e88dea01f4f37ff6d4c4ad15a7be85b9a0d07f4a9"
INDEX_SHA256 = "0e2122cfa5f4a05c00c504e074320de1f5474f47733eb3b1497bb86c46084cd4"
# Bilinen paketler: yalnızca "bilinen sürümle aynı mı" notu için.
KNOWN_ZIPS = {
    EXPECTED_SHA256: "giybul-data.zip (tam arşiv)",
    INDEX_SHA256: "giybul-index.zip (indeks paketi)",
}
PROJECT_ROOT = Path(__file__).resolve().parent

# Uygulamanın çalışmak için data/ altında beklediği dosyalar (src/model_config.py, color_check.py, kind_table.py,
# attributes.py, features.py). Yollar data/ klasörüne göre, "/" ayraçlı.
REQUIRED_FILES = [
    "embeddings/fashionclip/index.faiss",
    "embeddings/fashionclip/catalog.csv",
    "color_table_fc.npz",
    "kind_table_fc.npz",
    "attribute_table_fc.npz",
    "feature_table_fc.npz",
]
REQUIRED_DIRS = ["images", "shoes/images"]  # boş olmamalı (görseller: --images ya da tam arşiv)
MARKER = "embeddings/fashionclip/index.faiss"  # arşivdeki data/ kökünü bulmak için
SKIP_TOP_DIRS = {"queries"}  # kullanıcı yüklemeleri yerel kalır, arşivden alınmaz
IGNORED_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}

# --- Orijinal kaynaklar (23 Aralık 2026'da erişim ve içerik doğrulandı) ---
# DeepFashion In-Shop, Hugging Face (Marqo kopyası); sabit bir commit'e bağlıdır.
DEEPFASHION_URL = ("https://huggingface.co/datasets/Marqo/deepfashion-inshop/resolve/"
                   "886fbe26ceac0b2bc8195d606e3fde641e7157f8/data/data-00000-of-00001.parquet")
DEEPFASHION_SHA256 = "8ac454fb9517ce9a65e42b254c036ca17c4725c8b4e70e2d1507c18d5d504fd2"
DEEPFASHION_ROWS = 52591
# UT Zappos50K, UT Austin resmi sayfası (yalnızca akademik, ticari olmayan kullanım).
ZAPPOS_URL = "https://vision.cs.utexas.edu/projects/finegrained/utzap50k/ut-zap50k-images.zip"
ZAPPOS_SHA256 = "462af32659411c0eb6cbda6c4ce82b0efce3d614ab6ba74370c5e7e8113c52d5"
ZAPPOS_PREFIX = "ut-zap50k-images/"
JPEG_QUALITY = 90  # WebP → JPEG; yerel dosyalarla bayt bayt aynı sonucu veren ayar (Pillow 13.0.0'da doğrulandı)
META_COLUMNS = ["category1", "category2", "category3", "color", "description", "text", "item_ID"]
# Katalogda bilerek bulunmayan 3 görsel (manifest.json `missing_paths`); kaynakta var, ama indekste yok.
EXCLUDED_IMAGES = {
    "images/049131.jpg",
    "shoes/images/Boots/Ankle/adidas/8030969.3.jpg",
    "shoes/images/Boots/Prewalker Boots/Kid Express/7246004.494.jpg",
}
EXPECTED_IMAGE_COUNTS = {"images": DEEPFASHION_ROWS - 1, "shoes/images": 50025 - 2}


class SetupError(Exception):
    pass


def say(msg=""):
    print(msg, flush=True)


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def resolve_root(args) -> Path:
    return Path(args.root or os.environ.get("GIYBUL_SHARED_ROOT") or PROJECT_ROOT).expanduser().resolve()


# --------------------------------------------------------------------------- mevcut veri

def missing_files(data_dir: Path):
    return [r for r in REQUIRED_FILES if not (data_dir / r).is_file()]


def missing_dirs(data_dir: Path):
    out = []
    for d in REQUIRED_DIRS:
        p = data_dir / d
        if not p.is_dir() or not any(p.iterdir()):
            out.append(d + "/")
    return out


def sha256_of(path: Path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- indirme

def fetch(url: str, dest: Path, label: str, expected_sha256: str | None = None):
    """url'yi dest'e indirir (önce .part dosyasına). Boyut ve (verilmişse) SHA-256 doğrulanır."""
    part = dest.with_name(dest.name + ".part")
    part.unlink(missing_ok=True)
    say(f"İndiriliyor: {label}")
    req = urllib.request.Request(url, headers={"User-Agent": "giybul-download/1.0"})
    done = total = 0
    try:
        with urllib.request.urlopen(req, timeout=60) as resp, open(part, "wb") as out:
            total = int(resp.headers.get("Content-Length") or 0)
            last_pct = -1
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if total and done * 10 // total != last_pct:
                    last_pct = done * 10 // total
                    say(f"  %{last_pct * 10}  ({human(done)} / {human(total)})")
    except (urllib.error.URLError, OSError, ValueError) as exc:
        part.unlink(missing_ok=True)
        raise SetupError(f"İndirme başarısız ({label}): {exc}")
    if total and done != total:
        part.unlink(missing_ok=True)
        raise SetupError(f"İndirme yarım kaldı ({label}): {done} / {total} bayt.")
    if expected_sha256:
        got = sha256_of(part)
        if got != expected_sha256:
            part.unlink(missing_ok=True)
            raise SetupError(
                f"{label} beklenen içerikte değil (SHA-256 uyuşmuyor); kaynak değişmiş olabilir.\n"
                f"  beklenen: {expected_sha256}\n  bulunan : {got}"
            )
    os.replace(part, dest)


def parse_file_id(value: str) -> str:
    """Dosya kimliğini ya da bir Drive bağlantısını kimliğe çevirir."""
    value = value.strip()
    m = re.search(r"/d/([\w-]{10,})", value) or re.search(r"[?&]id=([\w-]{10,})", value)
    return m.group(1) if m else value


def download_zip(dest_zip: Path, file_id: str):
    try:
        import gdown
    except ImportError:
        raise SetupError("Drive'dan indirmek için 'gdown' gerekli. Kur: pip install gdown  (sonra komutu tekrar çalıştır)")
    part = dest_zip.with_name(dest_zip.name + ".part")
    part.unlink(missing_ok=True)
    say(f"Google Drive'dan indiriliyor: {dest_zip.name}")
    try:
        out = gdown.download(id=file_id, output=str(part), quiet=False)
    except Exception as exc:  # gdown kendi hata tiplerini kullanır (erişim, kota, ağ)
        part.unlink(missing_ok=True)
        raise SetupError(
            f"İndirme başarısız: {exc}\n"
            "Drive günlük indirme kotası dolmuş olabilir ya da bağlantı paylaşımı kapalıdır. "
            "Bir süre sonra tekrar dene veya ZIP'i elle indirip --from-zip ile ver."
        )
    if not out or not part.is_file():
        part.unlink(missing_ok=True)
        raise SetupError("İndirme tamamlanamadı (dosya oluşmadı).")
    if not zipfile.is_zipfile(part):
        part.unlink(missing_ok=True)
        raise SetupError("İndirilen dosya ZIP değil (Drive bir hata sayfası döndürmüş olabilir: kota/erişim).")
    os.replace(part, dest_zip)


# --------------------------------------------------------------------------- paket ZIP'i: doğrulama / plan

def _unsafe(name: str):
    n = name.replace("\\", "/")
    p = PurePosixPath(n)
    return n.startswith("/") or ".." in p.parts or (p.parts and ":" in p.parts[0])


def plan_extraction(zf: zipfile.ZipFile):
    """Arşivi tarar, data/ kökünü bulur; (önek, [(ZipInfo, göreli yol)...]) döndürür. Yapı varsayılmaz."""
    infos = [i for i in zf.infolist() if "__MACOSX/" not in i.filename]
    bad = [i.filename for i in infos if _unsafe(i.filename)]
    if bad:
        raise SetupError(f"ZIP güvenli değil (dışarı çıkan yol): {bad[0]}")
    names = [i.filename.replace("\\", "/") for i in infos]
    cands = [n for n in names if n == MARKER or n.endswith("/" + MARKER)]
    if not cands:
        top = sorted({n.split("/")[0] for n in names})[:10]
        raise SetupError(f"Arşivde '{MARKER}' bulunamadı; beklenen paket değil. Üst düzey girdiler: {top}")
    prefix = min(cands, key=len)[: -len(MARKER)]  # "" veya "data/" veya "giybul-data/data/"
    selected = []
    for info, name in zip(infos, names):
        if not name.startswith(prefix) or name.endswith("/"):
            continue
        rel = name[len(prefix):]
        parts = PurePosixPath(rel).parts
        if not parts or parts[-1] in IGNORED_NAMES or parts[0] in SKIP_TOP_DIRS:
            continue
        if stat.S_ISLNK(info.external_attr >> 16):
            continue  # sembolik bağlantı alınmaz
        selected.append((info, rel))
    rels = {r for _, r in selected}
    lacking = [r for r in REQUIRED_FILES if r not in rels]
    if lacking:  # görseller pakette olmayabilir (indeks paketi); onlar --images ile kurulur
        raise SetupError(f"Arşivde gerekli öğeler yok: {', '.join(lacking)}")
    return prefix, selected


def extract_to_staging(zf, selected, staging: Path):
    staging_resolved = staging.resolve()
    total = len(selected)
    for n, (info, rel) in enumerate(selected, 1):
        out = (staging / rel).resolve()
        if staging_resolved not in out.parents:
            raise SetupError(f"ZIP güvenli değil: {rel}")
        out.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(info) as src, open(out, "wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        if n % 10000 == 0 or n == total:
            say(f"  açıldı: {n}/{total}")


def merge_into(staging: Path, data_dir: Path, force: bool):
    moved = skipped = 0
    for src in staging.rglob("*"):
        if not src.is_file():
            continue
        target = data_dir / src.relative_to(staging)
        if target.exists() and not force:
            skipped += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(src, target)
        moved += 1
    return moved, skipped


# --------------------------------------------------------------------------- görseller (orijinal kaynaklar)

def _count_files(path: Path):
    if not path.is_dir():
        return 0
    return sum(1 for p in path.rglob("*") if p.is_file() and p.name not in IGNORED_NAMES)


def build_deepfashion(parquet_path: Path, out_dir: Path):
    """Parquet'i okur; data/images/NNNNNN.jpg (JPEG kalite 90) ve data/metadata.csv üretir."""
    try:
        import pyarrow.parquet as pq
        from PIL import Image
    except ImportError as exc:
        raise SetupError(f"Görsel kurulumu için 'pyarrow' ve 'Pillow' gerekli ({exc.name}). Kur: pip install pyarrow pillow")
    images_dir = out_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    pf = pq.ParquetFile(parquet_path)
    if pf.metadata.num_rows != DEEPFASHION_ROWS:
        raise SetupError(f"Beklenmeyen satır sayısı: {pf.metadata.num_rows} (beklenen {DEEPFASHION_ROWS}).")
    written = i = 0
    with open(out_dir / "metadata.csv", "w", encoding="utf-8", newline="") as mf:
        writer = csv.writer(mf)
        writer.writerow(["filename", *META_COLUMNS])
        for batch in pf.iter_batches(batch_size=500, columns=["image", *META_COLUMNS]):
            for row in batch.to_pylist():
                name = f"{i:06d}.jpg"
                writer.writerow([name, *(str(row[c]) for c in META_COLUMNS)])
                if f"images/{name}" not in EXCLUDED_IMAGES:
                    try:
                        with Image.open(io.BytesIO(row["image"]["bytes"])) as im:
                            im.load()
                            rgb = im.convert("RGB")
                        rgb.save(images_dir / name, "JPEG", quality=JPEG_QUALITY)
                    except Exception as exc:
                        raise SetupError(f"DeepFashion satır {i} görseli çözülemedi: {exc}")
                    written += 1
                i += 1
                if i % 10000 == 0:
                    say(f"  DeepFashion: {i}/{DEEPFASHION_ROWS}")
    say(f"  DeepFashion: {written} görsel + metadata.csv ({i} satır)")
    return written


def build_zappos(zip_path: Path, out_dir: Path):
    """Zappos ZIP'inden data/shoes/images/... üretir (üst klasör adı ut-zap50k-images/ atılır)."""
    base = (out_dir / "shoes" / "images").resolve()
    base.mkdir(parents=True, exist_ok=True)
    written = 0
    with zipfile.ZipFile(zip_path) as zf:
        bad = zf.testzip()
        if bad:
            raise SetupError(f"Zappos ZIP bozuk (CRC hatası): {bad}")
        for info in zf.infolist():
            name = info.filename.replace("\\", "/")
            if info.is_dir() or not name.startswith(ZAPPOS_PREFIX) or name.rsplit("/", 1)[-1] in IGNORED_NAMES:
                continue
            if _unsafe(name):
                raise SetupError(f"Zappos ZIP güvenli değil: {name}")
            rel = name[len(ZAPPOS_PREFIX):]
            if f"shoes/images/{rel}" in EXCLUDED_IMAGES:
                continue
            out = (base / rel).resolve()
            if base not in out.parents:
                raise SetupError(f"Zappos ZIP güvenli değil: {name}")
            out.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(out, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            written += 1
    say(f"  Zappos: {written} görsel")
    return written


def run_images(args):
    root = resolve_root(args)
    data_dir = root / "data"
    say(f"Hedef: {data_dir}")
    have_df, have_zp = _count_files(data_dir / "images"), _count_files(data_dir / "shoes" / "images")
    if not args.force and have_df >= EXPECTED_IMAGE_COUNTS["images"] and have_zp >= EXPECTED_IMAGE_COUNTS["shoes/images"]:
        say(f"Görseller zaten mevcut (giyim {have_df}, ayakkabı {have_zp}); indirme yapılmadı. (Yeniden için --force.)")
        return 0
    say("Görseller orijinal kaynaklardan indirilecek (yaklaşık 520 MB indirme, ~1 GB diskte geçici alan):")
    say("  - DeepFashion In-Shop: Hugging Face `Marqo/deepfashion-inshop`")
    say("  - UT Zappos50K: https://vision.cs.utexas.edu/projects/finegrained/utzap50k/ (yalnızca akademik, ticari olmayan kullanım)")
    say("Bu veri setlerinin kendi kullanım koşulları geçerlidir; indirerek bu koşulları kabul etmiş olursun.")
    root.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(root).free
    if free < 2_000_000_000:
        raise SetupError(f"Disk alanı yetersiz: yaklaşık 2 GB gerekli, {human(free)} boş.")
    work = Path(tempfile.mkdtemp(prefix=".giybul-staging-", dir=root))
    try:
        dl, out = work / "dl", work / "out"
        dl.mkdir()
        out.mkdir()
        fetch(DEEPFASHION_URL, dl / "deepfashion.parquet", "DeepFashion (Hugging Face)", DEEPFASHION_SHA256)
        fetch(ZAPPOS_URL, dl / "zappos.zip", "UT Zappos50K (UT Austin)", ZAPPOS_SHA256)
        say("Görseller hazırlanıyor...")
        n_df = build_deepfashion(dl / "deepfashion.parquet", out)
        n_zp = build_zappos(dl / "zappos.zip", out)
        if (n_df, n_zp) != (EXPECTED_IMAGE_COUNTS["images"], EXPECTED_IMAGE_COUNTS["shoes/images"]):
            raise SetupError(f"Beklenmeyen görsel sayısı: giyim {n_df}, ayakkabı {n_zp}.")
        shutil.rmtree(dl, ignore_errors=True)  # indirilen ham dosyalar taşıma öncesi silinir (disk alanı)
        moved, skipped = merge_into(out, data_dir, args.force)
        say(f"Yerleştirildi: {moved} dosya" + (f", {skipped} var olan dosyaya dokunulmadı" if skipped else ""))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if missing_files(data_dir):
        say("Sıradaki adım: FashionCLIP indeksi, katalog ve tablolar için paketi kur "
            "(python download_data.py --from-zip YOL/giybul-index.zip).")
    else:
        say("Tamam. Uygulamayı başlat:  streamlit run app.py")
    return 0


# --------------------------------------------------------------------------- paket kurulumu

def run_package(args):
    root = resolve_root(args)
    data_dir = root / "data"
    say(f"Hedef: {data_dir}")

    if not args.force:
        lacking_f, lacking_d = missing_files(data_dir), missing_dirs(data_dir)
        if not lacking_f and not lacking_d:
            say("Veri seti zaten mevcut; kurulum yapılmadı. (Yeniden kurmak için --force.)")
            return 0
        if not lacking_f:
            say("İndeks, katalog ve tablolar zaten kurulu. Eksik: " + ", ".join(lacking_d)
                + "\nGörselleri orijinal kaynaklardan kurmak için:  python download_data.py --images")
            return 0
        if data_dir.exists() and len(lacking_f) < len(REQUIRED_FILES):
            say(f"Eksik öğeler tamamlanacak: {', '.join(lacking_f)}")

    root.mkdir(parents=True, exist_ok=True)
    downloaded = False
    if args.from_zip:
        zip_path = Path(args.from_zip).expanduser().resolve()
        if not zipfile.is_zipfile(zip_path):
            raise SetupError(f"Geçerli bir ZIP değil: {zip_path}")
        say(f"Verilen ZIP kullanılıyor: {zip_path}")
    elif args.url:
        base = Path(urllib.parse.urlparse(args.url).path).name
        zip_path = root / (base if base.lower().endswith(".zip") else ZIP_NAME)
        if zip_path.exists():
            raise SetupError(f"{zip_path} zaten var; silip tekrar dene ya da --from-zip ile ver.")
        fetch(args.url, zip_path, zip_path.name)
        downloaded = True
        if not zipfile.is_zipfile(zip_path):
            zip_path.unlink()
            raise SetupError("İndirilen dosya ZIP değil.")
    else:
        zip_path = root / ZIP_NAME
        if zip_path.is_file() and zipfile.is_zipfile(zip_path):
            say(f"Var olan ZIP kullanılıyor (silinmeyecek): {zip_path}")
        else:
            if zip_path.exists():
                raise SetupError(f"{zip_path} var ama geçerli bir ZIP değil. Silip tekrar dene.")
            file_id = parse_file_id(args.file_id or os.environ.get(DRIVE_FILE_ID_ENV) or "")
            if not file_id:
                raise SetupError(
                    "Kurulacak paket belirtilmedi. Seçenekler:\n"
                    "  - Görseller (orijinal kaynaklardan):  python download_data.py --images\n"
                    f"  - İndeks paketi elindeyse:  python download_data.py --from-zip YOL{os.sep}giybul-index.zip\n"
                    "  - Paket bir bağlantıdaysa:  python download_data.py --url <bağlantı> --sha256 <hash>\n"
                    f"  - Drive'daki tam arşiv için kimliği {DRIVE_FILE_ID_ENV} ortam değişkeniyle ya da --file-id ile ver "
                    "(kimlik herkese açık yayımlanmaz; geliştiriciden alınır)."
                )
            download_zip(zip_path, file_id)
            downloaded = True

    say(f"ZIP boyutu: {human(zip_path.stat().st_size)}")
    digest = sha256_of(zip_path).lower()
    say(f"SHA-256: {digest}")
    if args.sha256:
        expected = args.sha256.strip().lower()
    elif args.skip_sha256 or args.from_zip or args.url:
        expected = None
    else:
        expected = EXPECTED_SHA256
    if expected and digest != expected:
        if downloaded and args.url:
            zip_path.unlink(missing_ok=True)  # --url ile az önce indirilen, doğrulanamayan dosya
        raise SetupError(
            "SHA-256 uyuşmuyor; dosya bozuk ya da kaynak güncellenmiş olabilir.\n"
            f"  beklenen: {expected}\n  bulunan : {digest}\n"
            "Hiçbir şey değiştirilmedi. Dosyanın içeriğine güveniyorsan --skip-sha256 ile devam et."
        )
    if not args.sha256:
        say("Not: ZIP " + (f"bilinen paketle aynı: {KNOWN_ZIPS[digest]}." if digest in KNOWN_ZIPS
                            else "bilinen bir sürümle eşleşmiyor (yapı denetimi yine de yapılır)."))

    staging = Path(tempfile.mkdtemp(prefix=".giybul-staging-", dir=root))
    try:
        with zipfile.ZipFile(zip_path) as zf:
            say("ZIP bütünlüğü denetleniyor (CRC)...")
            bad = zf.testzip()
            if bad:
                raise SetupError(f"ZIP bozuk (CRC hatası): {bad}")
            prefix, selected = plan_extraction(zf)
            need = sum(i.file_size for i, _ in selected)
            free = shutil.disk_usage(root).free
            if free < need * 1.05:
                raise SetupError(f"Disk alanı yetersiz: {human(need)} gerekli, {human(free)} boş.")
            say(f"Arşiv kökü: '{prefix or '(kök)'}' → {len(selected)} dosya, {human(need)}")
            extract_to_staging(zf, selected, staging)
        moved, skipped = merge_into(staging, data_dir, args.force)
        say(f"Yerleştirildi: {moved} dosya" + (f", {skipped} var olan dosyaya dokunulmadı" if skipped else ""))
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    lacking = missing_files(data_dir)
    if lacking:
        raise SetupError(f"Kurulum sonrası eksik öğeler var: {', '.join(lacking)} (ZIP korundu: {zip_path})")

    if downloaded and not args.keep_zip:
        zip_path.unlink()
        say("ZIP silindi (korumak için --keep-zip).")
    elif downloaded:
        say(f"ZIP korundu: {zip_path}")
    lacking_d = missing_dirs(data_dir)
    if lacking_d:
        say("Görseller henüz kurulu değil (" + ", ".join(lacking_d) + ").\n"
            "Orijinal kaynaklardan kurmak için:  python download_data.py --images")
    else:
        say("Tamam. Uygulamayı başlat:  streamlit run app.py")
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):  # Windows konsolunda Türkçe karakterler için
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="GiyBul veri dosyalarını kurar (görseller + indeks paketi).")
    ap.add_argument("--images", action="store_true", help="Görselleri orijinal kaynaklardan indirip kur.")
    ap.add_argument("--from-zip", metavar="YOL", help="Var olan paket ZIP'ini kullan (asla silinmez).")
    ap.add_argument("--url", metavar="URL", help="Paketi bir HTTP(S) bağlantısından indir.")
    ap.add_argument("--file-id", metavar="KİMLİK", help=f"Drive dosya kimliği ya da bağlantısı (varsayılan: {DRIVE_FILE_ID_ENV}).")
    ap.add_argument("--keep-zip", action="store_true", help="Kendi indirdiği ZIP'i silme.")
    ap.add_argument("--root", metavar="KLASÖR", help="data/ klasörünün kurulacağı kök.")
    ap.add_argument("--force", action="store_true", help="Veri tam olsa da çalış; var olan dosyaların üzerine yaz.")
    ap.add_argument("--sha256", metavar="DEĞER", help="Paket ZIP'i için beklenen SHA-256.")
    ap.add_argument("--skip-sha256", action="store_true", help="Drive'dan inen ZIP için sabit SHA-256 denetimini atla.")
    args = ap.parse_args()
    if args.images and (args.from_zip or args.url or args.file_id):
        ap.error("--images tek başına kullanılır; paket kurulumu için ayrı bir komut çalıştır.")
    if args.from_zip and args.url:
        ap.error("--from-zip ve --url birlikte verilemez.")
    try:
        return run_images(args) if args.images else run_package(args)
    except SetupError as exc:
        print(f"\nHATA: {exc}\nMevcut dosyalar korundu.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nİptal edildi. Mevcut dosyalar korundu.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
