"""Lembar contoh abjad BISINDO dari foto dataset, untuk orang yang belum tahu isyaratnya.

Per huruf dipilih satu foto yang labelnya ditebak benar oleh model demo dengan peluang >= 0,9,
jumlah tangannya sama dengan yang paling umum untuk huruf itu, dan tangannya paling besar di gambar.
Foto dipotong di sekitar tangan dan dicerminkan, supaya tampil seperti layar demo (tampilan cermin).

    PYTHONPATH=scripts .venv/bin/python scripts/kartu_contoh.py media/contoh_abjad.jpg
"""
import sys

import joblib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from fitur import matriks, muat

BERGERAK = {"J", "R"}
LATAR, TEKS, REDUP = "#08080a", "#f3f1ea", "#9a988f"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_TEBAL = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
KOLOM, SEL, FOTO, LABEL = 4, 270, 250, 56


def kotak_tangan(r):
    xs, ys = [], []
    for t in ("t0", "t1"):
        if not np.isnan(r[f"{t}_x0"]):
            xs += [r[f"{t}_x{i}"] * r["lebar"] for i in range(21)]
            ys += [r[f"{t}_y{i}"] * r["tinggi"] for i in range(21)]
    return min(xs), min(ys), max(xs), max(ys)


def ukuran_satu(r):
    """Sisi kotak tangan terbesar saja (bukan gabungan dua tangan)."""
    s = 0
    for t in ("t0", "t1"):
        if not np.isnan(r[f"{t}_x0"]):
            xs = [r[f"{t}_x{i}"] * r["lebar"] for i in range(21)]
            ys = [r[f"{t}_y{i}"] * r["tinggi"] for i in range(21)]
            s = max(s, max(xs) - min(xs), max(ys) - min(ys))
    return s


def tajam(r):
    """Varians Laplacian di area tangan: makin besar, makin tidak buram."""
    x0, y0, x1, y1 = (int(v) for v in kotak_tangan(r))
    abu = np.asarray(Image.open(r["file"]).convert("L").crop((x0, y0, x1, y1)), dtype=float)
    if abu.shape[0] < 3 or abu.shape[1] < 3:
        return 0.0
    lap = abu[1:-1, :-2] + abu[1:-1, 2:] + abu[:-2, 1:-1] + abu[2:, 1:-1] - 4 * abu[1:-1, 1:-1]
    return float(lap.var())


def pilih(d, peluang, kelas):
    """Foto yang yakin benar, tangan cukup besar tapi tidak terlalu dekat, utuh di dalam bingkai, lalu yang paling tajam."""
    hasil = {}
    for huruf in sorted(d["label"].unique()):
        m = (d["label"] == huruf).to_numpy()
        modus = d.loc[m, "n_tangan"].mode().iloc[0]
        i_kelas = list(kelas).index(huruf)
        ok = m & (peluang.argmax(1) == i_kelas) & (peluang[:, i_kelas] >= 0.95) & (d["n_tangan"] == modus).to_numpy()
        calon = d[ok].copy()
        if calon.empty:
            continue
        kotak = calon.apply(kotak_tangan, axis=1, result_type="expand")
        calon["satu"] = calon.apply(ukuran_satu, axis=1)
        calon["gabung"] = np.maximum(kotak[2] - kotak[0], kotak[3] - kotak[1])
        bawah, atas = calon["satu"].quantile([0.4, 0.9])
        utuh = (kotak[0] > 10) & (kotak[1] > 10) & (kotak[2] < calon["lebar"] - 10) & (kotak[3] < calon["tinggi"] - 10)
        rapat = calon["gabung"] <= 2.5 * calon["satu"]
        saring = calon[calon["satu"].between(bawah, atas) & utuh & rapat]
        if saring.empty:
            saring = calon
        j = saring.apply(tajam, axis=1).idxmax()  # indeks d sudah 0..n-1, jadi sama dengan baris di peluang
        hasil[huruf] = (d.loc[j], float(peluang[j, i_kelas]))
    return hasil


def potong(r):
    """Potongan persegi di sekitar tangan; jendela digeser (bukan dipotong) di tepi supaya tidak gepeng."""
    img = Image.open(r["file"]).convert("RGB")  # kolom file sudah berisi jalur lengkap
    x0, y0, x1, y1 = kotak_tangan(r)
    sisi = min(max(x1 - x0, y1 - y0) * 1.5, img.width, img.height)
    kiri = min(max(0, (x0 + x1) / 2 - sisi / 2), img.width - sisi)
    atas = min(max(0, (y0 + y1) / 2 - sisi / 2), img.height - sisi)
    kotak = (int(kiri), int(atas), int(kiri + sisi), int(atas + sisi))
    return ImageOps.mirror(img.crop(kotak)).resize((FOTO, FOTO), Image.LANCZOS)


def main():
    keluar = sys.argv[1] if len(sys.argv) > 1 else "media/contoh_abjad.jpg"
    d = muat()
    d = d[d["n_tangan"] > 0].reset_index(drop=True)
    clf = joblib.load("models/web_ringan.joblib")
    peluang = clf.predict_proba(matriks(d, versi=2))
    terpilih = pilih(d, peluang, clf.classes_)

    judul = ["Contoh abjad BISINDO", "Gambar sudah dicerminkan. Buat layar demo terlihat sama seperti gambar ini."]
    kaki = ["Foto: Arya Raden dan Muhammad Asshafi, BISINDO DATASET (Mendeley Data),",
            "doi:10.17632/4xnkvr88tk.1, CC BY 4.0. Dipotong di sekitar tangan dan dicerminkan.",
            "J dan R aslinya huruf bergerak, foto hanya menangkap satu saat."]
    baris = -(-26 // KOLOM)
    tinggi_judul, tinggi_kaki = 120, 110
    lebar = KOLOM * SEL + 20
    kanvas = Image.new("RGB", (lebar, tinggi_judul + baris * (FOTO + LABEL + 14) + tinggi_kaki), LATAR)
    g = ImageDraw.Draw(kanvas)
    f_judul, f_teks, f_huruf, f_kecil = (ImageFont.truetype(FONT_TEBAL, 40), ImageFont.truetype(FONT, 21),
                                         ImageFont.truetype(FONT_TEBAL, 36), ImageFont.truetype(FONT, 19))
    g.text((20, 22), judul[0], font=f_judul, fill=TEKS)
    g.text((20, 78), judul[1], font=f_teks, fill=REDUP)
    for n, huruf in enumerate(sorted(terpilih)):
        r, p = terpilih[huruf]
        x = 20 + (n % KOLOM) * SEL
        y = tinggi_judul + (n // KOLOM) * (FOTO + LABEL + 14)
        kanvas.paste(potong(r), (x, y))
        g.text((x, y + FOTO + 8), huruf, font=f_huruf, fill=TEKS)
        if huruf in BERGERAK:
            g.text((x + 40, y + FOTO + 20), "bergerak", font=f_kecil, fill=REDUP)
        print(f"{huruf}: {r['file'].rsplit('/', 1)[-1]} ({int(r['n_tangan'])} tangan, peluang {p:.2f})")
    y = kanvas.height - tinggi_kaki + 10
    for i, t in enumerate(kaki):
        g.text((20, y + i * 28), t, font=f_kecil, fill=REDUP)
    kanvas.save(keluar, quality=88, optimize=True)  # quality hanya dipakai untuk .jpg
    print(f"tersimpan: {keluar} {kanvas.size}, huruf: {len(terpilih)}")


if __name__ == "__main__":
    main()
