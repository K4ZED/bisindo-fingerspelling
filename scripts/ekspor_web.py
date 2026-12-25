"""Ubah model scikit-learn (MLP, regresi logistik, atau gabungan soft-voting keduanya) jadi JSON untuk web/model.js.

    PYTHONPATH=scripts .venv/bin/python scripts/ekspor_web.py models/web_mlp.joblib web/model.json
"""
import json
import sys

import joblib
import numpy as np
from sklearn.ensemble import VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ANGKA = 7  # angka penting; cukup untuk selisih peluang di bawah 1e-4


def bulat(a):
    return [float(f"{v:.{ANGKA}g}") for v in np.ravel(a)]


def ubah(m):
    if isinstance(m, VotingClassifier):
        assert m.voting == "soft" and m.weights is None
        return {"jenis": "rata", "anggota": [ubah(e) for e in m.estimators_]}
    assert isinstance(m, Pipeline) and isinstance(m.steps[0][1], StandardScaler)
    sk, akhir = m.steps[0][1], m.steps[-1][1]
    dasar = {"mean": bulat(sk.mean_), "scale": bulat(sk.scale_)}
    if isinstance(akhir, MLPClassifier):
        assert akhir.activation == "relu" and akhir.out_activation_ == "softmax"
        return {"jenis": "mlp", **dasar, "lapisan": [
            {"masuk": W.shape[0], "keluar": W.shape[1], "W": bulat(W), "b": bulat(b)}
            for W, b in zip(akhir.coefs_, akhir.intercepts_)]}
    if isinstance(akhir, LogisticRegression):
        W = akhir.coef_.T  # masuk x keluar, sama dengan MLP
        return {"jenis": "mlp", **dasar, "lapisan": [
            {"masuk": W.shape[0], "keluar": W.shape[1], "W": bulat(W), "b": bulat(akhir.intercept_)}]}
    raise TypeError(type(akhir))


def main(masuk, keluar):
    m = joblib.load(masuk)
    data = {"kelas": [str(k) for k in m.classes_], "model": ubah(m)}
    with open(keluar, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"{keluar}: {len(data['kelas'])} kelas")


if __name__ == "__main__":
    main(*sys.argv[1:3])
