import csv, json, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(H))
from color_check import is_dominant, load_table
from yargilar_kadin_ayakkabi import TEST, YES, UNSURE
rows = list(csv.DictReader(open(ROOT / "data/embeddings/fashionclip/catalog.csv"))); table = load_table()
pool = json.load(open(H / "cache/havuz_kadin_ayakkabi.json"))
stat = defaultdict(lambda: [0, 0, 0])  # dogru, yanlis, kacan
for s in range(6):
    chunk = [p for p in pool if p[0] in TEST[2 * s:2 * s + 2]]
    for n, (color, domain, i, group) in enumerate(chunk):
        if n in UNSURE[s]:
            continue
        truth, said = n in YES[s], is_dominant(table[rows[i]["image_path"]], (color,))
        for key in ("tum", color, domain, color + "/" + domain):
            cell = stat[key]; cell[0] += said and truth; cell[1] += said and not truth; cell[2] += truth and not said
fmt = lambda c: f"kesinlik {c[0]/max(c[0]+c[1],1):.2f} bulma {c[0]/max(c[0]+c[2],1):.2f} (dogru {c[0]}, yanlis {c[1]}, kacan {c[2]})"
print("TOPLAM", fmt(stat["tum"])); print("kadin giyim", fmt(stat["kadin"])); print("ayakkabi", fmt(stat["ayakkabi"]))
for color in TEST:
    print(f"{color:9s}", fmt(stat[color]), "| kadin", fmt(stat[color + "/kadin"])[:30], "| ayakkabi", fmt(stat[color + "/ayakkabi"])[:30])

print("\nEsik taramasi (kadin+ayakkabi | erkek | birlikte):")
from yargilar_erkek import YES as MY, UNSURE as MU
men = json.load(open(H / "cache/havuz.json"))["pool"]
for limit in (0.5, 0.6, 0.7, 0.8, 0.9):
    out = []
    for source in ("kadin", "erkek"):
        tp = fp = fn = 0
        if source == "kadin":
            for s in range(6):
                chunk = [p for p in pool if p[0] in TEST[2 * s:2 * s + 2]]
                for n, (color, domain, i, group) in enumerate(chunk):
                    if n in UNSURE[s]: continue
                    said, truth = is_dominant(table[rows[i]["image_path"]], (color,), limit), n in YES[s]
                    tp += said and truth; fp += said and not truth; fn += truth and not said
        else:
            for color in MY:
                for n, i in enumerate([i for c, i in men if c == color]):
                    if n in MU[color]: continue
                    said, truth = is_dominant(table[rows[i]["image_path"]], (color,), limit), n in MY[color]
                    tp += said and truth; fp += said and not truth; fn += truth and not said
        out.append((tp, fp, fn))
    t = [sum(x) for x in zip(*out)]
    f = lambda c: f"{c[0]/max(c[0]+c[1],1):.2f}/{c[0]/max(c[0]+c[2],1):.2f}"
    print(f"  esik {limit:.1f}: kadin {f(out[0])} erkek {f(out[1])} birlikte {f(t)}  (kesinlik/bulma)")
