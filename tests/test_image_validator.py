import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
from transformers import CLIPModel, CLIPProcessor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from image_validator import validate_image, MODEL_NAME

# CLIP modelini yukle
print("CLIP modeli yukleniyor...")

model = CLIPModel.from_pretrained(MODEL_NAME)
processor = CLIPProcessor.from_pretrained(MODEL_NAME)

model.eval()

# Dosya secme penceresi
root = tk.Tk()
root.withdraw()

try:
    while True:

        image_path = filedialog.askopenfilename(
            title="Test edilecek gorseli secin",
            filetypes=[
                ("Gorsel dosyalari", "*.jpg *.jpeg *.png *.webp")
            ]
        )

        if not image_path:
            break

        result = validate_image(
            image_path, model, processor
        )

        print("\n===== KATEGORI TESTI =====")
        print("Gorsel:", Path(image_path).name)
        print("Kategori:", result["label"])
        print(f"Guven skoru: {result['confidence']:.4f}")

        if result["is_supported"]:
            print("Karar: KABUL EDILDI")
        else:
            print("Karar: REDDEDILDI")

finally:
    root.destroy()
