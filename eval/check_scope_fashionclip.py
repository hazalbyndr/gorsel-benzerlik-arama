"""Mevcut kapsam kontrolü (src/image_validator.py, değiştirilmeden) CLIP ve FashionCLIP ile nasıl davranıyor?
36 gerçek fotoğraf kırpığı + rastgele 200 katalog görseli; hepsi kapsam İÇİ olduğundan her ret yanlış rettir."""
import csv
import json
import random

from embed_full_fashionclip import CATALOG_PATH, MODEL_NAME, ROOT, CLIPModel, CLIPProcessor, catalog_image_path
from image_validator import validate_image

products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
catalog = [catalog_image_path(p["image_path"]) for p in random.Random(9).sample(products, 205)]
sets = {"gercek_kirpik": [j["crop"] for j in json.loads((ROOT / "eval/cache/real/candidates.json").read_text())],
        "katalog": [p for p in catalog if p.is_file()][:200]}
report = {}
for key, name in (("clip", "openai/clip-vit-base-patch32"), ("fashionclip", MODEL_NAME)):
    model = CLIPModel.from_pretrained(name, local_files_only=True).eval()
    processor = CLIPProcessor.from_pretrained(name, local_files_only=True)
    for set_name, paths in sets.items():
        results = [validate_image(p, model, processor) for p in paths]
        report[f"{key}:{set_name}"] = {
            "n": len(results),
            "kesin_ret": sum(not r["is_supported"] and r["confidence"] >= 0.70 for r in results),
            "belirsiz": sum(not r["is_supported"] and r["confidence"] < 0.70 for r in results),
        }
print(json.dumps(report, indent=1))
(ROOT / "eval/results/fashionclip_full/scope_check.json").write_text(json.dumps(report, indent=2))
