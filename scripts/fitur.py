import numpy as np
import pandas as pd

UJI = {0: "uji_kacamata", 6: "uji_hijab"}

JARI = [[0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [0, 9, 10, 11, 12], [0, 13, 14, 15, 16], [0, 17, 18, 19, 20]]
UJUNG = [4, 8, 12, 16, 20]
CERMIN = np.array([-1, 1, 1])


def muat(landmark="data/fitur/landmark_v3_petak.csv", klaster="data/fitur/klaster_k10.csv"):
    d = pd.read_csv(landmark, low_memory=False)
    k = pd.read_csv(klaster, usecols=["file", "klaster"])
    d = d.merge(k, on="file", how="left")
    d["peran"] = d["klaster"].map(UJI).fillna("latih")
    return d


def _tangan(r, t, W, H):
    if pd.isna(r.get(f"{t}_x0")):
        return None
    p = np.array([[r[f"{t}_x{i}"] * W, r[f"{t}_y{i}"] * H, r[f"{t}_z{i}"] * W] for i in range(21)])
    w = np.array([[r[f"{t}_wx{i}"], r[f"{t}_wy{i}"], r[f"{t}_wz{i}"]] for i in range(21)])
    return p, w


def _skala(p):
    return np.linalg.norm(p[9, :2] - p[0, :2]) + 1e-6


def _lokal(p, w):
    s, sw = _skala(p), np.linalg.norm(w[9] - w[0]) + 1e-6
    return ((p - p[0]) / s)[1:].ravel(), ((w - w[0]) / sw)[1:].ravel()


def _bentuk(w):
    """Ciri bentuk satu tangan dari koordinat 3D dunia: tidak berubah oleh posisi, jarak, dan putaran."""
    sw = np.linalg.norm(w[9] - w[0]) + 1e-6
    sudut = []
    for j in JARI:
        for a, b, c in zip(j, j[1:], j[2:]):
            u, v = w[a] - w[b], w[c] - w[b]
            sudut.append(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9))
    ujung = [np.linalg.norm(w[a] - w[b]) / sw for i, a in enumerate(UJUNG) for b in UJUNG[i + 1:]]
    jempol = [np.linalg.norm(w[4] - w[k]) / sw for k in range(5, 21)]
    n = np.cross(w[5] - w[0], w[17] - w[0])
    n = n / (np.linalg.norm(n) + 1e-9)
    arah = (w[9] - w[0]) / sw
    return np.concatenate([sudut, ujung, jempol, n, arah])  # 15 + 10 + 16 + 3 + 3 = 47


def _bingkai(p):
    """Sumbu telapak di gambar: u dari pergelangan ke pangkal jari tengah, v tegak lurus."""
    u = (p[9, :2] - p[0, :2]) / _skala(p)
    return u, np.array([-u[1], u[0]])


def _silang(pa, pb):
    """Letak ujung jari tangan b di bingkai telapak tangan a, dan jarak terdekatnya ke tangan a."""
    s = _skala(pa)
    u, v = _bingkai(pa)
    rel = (pb[UJUNG, :2] - pa[0, :2]) / s
    letak = np.concatenate([rel @ u, rel @ v])
    dekat = [np.min(np.linalg.norm(pa[:, :2] - pb[k, :2], axis=1)) / s for k in UJUNG]
    return np.concatenate([letak, dekat])  # 15


N_BENTUK, N_SILANG = 47, 15


def _putar(p, sudut):
    c, s = np.cos(np.radians(sudut)), np.sin(np.radians(sudut))
    q = p.copy()
    q[:, :2] = p[:, :2] @ np.array([[c, s], [-s, c]])
    return q


def vektor(r, cermin=False, versi=1, putar=0.0):
    W, H = r["lebar"], r["tinggi"]
    tangan = [x for x in (_tangan(r, "t0", W, H), _tangan(r, "t1", W, H)) if x is not None]
    if cermin:
        tangan = [(p * CERMIN, w * CERMIN) for p, w in tangan][::-1]
    if putar:
        # seluruh adegan diputar bersama (kamera miring / badan condong), hubungan dua tangan tetap
        tangan = [(_putar(p, putar), _putar(w, putar)) for p, w in tangan]
    bagian = []
    for j in range(2):
        bagian += list(_lokal(*tangan[j])) if j < len(tangan) else [np.zeros(60), np.zeros(60)]
    if len(tangan) == 2:
        (p0, _), (p1, _) = tangan
        rel = (p1[0, :2] - p0[0, :2]) / _skala(p0)
        antar = np.array([rel[0], rel[1], _skala(p1) / _skala(p0), 1.0])
    else:
        antar = np.zeros(4)
    bagian.append(antar)
    if versi >= 2:
        for j in range(2):
            bagian.append(_bentuk(tangan[j][1]) if j < len(tangan) else np.zeros(N_BENTUK))
        if len(tangan) == 2:
            bagian += [_silang(p0, p1), _silang(p1, p0)]
        else:
            bagian += [np.zeros(N_SILANG), np.zeros(N_SILANG)]
    return np.concatenate(bagian)


def matriks(d, cermin=False, versi=1, putar=None):
    """putar: None, atau satu sudut (derajat) per baris d."""
    sudut = np.zeros(len(d)) if putar is None else putar
    return np.vstack([vektor(r, cermin, versi, a) for (_, r), a in zip(d.iterrows(), sudut)])
