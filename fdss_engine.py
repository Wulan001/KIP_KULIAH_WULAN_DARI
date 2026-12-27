
import json
import math
from pathlib import Path

def load_rules(path="rules_config.json"):
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(
            f"File konfigurasi tidak ditemukan: {path}"
        )

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def triangular(x, a, b, c):
    if x < a or x > c:
        return 0.0

    if x == b:
        return 1.0

    if x < b:
        if b == a:
            return 1.0
        return max(0.0, min(1.0, (x - a) / (b - a)))

    if c == b:
        return 1.0

    return max(0.0, min(1.0, (c - x) / (c - b)))


def trapezoidal(x, a, b, c, d):
    if x < a or x > d:
        return 0.0

    if b <= x <= c:
        return 1.0

    if a <= x < b:
        if b == a:
            return 1.0
        return max(0.0, min(1.0, (x - a) / (b - a)))

    if c < x <= d:
        if d == c:
            return 1.0
        return max(0.0, min(1.0, (d - x) / (d - c)))

    return 0.0


def membership(x, konfigurasi):
    tipe = str(konfigurasi.get("type", "")).lower()
    params = konfigurasi.get("params", [])

    if tipe == "triangle" and len(params) == 3:
        return triangular(float(x), *map(float, params))

    if tipe == "trapezoid" and len(params) == 4:
        return trapezoidal(float(x), *map(float, params))

    raise ValueError(
        f"Konfigurasi membership tidak valid: {konfigurasi}"
    )


def centroid_defuzzifikasi(derajat, rules):
    """
    Defuzzifikasi centroid berdasarkan output_sets Tahap 2.
    Fungsi ini disediakan untuk konsistensi struktur fuzzy.
    Evaluasi resmi pendaftar tetap menggunakan hasil Tahap 4
    yang sudah tersimpan di database.
    """

    fuzzy_engine = rules.get("fuzzy_engine", {})
    output_sets = fuzzy_engine.get("output_sets", {})

    defuzz = rules.get("defuzzification", {})

    minimum = float(defuzz.get("output_min", 0))
    maksimum = float(defuzz.get("output_max", 100))
    resolusi = int(defuzz.get("resolution", 1001))

    if resolusi < 2:
        raise ValueError("Resolusi centroid minimal 2.")

    if maksimum <= minimum:
        raise ValueError("Rentang output fuzzy tidak valid.")

    if not output_sets:
        raise ValueError("output_sets tidak tersedia.")

    hasil_x = []
    hasil_mu = []

    for i in range(resolusi):
        x = minimum + (
            (maksimum - minimum) * i / (resolusi - 1)
        )

        nilai_agregat = 0.0

        for nama, konfigurasi in output_sets.items():
            alpha = float(derajat.get(nama, 0.0))
            alpha = max(0.0, min(1.0, alpha))

            mu = membership(x, konfigurasi)
            nilai = min(alpha, mu)

            nilai_agregat = max(nilai_agregat, nilai)

        hasil_x.append(x)
        hasil_mu.append(nilai_agregat)

    penyebut = sum(hasil_mu)

    if penyebut == 0:
        return 0.0

    pembilang = sum(
        x * mu for x, mu in zip(hasil_x, hasil_mu)
    )

    return float(pembilang / penyebut)


def klasifikasi_indeks(nilai, rules):
    """
    Klasifikasi menggunakan ambang yang disimpan di rules_config.
    Tidak menggantikan proses evaluasi resmi Tahap 4.
    """

    threshold = rules.get("ranking_config", {})

    sangat_layak = float(
        threshold.get("threshold_sangat_layak", 0.75)
    )

    layak = float(
        threshold.get("threshold_layak", 0.55)
    )

    dipertimbangkan = float(
        threshold.get("threshold_dipertimbangkan", 0.40)
    )

    nilai = float(nilai)

    if nilai >= sangat_layak:
        return "SANGAT LAYAK"

    if nilai >= layak:
        return "LAYAK"

    if nilai >= dipertimbangkan:
        return "DIPERTIMBANGKAN"

    return "KURANG LAYAK"
