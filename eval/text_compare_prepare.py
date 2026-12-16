"""Metin/hibrit karşılaştırmasının sorgularını ve üç modelin sorgu vektörlerini hazırlar (PyTorch; FAISS yok).

Sorgu kümeleri
  metin_24    : önceki 24 el yapımı senaryo
  metin_96    : 16 ürün türü x 6 renk (sistematik)
  hibrit_12   : önceki 12 senaryo
  hibrit_60   : 12 ürün türü x 5 renk; sorgu görseli katalogdan rastgele (seed 13), rengi istenenden farklı
  aciklama_200: ürün açıklamasının ilk metni -> aynı ürün (İngilizce, yalnız giyim, seed 42)
Türkçe metin, uygulamanın kendi çeviri kodundan (src/encode_text.py) geçirilip üç modele AYNI İngilizce verilir;
SigLIP2'ye ayrıca Türkçesi doğrudan verilir.
"""
import ast
import contextlib
import csv
import io
import json
import os
import random
import sys
import tempfile
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["GIYBUL_QUERY_OUTPUT_DIR"] = tempfile.mkdtemp()
import numpy as np
import torch
import torch.nn.functional as F

from fashionclip_text_real import NAMES, ROOT, Encoder, unit
import encode_text as app_text
import scenarios_text_hybrid as sc
from fashion_catalog import matches_kind
from product_views import view_of
from project_paths import CATALOG_PATH, catalog_image_path
from PIL import Image

OUT = ROOT / "eval" / "cache" / "textcmp"
KIND_TR = {"dress": "elbise", "sweater": "kazak", "trousers": "pantolon", "boots": "bot", "t-shirt": "tişört",
           "shirt": "gömlek", "blouse": "bluz", "skirt": "etek", "jacket": "ceket", "sneakers": "spor ayakkabı",
           "sandals": "sandalet", "heels": "topuklu ayakkabı", "loafers": "loafer", "shorts": "şort",
           "cardigan": "hırka", "sweatshirt": "sweatshirt"}
COLOR_TR = {"red": "kırmızı", "black": "siyah", "white": "beyaz", "blue": "mavi", "green": "yeşil", "pink": "pembe"}


def english(text):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        app_text.encode_text(text)
    return next(l.split(":", 1)[1].strip() for l in buffer.getvalue().splitlines() if l.startswith("İngilizce sorgu:"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    products = list(csv.DictReader(open(CATALOG_PATH, encoding="utf-8", newline="")))
    sc.CATALOG, sc.ITEM = products, {r["image_path"]: r for r in products}
    queries = []
    for text, kind, color, negative in sc.TEXT_SCENARIOS:
        queries.append({"set": "metin_24", "text": text, "kind": kind, "color": color, "negative": negative})
    for kind, noun in KIND_TR.items():
        for color, word in COLOR_TR.items():
            queries.append({"set": "metin_96", "text": f"{word} {noun}", "kind": kind, "color": color, "negative": False})
    for (subcat, label), text, kind, color in sc.HYBRID_SCENARIOS:
        image = sc.pick_query_image(subcat, label)
        if image:
            queries.append({"set": "hibrit_12", "text": text, "kind": kind, "color": color, "negative": False, "image": image})
    rng = random.Random(13)
    on_disk = lambda r: catalog_image_path(r["image_path"]).is_file()
    for kind in ("dress", "sweater", "trousers", "t-shirt", "shirt", "blouse", "skirt", "jacket",
                 "sneakers", "boots", "sandals", "heels"):
        pool = [r for r in products if matches_kind(r, (kind,)) and view_of(r["image_path"]) not in ("back", "side")]
        for color in ("red", "black", "white", "blue", "green"):
            candidates = [r for r in pool if color not in (r["color"] or "").casefold()]
            row = rng.choice(candidates)
            while not on_disk(row):
                row = rng.choice(candidates)
            queries.append({"set": "hibrit_60", "text": COLOR_TR[color], "kind": kind, "color": color,
                            "negative": False, "image": row["image_path"]})

    groups = {}
    for position, r in enumerate(products):
        if r["category"] == "clothing":
            groups.setdefault(r["image_path"], position)
    meta = list(csv.DictReader(open(ROOT / "data" / "metadata.csv", encoding="utf-8", newline="")))
    members = {}
    for position, row in enumerate(meta):
        members.setdefault(row["item_ID"].rsplit("_", 2)[0], []).append(position)
    keys = sorted(members)
    random.Random(42).shuffle(keys)
    for key in keys:
        positions = [p for p in members[key] if on_disk(products[p])]
        try:
            description = ast.literal_eval(products[positions[0]]["description"])[0].strip()
        except (IndexError, ValueError, SyntaxError):
            continue
        queries.append({"set": "aciklama_200", "text": description, "relevant": positions})
        if sum(q["set"] == "aciklama_200" for q in queries) == 200:
            break

    for q in queries:
        q["en"] = q["text"] if q["set"] == "aciklama_200" else english(q["text"])
    print("sorgu sayıları:", {s: sum(q["set"] == s for q in queries) for s in dict.fromkeys(q["set"] for q in queries)}, flush=True)

    images = sorted({q["image"] for q in queries if "image" in q})
    loaded = [Image.open(catalog_image_path(p)).convert("RGB") for p in images]
    vectors = {}
    for key in NAMES:
        encoder = Encoder(key)
        vectors[f"{key}_text"] = np.concatenate([encoder.texts([q["en"] for q in queries[i:i + 32]])
                                                 for i in range(0, len(queries), 32)])
        vectors[f"{key}_image"] = encoder.images(loaded)
        if key == "siglip2":
            vectors["siglip2tr_text"] = np.concatenate([encoder.texts([q["text"] for q in queries[i:i + 32]])
                                                        for i in range(0, len(queries), 32)])
        if key == "clip":  # ürün türü kanıtı uygulamadaki gibi CLIP'ten (src/encode_query.py işlevi)
            tree = ast.parse((ROOT / "src" / "encode_query.py").read_text(encoding="utf-8"))
            nodes = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == "type_similarities")
                     or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "TYPE_PROMPTS")]
            space = {"torch": torch, "F": F}
            exec(compile(ast.Module(body=nodes, type_ignores=[]), "encode_query", "exec"), space)
            cpu = encoder.model.to("cpu")
            evidence = [space["type_similarities"](cpu, encoder.processor, torch.from_numpy(v[None]))
                        for v in vectors["clip_image"]]
        del encoder
        print(key, "hazır", flush=True)
    np.savez(OUT / "vectors.npz", **vectors)
    (OUT / "queries.json").write_text(json.dumps({"queries": queries, "images": images, "evidence": evidence}, ensure_ascii=False))


if __name__ == "__main__":
    main()
