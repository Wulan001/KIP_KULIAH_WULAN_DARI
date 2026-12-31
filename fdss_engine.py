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


def _fuzzy_mamdani(inputs):
    # Fungsi keanggotaan input: rendah, sedang, tinggi.
    def memberships(x):
        return [
            _trapmf(x, 0.0, 0.0, 0.20, 0.50),
            _trimf(x, 0.20, 0.50, 0.80),
            _trapmf(x, 0.50, 0.80, 1.0, 1.0),
        ]

    # 4 input x 3 himpunan menghasilkan 81 aturan Mamdani.
    levels = list(product(range(3), repeat=4))
    x_out = np.linspace(0.0, 1.0, 1001)
    aggregate = np.zeros_like(x_out)
    mus = [memberships(float(np.clip(v, 0.0, 1.0))) for v in inputs]
    for rule in levels:
        strength = min(mus[i][rule[i]] for i in range(4))
        avg_level = sum(rule) / 4.0
        if avg_level < 0.75:
            consequent = np.array([_trapmf(x, 0.0, 0.0, 0.20, 0.50) for x in x_out])
        elif avg_level < 1.75:
            consequent = np.array([_trimf(x, 0.20, 0.50, 0.80) for x in x_out])
        else:
            consequent = np.array([_trapmf(x, 0.50, 0.80, 1.0, 1.0) for x in x_out])
        aggregate = np.maximum(aggregate, np.minimum(strength, consequent))
    area = float(np.sum(aggregate))
    if area <= 1e-12:
        return 0.0
    return float(np.sum(x_out * aggregate) / area)


