
from pathlib import Path
import subprocess
import sys
import csv
import os

# Proje yolları
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

from project_paths import CATALOG_PATH, catalog_image_path


# Alt surecler modelleri yerel onbellekten yukler; ilk indirme icin HF_HUB_OFFLINE=0 verilir.
os.environ.setdefault("HF_HUB_OFFLINE", "1")


def run_script(filename, *args):
    print(f"\nÇalıştırılıyor: {filename}", flush=True)

    subprocess.run(
        [sys.executable, str(SRC / filename), *args],
        cwd=ROOT,
        check=True
    )

def select_external_image():
    # tkinter her Python kurulumunda yok; yalniz dosya penceresi istenince yuklenir.
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()

    try:
        file_path = filedialog.askopenfilename(
            title="Aramak istediğiniz ürün görselini seçin",
            filetypes=[
                ("Görsel dosyaları", "*.jpg *.jpeg *.png *.webp *.bmp"),
                ("Tüm dosyalar", "*.*")
            ]
        )
    finally:
        root.destroy()

    if not file_path:
        return None

    return Path(file_path).resolve()


def main():
    print("\n===== FindSimilar =====")

    print("\nArama yöntemini seçin:")
    print("1 - Katalogdan ürün seç")
    print("2 - Bilgisayardan görsel seç")
    print("0 - Çıkış")

    choice = input("\nSeçiminiz: ").strip()

    if choice == "1":

        # Katalogdaki ürünleri oku
        with open(CATALOG_PATH, "r", encoding="utf-8", newline="") as f:
            products = list(csv.DictReader(f))

        print(f"\nVeri setindeki ürün sayısı: {len(products)}")

        try:
            product_number = int(
                input("\nAramak istediğin ürün numarasını gir: ")
            )
        except ValueError:
            print("Hata: Lütfen bir tam sayı gir.")
            return

        if not 1 <= product_number <= len(products):
            print("Hata: Geçersiz ürün numarası.")
            return

        product = products[product_number - 1]
        image_path = Path(product["image_path"])

        if not image_path.is_absolute():
            image_path = catalog_image_path(image_path)

        image_path = image_path.resolve()

    elif choice == "2":

        # Bilgisayardan görsel seç
        image_path = select_external_image()

        if image_path is None:
            print("Görsel seçimi iptal edildi.")
            return

    elif choice == "0":
        print("Program kapatıldı.")
        return

    else:
        print("Hata: Geçersiz seçim.")
        return

    # Görselin varlığını kontrol et
    if not image_path.is_file():
        print("Hata: Görsel bulunamadı:", image_path)
        return

    print("\nSeçilen görsel:", image_path)

    # 1. CLIP ve kategori dogrulamasi
    try:
        run_script("encode_query.py", str(image_path))

    except subprocess.CalledProcessError as error:

        if error.returncode == 2:
            print("\nArama islemi durduruldu.")
            return

        raise

    # 2. FAISS
    run_script("search_faiss.py", str(image_path))

    # 3. Gorsellestirme
    run_script("visualize_results.py")

    print("\nArama tamamlandı!")


if __name__ == "__main__":
    main()