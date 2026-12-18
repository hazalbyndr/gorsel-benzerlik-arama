"""Elle verilen renk yargilarini uc yontemin kararlariyla karsilastirir (yontem.py ciktisi uzerinde).
Yargilar gorsel numarasina gore (kor, sayfa sirasiyla): E = hedef renk baskin, ? = belirsiz, kalanlar = degil."""
import csv, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
from color_check import is_dominant
from query_intent import catalog_colors
H = Path(__file__).resolve().parent
YES = {
 "red": [1,2,3,5,6,8,9,12,15,16,17,18,21,22,25,29,35,37,39,40,41,43,44],
 "yellow": [3,6,13,15,17,22,35,44,45,46,47],
 "green": [0,2,5,7,10,15,17,20,22,23,25,26,29,30,31,32,38,39,42,44],
 "blue": [1,3,4,5,6,8,10,11,16,17,20,22,23,27,28,29,32,33,34,36,38,39,41,45],
 "purple": [23,24,29,30],
 "orange": [7,26,38,42],
}
UNSURE = {
 "red": [7,11,20,24,30,34,45,46], "yellow": [0,11,14,20,21,23,24,29,33],
 "green": [8,9,11,13,16,18,21,33,34,36,37,41,43,45], "blue": [0,9,15,18,19,31,37,42,43,44],
 "purple": [0,3,6,8,9,10,12,14,15,20,21,22,31], "orange": [0,2,3,4,8,9,11,14,15,16,19,23,24,27,30,31,36,41,44,45,47],
}
rows = list(csv.DictReader(open(ROOT / "data/embeddings/fashionclip/catalog.csv")))
info = json.load(open(H / "cache/havuz.json"))
with np.load(ROOT / "data/color_table.npz") as data:
    table = dict(zip(data["paths"].tolist(), data["shares"].astype(np.float32) / 255))
report = {}
total = {m: [0, 0, 0, 0] for m in ("etiket", "model", "piksel", "model+piksel")}  # dogru, yanlis, kacan, (kullanilmaz)
for color in YES:
    items = [i for c, i in info["pool"] if c == color]
    for n, i in enumerate(items):
        if n in UNSURE[color]:
            continue
        truth = n in YES[color]
        decisions = {"etiket": color in catalog_colors(rows[i]["color"]), "model": info["model"][str(i)] == color,
                     "piksel": is_dominant(table[rows[i]["image_path"]], (color,))}
        decisions["model+piksel"] = decisions["model"] and decisions["piksel"]
        for method, said in decisions.items():
            cell = total[method]; cell[0] += said and truth; cell[1] += said and not truth; cell[2] += truth and not said
            report.setdefault(color, {}).setdefault(method, [0, 0, 0])
            r = report[color][method]; r[0] += said and truth; r[1] += said and not truth; r[2] += truth and not said
def fmt(tp, fp, fn):
    return f"kesinlik {tp / max(tp + fp, 1):.2f} bulma {tp / max(tp + fn, 1):.2f} (dogru {tp}, yanlis {fp}, kacan {fn})"
print("Toplam (belirsiz haric):")
for method, (tp, fp, fn, _) in total.items():
    print(f"  {method:13s} {fmt(tp, fp, fn)}")
for color, methods in report.items():
    print(color, "| gercek evet", len(YES[color]), "belirsiz", len(UNSURE[color]))
    for method, cell in methods.items():
        print(f"   {method:13s} {fmt(*cell)}")
