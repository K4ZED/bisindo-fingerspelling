import argparse
import json
import time

import joblib
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from fitur import matriks, muat

MODEL = {
    "knn": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(5)),
    "logreg": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=1.0)),
    "rf": lambda: RandomForestClassifier(500, n_jobs=-1, random_state=0),
    "lgbm": lambda: LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=31, subsample=0.8,
                                   subsample_freq=1, colsample_bytree=0.5, random_state=0, verbose=-1),
    "lgbm_reg": lambda: LGBMClassifier(n_estimators=600, learning_rate=0.03, num_leaves=15, min_child_samples=40,
                                       subsample=0.7, subsample_freq=1, colsample_bytree=0.3, reg_lambda=1.0,
                                       random_state=0, verbose=-1),
    "gabung": lambda: VotingClassifier([("lgbm", MODEL["lgbm"]()), ("rf", MODEL["rf"]()),
                                        ("logreg", MODEL["logreg"]())], voting="soft"),
    "ringan": lambda: VotingClassifier([("mlp", MODEL["mlp"]()), ("logreg", MODEL["logreg"]())], voting="soft"),
    "mlp": lambda: make_pipeline(StandardScaler(), MLPClassifier((256, 128), alpha=1e-3, max_iter=400,
                                                                early_stopping=True, random_state=0)),
}


def skor(y, p):
    return round(accuracy_score(y, p), 4), round(f1_score(y, p, average="macro"), 4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="knn,logreg,rf,lgbm,mlp")
    ap.add_argument("--cermin", action="store_true")
    ap.add_argument("--nama", default="")
    ap.add_argument("--putar", type=int, default=0, help="batas sudut augmentasi putaran (derajat), 0 = tanpa")
    ap.add_argument("--simpan", action="store_true", help="simpan model (data latih penuh) ke models/")
    ap.add_argument("--fitur", type=int, default=1, help="versi fitur: 1 (titik) atau 2 (+ bentuk dan antar-tangan)")
    a = ap.parse_args()
    out = Path("hasil")
    out.mkdir(exist_ok=True)

    d = muat()
    ada = d[d.n_tangan > 0].reset_index(drop=True)
    X = matriks(ada, versi=a.fitur)
    y = ada.label.values
    peran = ada.peran.values
    total = d.groupby("peran").size()
    print(f"gambar dengan tangan: {len(ada)} dari {len(d)}")

    lt = peran == "latih"
    Xl, yl = X[lt], y[lt]
    if a.cermin:
        Xl = np.vstack([Xl, matriks(ada[lt], cermin=True, versi=a.fitur)])
        yl = np.concatenate([yl, yl])
    if a.putar:
        rng = np.random.default_rng(0)
        for c in ((False, True) if a.cermin else (False,)):
            sudut = rng.uniform(-a.putar, a.putar, lt.sum())
            Xl = np.vstack([Xl, matriks(ada[lt], cermin=c, versi=a.fitur, putar=sudut)])
            yl = np.concatenate([yl, y[lt]])

    i_tr, i_te = train_test_split(np.arange(len(ada)), test_size=0.2, stratify=y, random_state=0)
    baris = []
    for nama in a.model.split(","):
        t = time.time()
        m = MODEL[nama]().fit(X[i_tr], y[i_tr])
        acak = skor(y[i_te], m.predict(X[i_te]))
        m = MODEL[nama]().fit(Xl, yl)
        hasil = {"eksperimen": a.nama or nama, "model": nama, "cermin": a.cermin, "fitur": a.fitur, "putar": a.putar,
                 "acak_acc": acak[0], "acak_f1": acak[1]}
        for uji in ("uji_kacamata", "uji_hijab"):
            mk = peran == uji
            pred = m.predict(X[mk])
            acc, f1 = skor(y[mk], pred)
            hasil[f"{uji}_acc"], hasil[f"{uji}_f1"] = acc, f1
            hasil[f"{uji}_acc_semua"] = round((pred == y[mk]).sum() / total[uji], 4)
            pd.DataFrame({"file": ada.file[mk].values, "label": y[mk], "pred": pred}).to_csv(
                out / f"pred_{a.nama + '_' if a.nama else ''}{nama}_{uji}.csv", index=False)
        if a.simpan:
            joblib.dump(m, f"models/{a.nama or 'model'}_{nama}.joblib")
        hasil["detik"] = round(time.time() - t, 1)
        baris.append(hasil)
        print(json.dumps(hasil), flush=True)

    log = out / "eksperimen.csv"
    df = pd.DataFrame(baris)
    if log.exists():
        df = pd.concat([pd.read_csv(log), df], ignore_index=True)
    df["fitur"] = df["fitur"].fillna(1).astype(int)
    df["putar"] = df["putar"].fillna(0).astype(int)
    df.to_csv(log, index=False)


if __name__ == "__main__":
    main()
