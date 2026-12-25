import argparse
import csv
import re
import sys
from multiprocessing import Pool
from pathlib import Path

import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python import vision

MODEL = Path(__file__).resolve().parents[1] / "models" / "hand_landmarker.task"
POLA = re.compile(r"^([A-Z])_(\d+)(?:_([A-Za-z0-9]+))?$")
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
    k = ["file", "label", "nomor", "grup", "lebar", "tinggi", "n_tangan"]
    for t in ("t0", "t1"):
        k += [f"{t}_sisi", f"{t}_skor"]
        k += [f"{t}_{s}{i}" for i in range(21) for s in "xyz"]
        k += [f"{t}_w{s}{i}" for i in range(21) for s in "xyz"]
    return k


def proses(path):
    m = POLA.match(Path(path).stem)
    if not m:
        return None
    label, nomor, grup = m.group(1), int(m.group(2)), m.group(3) or "polos"
    try:
        img = mp.Image.create_from_file(str(path))
    except Exception:
        return {"file": path, "label": label, "nomor": nomor, "grup": grup, "n_tangan": -1}
    hasil = _det.detect(img)
    tangan = []
    for lm, wl, hd in zip(hasil.hand_landmarks, hasil.hand_world_landmarks, hasil.handedness):
        tangan.append((min(p.x for p in lm), lm, wl, hd[0]))
    tangan.sort(key=lambda t: t[0])
    baris = {"file": path, "label": label, "nomor": nomor, "grup": grup,
             "lebar": img.width, "tinggi": img.height, "n_tangan": len(tangan)}
    for j, (_, lm, wl, hd) in enumerate(tangan[:2]):
        t = f"t{j}"
        baris[f"{t}_sisi"] = hd.category_name
        baris[f"{t}_skor"] = round(hd.score, 4)
        for i, p in enumerate(lm):
            baris[f"{t}_x{i}"], baris[f"{t}_y{i}"], baris[f"{t}_z{i}"] = p.x, p.y, p.z
        for i, p in enumerate(wl):
            baris[f"{t}_wx{i}"], baris[f"{t}_wy{i}"], baris[f"{t}_wz{i}"] = p.x, p.y, p.z
    return baris


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("masukan")
    ap.add_argument("keluaran")
    ap.add_argument("--proses", type=int, default=6)
    a = ap.parse_args()
    files = sorted(str(p) for p in Path(a.masukan).rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    print(f"gambar ditemukan: {len(files)}")
    n = gagal = 0
    with open(a.keluaran, "w", newline="") as f, Pool(a.proses, initializer=init) as pool:
        w = csv.DictWriter(f, fieldnames=kolom(), restval="")
        w.writeheader()
        for b in pool.imap_unordered(proses, files, chunksize=16):
            if b is None:
                gagal += 1
                continue
            w.writerow(b)
            n += 1
            if n % 1000 == 0:
                print(f"diproses {n}/{len(files)}", flush=True)
    print(f"selesai: {n} baris, {gagal} nama file tidak sesuai pola")


if __name__ == "__main__":
    sys.exit(main())
