from ortak import *
Q = json.load(open(OUT / "ham/yeni_sorgular.json")); rng = np.random.default_rng(0)
def pair(R, defs, rel, ka, kb, metric="hit@10"):
    a = np.array([retrieval(r["stages"][ka], set(q[rel]))[metric] for r, q in zip(R, defs)])
    b = np.array([retrieval(r["stages"][kb], set(q[rel]))[metric] for r, q in zip(R, defs)])
    d = a - b; m = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
    return f"{d.mean():+.3f} [{np.percentile(m,2.5):+.3f}, {np.percentile(m,97.5):+.3f}]"
rows = []
for name, defs in (("yeni_giyim", Q["giyim"]), ("eski_giyim", json.load(open(OUT/"ham/asama2_eski_giyim.defs.json"))),
                   ("yeni_ayakkabi", Q["ayakkabi"]), ("eski_ayakkabi", json.load(open(OUT/"ham/asama2_eski_ayakkabi.defs.json")))):
    R = json.load(open(OUT / f"ham/asama2_{name}.json")); shoes = "ayakkabi" in name
    rel = "relevant" if shoes else "visible"
    cmp = [("renk ekleme (faiss → +renk), filtresiz", "100|renk|yok", "100|faiss|yok"),
           ("doku ekleme (+renk → +renk+doku), filtresiz", "100|renk_doku|yok", "100|renk|yok"),
           ("şekil ekleme (+renk → +renk+şekil), filtresiz", "100|renk_sekil|yok", "100|renk|yok"),
           ("uygulama (tam+filtre) − yalnız FAISS", "100|tam|on", "100|faiss|yok"),
           ("yalnız FAISS + filtre − yalnız FAISS", "100|faiss|on", "100|faiss|yok")]
    for label, ka, kb in cmp:
        rows.append(f"| {name} | {label} | {pair(R, defs, rel, ka, kb)} |")
    if not shoes:  # tüm görünümler tanımıyla ham − uygulama (önceki raporun karşılaştırması)
        rows.append(f"| {name} | **önceki raporun karşılaştırması:** ham(tüm görünüm) − uygulama(tüm görünüm) | {pair(R, defs, 'relevant', '100|faiss|yok', '100|tam|on')} |")
print("| Küme | Karşılaştırma (Hit@10 farkı, eşleştirilmiş, %95 aralık) | Fark |\n|---|---|---|\n" + "\n".join(rows))
open(OUT / "tablolar/asama2_eslesmis_farklar.md", "w").write("| Küme | Karşılaştırma (Hit@10 farkı, eşleştirilmiş bootstrap, %95 aralık) | Fark |\n|---|---|---|\n" + "\n".join(rows))
