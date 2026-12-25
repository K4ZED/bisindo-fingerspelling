"""Validasi tinggalkan-satu-klaster di data latih saja (orang uji tidak disentuh).

Dipakai untuk memilih fitur dan model. Akurasi = semua gambar latih, masing-masing
diprediksi oleh model yang tidak melihat klasternya.

    PYTHONPATH=scripts .venv/bin/python scripts/validasi.py --model lgbm --fitur 2 --kolom semua
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

from fitur import matriks, muat
from latih import MODEL

# letak kelompok kolom di fitur versi 2 (versi 1 = 244 kolom pertama)
KELOMPOK = {"t0_gambar": slice(0, 60), "t0_dunia": slice(60, 120), "t1_gambar": slice(120, 180),
            "t1_dunia": slice(180, 240), "antar": slice(240, 244), "bentuk": slice(244, 338),
            "silang": slice(338, 368)}
PILIHAN = {
    "semua": list(KELOMPOK),
    "tanpa_gambar": ["t0_dunia", "t1_dunia", "antar", "bentuk", "silang"],
    "tanpa_dunia": ["t0_gambar", "t1_gambar", "antar", "bentuk", "silang"],
    "bentuk_saja": ["antar", "bentuk", "silang"],
}


def latih_dasar():
    d = muat()
    return d[(d.n_tangan > 0) & (d.peran == "latih")].reset_index(drop=True)


def data(versi):
    cache = Path(f"data/fitur/cache_latih_v{versi}.npz")
    if cache.exists():
        z = np.load(cache, allow_pickle=True)
        return z["X"], z["Xc"], z["y"], z["g"]
    a = latih_dasar()
    X, Xc = matriks(a, versi=versi), matriks(a, cermin=True, versi=versi)
    y, g = a.label.values, a.klaster.values
    np.savez(cache, X=X, Xc=Xc, y=y, g=g)
    return X, Xc, y, g


def data_putar(versi, batas, salinan):
    """Salinan tambahan (asli dan cermin) yang diputar acak dalam [-batas, batas] derajat."""
    cache = Path(f"data/fitur/cache_latih_v{versi}_putar{batas}x{salinan}.npz")
    if cache.exists():
        return np.load(cache)["Xp"]
    a = latih_dasar()
    rng = np.random.default_rng(0)
    Xp = np.vstack([matriks(a, cermin=c, versi=versi, putar=rng.uniform(-batas, batas, len(a)))
                    for _ in range(salinan) for c in (False, True)])
    np.savez(cache, Xp=Xp)
    return Xp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="lgbm")
    ap.add_argument("--fitur", type=int, default=2)
    ap.add_argument("--kolom", default="semua")
    ap.add_argument("--tanpa-cermin", action="store_true")
    ap.add_argument("--putar", type=int, default=0, help="batas sudut augmentasi putaran (derajat)")
    ap.add_argument("--salinan", type=int, default=1, help="jumlah salinan putaran per gambar")
    a = ap.parse_args()
    X, Xc, y, g = data(a.fitur)
    Xp = data_putar(a.fitur, a.putar, a.salinan) if a.putar else None
    n_salin = 2 * a.salinan
    if a.fitur >= 2:
        idx = np.concatenate([np.arange(X.shape[1])[KELOMPOK[k]] for k in PILIHAN[a.kolom]])
        X, Xc = X[:, idx], Xc[:, idx]
        Xp = Xp[:, idx] if Xp is not None else None
    t = time.time()
    pred = np.empty(len(y), dtype=object)
    for k in np.unique(g):
        tr, te = g != k, g == k
        Xl, yl = X[tr], y[tr]
        if not a.tanpa_cermin:
            Xl, yl = np.vstack([Xl, Xc[tr]]), np.concatenate([yl, yl])
        if Xp is not None:
            Xl = np.vstack([Xl, Xp[np.tile(tr, n_salin)]])
            yl = np.concatenate([yl] + [y[tr]] * n_salin)
        pred[te] = MODEL[a.model]().fit(Xl, yl).predict(X[te])
    per_klaster = {int(k): round(accuracy_score(y[g == k], pred[g == k]), 4) for k in np.unique(g)}
    hasil = {"model": a.model, "fitur": a.fitur, "kolom": a.kolom, "cermin": not a.tanpa_cermin, "putar": a.putar, "salinan": a.salinan,
             "n_kolom": X.shape[1], "val_acc": round(accuracy_score(y, pred), 4),
             "val_f1": round(f1_score(y, pred, average="macro"), 4),
             "val_rata_klaster": round(float(np.mean(list(per_klaster.values()))), 4),
             "per_klaster": json.dumps(per_klaster), "detik": round(time.time() - t, 1)}
    print(json.dumps(hasil), flush=True)
    log = Path("hasil/validasi.csv")
    df = pd.DataFrame([hasil])
    if log.exists():
        df = pd.concat([pd.read_csv(log), df], ignore_index=True)
    df[["putar", "salinan"]] = df[["putar", "salinan"]].fillna({"putar": 0, "salinan": 1}).astype(int)
    df.to_csv(log, index=False)


if __name__ == "__main__":
    main()
