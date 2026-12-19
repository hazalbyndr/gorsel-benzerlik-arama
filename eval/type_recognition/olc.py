"""Urun turu tanima yontemlerini ayni test kumesinde karsilastirir (ana uygulamaya dokunmaz)."""
import itertools, json, os, pickle, random, time, collections
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np, torch, torch.nn.functional as F
from transformers import CLIPModel, CLIPProcessor
from ortak import *
from fashion_catalog import predict_kind, resolve_kind, product_kind

SIMPLE = {k: [f"a photo of a {k}"] for k in KINDS}
SIMPLE.update({k: [f"a photo of {k}"] for k in ("trousers", "shorts", "leggings", "sneakers", "boots", "sandals", "flats", "heels", "loafers")})
SIMPLE["shirt"] = ["a photo of a button-up shirt or blouse"]
DETAILED = {
    "sweater": ["a knitted pullover sweater", "a knit jumper with long sleeves and ribbed cuffs", "a cable-knit or fine-knit sweater pulled over the head", "a turtleneck or crew neck knitwear top made of wool yarn"],
    "cardigan": ["an open-front knit cardigan", "a long cardigan worn open over a top", "a button-front knitted cardigan"],
    "sweatshirt": ["a fleece sweatshirt with ribbed hem and cuffs", "a hoodie with a drawstring hood", "a french terry crew neck sweatshirt", "a zip-up hooded sweatshirt"],
    "t-shirt": ["a short-sleeve cotton t-shirt", "a thin jersey tee", "a sleeveless tank top", "a polo t-shirt"],
    "shirt": ["a button-down shirt with a collar", "a woven dress shirt with buttons down the front", "a blouse made of light woven fabric", "a flannel or denim button-up shirt"],
    "jacket": ["a jacket", "a coat or blazer", "a leather or bomber jacket"],
    "trousers": ["a pair of trousers", "a pair of jeans", "long pants"], "dress": ["a dress", "a one-piece dress for women"],
    "skirt": ["a skirt"], "shorts": ["a pair of shorts"], "jumpsuit": ["a jumpsuit or romper"], "leggings": ["a pair of tight leggings"],
    "sneakers": ["a pair of sneakers", "athletic running shoes"], "boots": ["a pair of boots"], "sandals": ["a pair of open sandals"],
    "flats": ["a pair of flat ballet shoes"], "heels": ["a pair of high heel shoes"], "loafers": ["a pair of loafers or moccasins"],
}
DETAILED = {k: [f"a product photo of {t}" for t in v] + [f"a photo of a person wearing {t}" for t in v] for k, v in DETAILED.items()}
SEG_KIND = {1: "shirt", 2: "t-shirt", 3: "sweater", 4: "cardigan", 5: "jacket", 6: "jacket", 10: "jacket", 7: "trousers",
            8: "shorts", 9: "skirt", 11: "dress", 12: "jumpsuit", 24: "shoes"}
UPPER_SEG = [1, 2, 3, 4, 5, 6, 10]
K = {k: i for i, k in enumerate(KINDS)}
U = [K[k] for k in UPPER]

catalog = load(); tests = test_set(catalog); extract = pickle.loads((CACHE / "cikti.pkl").read_bytes())
FC = torch.from_numpy(np.load(CACHE / "fc.npy")); CL = torch.from_numpy(np.load(CACHE / "clip.npy"))
positions = [p for p, _, _ in tests]; truth = [k for _, k, _ in tests]; y = np.array([K[k] for k in truth])
test_products = {catalog["product"].iat[p] for p in positions}
bank = np.flatnonzero(~catalog["product"].isin(test_products).to_numpy())
real = real_files()

# ---- metin vektorleri
models = {n: (CLIPModel.from_pretrained(r).eval(), CLIPProcessor.from_pretrained(r)) for n, r in
          (("clip", "openai/clip-vit-base-patch32"), ("fc", "patrickjohncyh/fashion-clip"))}
def text_matrix(name, prompts):
    model, proc = models[name]; rows = []
    for kind in KINDS:
        inputs = proc(text=prompts[kind], return_tensors="pt", padding=True)
        with torch.inference_mode():
            out = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
            vectors = F.normalize(model.text_projection(out.pooler_output), dim=-1)
        rows.append(F.normalize(vectors.mean(0), dim=-1))
    return torch.stack(rows)
times = {}
TEXT = {}
for n in ("clip", "fc"):
    for label, prompts in (("basit", SIMPLE), ("ayrintili", DETAILED)):
        start = time.perf_counter(); TEXT[n, label] = text_matrix(n, prompts); times[f"metin_{n}_{label}"] = time.perf_counter() - start

def zero_shot(vectors, key):
    return torch.softmax(100 * vectors @ TEXT[key].T, dim=1).numpy()

