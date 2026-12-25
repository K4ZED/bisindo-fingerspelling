"""Cek web/model.js memberi peluang yang sama dengan model scikit-learn pada data orang uji."""
import json
import subprocess
import sys

import joblib
import numpy as np

from fitur import matriks, muat

model, js_model = sys.argv[1], sys.argv[2]
d = muat()
a = d[(d.n_tangan > 0) & (d.peran != "latih")].sample(300, random_state=4)
X = matriks(a, versi=2)
P = joblib.load(model).predict_proba(X)
js = f"""
import {{ readFileSync }} from 'node:fs';
import {{ peluang }} from './web/model.js';
const data = JSON.parse(readFileSync('{js_model}', 'utf8'));
let s = ''; process.stdin.on('data', c => s += c).on('end', () =>
  process.stdout.write(JSON.stringify(JSON.parse(s).map(x => peluang(data, x)))));
"""
out = subprocess.run(["node", "--input-type=module", "-e", js], input=json.dumps(X.tolist()),
                     capture_output=True, text=True, check=True)
J = np.array(json.loads(out.stdout))
beda = np.abs(J - P).max()
sama = (J.argmax(1) == P.argmax(1)).mean()
print(f"{len(X)} contoh, selisih peluang maksimum {beda:.1e}, huruf teratas sama {sama:.1%}")
sys.exit(0 if beda < 1e-4 and sama == 1 else 1)
