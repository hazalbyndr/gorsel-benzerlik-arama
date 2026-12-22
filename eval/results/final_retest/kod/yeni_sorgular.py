"""Seed 2026 ile yeni sorgu grubu. Önceki sorgu gruplarıyla ve elle denenen örneklerle çakışan ürün grupları çıkarılır."""
from ortak import *

N = 400
SEED = 2026
indexes, products = searchers()
row_of = {p["image_path"]: i for i, p in enumerate(products)}
ctx = ev.load_context()

# ---- önceki / elle denenen örneklerin ürün grupları ----
def cgroup(path):  # giyim grup kimliği
    pos = ctx["path_to_position"].get(path)
    return ctx["group_of"].get(pos) if pos is not None else None

def sgroup(path):  # ayakkabı grup kimliği (karsilastir.py ile aynı)
    return (os.path.dirname(path), os.path.basename(path).split(".")[0])

old_c, old_s, sources = set(), set(), {}
def add_old(label, path):
    if "shoes" in path: old_s.add(sgroup(path)); sources[label] = sources.get(label, 0) + 1
    elif cgroup(path): old_c.add(cgroup(path)); sources[label] = sources.get(label, 0) + 1

for n, s in ((300, 42), (200, 42), (20, 1)):
    for q in ev.build_queries(ctx, n, s):
        old_c.add(q["group"])
    sources[f"giyim build_queries(n={n}, seed={s})"] = len(old_c)
# eski ayakkabı sorguları (karsilastir.py: seed 42, ilk 300 uygun grup)
groups = defaultdict(list)
for row, p in enumerate(products):
    if p["category"] == "shoes":
        groups[sgroup(p["image_path"])].append(row)
eligible = sorted(k for k, v in groups.items() if len(v) >= 2)
r = random.Random(42); r.shuffle(eligible)
for k in eligible[:300]: old_s.add(k)
sources["ayakkabi seed 42 ilk 300 grup"] = 300
# metin/hibrit senaryolarında ve önceki sonuçlarda sorgu olarak geçen görseller
text_json = DATA_ROOT / "eval/cache/textcmp/queries.json"
paths_seen = set(re.findall(r"data/[A-Za-z0-9_./-]+\.(?:jpg|png|jpeg)", text_json.read_text(encoding="utf-8")))
for p in json.load(open(DATA_ROOT / "eval/results/final_comparison/sorgu_sonuclari.json")):
    paths_seen.add(p["query"])
for p in paths_seen: add_old("metin/hibrit/önceki sorgu görselleri", p)

# ---- yeni giyim ----
elig = sorted(g for g, m in ctx["groups"].items() if len(m) >= 2 and g not in old_c)
random.Random(SEED).shuffle(elig)
clothing = []
skipped = defaultdict(int)
for g in elig:
    members = ctx["groups"][g]
    pos2row = lambda ps: {row_of[ctx["products"][p]["image_path"]] for p in ps if ctx["products"][p]["image_path"] in row_of}
    allrows = pos2row(members)
    front = [p for p in members if view_of(ctx["products"][p]["image_path"]) == "front"]
    q = (front or members)[0]
    qpath = ctx["products"][q]["image_path"]
    if qpath not in row_of: skipped["sorgu ortak katalogda yok"] += 1; continue
    rel = allrows - {row_of[qpath]}
    vis = {r for r in rel if view_of(products[r]["image_path"]) not in HIDDEN_VIEWS}
    if not rel: skipped["ilgili görsel yok"] += 1; continue
    if not vis: skipped["gösterilebilir (ön) ilgili görsel yok"] += 1; continue
    clothing.append({"group": g, "query": row_of[qpath], "relevant": sorted(rel), "visible": sorted(vis)})
    if len(clothing) == N: break

# ---- yeni ayakkabı ----
elig = sorted(k for k, v in groups.items() if len(v) >= 2 and k not in old_s)
random.Random(SEED).shuffle(elig)
shoes = []
rng = random.Random(SEED)
for k in elig[:N]:
    q = rng.choice(groups[k]); others = sorted(set(groups[k]) - {q})
    shoes.append({"group": "/".join(k), "query": q, "relevant": others, "visible": others})

def counts(items, key):
    d = defaultdict(int)
    for it in items: d[key(it)] += 1
    return dict(d)
report = {
    "seed": SEED, "hedef_n": N, "giyim_n": len(clothing), "ayakkabi_n": len(shoes),
    "atlananlar": dict(skipped),
    "dislanan_giyim_grubu": len(old_c), "dislanan_ayakkabi_grubu": len(old_s), "dislama_kaynaklari": sources,
    "giyim_ilgili_ortalama": float(np.mean([len(c["relevant"]) for c in clothing])),
    "giyim_gorunur_ortalama": float(np.mean([len(c["visible"]) for c in clothing])),
    "ayakkabi_ilgili_ortalama": float(np.mean([len(c["relevant"]) for c in shoes])),
    "giyim_alt_kategori": counts(clothing, lambda c: products[c["query"]]["subcategory"]),
    "ayakkabi_alt_kategori": counts(shoes, lambda c: products[c["query"]]["subcategory"]),
    "cakisan_giyim_grubu_eski_ile": len({c["group"] for c in clothing} & old_c),
    "cakisan_ayakkabi_grubu_eski_ile": len({c["group"] for c in shoes} & {"/".join(k) for k in old_s}),
    "cakisan_sorgu_gorseli_eski_sorgularla": 0,
}
json.dump({"rapor": report, "giyim": clothing, "ayakkabi": shoes}, open(OUT / "ham/yeni_sorgular.json", "w"), ensure_ascii=False)
print(json.dumps(report, ensure_ascii=False, indent=1))