# ---- komsu oylamasi
def neighbours(vectors, k=50):
    scores = vectors @ FC[bank].T
    values, index = scores.topk(k, dim=1)
    return values.numpy(), bank[index.numpy()]

def knn(values, index, column, alpha):
    ids = np.array([K.get(v, -1) for v in catalog[column]])
    count = np.bincount(ids[bank][ids[bank] >= 0], minlength=len(KINDS)).astype(float)
    weight = np.exp((values - values[:, :1]) / 0.02)
    out = np.zeros((len(values), len(KINDS)))
    for row in range(len(values)):
        for w, j in zip(weight[row], index[row]):
            if ids[j] >= 0:
                out[row, ids[j]] += w
    out /= np.maximum(count, 1) ** alpha
    return out / out.sum(1, keepdims=True)

# ---- dogrusal siniflandirici (mevcut vektorler uzerinde)
def train_linear(x, target, classes, epochs=300, decay=1e-3):
    torch.manual_seed(0)
    counts = torch.bincount(target, minlength=classes).float()
    weight = torch.where(counts > 0, counts.sum() / (classes * counts.clamp(min=1)), torch.zeros_like(counts))
    layer = torch.nn.Linear(x.shape[1], classes)
    opt = torch.optim.AdamW(layer.parameters(), lr=0.05, weight_decay=decay)
    for _ in range(epochs):
        opt.zero_grad(); F.cross_entropy(layer(x), target, weight=weight).backward(); opt.step()
    return layer

def probe(column):
    rng = random.Random(3); rows = []
    views = catalog.image_path.iloc[bank]
    for kind in KINDS:
        pool = bank[(catalog[column].iloc[bank] == kind).to_numpy()].tolist(); rng.shuffle(pool); rows += pool[:1500]
    x = FC[rows] * 30; target = torch.tensor([K[catalog[column].iat[i]] for i in rows])
    layer = train_linear(x, target, len(KINDS))
    def predict(vectors):
        with torch.inference_mode():
            return torch.softmax(layer(vectors * 30), 1).numpy()
    return predict

# ---- goruntu isleme ozellikleri (yalniz ust giyim siniflari)
train_keys = [k for k in extract if k[0] == "train"]
train_y = torch.tensor([UPPER.index(catalog.clean.iat[k[1]]) for k in train_keys])
def feature_model(select):
    raw = np.array([select(extract[k]) for k in train_keys], np.float32)
    mean, std = raw.mean(0), raw.std(0) + 1e-6
    layer = train_linear(torch.from_numpy((raw - mean) / std), train_y, 5, decay=0.05)
    def predict(records):
        x = torch.from_numpy((np.array([select(r) for r in records], np.float32) - mean) / std)
        with torch.inference_mode():
            small = torch.softmax(layer(x), 1).numpy()
        out = np.zeros((len(records), len(KINDS))); out[:, U] = small
        return out
    return predict

def seg_class(records):
    out = np.zeros((len(records), len(KINDS))); labels = []
    for r in records:
        shares = r["shares"]
        best = UPPER_SEG[int(np.argmax(shares))] if r["upper"] >= 0.05 else r["seg_best"]
        labels.append(SEG_KIND.get(best, ""))
    return labels

def current(vectors, clip_vectors, values, index):
    records = [{k: ("" if isinstance(v, float) and v != v else v) for k, v in row.items()} for row in catalog.to_dict("records")]
    prompts = {k: t for k, t in __import__("re").findall(r'"([a-z-]+)": "(a [^"]+)"', (ROOT / "src/encode_query.py").read_text())}
    model, proc = models["clip"]
    labels = list(prompts.values())
    inputs = proc(text=[f"a product photo of {l}" for l in labels] + [f"a photo of {l}" for l in labels], return_tensors="pt", padding=True)
    with torch.inference_mode():
        out = model.text_model(input_ids=inputs["input_ids"], attention_mask=inputs["attention_mask"])
        v = F.normalize(model.text_projection(out.pooler_output), dim=-1)
        text = F.normalize(v[:len(labels)] + v[len(labels):], dim=-1)
    similarity = (clip_vectors @ text.T).numpy()
    result = []
    for row in range(len(values)):
        hits = [(int(i), float(s)) for i, s in zip(index[row][:16], values[row][:16])]
        kind = resolve_kind(predict_kind(records, hits), dict(zip(prompts, similarity[row].tolist())))
        if not kind and sum(records[i].get("category") == "shoes" for i, _ in hits) >= 0.8 * len(hits):
            kind = "shoes"
        result.append(merge(kind))
    return result

def stack(records, key):
    return torch.from_numpy(np.stack([r[key] for r in records]).astype(np.float32))

probe_raw, probe_clean = probe("kind"), probe("clean")
feat_hand = feature_model(lambda r: r["features"])
feat_all = feature_model(lambda r: r["features"] + r["shares"])

