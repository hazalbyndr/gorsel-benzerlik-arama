"""Kombin fotograflarini bolutler ve uygulamadaki crop_region mantigiyla her bolgenin kirpigini cikarir.
Segmentasyon maskesi ve kirpma kodu degistirilmez; kes.py uygulamadaki mantigin kopyasidir."""
import glob, subprocess, sys, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent
photos = sorted(f for f in glob.glob(str(ROOT / "data/queries/*.png")) if "_r" not in Path(f).stem.split("_")[-1:][0][:1] and not Path(f).stem.endswith(tuple(f"_r{i}" for i in range(14)))) + [str(ROOT / f) for f in
          ("erkek-ofis-kombini-.jpg", "images.jpeg", "test_tshirt.jpg", "testceket.jpg")]
for p in photos:
    name = hashlib.sha1(p.encode()).hexdigest()[:6]
    out = H / "cache" / name
    if (out / "segments.json").exists(): continue
    r = subprocess.run([sys.executable, str(H / "kes.py"), p, str(out)], capture_output=True, text=True, cwd=ROOT)
    (out / "kaynak.txt").write_text(p)
    print(name, Path(p).name[:14], [l for l in r.stdout.splitlines() if l.startswith("[")][:1])
