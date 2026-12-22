"""Eski (seed 42) sorgu tanımlarını asama2 betiğiyle aynı kuralla yeniden kurar ve kaydeder."""
from ortak import *
indexes, products = searchers(); row_of = {p["image_path"]: i for i, p in enumerate(products)}
ctx = ev.load_context(); old_cloth = []
for q in ev.build_queries(ctx, 300, 42):
    rows = lambda ps: {row_of[ctx["products"][p]["image_path"]] for p in ps if ctx["products"][p]["image_path"] in row_of}
    qp = ctx["products"][q["query"]]["image_path"]
    if qp in row_of and rows(q["relevant"]) and rows(q["visible"]):
        old_cloth.append({"query": row_of[qp], "relevant": sorted(rows(q["relevant"])), "visible": sorted(rows(q["visible"]))})
groups = defaultdict(list)
for row, p in enumerate(products):
    if p["category"] == "shoes":
        groups[(os.path.dirname(p["image_path"]), os.path.basename(p["image_path"]).split(".")[0])].append(row)
elig = sorted(k for k, v in groups.items() if len(v) >= 2); rng = random.Random(42); rng.shuffle(elig)
old_shoes = []
for k in elig[:300]:
    q = rng.choice(groups[k]); o = sorted(set(groups[k]) - {q}); old_shoes.append({"query": q, "relevant": o, "visible": o})
json.dump(old_cloth, open(OUT / "ham/asama2_eski_giyim.defs.json", "w")); json.dump(old_shoes, open(OUT / "ham/asama2_eski_ayakkabi.defs.json", "w"))
print(len(old_cloth), len(old_shoes))