def all_probabilities(vectors, clip_vectors, crop_vectors, records):
    values, index = neighbours(vectors); cvalues, cindex = neighbours(crop_vectors)
    probs = {
        "CLIP sıfır-örnek, basit metin": zero_shot(clip_vectors, ("clip", "basit")),
        "CLIP sıfır-örnek, ayrıntılı metin": zero_shot(clip_vectors, ("clip", "ayrintili")),
        "FashionCLIP sıfır-örnek, basit": zero_shot(vectors, ("fc", "basit")),
        "FashionCLIP sıfır-örnek, ayrıntılı": zero_shot(vectors, ("fc", "ayrintili")),
        "Ağırlıklı komşu, katalog etiketi": knn(values, index, "kind", 0.5),
        "Ağırlıklı komşu, temiz etiket": knn(values, index, "clean", 0.5),
        "Doğrusal sınıflandırıcı, katalog etiketi": probe_raw(vectors),
        "Doğrusal sınıflandırıcı, temiz etiket": probe_clean(vectors),
        "SegFormer kırpık + doğrusal": probe_clean(crop_vectors),
        "SegFormer kırpık + komşu": knn(cvalues, cindex, "clean", 0.5),
    }
    return probs, current(vectors, clip_vectors, values, index)

records = [extract["test", p] for p in positions]
probs, now = all_probabilities(FC[positions], CL[positions], stack(records, "crop_fc"), records)
real_keys = list(real); real_records = [extract["real", k] for k in real_keys]
real_probs, real_now = all_probabilities(stack(real_records, "fc"), stack(real_records, "clip"), stack(real_records, "crop_fc"), real_records)
hand, both = feat_hand(records), feat_all(records)
real_hand, real_both = feat_hand(real_records), feat_all(real_records)

# ---- birlestirme: agirliklar bir yarida secilir, diger yarida olculur
fold = np.zeros(len(tests), int); seen = collections.Counter()
for i, k in enumerate(truth):
    fold[i] = seen[k] % 2; seen[k] += 1
PARTS = ["Doğrusal sınıflandırıcı, temiz etiket", "Ağırlıklı komşu, temiz etiket", "FashionCLIP sıfır-örnek, ayrıntılı",
         "CLIP sıfır-örnek, ayrıntılı metin", "SegFormer kırpık + doğrusal"]
def balanced(pred, rows):
    return np.mean([np.mean(pred[rows][y[rows] == c] == c) for c in np.unique(y[rows])])
def mix(source, features, weights, gamma):
    total = sum(w * source[n] for w, n in zip(weights, PARTS) if w)
    total = total / total.sum(1, keepdims=True)
    mass = total[:, U].sum(1, keepdims=True)
    adjusted = total.copy()
    adjusted[:, U] = (1 - gamma) * total[:, U] + gamma * features[:, U] * mass
    return adjusted
grid = [w for w in itertools.product((0, 1, 2), repeat=len(PARTS)) if any(w)]
def tune(rows):
    return max(((w, g) for w in grid for g in (0, 0.2, 0.4)), key=lambda wg: balanced(mix(probs, both, *wg).argmax(1), rows))
fused = np.zeros((len(tests), len(KINDS))); chosen = []
for f in (0, 1):
    wg = tune(np.flatnonzero(fold != f)); chosen.append(wg)
    fused[fold == f] = mix(probs, both, *wg)[fold == f]
final = tune(np.arange(len(tests)))
probs["Birleşik (güven skorları)"] = fused
real_probs["Birleşik (güven skorları)"] = mix(real_probs, real_both, *final)

# ---- olcum
def predictions(matrix):
    return [KINDS[i] for i in matrix.argmax(1)]
table = {"Şimdiki sistem": (now, real_now), "SegFormer sınıfı": (seg_class(records), seg_class(real_records))}
table.update({n: (predictions(p), predictions(real_probs[n])) for n, p in probs.items()})
def score(pred, gold):
    out = {"tum": float(np.mean([p == g for p, g in zip(pred, gold)])),
           "tahmin_verilen": float(np.mean([p != "" for p in pred]))}
    for kind in KINDS:
        rows = [i for i, g in enumerate(gold) if g == kind]
        if rows:
            hit = sum(pred[i] == kind for i in rows); said = sum(p == kind for p in pred)
            out[kind] = {"n": len(rows), "bulma": hit / len(rows), "kesinlik": hit / said if said else 0.0}
    return out
