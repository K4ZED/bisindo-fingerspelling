import argparse
import csv
import re
import sys
from multiprocessing import Pool
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python import vision

MODEL = Path(__file__).resolve().parents[1] / "models" / "hand_landmarker.task"
POLA = re.compile(r"^([A-Z])_(\d+)(?:_([A-Za-z0-9]+))?$")
PETAK = [(x0, y0) for y0 in (0, 0.25, 0.5) for x0 in (0, 0.25, 0.5)]
RASIO_MIN = 0.45
_det = None


def init():
    global _det
    opsi = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.IMAGE,
        num_hands=2,
        min_hand_detection_confidence=0.3,
        min_hand_presence_confidence=0.3,
    )
    _det = vision.HandLandmarker.create_from_options(opsi)


def kolom():
    k = ["file", "label", "nomor", "grup", "lebar", "tinggi", "n_kandidat", "n_tangan"]
    for t in ("t0", "t1"):
        k += [f"{t}_sisi", f"{t}_skor", f"{t}_sumber"]
        k += [f"{t}_{s}{i}" for i in range(21) for s in "xyz"]
        k += [f"{t}_w{s}{i}" for i in range(21) for s in "xyz"]
    return k


def deteksi(rgb, x0, y0, W, H):
    h, w = rgb.shape[:2]
    hasil = _det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    out = []
    for lm, wl, hd in zip(hasil.hand_landmarks, hasil.hand_world_landmarks, hasil.handedness):
        p = np.array([[(x0 + q.x * w) / W, (y0 + q.y * h) / H, q.z * w / W] for q in lm])
        pw = np.array([[q.x, q.y, q.z] for q in wl])
        out.append({"p": p, "pw": pw, "sisi": hd[0].category_name, "skor": hd[0].score, "sumber": "penuh" if w == W else "petak"})
    return out


def ukuran(t):
    return float(np.ptp(t["p"][:, 0]) + np.ptp(t["p"][:, 1]))


def gabung(kand):
    kand = sorted(kand, key=lambda t: -(t["skor"] + 0.001 * ukuran(t)))
    unik = []
    for t in kand:
        pusat = t["p"][:, :2].mean(0)
        if all(np.linalg.norm(pusat - u["p"][:, :2].mean(0)) > 0.5 * max(ukuran(t), ukuran(u)) / 2 for u in unik):
            unik.append(t)
    return unik


def pilih_pasangan(unik):
    if not unik:
        return []
    utama = max(unik, key=ukuran)
    sisa = [u for u in unik if u is not utama
            and ukuran(u) >= RASIO_MIN * ukuran(utama)
            and np.linalg.norm(u["p"][0, :2] - utama["p"][0, :2]) < 4 * ukuran(utama)]
    return [utama, max(sisa, key=ukuran)] if sisa else [utama]


def proses(path):
    m = POLA.match(Path(path).stem)
    if not m:
        return None
    label, nomor, grup = m.group(1), int(m.group(2)), m.group(3) or "polos"
    bgr = cv2.imread(path)
    if bgr is None:
        return {"file": path, "label": label, "nomor": nomor, "grup": grup, "n_tangan": -1}
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    H, W = rgb.shape[:2]
    kand = deteksi(rgb, 0, 0, W, H)
    tw, th = W // 2, H // 2
    for fx, fy in PETAK:
        x0, y0 = int(fx * W), int(fy * H)
        kand += deteksi(rgb[y0:y0 + th, x0:x0 + tw], x0, y0, W, H)
    unik = gabung(kand)
    tangan = sorted(pilih_pasangan(unik), key=lambda t: t["p"][:, 0].min())
    baris = {"file": path, "label": label, "nomor": nomor, "grup": grup, "lebar": W, "tinggi": H,
             "n_kandidat": len(unik), "n_tangan": len(tangan)}
    for j, t in enumerate(tangan):
        k = f"t{j}"
        baris[f"{k}_sisi"], baris[f"{k}_skor"], baris[f"{k}_sumber"] = t["sisi"], round(t["skor"], 4), t["sumber"]
        for i in range(21):
            baris[f"{k}_x{i}"], baris[f"{k}_y{i}"], baris[f"{k}_z{i}"] = (float(v) for v in t["p"][i])
            baris[f"{k}_wx{i}"], baris[f"{k}_wy{i}"], baris[f"{k}_wz{i}"] = (float(v) for v in t["pw"][i])
    return baris


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("masukan")
    ap.add_argument("keluaran")
    ap.add_argument("--proses", type=int, default=8)
    a = ap.parse_args()
    files = sorted(str(p) for p in Path(a.masukan).rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    print(f"gambar ditemukan: {len(files)}")
    n = 0
    with open(a.keluaran, "w", newline="") as f, Pool(a.proses, initializer=init) as pool:
        w = csv.DictWriter(f, fieldnames=kolom(), restval="")
        w.writeheader()
        for b in pool.imap_unordered(proses, files, chunksize=8):
            if b is None:
                continue
            w.writerow(b)
            n += 1
            if n % 1000 == 0:
                print(f"diproses {n}/{len(files)}", flush=True)
    print(f"selesai: {n} baris")


if __name__ == "__main__":
    sys.exit(main())
