"""Onerilen yontemin (FashionCLIP + ayrintili tarif) guven esigi: olasilik altinda kalirsa tur atanmaz."""
exec(open(__file__.replace("esik", "olc")).read().split("# ---- olcum")[0])
m = probs["FashionCLIP sıfır-örnek, ayrıntılı"]; p = np.array([KINDS[i] for i in m.argmax(1)]); g = np.array(truth); c = m.max(1)
rm = real_probs["FashionCLIP sıfır-örnek, ayrıntılı"]
for t in (0.0, 0.5, 0.7, 0.8, 0.9, 0.95):
    taken = c >= t; upper = np.isin(g, UPPER)
    print(f"eşik {t:.2f}: kapsam {taken.mean():.2f} kesinlik {(p[taken] == g[taken]).mean():.2f} | üst giyim kapsam {taken[upper].mean():.2f} kesinlik {(p[taken & upper] == g[taken & upper]).mean():.2f} | gerçek tür atanan {int((rm.max(1) >= t).sum())}/30")
    print("   ", {k: (round(float(taken[g == k].mean()), 2), round(float((g[taken & (p == k)] == k).mean()), 2)) for k in UPPER})