result = {}
for name, (pred, real_pred) in table.items():
    s = score(pred, truth)
    upper_rows = [i for i, g in enumerate(truth) if g in UPPER]
    s["ust"] = float(np.mean([pred[i] == truth[i] for i in upper_rows]))
    s["ust_grubu"] = float(np.mean([pred[i] in UPPER for i in upper_rows]))
    s["diger"] = float(np.mean([pred[i] == truth[i] for i in range(len(truth)) if truth[i] in OTHER]))
    s["dengeli"] = float(np.mean([s[k]["bulma"] for k in KINDS if k in s]))
    s["karisiklik"] = {g: dict(collections.Counter(pred[i] if pred[i] in UPPER else ("boş" if not pred[i] else "diğer")
                        for i in range(len(truth)) if truth[i] == g)) for g in UPPER}
    s["gercek"] = [[k, real[k][1], p] for k, p in zip(real_keys, real_pred)]
    result[name] = s
# yalniz 5 ust sinif arasinda secim (goruntu isleme dahil)
rows = [i for i, g in enumerate(truth) if g in UPPER]
five = {}
for name, matrix in {**probs, "Görüntü işleme özellikleri": hand, "Görüntü işleme + SegFormer parçaları": both}.items():
    pred = [UPPER[j] for j in matrix[rows][:, U].argmax(1)]
    gold = [truth[i] for i in rows]
    five[name] = {"dogruluk": float(np.mean([p == g for p, g in zip(pred, gold)])),
                  **{k: float(np.mean([p == g for p, g in zip(pred, gold) if g == k])) for k in UPPER}}
for name, matrix in {"Görüntü işleme özellikleri": real_hand, "Görüntü işleme + SegFormer parçaları": real_both, **real_probs}.items():
    five[name]["gercek_ust"] = [[real[k][1], UPPER[int(matrix[i, U].argmax())]] for i, k in enumerate(real_keys) if real[k][1] in UPPER]
# guven esigi: diger yarida secilir
confidence = fused.max(1); pred = fused.argmax(1); gate = {}
for target in (0.80, 0.85, 0.90):
    taken = np.zeros(len(tests), bool); used = []
    for f in (0, 1):
        r = np.flatnonzero(fold != f); order = r[np.argsort(-confidence[r])]
        precision = np.cumsum(pred[order] == y[order]) / np.arange(1, len(order) + 1)
        ok = np.flatnonzero(precision >= target); threshold = confidence[order[ok[-1]]] if len(ok) else 1.01
        taken[fold == f] = confidence[fold == f] >= threshold; used.append(float(threshold))
    gate[str(target)] = {"esik": used, "kapsam": float(taken.mean()), "kesinlik": float((pred[taken] == y[taken]).mean()),
        "tur_bazinda": {k: [float(taken[y == K[k]].mean()), float((pred[taken & (y == K[k])] == K[k]).mean()) if (taken & (y == K[k])).any() else None] for k in KINDS if (y == K[k]).any()}}
# sure
x = FC[positions[:1]]
for name, call in {"komşu araması": lambda: knn(*neighbours(x), "clean", 0.5), "doğrusal": lambda: probe_clean(x),
                   "sıfır-örnek (metin hazır)": lambda: zero_shot(x, ("fc", "ayrintili"))}.items():
    start = time.perf_counter()
    for _ in range(10): call()
    times[name] = (time.perf_counter() - start) / 10
times["segformer_cikarim"] = float(np.median([r["seg_time"] for r in records]))
times["goruntu_isleme"] = float(np.median([r["feature_time"] for r in records]))
json.dump({"yontemler": result, "bes_sinif": five, "guven": gate, "sure_s": times, "agirliklar": {"katlar": chosen, "son": final, "sira": PARTS},
           "test_sayisi": dict(collections.Counter(truth))}, open(HERE / "sonuclar.json", "w"), ensure_ascii=False, indent=1)
pickle.dump({"truth": truth, "tests": tests, "pred": {n: p for n, (p, _) in table.items()}}, open(CACHE / "tahmin.pkl", "wb"))

print(f"{'yöntem':44s} genel deng üst5  diğer kazak hırka sweat tiş göml gerçek")
for name, s in result.items():
    ok = sum(g == p or (g == "shoes" and p in SHOES) for _, g, p in s["gercek"])
    print(f"{name:44s} {s['tum']:.2f}  {s['dengeli']:.2f} {s['ust']:.2f}  {s['diger']:.2f}  " + " ".join(f"{s[k]['bulma']:.2f}" for k in UPPER) + f"  {ok}/{len(s['gercek'])}")
print("\nYalnız 5 üst sınıf:")
for name, s in five.items():
    print(f"{name:44s} {s['dogruluk']:.2f} " + " ".join(f"{s[k]:.2f}" for k in UPPER) + f"  gerçek {sum(a==b for a,b in s['gercek_ust'])}/{len(s['gercek_ust'])}")
print("\nağırlık", chosen, final)
for t, g in gate.items(): print("hedef", t, "kapsam %.2f kesinlik %.2f" % (g["kapsam"], g["kesinlik"]), {k: v for k, v in g["tur_bazinda"].items() if k in UPPER})
print(times)
