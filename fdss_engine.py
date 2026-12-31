import re
import json
import numpy as np
from itertools import product
from datetime import datetime


def load_rules(config_path="rules_config.json"):
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def teks_bersih(value):
    if value is None:
        return ""
    t = str(value).strip().lower()
    t = t.replace("–", "-").replace("—", "-").replace("m²", "m2")
    t = re.sub(r"\s+", " ", t)
    return t


def _pilih(row, *keys, default=""):
    for key in keys:
        try:
            value = row.get(key, None)
        except AttributeError:
            value = None
        if value is not None and str(value).strip().lower() not in ("", "nan", "none"):
            return value
    return default


def _peta(teks, mapping):
    t = teks_bersih(teks)
    for k, v in mapping.items():
        if t == teks_bersih(k):
            return v
    return None


def _angka(value):
    m = re.search(r"\d+(?:[.,]\d+)?", str(value))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", "."))
    except Exception:
        return None


def _trapmf(x, a, b, c, d):
    if x <= a or x >= d:
        if x == a and a == b: return 1.0
        if x == d and c == d: return 1.0
        return 0.0
    if b <= x <= c: return 1.0
    if a < x < b: return (x-a)/(b-a) if b != a else 1.0
    if c < x < d: return (d-x)/(d-c) if d != c else 1.0
    return 0.0


def _trimf(x, a, b, c):
    if x == b: return 1.0
    if x <= a or x >= c: return 0.0
    if x < b: return (x-a)/(b-a) if b != a else 1.0
    return (c-x)/(c-b) if c != b else 1.0



def _fuzzy_mamdani(inputs, cfg):
    """
    Inferensi Fuzzy Mamdani menggunakan konfigurasi
    rules_config.json, 81 aturan, dan defuzzifikasi centroid.
    """

    fm = cfg["fuzzy_membership"]
    parameter = fm["parameter_kurva"]

    # Fungsi keanggotaan membaca parameter dari JSON.
    def memberships(x):
        hasil = []

        for nama in ["rendah", "sedang", "tinggi"]:
            metode = parameter[nama]["metode"]
            p = parameter[nama]["parameter"]

            if metode == "trapmf":
                nilai = _trapmf(x, *p)
            elif metode == "trimf":
                nilai = _trimf(x, *p)
            else:
                raise ValueError(
                    f"Metode fuzzy tidak dikenal: {metode}"
                )

            hasil.append(nilai)

        return hasil

    # Rentang output dibaca dari konfigurasi.
    x_min = float(fm["rentang_output_min"])
    x_max = float(fm["rentang_output_max"])

    x_out = np.linspace(x_min, x_max, 1001)
    aggregate = np.zeros_like(x_out)

    # Fuzzifikasi empat dimensi input.
    mus = [
        memberships(float(np.clip(v, 0.0, 1.0)))
        for v in inputs
    ]

    # Fungsi keanggotaan output.
    output_memberships = {}

    for indeks, nama in enumerate(
        ["rendah", "sedang", "tinggi"]
    ):
        metode = parameter[nama]["metode"]
        p = parameter[nama]["parameter"]

        if metode == "trapmf":
            output_memberships[indeks] = np.array([
                _trapmf(x, *p) for x in x_out
            ])
        elif metode == "trimf":
            output_memberships[indeks] = np.array([
                _trimf(x, *p) for x in x_out
            ])
        else:
            raise ValueError(
                f"Metode output tidak dikenal: {metode}"
            )

    # 4 dimensi x 3 himpunan = 81 aturan.
    levels = list(product(range(3), repeat=4))

    for rule in levels:

        # Operator AND menggunakan minimum.
        strength = min(
            mus[i][rule[i]]
            for i in range(4)
        )

        # Penentuan konsekuen mengikuti Tahap 4.
        avg_level = sum(rule) / 4.0

        if avg_level < 0.75:
            consequent = 0
        elif avg_level < 1.75:
            consequent = 1
        else:
            consequent = 2

        # Implikasi MIN dan agregasi MAX.
        aggregate = np.maximum(
            aggregate,
            np.minimum(
                strength,
                output_memberships[consequent]
            )
        )

    # Defuzzifikasi menggunakan metode centroid.
    area = float(np.sum(aggregate))

    if area <= 1e-12:
        return 0.0

    return float(
        np.sum(x_out * aggregate) / area
    )



