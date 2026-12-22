from ortak import *
indexes, products = searchers()
Q = json.load(open(OUT / "ham/yeni_sorgular.json"))
rng = np.random.default_rng(0)
def ci(x):
    x = np.array(x, float); b = rng.integers(0, len(x), (5000, len(x)))
    m = x[b].mean(1); return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))
f = lambda t: f"{t[0]:.3f} [{t[1]:.3f}–{t[2]:.3f}]"
# sorgu tanımları (ilgili kümeler) kümeye göre
import importlib.util
def defs_for(set_name):
    # eski kümeler için ilgili kümeleri karşılaştırma betiğindekiyle yeniden kur
    if set_name.startswith("yeni"):
        return Q["giyim" if "giyim" in set_name else "ayakkabi"]
    return json.load(open(OUT / f"ham/asama2_{set_name}.defs.json"))
STAGES = {"faiss": "yalnız FAISS", "renk": "+ renk (0,75·CLIP+0,25·renk)", "renk_doku": "+ renk + doku", "renk_sekil": "+ renk + şekil", "tam": "renk + doku + şekil (uygulama formülü)"}
out = []; raw = {}
for set_name in ("yeni_giyim", "eski_giyim", "yeni_ayakkabi", "eski_ayakkabi"):
    p = OUT / f"ham/asama2_{set_name}.json"
    if not p.exists(): continue
    R = json.load(open(p)); defs = defs_for(set_name); shoes = "ayakkabi" in set_name
    out.append(f"\n## {set_name} (n={len(R)})\n")
    ds = {"ayni_urun": "relevant"} if shoes else {"tum": "relevant", "on": "visible"}
    def ev_(key, d, metric):
        v = []
        for r, q in zip(R, defs):
            v.append(retrieval(r["stages"][key], set(q[ds[d]]))[metric])
        return v
    for d in ds:
        out.append(f"\n### Aşama etkisi · havuz 100 · ilgili={d}\n\n| Aşama | ön filtre | Hit@1 | Hit@5 | Hit@10 | Recall@10 | MRR |\n|---|---|---|---|---|---|---|")
        for v, label in STAGES.items():
            for flt in ("yok", "on"):
                key = f"100|{v}|{flt}"
                cells = [f(ci(ev_(key, d, m))) for m in ("hit@1", "hit@5", "hit@10", "recall@10", "mrr")]
                out.append(f"| {label} | {'var' if flt=='on' else 'yok'} | " + " | ".join(cells) + " |")
        out.append(f"\n### Aday havuzu · ilgili={d} · Hit@10 (faiss yok-filtre / tam+filtre)\n\n| Havuz | yalnız FAISS | tam + filtre | tam (filtresiz) |\n|---|---|---|---|")
        for K in (20, 50, 100, 200, 500):
            out.append(f"| {K} | {f(ci(ev_(f'{K}|faiss|yok', d, 'hit@10')))} | {f(ci(ev_(f'{K}|tam|on', d, 'hit@10')))} | {f(ci(ev_(f'{K}|tam|yok', d, 'hit@10')))} |")
        out.append(f"\n### Havuzda en az bir ilgili ürün olma oranı (FAISS sırasına göre) · ilgili={d}\n\n| Havuz | oran |\n|---|---|")
        for K in (10, 20, 50, 100, 200, 500):
            out.append(f"| {K} | {f(ci([float(any(rk < K for rk in r['relevant_faiss_rank']['tum' if d == 'ayni_urun' else d])) for r in R]))} |")
    # eleme analizi (giyim)
    if not shoes:
        lost, hidden_removed, n_pool = 0, 0, 0
        rows = []
        for r, q in zip(R, defs):
            rel, vis = set(q["relevant"]), set(q["visible"])
            before = r["stages"]["100|tam|yok"]; after = r["stages"]["100|tam|on"]
            hid_in = [x for x in before if x in rel and x not in vis]
            hid_out = [x for x in after if x in rel and x not in vis]
            rows.append((len(hid_in), len(hid_out), any(x in vis for x in before), any(x in vis for x in after), any(rk < 100 for rk in r["relevant_faiss_rank"]["on"])))
        a = np.array(rows, float)
        out.append(f"\n### Ön görünüm filtresinin etkisi (havuz 100, tam yeniden sıralama)\n\n- Filtresiz ilk 10'da arka/yan görünümde ilgili ürün bulunan sorgu: {int((a[:,0]>0).sum())}/{len(a)}; filtre sonrası: {int((a[:,1]>0).sum())}/{len(a)}.\n- Ön görünümde ilgili ürünü ilk 10'da olan sorgu: filtresiz {int(a[:,2].sum())}, filtreli {int(a[:,3].sum())} (filtre ön görünümdeki doğru ürünü hiç elemez; yalnız arka/yan görünümleri çıkarır).\n- Havuzda (100) ön görünümde ilgili ürün olan sorgu: {int(a[:,4].sum())}/{len(a)}.")
    # ürün türü uyumu aşamaya göre
    out.append("\n### Ürün türü uyumu (ilk 10, sorgu türüyle aynı) · havuz 100\n\n| Aşama | filtreli |\n|---|---|")
    for v, label in STAGES.items():
        vals = []
        for r, q in zip(R, defs):
            kind = product_kind(products[q["query"]])
            vals.append(np.mean([matches_kind(products[x], (kind,)) for x in r["stages"][f"100|{v}|on"]]))
        out.append(f"| {label} | {f(ci(vals))} |")
open(OUT / "tablolar/asama2_tablolar.md", "w").write("\n".join(out))
print("\n".join(out))
