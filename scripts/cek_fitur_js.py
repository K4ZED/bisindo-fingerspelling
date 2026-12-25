"""Cek web/fitur.js menghasilkan vektor yang sama dengan scripts/fitur.py (versi 2)."""
import json
import subprocess
import sys

import numpy as np

from fitur import matriks, muat

d = muat()
a = d[d.n_tangan > 0].sample(300, random_state=3)
X = matriks(a, versi=2)
contoh = []
for _, r in a.iterrows():
    tangan = []
    for t in ("t0", "t1"):
        if r.get(f"{t}_x0") == r.get(f"{t}_x0"):  # bukan NaN
            lm = [{"x": r[f"{t}_x{i}"], "y": r[f"{t}_y{i}"], "z": r[f"{t}_z{i}"]} for i in range(21)]
            wl = [{"x": r[f"{t}_wx{i}"], "y": r[f"{t}_wy{i}"], "z": r[f"{t}_wz{i}"]} for i in range(21)]
            tangan.append({"lm": lm, "wl": wl})
    contoh.append({"W": int(r["lebar"]), "H": int(r["tinggi"]), "tangan": tangan})

js = """
import { tanganDari, urutkan, vektor } from './web/fitur.js';
let s = ''; process.stdin.on('data', c => s += c).on('end', () => {
  const out = JSON.parse(s).map(c => vektor(urutkan(c.tangan.map(t => tanganDari(t.lm, t.wl, c.W, c.H)))));
  process.stdout.write(JSON.stringify(out));
});
"""
hasil = subprocess.run(["node", "--input-type=module", "-e", js], input=json.dumps(contoh),
                       capture_output=True, text=True, check=True)
J = np.array(json.loads(hasil.stdout))
beda = np.abs(J - X).max()
print(f"{len(a)} contoh, {X.shape[1]} fitur, selisih maksimum {beda:.2e}")
sys.exit(0 if beda < 1e-9 else 1)