def _skor_jarak(value, cfg):
    """Terapkan aturan jarak persis dari rules_config.json Tahap 2."""
    jarak = _angka(value)
    aturan_cfg = cfg["kriteria_jarak"]
    minimum = float(aturan_cfg["nilai_minimum"])
    maksimum = float(aturan_cfg["nilai_maksimum"])
    if jarak is None or not minimum <= jarak <= maksimum:
        return None

    for kode, aturan in aturan_cfg["aturan"].items():
        batas_min = float(aturan["min"])
        batas_max = float(aturan["max"])
        min_eksklusif = bool(aturan.get("min_eksklusif", False))
        max_eksklusif = bool(aturan.get("max_eksklusif", False))
        lolos_min = jarak > batas_min if min_eksklusif else jarak >= batas_min
        lolos_max = jarak < batas_max if max_eksklusif else jarak <= batas_max
        if lolos_min and lolos_max:
            return int(aturan["skor"])
    return None


def evaluate_applicant(row, cfg):
    """Evaluasi 15 kriteria dan FDSS Mamdani yang mengikuti Tahap 4."""
    bk = cfg["bobot_khusus"]
    bu = cfg["bobot_prioritas_umum"]
    veto_cfg = cfg.get("aturan_veto", {})
    detail = {}
    errors = []
    veto_reasons = []

    # C1: administrasi dan status ekonomi.
    aktif = teks_bersih(_pilih(row, "Aktif DTSEN", "aktif_dtsen"))
    if aktif == "aktif":
        p_aktif = int(bk["aktif_dtsen"])
    elif aktif in ("tidak aktif", "nonaktif", "non aktif"):
        p_aktif = 0
    else:
        p_aktif = None
        errors.append("Status Aktif DTSEN belum valid")

    desil_raw = _pilih(row, "Desil DTSEN", "desil_dtsen")
    desil_num = _angka(desil_raw)
    if desil_num is None or not desil_num.is_integer() or not 1 <= int(desil_num) <= 10:
        p_desil = None
        desil = None
        errors.append("Desil DTSEN harus bernilai 1 sampai 10")
    else:
        desil = int(desil_num)
        p_desil = int(bk["desil"].get(str(desil), 0))
        if veto_cfg.get("aktif", True) and desil in [int(x) for x in veto_cfg.get("desil_gugur", [])]:
            veto_reasons.append(
                f"Desil {desil} termasuk kelompok Desil yang terkena aturan veto"
            )

    def cek_nomor(value, weight, label):
        t = teks_bersih(value)
        if t == "-":
            return 0
        if t in ("", "nan", "none", "null", "tidak diketahui"):
            errors.append(f"{label} belum tersedia atau perlu validasi")
            return None
        return int(weight)

    p_kip = cek_nomor(_pilih(row, "No. KIP", "no_kip"), bk["no_kip"], "Nomor KIP")
    p_kks = cek_nomor(_pilih(row, "No. KKS", "no_kks"), bk["no_kks"], "Nomor KKS")

    # Pemetaan skor prioritas umum mengikuti tabel Tahap 4.
    pekerjaan_map = {
        "belum / tidak bekerja":"P1", "ibu rumah tangga":"P1",
        "buruh harian lepas":"P2", "pembantu rumah tangga":"P2",
        "tukang batu":"P3", "tukang kayu":"P3", "mekanik":"P3",
        "sopir":"P3", "tukang jahit":"P3", "penata rias":"P3",
        "buruh tani / perkebunan":"P4", "petani / pekebun":"P4", "pedagang":"P4",
        "guru":"P5", "bidan":"P5", "karyawan honorer":"P5",
        "karyawan swasta":"P5", "pensiunan":"P5"
    }
    penghasilan_map = {
        "tidak berpenghasilan":"P1",
        "< rp 1.000.000 / bulan":"P2",
        "rp 1.000.000 - rp 2.500.000 / bulan":"P3",
        "rp 2.500.001 - rp 4.000.000 / bulan":"P4",
        "> rp 4.000.000 / bulan":"P5"
    }
    rumah_map = {"bebas sewa / menumpang":"P1", "kontrak / sewa":"P2", "rumah dinas":"P3", "milik sendiri":"P5"}
    listrik_map = {"tidak ada listrik":"P1", "menumpang (sambungan dari pihak lain)":"P2", "genset / mandiri":"P3", "pln":"P5"}
    tanah_map = {
        "tidak memiliki tanah (0 m2)":"P1", "sangat sempit / padat (< 50 m2)":"P2",
        "sederhana / standar subsidi (50-100 m2)":"P3", "menengah luas (101-200 m2)":"P4",
        "sangat luas (> 200 m2)":"P5"
    }
    bangunan_map = {
        "sangat sempit / hunian darurat (< 21 m2)":"P1", "kecil / standar mbr (21 - 36 m2)":"P2",
        "sederhana menengah (37-60 m2)":"P3", "menengah luas (61-100 m2)":"P4", "besar (> 100 m2)":"P5"
    }
    air_map = {
        "sungai / danau / waduk":"P1", "air hujan":"P1", "mata air":"P2",
        "sumur gali terlindung":"P2", "sumur bor / pompa listrik":"P3", "leding / pdam":"P5"
    }
    mck_map = {"berbagi pakai":"P1", "kepemilikan sendiri diluar":"P2", "kepemilikan sendiri didalam":"P5"}
    prestasi_map = {"tingkat nasional":"P1", "tingkat provinsi":"P2", "tingkat kabupaten/kota":"P3", "tingkat sekolah":"P4", "tidak ada prestasi":"P6"}

    def skor_map(label, value, mapping):
        p = _peta(value, mapping)
        if p is None:
            errors.append(f"{label} tidak cocok dengan kategori aturan")
            return None
        return int(bu[p])

    p_pa = skor_map("Pekerjaan Ayah", _pilih(row,"Pekerjaan Ayah","pekerjaan_ayah"), pekerjaan_map)
    p_pi = skor_map("Pekerjaan Ibu", _pilih(row,"Pekerjaan Ibu","pekerjaan_ibu"), pekerjaan_map)
    p_ga = skor_map("Penghasilan Ayah", _pilih(row,"Penghasilan Ayah","penghasilan_ayah"), penghasilan_map)
    p_gi = skor_map("Penghasilan Ibu", _pilih(row,"Penghasilan Ibu","penghasilan_ibu"), penghasilan_map)
    p_rumah = skor_map("Kepemilikan Rumah", _pilih(row,"Kepemilikan Rumah","kepemilikan_rumah"), rumah_map)
    p_listrik = skor_map("Sumber Listrik", _pilih(row,"Sumber Listrik","sumber_listrik"), listrik_map)
    p_tanah = skor_map("Luas Tanah", _pilih(row,"Luas Tanah","luas_tanah"), tanah_map)
    p_bangunan = skor_map("Luas Bangunan", _pilih(row,"Luas Bangunan","Sumber Bangunan","luas_bangunan"), bangunan_map)
    p_air = skor_map("Sumber Air", _pilih(row,"Sumber Air","sumber_air"), air_map)
    p_mck = skor_map("MCK", _pilih(row,"MCK","mck"), mck_map)
    p_prestasi = skor_map("Prestasi Siswa", _pilih(row,"Prestasi Siswa","prestasi_siswa"), prestasi_map)

    tanggungan = _angka(_pilih(row,"Jumlah Tanggungan","jumlah_tanggungan"))
    if tanggungan is None or not tanggungan.is_integer() or tanggungan < 1:
        p_tanggungan = None
        errors.append("Jumlah Tanggungan harus berupa bilangan bulat minimal 1")
    else:
        n = int(tanggungan)
        tier = "P1" if n >= 6 else {1:"P6",2:"P5",3:"P4",4:"P3",5:"P2"}[n]
        p_tanggungan = int(bu[tier])

    jarak_raw = _pilih(row, "Jarak Pusat Kota (KM)", "Jarak Pusat Kota", "jarak_pusat_kota_km", "jarak_pusat_kota")
    jarak = _angka(jarak_raw)
    jarak_cfg = cfg["kriteria_jarak"]
    if jarak is None or not float(jarak_cfg["nilai_minimum"]) <= jarak <= float(jarak_cfg["nilai_maksimum"]):
        p_jarak = None
        errors.append("Jarak Pusat Kota harus berada pada rentang konfigurasi 1–60 KM")
    else:
        p_jarak = _skor_jarak(jarak, cfg)
        if p_jarak is None:
            errors.append("Jarak Pusat Kota tidak cocok dengan aturan skor pada konfigurasi")

    dim1_parts = [p_aktif, p_desil, p_kip, p_kks]
    dim2_parts = [p_pa, p_pi, p_ga, p_gi]
    dim3_parts = [p_rumah, p_listrik, p_tanah, p_bangunan, p_air, p_mck]
    dim4_parts = [p_prestasi, p_tanggungan, p_jarak]
    all_parts = dim1_parts + dim2_parts + dim3_parts + dim4_parts
    valid_all = all(v is not None for v in all_parts)

    detail = {
        "Aktif DTSEN": p_aktif if p_aktif is not None else 0,
        "Desil DTSEN": p_desil if p_desil is not None else 0,
        "No. KIP": p_kip if p_kip is not None else 0,
        "No. KKS": p_kks if p_kks is not None else 0,
        "Pekerjaan Ayah": p_pa if p_pa is not None else 0,
        "Pekerjaan Ibu": p_pi if p_pi is not None else 0,
        "Penghasilan Ayah": p_ga if p_ga is not None else 0,
        "Penghasilan Ibu": p_gi if p_gi is not None else 0,
        "Kepemilikan Rumah": p_rumah if p_rumah is not None else 0,
        "Sumber Listrik": p_listrik if p_listrik is not None else 0,
        "Luas Tanah": p_tanah if p_tanah is not None else 0,
        "Luas Bangunan": p_bangunan if p_bangunan is not None else 0,
        "Sumber Air": p_air if p_air is not None else 0,
        "MCK": p_mck if p_mck is not None else 0,
        "Prestasi Siswa": p_prestasi if p_prestasi is not None else 0,
        "Jumlah Tanggungan": p_tanggungan if p_tanggungan is not None else 0,
        "Jarak Pusat Kota": p_jarak if p_jarak is not None else 0
    }
    for nama, parts in zip(
        ["C1_ADMINISTRASI", "C2_EKONOMI", "C3_RUMAH_SANITASI", "C4_PENDUKUNG"],
        [dim1_parts, dim2_parts, dim3_parts, dim4_parts]
    ):
        detail[nama] = int(sum(v for v in parts if v is not None))

    skor_pakar = int(sum(v for v in all_parts if v is not None))
    flag_gugur = bool(veto_reasons)
    flag_validasi = bool(errors)

    if flag_gugur:
        return {
            "Skor_Pakar": skor_pakar,
            "Indeks_Fuzzy": 0.0,
            "Kategori_Keputusan": veto_cfg.get("status_gugur", "GUGUR ADMINISTRATIF"),
            "Flag_Gugur": True,
            "Flag_Validasi_Data": flag_validasi,
            "Keterangan": "; ".join(veto_reasons),
            "Detail_Poin": detail,
            "Skor_Dimensi": {k: detail[k] for k in ["C1_ADMINISTRASI", "C2_EKONOMI", "C3_RUMAH_SANITASI", "C4_PENDUKUNG"]}
        }

    if not valid_all:
        return {
            "Skor_Pakar": skor_pakar,
            "Indeks_Fuzzy": 0.0,
            "Kategori_Keputusan": "PERLU VALIDASI DATA",
            "Flag_Gugur": False,
            "Flag_Validasi_Data": True,
            "Keterangan": "; ".join(errors),
            "Detail_Poin": detail,
            "Skor_Dimensi": {k: detail[k] for k in ["C1_ADMINISTRASI", "C2_EKONOMI", "C3_RUMAH_SANITASI", "C4_PENDUKUNG"]}
        }

    # Batas dinamis identik dengan rentang skor pemetaan Tahap 4.
    def rentang_mapping(mapping):
        nilai = [int(bu[tier]) for tier in set(mapping.values())]
        return min(nilai), max(nilai)

    c1_min = min(int(v) for v in bk["desil"].values())
    c1_max = int(bk["aktif_dtsen"]) + max(int(v) for v in bk["desil"].values()) + int(bk["no_kip"]) + int(bk["no_kks"])
    job_min, job_max = rentang_mapping(pekerjaan_map)
    income_min, income_max = rentang_mapping(penghasilan_map)
    c2_min, c2_max = (2 * job_min) + (2 * income_min), (2 * job_max) + (2 * income_max)
    mapping_c3 = [rumah_map, listrik_map, tanah_map, bangunan_map, air_map, mck_map]
    c3_min = sum(rentang_mapping(m)[0] for m in mapping_c3)
    c3_max = sum(rentang_mapping(m)[1] for m in mapping_c3)
    prestasi_min, prestasi_max = rentang_mapping(prestasi_map)
    tanggungan_scores = [int(bu[f"P{i}"]) for i in range(1, 7)]
    jarak_scores = [int(v["skor"]) for v in jarak_cfg["aturan"].values()]
    c4_min = prestasi_min + min(tanggungan_scores) + min(jarak_scores)
    c4_max = prestasi_max + max(tanggungan_scores) + max(jarak_scores)

    raw_dims = [sum(dim1_parts), sum(dim2_parts), sum(dim3_parts), sum(dim4_parts)]
    bounds = [(c1_min,c1_max),(c2_min,c2_max),(c3_min,c3_max),(c4_min,c4_max)]
    normalized = []
    for value, (minimum, maksimum) in zip(raw_dims, bounds):
        if maksimum <= minimum:
            raise ValueError("Rentang normalisasi tidak valid.")
        normalized.append(float(np.clip((value-minimum)/(maksimum-minimum), 0.0, 1.0)))

    indeks = _fuzzy_mamdani(normalized, cfg)
    ambang = cfg["fuzzy_membership"]["ambang_kategori"]
    if indeks >= float(ambang["sangat_layak_min"]):
        kategori = "SANGAT LAYAK"
    elif indeks >= float(ambang["layak_min"]):
        kategori = "LAYAK"
    elif indeks >= float(ambang["dipertimbangkan_min"]):
        kategori = "DIPERTIMBANGKAN"
    else:
        kategori = "KURANG LAYAK"

    return {
        "Skor_Pakar": skor_pakar,
        "Indeks_Fuzzy": round(float(indeks), 6),
        "Kategori_Keputusan": kategori,
        "Flag_Gugur": False,
        "Flag_Validasi_Data": False,
        "Keterangan": "Memenuhi Syarat Administratif",
        "Detail_Poin": detail,
        "Skor_Dimensi": {k: round(v, 6) for k,v in zip(["C1_ADMINISTRASI","C2_EKONOMI","C3_RUMAH_SANITASI","C4_PENDUKUNG"], normalized)}
    }
