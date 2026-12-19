"""olc.py sonrasi: eslestirilmis bootstrap, karisiklik, guven kurali ve gercek fotograf ayrintisi."""
exec(open(__file__.replace("ek_analiz", "olc")).read().split("# ---- olcum")[0])
def pred(m): return np.array([KINDS[i] for i in m.argmax(1)])
gold = np.array(truth); zs = probs["FashionCLIP sıfır-örnek, ayrıntılı"]; nn = probs["Ağırlıklı komşu, temiz etiket"]
a = pred(zs); rng = np.random.default_rng(0); idx = rng.integers(0, len(gold), (5000, len(gold)))
upper = np.isin(gold, UPPER)
for name, other in (("şimdiki", np.array(now)), ("birleşik", pred(fused)), ("komşu temiz", pred(nn)), ("CLIP ayrıntılı", pred(probs["CLIP sıfır-örnek, ayrıntılı metin"]))):
    d = (a == gold).astype(float) - (other == gold).astype(float)
    for label, rows in (("tüm", np.ones(len(gold), bool)), ("üst", upper)):
        x = d[rows]; boot = x[rng.integers(0, len(x), (5000, len(x)))].mean(1)
        print(f"FC-ayrıntılı eksi {name} [{label}]: {x.mean():+.3f}  %95 [{np.quantile(boot, .025):+.3f}, {np.quantile(boot, .975):+.3f}]")
for name, p in (("şimdiki", np.array(now)), ("FC ayrıntılı", a), ("birleşik", pred(fused))):
    print("\nKarışıklık:", name, "(satır gerçek; sütun:", UPPER, "diğer, boş)")
    for g in UPPER:
        r = p[gold == g]
        print(f"  {g:11s}", [int((r == c).sum()) for c in UPPER], int((~np.isin(r, UPPER) & (r != "")).sum()), int((r == "").sum()))
    shoes = np.isin(gold, list(SHOES)); print("  ayakkabı grubu doğru:", round(float(np.isin(p[shoes], list(SHOES)).mean()), 2))
    clothes = ~shoes; print("  tahmin verilen oran:", round(float((p != "").mean()), 2))
# guven kurali: iki bagimsiz yontem ayni turu soyluyorsa "emin"
b = pred(nn); agree = a == b
print("\nUyuşma kuralı: kapsam %.2f kesinlik %.2f | uyuşmayınca FC doğru %.2f" % (agree.mean(), (a[agree] == gold[agree]).mean(), (a[~agree] == gold[~agree]).mean()))
for g in UPPER:
    r = gold == g; s = r & agree; said = agree & (a == g)
    print(f"  {g:11s} kapsam {s.sum()/r.sum():.2f} kesinlik {(gold[said] == g).mean():.2f}")
ra, rb = pred(real_probs["FashionCLIP sıfır-örnek, ayrıntılı"]), pred(real_probs["Ağırlıklı komşu, temiz etiket"])
print("gerçek: uyuşan", int((ra == rb).sum()), "/ 30")
print("\nGerçek fotoğraflar (gerçek | şimdiki | FC ayrıntılı (olasılık) | komşu)")
m = real_probs["FashionCLIP sıfır-örnek, ayrıntılı"]
for i, k in enumerate(real_keys):
    print(f"  {k:22s} {real[k][1]:9s} | {real_now[i] or '-':9s} | {ra[i]:9s} {m[i].max():.2f} | {rb[i]}")
# kullanicinin beyaz kazaginin diger kirpimi
from PIL import Image
for prefix in ("0ac4e7096f35",):
    img = Image.open(next((ROOT / "data/queries").glob(prefix + "*.png"))).convert("RGB")
    model, proc = models["fc"]
    with torch.inference_mode():
        v = F.normalize(model.visual_projection(model.vision_model(**proc(images=img, return_tensors="pt")).pooler_output), dim=-1)
    q = zero_shot(v, ("fc", "ayrintili"))[0]; o = np.argsort(-q)[:3]
    print("  beyaz kazak 2. kırpım:", [(KINDS[i], round(float(q[i]), 2)) for i in o])
