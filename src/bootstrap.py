"""İzinli, özel bir ortamda (ör. test amaçlı Streamlit Cloud uygulaması) ilk açılışta veriyi kurar.

VARSAYILAN OLARAK KAPALIDIR: yalnızca GIYBUL_AUTO_SETUP=1 ise çalışır (Streamlit Cloud'da bu değer
"Secrets" bölümüne `GIYBUL_AUTO_SETUP = "1"` olarak yazılır; üst düzey secret'lar ortam değişkeni olur).
Kapalıyken veri eksikse yalnızca açıklayıcı bir hata gösterilir; hiçbir şey indirilmez.

`download_data.py` betiğini (görseller: orijinal kaynaklar, indeks paketi: Drive) alt süreç olarak çalıştırır.
- Veri tamsa hiçbir şey yapmaz (her açılışta yalnızca dosya varlığı denetlenir).
- Aynı sunucuda birden çok oturum açılsa bile kurulum bir kez çalışır: süreç içi kilit + kilit dosyası.
- Etkinken modeller ilk kullanımda indirilebilsin diye HF_HUB_OFFLINE=0 verilir (ayarlanmamışsa);
  kapalıyken varsayılan (çevrimdışı önbellek) değişmez.
Bu modül yalnızca standart kütüphane ve streamlit kullanır; torch/faiss yüklemez.
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED_ROOT = Path(os.environ.get("GIYBUL_SHARED_ROOT") or ROOT).expanduser().resolve()
DATA = SHARED_ROOT / "data"
REQUIRED = [
    "embeddings/fashionclip/index.faiss",
    "embeddings/fashionclip/catalog.csv",
    "color_table_fc.npz",
    "kind_table_fc.npz",
    "attribute_table_fc.npz",
    "feature_table_fc.npz",
]
IMAGE_DIRS = ["images", "shoes/images"]
LOCK_FILE = SHARED_ROOT / ".giybul-setup.lock"
LOCK_STALE_SECONDS = 3600
_PROCESS_LOCK = threading.Lock()


def auto_setup_enabled() -> bool:
    return os.environ.get("GIYBUL_AUTO_SETUP") == "1"


def configure_environment():
    """Otomatik kurulum etkinse modellerin ilk kullanımda indirilmesine izin verir (alt süreçler miras alır)."""
    if auto_setup_enabled():
        os.environ.setdefault("HF_HUB_OFFLINE", "0")


def missing() -> list[str]:
    out = [r for r in REQUIRED if not (DATA / r).is_file()]
    for d in IMAGE_DIRS:
        p = DATA / d
        if not p.is_dir() or not any(p.iterdir()):
            out.append(d + "/")
    return out


def _acquire_file_lock() -> bool:
    try:
        if LOCK_FILE.exists() and time.time() - LOCK_FILE.stat().st_mtime > LOCK_STALE_SECONDS:
            LOCK_FILE.unlink(missing_ok=True)
        fd = os.open(LOCK_FILE, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    except FileExistsError:
        return False


def _run_setup(report):
    """download_data.py'yi çalıştırır; çıktıdan son satırı report'a iletir. (başarı, son çıktı) döndürür."""
    cmd = [sys.executable, str(ROOT / "download_data.py"), "--root", str(SHARED_ROOT)]
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    tail: list[str] = []
    for line in proc.stdout:
        line = line.rstrip()
        if line.strip():
            tail = (tail + [line])[-12:]
            report(line.strip()[:140])
    return proc.wait() == 0, "\n".join(tail)


def ensure_data(st) -> None:
    """Veri eksikse kurar; kurulamazsa hata gösterip uygulamayı durdurur. Tam veride maliyeti ihmal edilebilir."""
    configure_environment()
    if not missing():
        return
    if not auto_setup_enabled():
        st.error("Veri dosyaları bulunamadı. Eksik: " + ", ".join(missing())
                 + "\n\nVeriyi kurmak için proje klasöründe `python download_data.py` çalıştır (bkz. README). "
                 "Otomatik kurulum yalnızca izinli ortamlarda `GIYBUL_AUTO_SETUP=1` ile etkinleştirilir.")
        st.stop()
    with _PROCESS_LOCK:  # aynı süreçteki oturumlar sırayla bekler
        if not missing():
            return
        with st.status("GiyBul ilk kurulum: veri indiriliyor (yaklaşık 700 MB, birkaç dakika sürebilir)...",
                       expanded=True) as status:
            line_box = st.empty()
            ok, tail = False, ""
            if _acquire_file_lock():
                try:
                    ok, tail = _run_setup(lambda s: line_box.write(s))
                finally:
                    LOCK_FILE.unlink(missing_ok=True)
            else:  # başka bir süreç kuruyor: bitmesini bekle
                deadline = time.time() + LOCK_STALE_SECONDS
                while LOCK_FILE.exists() and time.time() < deadline:
                    line_box.write("Başka bir oturum veriyi kuruyor, bekleniyor...")
                    time.sleep(5)
                ok = not missing()
            if ok and not missing():
                status.update(label="Veri hazır.", state="complete", expanded=False)
                return
            status.update(label="Veri kurulumu başarısız.", state="error")
        st.error("Veri dosyaları kurulamadı. Eksik: " + ", ".join(missing() or ["(bilinmiyor)"])
                 + "\n\nSon çıktı:\n\n```\n" + tail + "\n```\nSayfayı yenileyerek tekrar deneyebilirsin; "
                 "kurulum yalnızca eksik parçaları indirir.")
        st.stop()
