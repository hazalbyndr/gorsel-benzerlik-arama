"""FashionCLIP renk tablosunun olasilik esigini, daha once verilen elle yargilarla olcer."""
import csv, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(H))
from color_check import COLORS, load_table, is_dominant
from yargilar_erkek import YES, UNSURE
rows = list(csv.DictReader(open(ROOT / "data/embeddings/fashionclip/catalog.csv")))
pool = json.load(open(H / "cache/havuz.json"))["pool"]; table = load_table()
for limit in (0.0, 0.3, 0.5, 0.7, 0.9):
    tp = fp = fn = 0
    for color in YES:
        for n, i in enumerate([i for c, i in pool if c == color]):
            if n in UNSURE[color]:
                continue
            said = is_dominant(table[rows[i]["image_path"]], (color,), limit); truth = n in YES[color]
            tp += said and truth; fp += said and not truth; fn += truth and not said
    print(f"esik {limit:.1f}: kesinlik {tp/max(tp+fp,1):.2f} bulma {tp/max(tp+fn,1):.2f} (dogru {tp}, yanlis {fp}, kacan {fn})")
