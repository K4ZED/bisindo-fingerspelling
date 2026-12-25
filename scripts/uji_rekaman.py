"""Uji model pada CSV dari mode "Rekam data uji" di web/index.html.

Contoh (dari akar proyek):
    .venv/bin/python scripts/uji_rekaman.py rekaman_bisindo_*.csv
    .venv/bin/python scripts/uji_rekaman.py rekaman.csv --model models/web_ringan.joblib models/web_mlp.joblib
"""
import argparse
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fitur import matriks  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="+")
    ap.add_argument("--model", nargs="+", default=["models/web_ringan.joblib"])
    a = ap.parse_args()
    d = pd.concat([pd.read_csv(f, low_memory=False) for f in a.csv], ignore_index=True)
    d = d[d.n_tangan > 0].reset_index(drop=True)
    print(f"bingkai: {len(d)}, orang: {sorted(d.grup.astype(str).unique())}, huruf: {d.label.nunique()}")
    X = matriks(d, versi=2)
    for m in a.model:
        clf = joblib.load(m)
        pred = clf.predict(X)
        benar = pred == d.label.to_numpy()
        print(f"\n{m}: akurasi {benar.mean():.1%}")
        for g, idx in d.groupby(d.grup.astype(str)).groups.items():
            print(f"  orang {g}: {benar[idx].mean():.1%} ({len(idx)} bingkai)")
        per = pd.DataFrame({"label": d.label, "pred": pred, "benar": benar})
        ringkas = per.groupby("label").agg(akurasi=("benar", "mean"), n=("benar", "size"),
                                           tebakan_terbanyak=("pred", lambda s: s.value_counts().index[0]))
        print(ringkas.sort_values("akurasi").to_string(float_format=lambda v: f"{v:.0%}"))


if __name__ == "__main__":
    main()