def evaluate_applicant(row, cfg):
    """Evaluasi sistem pakar + FDSS 4 dimensi dengan Mamdani 81 aturan."""
    bk = cfg["bobot_khusus"]
    bu = cfg["bobot_prioritas_umum"]
    detail = {}
    errors = []
    veto_reasons = []
    skor_pakar = 0

    # A. Komponen administrasi / bobot khusus.
    aktif = teks_bersih(_pilih(row, "Aktif DTSEN", "aktif_dtsen"))
    if "aktif" in aktif and "tidak" not in aktif:
        p_aktif = int(bk["aktif_dtsen"])
    elif aktif in ("tidak aktif", "nonaktif", "non aktif"):
        p_aktif = 0
    else:
        p_aktif = None
        errors.append("Status Aktif DTSEN belum valid")
    detail["Aktif DTSEN"] = p_aktif if p_aktif is not None else 0

    desil_raw = _pilih(row, "Desil DTSEN", "desil_dtsen")
    desil_num = _angka(desil_raw)
    if desil_num is None or not desil_num.is_integer() or not 1 <= int(desil_num) <= 10:
        p_desil = None
        errors.append("Desil DTSEN harus bernilai 1 sampai 10")
        desil = None
    else:
        desil = int(desil_num)
        p_desil = int(bk["desil"].get(str(desil), 0))
        if desil >= 5:
            veto_reasons.append(f"Desil {desil} termasuk kelompok 5–10 (veto mutlak)")
    detail["Desil DTSEN"] = p_desil if p_desil is not None else 0

    def cek_nomor(value, weight):
        t = teks_bersih(value)
        if t in ("", "-", "0", "nan", "none", "tidak diketahui", "tidak ada"):
            return 0
        return int(weight)

    p_kip = cek_nomor(_pilih(row, "No. KIP", "no_kip"), bk["no_kip"])
    p_kks = cek_nomor(_pilih(row, "No. KKS", "no_kks"), bk["no_kks"])
    detail["No. KIP"] = p_kip
    detail["No. KKS"] = p_kks

    # B. Pemetaan prioritas umum. Tidak ada nilai default jika kategori tak dikenali.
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

    jarak = _angka(_pilih(row,"Jarak Pusat Kota (KM)","Jarak Pusat Kota","jarak_pusat_kota"))
    if jarak is None or not 1 <= jarak <= 60:
        p_jarak = None
        errors.append("Jarak Pusat Kota harus berada pada rentang 1–60 KM")
    else:
        if jarak > 30: tier_jarak = "P1"
        elif jarak > 20: tier_jarak = "P2"
        elif jarak > 10: tier_jarak = "P3"
        elif jarak >= 5: tier_jarak = "P4"
        else: tier_jarak = "P5"
        p_jarak = int(bu[tier_jarak])

    # Skor per dimensi mengikuti susunan kriteria Tahap 4.
    dim1_parts = [p_aktif, p_desil, p_kip, p_kks]
    dim2_parts = [p_pa, p_pi, p_ga, p_gi]
    dim3_parts = [p_rumah, p_listrik, p_tanah, p_bangunan, p_air, p_mck]
    dim4_parts = [p_prestasi, p_tanggungan, p_jarak]
    all_parts = dim1_parts + dim2_parts + dim3_parts + dim4_parts
    valid_all = all(v is not None for v in all_parts)

    # Detail poin yang ditampilkan pada portal dan disimpan sebagai JSON.
    for key, value in {
        "Pekerjaan Ayah":p_pa, "Pekerjaan Ibu":p_pi,
        "Penghasilan Ayah":p_ga, "Penghasilan Ibu":p_gi,
        "Kepemilikan Rumah":p_rumah, "Sumber Listrik":p_listrik,
        "Luas Tanah":p_tanah, "Luas Bangunan":p_bangunan,
        "Sumber Air":p_air, "MCK":p_mck, "Prestasi Siswa":p_prestasi,
        "Jumlah Tanggungan":p_tanggungan, "Jarak Pusat Kota":p_jarak
    }.items():
        detail[key] = value if value is not None else 0

    # Total skor pakar hanya dijumlahkan dari nilai yang valid; nilai invalid ditandai.
    skor_pakar = int(sum(v for v in all_parts if v is not None))
    detail["C1_ADMINISTRASI"] = int(sum(v for v in dim1_parts if v is not None))
    detail["C2_EKONOMI"] = int(sum(v for v in dim2_parts if v is not None))
    detail["C3_RUMAH_SANITASI"] = int(sum(v for v in dim3_parts if v is not None))
    detail["C4_PENDUKUNG"] = int(sum(v for v in dim4_parts if v is not None))

    if veto_reasons:
        return {"Skor_Pakar":skor_pakar,"Indeks_Fuzzy":0.0,"Kategori_Keputusan":"TIDAK MEMENUHI SYARAT",
                "Flag_Gugur":True,"Keterangan":"; ".join(veto_reasons),"Detail_Poin":detail,
                "Skor_Dimensi":{k:detail[k] for k in ["C1_ADMINISTRASI","C2_EKONOMI","C3_RUMAH_SANITASI","C4_PENDUKUNG"]}}

    if not valid_all:
        return {"Skor_Pakar":skor_pakar,"Indeks_Fuzzy":0.0,"Kategori_Keputusan":"DATA BELUM VALID",
                "Flag_Gugur":True,"Keterangan":"; ".join(errors),"Detail_Poin":detail,
                "Skor_Dimensi":{k:detail[k] for k in ["C1_ADMINISTRASI","C2_EKONOMI","C3_RUMAH_SANITASI","C4_PENDUKUNG"]}}

    # Dynamic Min-Max Normalization berdasarkan konfigurasi aktif.
    normalisasi_cfg = cfg.get("normalisasi_skor", {})
    if normalisasi_cfg.get("aktif", True):
        bk = cfg["bobot_khusus"]
        bu = cfg["bobot_prioritas_umum"]

        p1_p5 = [float(bu[f"P{i}"]) for i in range(1, 6)]
        p1_p6 = [float(bu[f"P{i}"]) for i in range(1, 7)]

        bounds = [
            (
                min(0, bk["aktif_dtsen"]) + min(bk["desil"].values())
                + min(0, bk["no_kip"]) + min(0, bk["no_kks"]),
                max(0, bk["aktif_dtsen"]) + max(bk["desil"].values())
                + max(0, bk["no_kip"]) + max(0, bk["no_kks"])
            ),
            (4 * min(p1_p5), 4 * max(p1_p5)),
            (6 * min(p1_p5), 6 * max(p1_p5)),
            (
                2 * min(p1_p6) + min(p1_p5),
                2 * max(p1_p6) + max(p1_p5)
            )
        ]
    else:
        raise ValueError("Dynamic Min-Max Normalization tidak aktif.")

    raw_dims = [
        sum(dim1_parts),
        sum(dim2_parts),
        sum(dim3_parts),
        sum(dim4_parts)
    ]

    normalized = []
    for v, (lo, hi) in zip(raw_dims, bounds):
        if hi <= lo:
            raise ValueError("Batas normalisasi tidak valid.")
        nilai = (float(v) - float(lo)) / (float(hi) - float(lo))
        if normalisasi_cfg.get("gunakan_clip", True):
            nilai = float(np.clip(nilai, 0.0, 1.0))
        normalized.append(nilai)

    indeks = _fuzzy_mamdani(normalized)

    fm = cfg.get("fuzzy_membership", {})
    ambang = fm.get("ambang_kategori", {})

    batas_d = float(ambang.get("dipertimbangkan_min", 0.40))
    batas_l = float(ambang.get("layak_min", 0.55))
    batas_sl = float(ambang.get("sangat_layak_min", 0.75))

    if not (0.0 <= batas_d < batas_l < batas_sl <= 1.0):
        raise ValueError("Ambang kategori fuzzy tidak valid.")
    if indeks >= batas_sl: kategori = "SANGAT LAYAK"
    elif indeks >= batas_l: kategori = "LAYAK"
    elif indeks >= batas_d: kategori = "DIPERTIMBANGKAN"
    else: kategori = "KURANG LAYAK"

    return {"Skor_Pakar":skor_pakar,"Indeks_Fuzzy":round(float(indeks),6),"Kategori_Keputusan":kategori,
            "Flag_Gugur":False,"Keterangan":"Memenuhi Syarat Administratif",
            "Detail_Poin":detail,
            "Skor_Dimensi":{k:round(v,4) for k,v in zip(["C1_ADMINISTRASI","C2_EKONOMI","C3_RUMAH_SANITASI","C4_PENDUKUNG"],normalized)}}
