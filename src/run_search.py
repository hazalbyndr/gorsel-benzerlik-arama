
from pathlib import Path
import subprocess
import sys
import csv

# Proje yolları
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

CATALOG_PATH = ROOT / "data" / "embeddings" / "full_catalog.csv"


def run_script(filename, *args):
    print(f"\nÇalıştırılıyor: {filename}", flush=True)

    subprocess.run(
        [sys.executable, str(SRC / filename), *args],
        cwd=ROOT,
        check=True
    )


def main():
    print("\n===== FindSimilar =====")

    # Katalogdaki ürünleri oku
    with open(CATALOG_PATH, "r", encoding="utf-8", newline="") as f:
        products = list(csv.DictReader(f))

    print(f"\nVeri setindeki ürün sayısı: {len(products)}")

    # Kullanıcıdan ürün numarasını al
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

    # Ürünün görsel yolunu bul
    product = products[product_number - 1]
    image_path = Path(product["image_path"])

    if not image_path.is_absolute():
        image_path = ROOT / image_path

    image_path = image_path.resolve()

    if not image_path.is_file():
        print("Hata: Görsel bulunamadı:", image_path)
        return

    print("\nSeçilen ürün:", product_number)
    print("Görsel:", image_path)

    # 1. CLIP
    run_script("encode_query.py", str(image_path))

    # 2. FAISS
    run_script("search_faiss.py", str(image_path))

    # 3. Görselleştirme
    run_script("visualize_results.py")

    print("\nArama tamamlandı!")


if __name__ == "__main__":
    main()
