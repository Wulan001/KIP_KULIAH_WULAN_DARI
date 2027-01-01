import os
import io
import json
import time
import sqlite3
import hashlib
import hmac
import shutil
from datetime import datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from fdss_engine import load_rules, evaluate_applicant

# ==============================================================================
# KONFIGURASI HALAMAN & GAYA ANTARMUKA PROFESIONAL
# ==============================================================================
st.set_page_config(
    page_title="SPK KIP Kuliah - Universitas Lembah Dempo",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif; }

    :root {
        --navy: #0B192C;
        --navy-mid: #12385A;
        --teal: #087E8B;
        --teal-light: #16A6A3;
        --gold: #F5B21B;
        --gold-light: #FFD76A;
        --purple: #7256C8;
        --ink: #14243A;
    }

    /* Latar utama tetap terang agar data mudah dibaca. */
    .stApp {
        background: linear-gradient(145deg, #F8FAFC 0%, #F4F8FB 55%, #F7F5FC 100%);
        color: var(--ink);
    }

    /* Sidebar: navy-teal dengan aksen emas. */
    [data-testid="stSidebar"] {
        background: linear-gradient(155deg, #0B192C 0%, #103B5C 52%, #087E8B 100%);
        border-right: 3px solid var(--gold);
    }
    [data-testid="stSidebar"] > div {
        background: transparent;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span {
        color: #F8FAFC;
    }
    [data-testid="stSidebar"] hr {
        border-color: rgba(255, 215, 106, 0.48);
    }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        border-radius: 10px;
        padding: 7px 9px;
        transition: background 0.2s ease;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: rgba(255, 215, 106, 0.13);
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background: rgba(245, 178, 27, 0.19);
        border-left: 3px solid var(--gold);
    }

    /* Banner utama: navy, turquoise, dan garis emas lebih menonjol. */
    .hero-header {
        background: linear-gradient(118deg, #0B192C 0%, #12385A 48%, #087E8B 100%);
        padding: 2rem 2.5rem;
        border-radius: 18px;
        color: #FFFFFF;
        margin-bottom: 1.5rem;
        border-left: 7px solid var(--gold);
        border-bottom: 3px solid var(--gold);
        box-shadow: 0 14px 30px rgba(11, 25, 44, 0.19);
        position: relative;
        overflow: hidden;
    }
    .hero-header h1 {
        font-size: 1.8rem;
        font-weight: 800;
        margin: 0 0 0.4rem 0;
        color: #FFFFFF;
    }
    .hero-header p { font-size: 0.96rem; color: #E2E8F0; margin: 0; }

    .realtime-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(8, 126, 139, 0.28);
        border: 1px solid #35D0C2;
        color: #B9FFF0;
        padding: 5px 13px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        margin-bottom: 0.75rem;
    }

    /* Kartu statistik: garis emas dan bayangan lembut. */
    .kpi-card {
        background: linear-gradient(155deg, #FFFFFF 0%, #FFFCF4 100%);
        padding: 1.2rem;
        border-radius: 14px;
        border: 1px solid #E7D7A8;
        border-top: 4px solid var(--gold);
        box-shadow: 0 6px 16px rgba(11, 25, 44, 0.06);
        text-align: center;
    }
    .kpi-card span {
        font-size: 0.8rem;
        font-weight: 700;
        color: #52647A;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .kpi-card h2 {
        font-size: 1.85rem;
        font-weight: 800;
        margin: 0.25rem 0 0 0;
        color: var(--navy);
    }

    .role-badge {
        display: inline-block;
        padding: 0.3rem 0.85rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 800;
        text-transform: uppercase;
        background: linear-gradient(100deg, #F5B21B, #FFD76A) !important;
        color: #17263B !important;
        box-shadow: 0 3px 10px rgba(245, 178, 27, 0.24);
    }

    /* Tombol utama memakai emas; tombol tetap menjalankan aksi semula. */
    .stButton > button,
    .stFormSubmitButton > button {
        background: linear-gradient(110deg, #E9A90D 0%, #FFD76A 100%);
        color: #14243A !important;
        border: 1px solid #D99A08;
        border-radius: 10px;
        font-weight: 750;
        box-shadow: 0 4px 11px rgba(190, 135, 10, 0.16);
        transition: all 0.2s ease;
    }
    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        background: linear-gradient(110deg, #FFD76A 0%, #F5B21B 100%);
        color: #0B192C !important;
        border-color: #B98205;
        transform: translateY(-1px);
    }

    /* Tab, input, expander, dan tabel diberi aksen warna yang senada. */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid #E8D8AE;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        color: #9A6900;
        border-bottom-color: var(--gold);
    }
    .stTabs [data-baseweb="tab-highlight"] {
        background-color: var(--gold);
    }
    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within,
    div[data-baseweb="textarea"] > div:focus-within {
        border-color: var(--gold) !important;
        box-shadow: 0 0 0 1px var(--gold) !important;
    }
    [data-testid="stExpander"] {
        border: 1px solid #E7D7A8;
        border-radius: 12px;
        background: rgba(255, 255, 255, 0.82);
    }
    [data-testid="stDataFrame"] {
        border: 1px solid #DCE6EE;
        border-radius: 10px;
        overflow: hidden;
    }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #FFFFFF, #F7FAFC);
        border: 1px solid #E2E8F0;
        border-bottom: 3px solid var(--gold);
        border-radius: 12px;
        padding: 12px;
    }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# DATABASE RELASIONAL REAL-TIME (5 TABEL + WAL MODE)
# ==============================================================================
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_kip_persisten.db") if "__file__" in globals() else os.path.abspath("data_kip_persisten.db")

def hash_pwd(pwd):
    # Hash baru untuk akun yang dibuat melalui aplikasi.
    return hashlib.sha256(pwd.encode("utf-8")).hexdigest()

def verifikasi_password(password, password_tersimpan):
    # Kompatibel dengan hash PBKDF2-SHA256 dari Tahap 5 dan SHA256 lama Tahap 7.
    if not password_tersimpan:
        return False
    if "$" in password_tersimpan:
        try:
            salt, hash_asli = password_tersimpan.split("$", 1)
            kandidat = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                bytes.fromhex(salt),
                200000
            ).hex()
            return hmac.compare_digest(kandidat, hash_asli)
        except (ValueError, TypeError):
            return False
    return hmac.compare_digest(hash_pwd(password), password_tersimpan)

def get_db_connection():
    conn = sqlite3.connect(DB_FILE, timeout=30, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn

def init_database():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            nama_lengkap TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'operator', 'pendaftar')),
            no_pendaftaran TEXT,
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS calon_pendaftar (
            no_pendaftaran TEXT PRIMARY KEY,
            nik TEXT,
            nama_siswa TEXT NOT NULL,
            asal_sekolah TEXT,
            prodi TEXT,
            prodi_2 TEXT,
            aktif_dtsen TEXT,
            desil_dtsen TEXT,
            no_kip TEXT,
            no_kks TEXT,
            pekerjaan_ayah TEXT,
            pekerjaan_ibu TEXT,
            penghasilan_ayah TEXT,
            penghasilan_ibu TEXT,
            kepemilikan_rumah TEXT,
            sumber_listrik TEXT,
            luas_tanah TEXT,
            luas_bangunan TEXT,
            sumber_air TEXT,
            mck TEXT,
            prestasi_siswa TEXT,
            jumlah_tanggungan TEXT,
            jarak_pusat_kota_km REAL,
            jalur_seleksi TEXT DEFAULT 'Reguler KIP',
            status_verifikasi TEXT DEFAULT 'Menunggu Verifikasi',
            catatan_operator TEXT DEFAULT '',
            updated_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS hasil_evaluasi_fdss (
            eval_id INTEGER PRIMARY KEY AUTOINCREMENT,
            no_pendaftaran TEXT UNIQUE,
            skor_pakar REAL,
            indeks_fuzzy REAL,
            kategori_keputusan TEXT,
            flag_gugur INTEGER DEFAULT 0,
            flag_validasi_data INTEGER DEFAULT 0,
            peringkat_fdss INTEGER,
            keterangan TEXT,
            rincian_json TEXT,
            evaluated_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS calon_penerima (
            nominasi_id INTEGER PRIMARY KEY AUTOINCREMENT,
            no_pendaftaran TEXT UNIQUE,
            nama_siswa TEXT,
            prodi TEXT,
            indeks_fuzzy REAL,
            peringkat_prodi INTEGER,
            diverifikasi_oleh TEXT,
            tanggal_nominasi TEXT,
            status_rekomendasi TEXT DEFAULT 'Direkomendasikan',
            peringkat_fdss INTEGER
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS penetapan_final (
            sk_id INTEGER PRIMARY KEY AUTOINCREMENT,
            nomor_sk TEXT,
            no_pendaftaran TEXT UNIQUE,
            nama_siswa TEXT,
            asal_sekolah TEXT,
            prodi TEXT,
            indeks_fuzzy REAL,
            status_penetapan TEXT DEFAULT 'DITETAPKAN SEBAGAI PENERIMA KIP KULIAH',
            ditetapkan_oleh TEXT,
            tanggal_penetapan TEXT
        )
    """)

    # Migrasi non-destruktif agar kompatibel dengan database Tahap 5 dan updater Tahap 8.
    def tambah_kolom_aman(tabel, kolom, tipe):
        ada = {r[1] for r in c.execute(f"PRAGMA table_info({tabel})").fetchall()}
        if kolom not in ada:
            c.execute(f"ALTER TABLE {tabel} ADD COLUMN {kolom} {tipe}")

    tambah_kolom_aman("calon_pendaftar", "prodi_2", "TEXT")
    tambah_kolom_aman("calon_pendaftar", "jarak_pusat_kota_km", "REAL")
    tambah_kolom_aman("calon_pendaftar", "jalur_seleksi", "TEXT DEFAULT 'Reguler KIP'")
    # Salin jarak dari nama kolom lama jika database berasal dari versi awal Tahap 7.
    kolom_cp = {r[1] for r in c.execute("PRAGMA table_info(calon_pendaftar)").fetchall()}
    if "jarak_pusat_kota" in kolom_cp:
        c.execute("UPDATE calon_pendaftar SET jarak_pusat_kota_km = jarak_pusat_kota WHERE jarak_pusat_kota_km IS NULL")

    tambah_kolom_aman("hasil_evaluasi_fdss", "flag_validasi_data", "INTEGER DEFAULT 0")
    tambah_kolom_aman("hasil_evaluasi_fdss", "peringkat_fdss", "INTEGER")
    tambah_kolom_aman("calon_penerima", "peringkat_fdss", "INTEGER")

    c.execute("""
        CREATE TABLE IF NOT EXISTS audit_rules (
            audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu_perubahan TEXT,
            nama_pengguna TEXT,
            versi_lama TEXT,
            versi_baru TEXT,
            hash_konfigurasi TEXT,
            keterangan TEXT
        )
    """)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT OR IGNORE INTO users (username, password_hash, nama_lengkap, role, no_pendaftaran, created_at) VALUES (?, ?, ?, 'admin', NULL, ?)",
              ("admin", hash_pwd("adminunived2026"), "Administrator Utama SPK Unived", now_str))
    c.execute("INSERT OR IGNORE INTO users (username, password_hash, nama_lengkap, role, no_pendaftaran, created_at) VALUES (?, ?, ?, 'operator', NULL, ?)",
              ("operator", hash_pwd("unived2026"), "Operator Seleksi Kemahasiswaan", now_str))

    conn.commit()
    conn.close()

init_database()
CONFIG_FILE = "rules_config.json"
if not os.path.exists(CONFIG_FILE):
    candidate_cfg = os.path.join(os.path.dirname(__file__), "rules_config.json") if "__file__" in globals() else ""
    if candidate_cfg and os.path.exists(candidate_cfg):
        CONFIG_FILE = candidate_cfg
cfg = load_rules(CONFIG_FILE)

# Session State Login & Real-Time Sync
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_role = "publik"
    st.session_state.username = ""
    st.session_state.nama_lengkap = "Pengunjung Publik"
    st.session_state.no_pendaftaran = None
if "last_sync" not in st.session_state:
    st.session_state.last_sync = datetime.now().strftime("%H:%M:%S")

# ==============================================================================
# BANNER UTAMA DENGAN INDIKATOR REAL-TIME
# ==============================================================================
st.markdown(f"""
<div class="hero-header">
    <div class="realtime-pill">🟢 REAL-TIME DATABASE SYNC • Terakhir Sinkron: {datetime.now().strftime('%d %b %Y %H:%M:%S')} WIB</div>
    <h1><img src="data:image/jpeg;base64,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pHFpsWRfQAAAA+fRjtXInn1aMek1IzNO7836X7jb1SzrTvn1dfx/pON4u2KXLnofca21eRyXYKAAfKyWoKCc+bNni3uvkUeuvk3p/Jbex7ik8+uc37enJldGJNT59dQuwAAAAEchMWTRypw1aPN9qbinoXp5yD1WH1uZ6Gz5Ood3PpdJ7SpdzvKi5u2mM2SzxEST6V4tCQybFua2GDzej01o+P8AZZGkEc/O1nfr2uFZs/zGJc+aox91+JmwvQAAAAAABDMTEty5s8961HWdNNx3ekXkvZfNvNy3LmnHlku5b3/N7uLhbnkp+k3NfD3OF48T7nxfST6Gx5OrEfoPKV6a9570HG5W0Q+cVJI7LOnLjTr6ShewAAAAAAAADJ1qsxVt5cjja4+TtRWJYm7P3MkW2+93Xnr2m0891vQ6UdWOTB5P1nyvKa+p9pyqYlyvVszNf5erM/O60SW6K0zodF9AKAAAAAAAAA+fRUjvpjLg2zOFYuU2LkmR0tvjqysPU/DUUVv4lKf5Kkqv8a7gsSpStwU00KcE7NfrSsLmS3zdOxIugaAAAAAAAAAAAAAAjqXzOLxuxTnkdXvjNHnRlXJ+7dUq9fPicxWrBnWtD63FKXoCgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAf/8QAAv/aAAwDAQACAAMAAAAh8888888888888888888888888888888888888888W188888888888888888888806wVOao2188888888888888881N4uiqATLO8C888888888888896P+CsBUVDEQzXx1888888888840JfFAWaGTJYsAQ+L6888888888BfhHqCA8aym3oH6UiN+8888888ycLOIyo7QAABCXDACkWs0888884s2ARFrAAAAAAAA0DoAQ7n88888U7m0GHBAAAAAFMAATqICWJ+888aDgTIYhAABIBWDKnBAXS6AL1d88uLgCCzBa/CeFAAARWDADEOT0888q5Gq9fDiAAABAAAAAQCuidC9888uGABApbCAAAAAABLAAAiTgU19886aEHGgyDAAAAAEx6aAA2EJAc888r7LoVLCqsTEBUcfV3qAKBhX+d88v5uAQq2404w86zhX/kFqAAKPd888MiAeLIAAAAAAB+CT4SJADNG8888UjB4OjIAAAAACWuyzaXGHdV8888bXpUAsjBAAAAGgABnZ+4WA88888s1LJ0peDmJAAAEPoreo/C3888888tIbZQkgGUuiS4rj2xewv8APPPPPPPLHegcGAkBAg7VjgTKd/PPPPPPPPPKrcwhgUgIV6Aa3wNXfPPPPPPPPPLHy5FH3t9w6/oJX/fPPPPPPPPPPPPPPLMCFIoAB/fPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPP/xAAC/9oADAMBAAIAAwAAABDzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzznvTzzzzzzzzzzzzzzzzzzzzzzNdsWWrLzzzzzzzzzzzzzzzzzXrOifpFN/CsrzzzzzzzzzzzzzmY3cIEtJ4MDoeePTzzzzzzzzzzmN/ocDnVC8N3UAD5X7zzzzzzzzxKpAVMoCEaYESBEsVaLvzzzzzzytMPECecKGABBJvEAy/p/3zzzzzxOoJGh4AAAAAAACSoPBEK/zzzzxKKGWRqEAAAAAwUADeswhbZvzzzswBGbIAAAEkipqo8kCJHsC57Tzy4CE8gO8JfLMYEABC8dGggQZdXzz6qnhS+xsAADCQAAADHe5VJZZXzy5MBHYHYgAAAAAA2MAAB+EBDdXzzvIAkIGGEAAAAAXDI8ABsI8VZXzzt8GlCN3jdTgMVYQE0MAtewZ/TzytqoBBPHJXq2zHtivIcFMAAKF3zzza4B8oEAAAAAAFZLv4oABY6fzzzx+ZOIdYgAAAAAoVPNfIAEfbzzzzxveCNle8AAAAA8EAjsSYbfPzzzzzwa81X93MsEAAABZRa8JKVfzzzzzy2tuDLwH0vN+WArClsfKfzzzzzzzz0c8GXh86usCwl+NFO7zzzzzzzzzy5snaLsHEMVsxeMrJzzzzzzzzzzyw7q8P8cI4rvbec+zzzzzzzzzzzzzzzw15vb1stZ3zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz/8QAOhEAAQMCBAIIAgkDBQAAAAAAAgADBAESEBETIgUyFCAjMDFCQ1IzchUhJEBBUFNisnOD8DSTosLS/9oACAECAQE/APyjP7xmrsNuFyzH7ncStW3DLDLDarVn3+eOSbYec2gF6fjvMFa7RUpmWSd4ZFbd0jl7z/YpDBR3nGiwrTLxWWHL3vMrcGmHHr7PJhAOjvDnAq/Zp/wUzROlzOqf6jhoecE7LZ+kQaNtr+opgvDKc1edcOqTT1JBN3gClFXo5mfbsn8Nz2YZF+OI17osY2hrfaORRIhR5Ym12jJ/inQsdMFEmFE1Nl96f4jJeGytbQWazJVPPxUSYbFTpZeB+NFInCcfQZYsBRIxyZDbYriL7bjgNByM4khr3FSQqiYhdIYMmj3h6ay8pKLOkRS7Ou1OOk8ZmXnWSt6mWDEl5kXBDz4cIAifItOml6l6nRRZLUareya5UW3uOZUwbccZcvA96lyWZFh0bsd9Rc3c2rNPTanHbZaCwFmVuRY063Ng2244VgBeajRZZNtsSojdi4jBbikFQfvvXN3dVRNcIkG1qVNoAT3DSbjm8L7R2exfKiVC6lV5cG3HGnLw51TiDMoaBKb/ALgJy2hHSnJ1LsLlmslks8arhWdZH1ns0u0+RTZYu9izsZDEupXEuGTrbhbRC4BWmFionGiboFfes8MlkhHrZ4BXJZIm3G+cLFVEqY1wbEjcAB866BxZjkP/AGzXFKuaUQXfjZISTzZVEP6QIad3uXmTTV48NEA7Hnc+dTndaGZOOetXS+RVRKmNV5cAedCux5OERldU1RGPZRnRc/wEdBoZjTr3KnUqm5UhtuwHNizJEiVMaryqlMyyonIshkbzCwFVUUcxrQ2TDn+H86kAQPUGv7P49x4LzY1VKFUsqJ6PIZ+t0LESLqVwjuCzIbOvkXEeJRX4tgHeZryqigRaPubg2f8AdcShui2Egg3+onWWxhRXR5zvTEGKUlsCDZ0XURwRZYl6gbws005CYF+WNA5Gb6LhzLb0qjZ8ilsCAh9h0e0/UvRR4JTDhixYf6l/7bkVMiywph5lCeGPKbdPkXFuIRX2aNNHevKq9Sqp7VTGigcRKJeNl4Gp/FukNm0DdgJuS10cGHm77F9I3PGens0tNtfSBFB6MQf3EXEQq8+5Vva41YmJLLEgHWwRnG2VbBy751XiDFH3HxY7VVrmWA82FO5LGNw2Q8N9dgfqGjG0zp3PMvlWSuVVTCqJCPVLBlzTdA1xVx4nQ7TsT+Gm4sh1k3Rb2AvDr1xywonTZ4foNaDR3tajintR7GJDGwHPTVUXWqh3KigtMvSGxeNOTCtOjXYmz6fvBSBBwzNgHLP4dxljShVJMcNZ2NPP2PH8NtdNbp9nlMamnsUqV0ggyCwA+HRfuXN167VzKlfaqk9NeZDzoLWorjUYL/Tz95qVw448dt0josios+tmqCVfAEzw4Tha7Tna/wDhRpgyWzEtkr8HUXid2NO4ytwpUqeCiza1BuMbmmAf803UuITAGuxkE8w3JNy9tqjPputoGnHXLAC9GBgVh7DW5blkSsyVIDLItlIc5/TbXDJGg85HqFl/w1Um2mH6h2Ztu6ml/nuUp1l15w2gswJCPdcuMWaUe8bLwP4idlRei9Hjtu73VGjVjMZAbXSXP4LiQXcSIffYpHDtWeFR0bNnZqeLYzHxb5Fwev8AqhHn0uzTbpTeHytbmZ8FDeN/h9oOWPB7/YpdGaFSoyr3U6+485cfPh4Knd1Vy24ZqhFnmilkcoHzD6wVJtK8Q6UYJ9zUeM/eokooz2qKf4g463pC20AfsV2HzLaubvclkrVd1dy3LarlasvuNqtVpK0lktytJZfk3//EADgRAAEEAQIDAwsCBQUAAAAAAAIAAwQSASIyBRATESBCFCEjJDAzNENSU2NiczFAUHKDFUSTorL/2gAIAQMBAT8A/o7jrbQ2M03xJsnKkCxkSGw/yxvNh/E0fEI47daPiTxbNC8nkO63T0fkWGopadn5F0pUfUKDiRDvBBPjn41gxLaf8i/JbZHUjlSniqC8jLc6dEIQx+6aAXvlMNAhi2Kzp3WWmzGpLMVxrzsmjt8+L/xrowz2nT+9ZiSGtQa03PeaKrutNuNujYfalkR1EnZrICdT1poCkEZunoTeHDGrAUBBCZHUetVbBYyJbeVyrsWCsNuRssnuBZh11NHROatEgP8AIgy5EkVJYyJDYfZuOC0NiRuPS3KjsRxmQ0kdz/GmWSdoFKAC7RDkeOwkP6lldhdOwoNulHq0rG7k42Lo0JHgTGjp0METMiPrA9CjTRd0nv8AZS3ikPUBCFPQtb/mOJlhtoaiCzaulZOw6lhOVrqOiKZFD9azxC2xheXvfYWOJD4gQyY7v8DWA1WRlUUGK+ckYNnuBGwUfW1s+2pDIkPXYUGT1R7C3+wnyOk3Qd5qOHRb6pbz92ozPSGxbzRHUuR4GtiRzCMqRwQQiPU+aCMyG0FUeWQEtwI4Uc/BRZalRtQHcEzLZe050Hyc2oDtuTgeTvX8B+8ToFFkAQpsxNsDHvOOC03ck0JSpFz2Jkes91fAHu+RYsiIWhsR6F2PTS+hlNtttDUfYPxW3dWNBpiS4BdJ5YDxFycATExJdMnWzYLeC4e/RzpF3XHG2hsaeecluVBYD/btf5EOBaGooiHcKA7blm0x6vyQWMCA1HvPTGWiqSZksvbT5yYwvD+tQ3yL0R7wROCsHqqpLRaHQ3gpIDn1hpQ5QujUt/c4oHowNBphgQ/d9Im2xaGorOLKhDtU14qg0O80wyLLdOVqrMyOJajQONnqE06+y0Oo0cuRIKjQIOHt11705w9wNTRpmeQaH1jI5Gw8prdCB8FcTbAxQY7NWeT7fk/pQ2H8tS2xZcCqjZI2QIuc/wCFNNfAmgzYbLqCu2yYx1phu/QsZsnprYaR1mujKkanToC/02OnYDwamlGji69V1A2IDUebjDbo1MF0ZEYu1rWCZlNu6dhowExqSgEQ3ZLwcsZ7VP8Adhj8q4j8RVRfhw5z81immtPDz/dQaW1dstyPNG3yFRZItt1ELmq3ExJMxmWtvccYbd3IAkAXZe4d1yMy7uXrTP6w/wC6B4czu0fGiLeg3aVN2t/uriPxCi/Dhz4ln0IYQ49RYH63eWcDlTvNFOqiiIxwWPpWO+/KbZ/vUZ8Xm7dyZpkMEuwS1cp/ubLiHneAvxKL8OHPiZaQXyYv7vIciSnj6q4ovw4LOPEsd47V0ptgQ1eNOWiSLDsNA48zKq6eg+c3VIYHljIkpnw5qdtYL8Si/Dhz4mOkCXb6qwf0OrOodKACElJC7LgqAdo9UZVFAY7VjPpDRGVVftJXKqMqihK3zFYq2upLPWZqh9Yi18YKG91WfPv5Oa+IBj6EY2FNAQlqU3NY5riPm6AqNj1cOcxrqsnVQzEmzjn41FcLI9I94c4vopTjKMLIG6osFawqmlU1WXT0osEQrsJZxUdR6E5McdKkcEwyMcrunvTDwhMOmw1nNRsShY6rj75czz5Q9XwAnclJlaVjFRr3J7QtOWHxpuxvRbb+RGIqcBCQPB4E24Lrdx7+U5kpbltjIIXSLRFDR9xYisjqkPp2Q2082TOxTHrNgAbzTDXSbAOU0iGO5VSTIPQBsUKJ0RuW/u8S98CxkQkMF9bSzjtFNiKOpaCTZlEe6R7D78orUaHx/wDhEYnpLQz9v61huU6NR9CCDh7Pj1p5mKy3YgUJixdcg/bWMXQZLaSm59DTxmp/vgEftINvd4gzdu4+BRyGRH6Od4e7UZ6+g94IyIR0rAp5kXW6Gm33IxdJ7YsZEhsPdfZedeMRTMZtrV4+Tz7bI6k005Jc6ruxX+nYqF/EVpaG2TQFcjlO7A92mcFJlWLvZ1aVJYcjudUNixkZI3DQ8CYf6ukt62LxWJGLb2ggRMyo2prWH203PZLSeg0JCW3uG82G40c0j0sAmoeq7x3NXqVVkKrt7Bss58pL8IKQ8Uguk1sUZjot18ffMBMakn2HIrlw2LGfKB6zWh0Ew8Lw2WQ8SLQKEqp5hkx1gswPE05RdHiA7X1TiX1ryaYW99Bw9kdR61io6QBGNhstxAgx2DVPmTznQD/Ipb1vQNbFDiC0Ni3+xMBMakjFyHIsKExakAY7HlghLaiCyEStYlkrF+hB7tCelBtTiLQXmRjUkFvoWMCKefbBu1066UePX5xqBG+afs5rPVZ7foTMlsW6OhcEPkJbTohGQHnafugmDaroUQ5HI6VTTVU01WMdg1R4sKEKp19lrea60h33QU/cRgyPv5V0T0EdrCsUqQsYERqPs620kswo5eBHw1stprMaVH1Agn9ul4LoMRT1NP0VJg7X2kQSvmvtAm629BK1/kXUnfQiCUfvX6AsvQ2dus0UmVI0im+GuFvNBw+OKBhkCsAfyDkZl3cCPhheA15DMHasQJB7k7w17A2A168On0qxFmO7k1w1sd+tCAgNR/ov/8QARxAAAQMCAwMIBggEBAYDAQAAAQACAwQREiExBRBBEyIyQlFhcYEUIDAzUpEjQGJyobHB0SQ0c4IVRFDhNVRkkqLwQ2NwU//aAAgBAQABPwL/APBi9oIBOZ/1WWoazIZlFxcblRVL2a5hMkY/Q/6g6RjdXBPq2Doi6fPI/juZTSPF9E+J7NRuZVPbrmm1MTuNlf8A0kkDUp1VEON06sdwanTyu629lNI7uWCGDM5uRfNI7EL+SZVdWQJ1NG8XYU+CVvD5bg4jQlNqpR3ptY3iLJs0btHf6JJUMZ3lPqpDpkiSddzYZXdUptG/i5ejQt6R+a5eBnR/BGolfkwJlKTnIfJAACwUkLH6jNGGaI3YfkmVfxtV6eXsTqNnAkJ1LKNM0WubqLbmyyN0cmVnxBNe14yP19zg0XKlqXPyGQ3MhkfoE2kYOkbrlKePS3knVnwt+ax1T9LoUkh6Tk2liGuaAA0HqujY/VqdR/C75rBVR6XQq5B0ghVRO1yXIwSafgn0buqbotc05iyBIORUFTi5rtfrpIAuppTI7u4JrHPNgEynjjF3p9X8AXJ1Euv4ptIzrElNjY3Ro9b0iD/+zPmhIw9ceqWtOounUsR7kaV7c2OQnnjyeE2WGYWPyKmpcObNOzdTTYuadfrTntbqU6rZwF1NUYxa1kBc2C5lPH3/AJoCWod3KOBjOGe9z2MF3OAHepdrUcejsR+yo9tcpURs5KzS62e9/Qd4KkpjUzcmHWyVRsiWGJ0nKNNtVsSokeJI3G4bYje5zWi7iAO1MqIHmzJWO8DvIBUtINWfJRVDmHDIqqIDnt80x2FwKZIx4yP1iaoDMhqnOc43J3YH/CVTswYpHi1k1rp5CTogABYept2L6OKTsNlQQUL43PqH2sdL2X+IbMpvcxX7wP3QNwCN0xtDIfslUoqTJ9BfHbgpaireeSlldrYg/qtm0QpoyS4Oc7iNPLftx8nLsZ1cNwotlNmpmyRT8+2nf2LZVfKZRBI7ED0T6lRDjFxqFA7lInRlEEG26OpkbrmFHKyTT5fVZ5sAsOluhpy/M6J0kUOTRmuWqJOj+CMVS7W/zUTMDANx2rIa5kQGFgkwnv4b6+LlaSZv2bjyVHTipnEePDf9E3ZVBCMUhv3uNgoKinku2JwOC2m6qNqac/8A1uWxP5t39MrbNJdvpDdR0lsWqxMMDjm3Nvhumk5KF8lr4WkrlqXan0RY5rwLgqSCs2c/EHZX6Q0Pitnvp6kctyLWytOdhvMsYeGFwxHQdu6Rr4ZMTdEKpp6bFyMEouz8FJC+PXTtQJCgqMfNdr9TkeGMunOLjcqnhxm50VRPh5jNVDTdZ/yWm6r2tFA/A1pe4HncLKCoiqIw+M3W1WclXOI42cFG/HG13aAfnvdT1EdXI2FrrtcbW703ZNdMbyut943KotnNpCXcoXEi3dvvGOIV2EWyTYomm7Y2jwG57Q9jmnQixUtPV0E+Nug0fw81VbTnqYuTc1oHGy2PTPhhe94sX2y7tz3tYxznGwGqLpdoVuWVzl9kBNGFoFzl27nwRO6qfBJFzmFQ1AfzX6/mp6fDzm6bqebGLHUfUp5cb+4aKKMyOsppBEzC3VU0PXd5epW0EVUM8n8HK1Xs6fsP/i5bQqoquOGQZPFw5q2XJjoou7Le6RjdXJ1Y3gLo1cp7AuVld1isEp6rlyMvwFclJ8BXPb2hCeUdZNrD1mptRE7j80IogbiNt+22/bNZd3o7DkOn+y2VR8hDjcOe/wDL1Z6e/OZr2Knnxcx2qqIcBxDRNcWuBCY8PaCPqFVLhGHid0bRBFc+ajaZpC52m572saXONgNSmuDgCDcdu+aGOZhY9twqrZE8b/ohjadP91s6kfSwlrnXJddSVDGd5T6iR3G3gmU8r+FvFNo29ZyEEQ6g9YxRu1aE6kjOmSfSyN0zTZJY8rnwUdU09LJHMZFQbJlFXim5zBnf4j6le6tpq3lS/wC52W7FR1bKmLG3XiOzdUxWPKN81E8TR2PmpGFjrKmlwusdD7d7g1pJT3FziSqWK5xnyVQ8yPDG/wDpUbAxtt20KR1VDha+xHyKoq6WikMUoOG+Y7Ex7XtDmm4Oh3ve1gu4qWoc/TIKOme/XIJkMbNB7RzGv6QUlIR0M0yWSI/oopmyePZvc5rWlzjYDiq+ufWSCKIcy+XeVaq2dO0ns8iqecTwtkAIv2oi4WdPN3KeMSR3Hlup5MbO8e2qZcbsI0CjYXuDVM8RR2b5Kki658vUr6BlU3seNHfuqWqnoJnRyA4es39Qo3texr26EXClmbGO/sRMkr+0qGma3M5n6hJE2TVSRPiP5FQVOLmv13V1VPWT8ixjgL2DOPmqDZ7KVtznIeP7KaCKZuGRtxe6AsLDdPHjZ3jRUknUPkqmPA+/AqKTA+/z9rUzYRhGu6BnJMLna8UL1E3duxsBDS4AnQepPSQTlhkZfCVNMIh38E1r5XqOJsYy+pEAixU8BjzHRVPUdV3kUIoxIZMAxHU+tO0xyB7U4NmiRFjZUsvUPl7OaYRjvRJJuVTQ3OM6cFUS43cm1RR8m23z3bUoaqaTlWHFYZN4hU+1aqnOCUFwHb0gqatp6kcx+fwnXdLII23QD5pO9RxtjbYfVLXU8PJm40VNNi5rtfWewPaWqB5ikLHKri6480CQbqGXlG9/H2M1SG5NzKJLjcqCEyHuU84aMDFTQYOcdd1bXR0jW3FydAnbed1YB5lVW0JKkWfHH42zTI5XdBjj4BU7XxU7BK+7gOcVI8yv/JQxCNvfx9rLOyPx7EaqU6ZJlWeuE1zXC4PrOaHCxT2Oif8AkopOUZf5qq2nXRTPj5gsexCu2lK7C2RxPYApY9pNYXyveG971sSd5MkRuR0r9m6phxDENQoJg8YHaqaIxu7uCY8sdcKOVsgy9gRY2UEQkfmppXYuTZkFBTYec7XfW7Oiqudch9sip6GppTiLbj4tQqPakA5ssLWfaaMkx7HtxNcCO0Krl6g81SRdc+XtHODRclS1ROTPmmse85BehydoT43s1Ca9zDcFRVLXZOyPrTxcozvGigk5N/dxWFt8VhftW04nUtWypj4n8f8AdSSVG0qkNHkOACpaaOmiDGeZ7d88BBxsTJmStwSKWF0Z7u1AkHJQSY2XPr1ItK75qkP0vkpubU37wfWqtkU8tyzmO7tFTwtpKUN7Ne8poMknigABYeqSAnVcY0zXpv2PxTKiN/ce/cXNbqVJVjqC6c9zzmVFSudm7IJrQ0WA3yUrHdHJPjezUKKpczI5hMe14u0+rVR4X4uBVNJijtxC2j6VPXcjbjzG/qqKjZSxW1cekfVqmtEmXYpsqY+A3Ufuz9716zpN8FT++Yqwc9vggbgHu9asfo1UbMi9XF7Xz7PUkqmjo5pzpJDxKFNMeCNLL2BFrm6hYnfEd0UTpDl81HAxnj6xAORUlIOovpIndhUVS12Tsj6kzMbCPkqZ+GQd65NmPHh51rX7vWqc5wPBVZ+i891H7s/e9et6nmofes8VW9TzUXumeA3SbZnZPIMLC0ONkzbsfXhcPA3VPX01QbMfn2HdKS+U+OSY3C0DsVTOYdqxu6vJAP8AC+6SpY3TMpz5ZTb8FHSfGfJNa1ug3kAjMKSkHU+ScxzTzgqVzeTAGvH2LmtcLEKSk+D5Jk0kRwkeSjlY/Q+W+duCU/NRuxMae5Oc1ou4gDtKxtw4sQw2vdDalCX4eV/bfJnV+YVZ0G+O6j92fvevW6s81B75irep5qL3bPujc+jpX9KFnyT9jUTtA5vgf3VZSuop24X97SuU/hw/tZdUzbyjuz3OY2XakrHaGmsoS+SldG73kfNPfZR0jj08kxjWDIeu5ocLEJ1KQbxlCpe3KVqY9rxkfYuY14zCfSuGbCmVL2ZSBMkY/olVjcmnyVG76MjsK2vNJLVcgNG2y7SVW8tBsuKJ5zvY27F6CfQPSsXHTzstkTGSkF9WHDud/OeYVZ7seO6j92fvevWdNvgqX3wVZ02+Cb0W+Cr5HxUkjmdLgmbYrW6lrvEfsmbePWg+RU80u0KpgDbcGhVPNgDfAKOQxkkK083ap/ShtQmEAuEQJHaEyZoqWSi4EvMe08HjT2ZAOoQijabhvs3sa/pBPpHDOMqSSW2F6ozz3DuW1A6DaDZra4XDyW06+KpZE2O/aVVPmj2ZSs6rxzvzWyIHw0vPFi517bpP5tviFV+6891H7s/e9eq96VRj6Q+Cqc5wPDe+GGTpxtPiE/ZVC7/4reBUFHT0/u47d6rTkwKkY3DiIzvuflteL7UJCq4uUgkHWtl4jNQScrDG/wCJoP1DL2EovG7wVMfpmqppoqiPBIFHsSBr7ue5w7EWMOG7Rlp3b6nKZp8FU+5duo/dn73rzG8r/FUXX8k7Or/uHrVurFSe6892143Y6aQPwjFbF2Kn9LbzZsLvtD9Vs/KAs+B72/j7Z72sFyVJUPfkMgqeXA/uPsHdEqD3rPWrOk1S5wO8N1H7s/e9dxu53iqPou8UzOr/ALj61Z0mqk9157qmATwPjPEKiq610nIOiBwZON81SZS1jf8A7r/Me1e8MbcpsT5jjk04BNY1ugVRHgf3FQzjks+qn1bz0clC/HGD8/VOhUPvWePrVujF/lv7N1H7s/e9hR+7d4qL+aPidz3tY0ucbAalO25Th1gx5HaoJ4p48cZuN1b1PNUfuz4766J8b21cQ5zOmPiatnzNnkq5G6Fzfy9q6MOcCeGg3zR42EceCjdgdnpoVNAzk7sCpZML7cD6r+g7wVP75u6aeOBhfIbBf45T4ug+3amPa9oc03B0O6s6LfFR504+7uo/dn73sKPoO8UzKr/uO7bhd6K22mPPdsEuxzDhYbqwfRjxVEemN9TtBkUnJNjdI/sC2dV+iMdykL8DndJNcHNDhoRcKvr/AEPk/o8WK/G2ihk5SKOS1sTQbeKi2njrfR+StznDFfsVVtb0eodFyN7WzunzAU7phmAzEO9UFf6Zyn0eHDbjfVUO0/SpSzksPNvrdRbTx1vo/I9ZwxX7N1dtP0SUR8li5t9bL/H/APpv/P8A2UNbytG+owWsHc2/Yv8AH/8Apv8Ay/2VNtiGZ4Y5hYTpxG6qjwuxdqpZMTcPYpmcnJ+ShkxsB48fUqDaJ6pB9J5btvYrwDhnu2ISaQ30DzbdW6MUfuG/d3UnuvP15BaRw71RnNwU/MqMXgd00TJo3MeMijsJ2LKbm+GapKSKljws8z27p23id4KldaXxG6pnbTwvlIyCq6nl6gyjLs4WV3WtdbMr/SG8m5tntHDSy29/lv7/ANFR/wApT/0m/kqX/jTv6sn6raTC/acjBq4sA+So6o+i1NM/URvw38NFsD/M/wBv6rYf82/+kfzVL/xo/wBWT9d23P5tn9Mfmv8AHv8Apv8Ay/2TpuX2bJJa2KJ+S2D/AJn+z9VtuJjJIXtFi69/JU7y+CJx4sB+akYHsLUxxjk8DmqhmOO44KmkwvtwPqVjuYB3qjbk47quljqYsDvI9iGwX4s5hbwUELII2xsGQ3VZvI1v/uak5sLu5u6mH0I9erbaS/aoX4JGlVbLsxDgqWTFHbiPWP0cvgUM1tNj30MrWNJOWQ8UQQbEZ7tiRSCZ7yw4SzIrbUDnwskaL4Cb+BVNtmKOnYx0bsTW2yWy45Jq11QW5XcfMqq/40P6sf6LbFHhd6QzQ9NbB/zP9n6rYf8ANv8A6R/NNnbBtSSVwNhLJohtulJtgk+QW3P5tn9Mfmv8cpfgl/D90auOqoKp7ARzHjPwWzK6Kk5XG1xxW07lVTv2jURsjYbDT9ymNDGNaNALfJS1TW5NzKJLnX4qDEIxiCmZgkP4KCTHGDx476p15fBQNwxN9UkAXUV5Z8Xmqt9mBvbuY3Cxo9eojxs791NKHtwO1Tg6nluNEx4eLj1atnPDu1Ur8UduzdLTwTC0kYcodn0kJu2IX7895paYm5gjv90IAAWARggL8ZiZi+K2eSc1rhZwuDwUcMUd8EbW31sLJkEEZuyJjT3CyNLTE3MEZP3QvRKX/l4/+0J8EEhu+Jjj3i69DpP+Xi/7QmwxNYWNjaGnUAL0Ok/5eL/tCtDA3JrW+AUs739wUVO9/cEyKOP906pibxv4Kablbc2ypXESW4Hc92FpKjbyko/H1qibEcDVEwQx5+akfjfdU0eJ9+A9jUw25481dMkbNE4O1Co78oey3qzMxxkfJU8mCTuP1GSQRtuUS+V/aVFTNZm/VSVbRk3NOfJIeJ7kylkOuSfCyJmK2LxVPPd+E27t1W/RnzVIzIv9WqlcOaOxQxsibjfqppjIe5NaXGwUbAxtvYu6LvDcwYaaR3aqMc1x799VtSngyvjf2BTVlZWuwC9vgaqJszKZjZukFUx4X34FU0uNluI9uTYXKcXzyZeSAjp2Z6qSZ8pt+CjpD10GsjHAJ1TEON1JVBzS3DuEzeSxoYppfEoCwA9WtGbCqnOKN26CJrG34n2VQfoXbnj+E8gqT3Xnu2xy/o+KN5AHTC2ds8VV3OkyB0Gqhp4YG4Y2AbpGB7SE1zopPzTXBwuPbVTySIx5oBtPHc6oNknevoafxT6t56OSEU0nA+aFG/i4IUbfiK9Ei71JhxWb0VTRYW4jqVtLaRgPJRdPiexOftRn0hM4HnZUO1y9wjn1Ojv331p6AUo/hfADdH7tngPZVPuXbmc+nA+zZUjsL3MPHc9rXtc1wyORUDnbP2gWO6JyPh27qipip48ch/3VFtblpyx4Db9BVMOIYhqFBNyZsej7Vzg1pPYoetM9ZzOLnGzQjMehEMkykcemUyKNmjfUqZ+o3zVNDiOI6DdSFr9qXl+N3z3bXpo4JmlmQeNFTFzqeEu1LBfcfpqjuVUbReO5gsxo7vZOGJpHaiLGypJNWfJVLML8YUUgkbf57jFGZA8sGIcVW18VK3tfwap55ah+OQ/7KbZkfojJqdxcQLnvWzK/0hmB5+kb+KqIOu3zUE+Dmu09pU5hrB1ipHhxDR0WpkL5LX5reATGNYMh6s9Rbmt14lQwmQ9yJYxtzYNCj2hRyPwNmF1tPZ8jZHTRC7TmbcFDtmqjbZ1n+OqhZPtKqxydAa9ngN1VLhbhGpVLFhbiOpVVJifbsULMcgHtKuPPGPNAkG4TXNmj/Nc6nk7k1wc243bWonMeZ25tcc+4qlZSVdBybW27RxDu1bO9Kpqt1MWkt/LvTKKmimfOBY/gFTVtPUFwY7McFPTdZnyUU7o/BMe14uD7KoBIGEZ6KGma3M5n1b2U1Tfms+ahgMmZ6KJjiYSThaApp59pT8lHkwf+3Kr9n+iYCJMWJbPkfJRxOfrb8k6lpnnE6FhPbZNa1osBYKWQRtv8lDGZn4naKol5NuWp3UseFl+J9oQHCxUsRjd+SikMbr/NEMmjQdJTvsdE1wcLhOa17S1wuDqE2kqqSvbyIxMd+Xfu2rXl59Hi061uPcqWCQ1jI2usQcyOFkXNba5tcqana/MZFfSRO7Co6ppydkfbSTsZ3lSSvkP6KGl4v+SlljhZie4NCZJT19O7i05EHUKop56CcOaePNcomy7TqfpHWa38u5Ma1jQ1osAMtznBguUMdRJ3fknOZCz8k95e65VPFjdc6D20kYe2xT2OY6xUMxjPcnNZMz8k1z6d9jomuDhcbtrVroGBjL4n9ZQwei0pqpOmfdD9VRVEVHC+V3Olf0W93eqmaomLZJTr0R+y2VJUyU95dOqeJVo5BwKkpCM2Zpr5Iz2dyZWDrBNkY7R3sCQNSn1UbdM0+okf3BR08j+4KOFkenzXpVPy3JcoMfYtuxuxRScNFR1DqKoF+g61/DtUsUU8WFwu0hTU1RQ1LcF9eY4cVEZDG0vbZ1swibC5TnOqJLDRAMhjUkhkdcqKIyOsmtDRYe3liEjbFPYWGxUMxjPcnsZMz8imPdA8tdotVJHHILPaCO9bZjqXyRWZdnC3am0cVHFy1Tm7qx/uqOmkr6gyS9G+f7BVtQ2lpiRrowKl9N58sGLLpKj2uyUhkowv/BOYx/SCfRjquToJW9X5ISyt6xQq5e5emn4F6b9j8V6b9j8Uax/whGomPWQjlfwJTaM9YpkMbNAqivpYOk/P4RmVKXVVFeF5aXNy/ZRxvMmEZP4eKNZ6TSvp58pB0T2kKGH0uhIHvIdO9pWx6y/8O8/c/ZWB3TymR2BqijbEz81PNyju4JjC82CjjEbbD6jLEJAntLDYqCbkzY9FTRCVnfwKppbHk3eW+v2dPU1LHCTmcfsqKJkMbWMFgFtKpNTU4GZtbzW+KgqqjZ30UsPNKmc6tqyYo7YuH6oaKt2hHS4RbE48FSVsVUHFl8tbotB1CNPCeovRIu9ehx9pXokXehTw/Cg1jeAC5eC9uVZfsvuqa2tlmMTn4OdawyCj2TTQtx1Mt/wCpJ6WQOZBozuW2KPCfSWf3/uhC3aMGMWFQzpfaWyI6hlWfozbMPUdJBHI6RrOc467qqXC3CNSqaHCMR1KqZrnANOKAJNgoYhG3v4/U5ohIO9EEGxVNNbmO8lVR2OMeahfjYD898rHPje1rsJItfsTqepoJmyGMOA48FU7Vp56RzDGcZWwnPwTA9EEWVXVMpoS868B2qOGWs9InecmtcSe/sWwTzpx3NUzsMUjuxpK2RNO+qsZXkBpNiVXzPgpXvZ0hay2VVz1Il5S3Ntbc8EscAbEjVRCaqnbG6U3PxZqq2RJBEZBJitrlZbGrHSB0LzctzHgtt0+GZso0fr4qkoZa4cpJPkDbtKZHQ7PbfFhvxOpXMlj7WuH4FUezH09S6TlObwHaO/eTYXUY5aYuOiqZsAwjU7qeHAMR1+q1MWIYhrujPLQ2OuippMDiHISMOjhvyKk2TRPdfAW+Ca2GlhyGFjRdTST7RqbNH3R2BcptCkhdC6PmEEadveFsI/xEo+wq92Gjn+4QqR1Wx7nU4de2dhdVVZWyRcnM2wv8NlsJv8ADyH7e+T+H2kfszX8lLYxPB0wm62Pf05vgbqvg5emezjq3xCpJK0YmU+Lna2UOxpXnFUS/LMqKNsUbWN0Ay3mSMdcKonaW4WlRARQXPinOLnElU0WJ2I6D6vPHgk7joqZ+GS3Ap9KxxJuUaI8HrkahnRPyKFTMzpBMqo3a5bxFG1xcGAOOpspW443t7WkfNbNoqmmqyXtywEXC2sbUMnfb81sFvNnd90Lbzvo4W/aJWx22omntcd+2Yj6YCB02hH/ABepbgs7D/2rZ2z/AEUFzjd5/Dc1rWizQB4bn1Ube9Gomf0R8l6PO/pH5lCi7XoUbfiKq36MQFzZMbgaG/V6tt479m4SyDR5Qq5R2FCsbxahJFJxB7k+ljdpkuSnizb+CZV/GE17X9E+pYDQKangntyjA62iijZEwMYLNHD1i5rdSn1Y6ousFRNromUsbdc0ZI49SB3J1YOq1GqlPGyMkh6x3UjLvv2fWHNDgQV6Gz4ijR9j0aWUcLotcNRuZUSN438UyqjdrknRRycPNOpHDoOXK1Meo+aFZ2sXpkfY5Gsb8JRq5D0Wr+J6XOTKvg8ITxfGFy0XxhOq4xpco1Mr8mhNppX5vKZDGzh5p9VG3TNPqZHcbeG4AnQIU0p4WQo+169DZ8RUcbYxYfXLAp9LG7TJPppG943Ne5nRKZWHrBNqIndb5rBE7qgr0aH4V6PCOqjJBH2eSNZ2MQMM40zRo28HFehfb/BNpYh2lYoo+wJ9YOqE+V79TuZTSO4WCZSxjXNAAaD/AEN8TH6hPoz1SnMe3Ub8b/iKLnHifUFTKON16XL3IzSnr7gCdAmUjj0jZMhYzQf6S6GJ3VRo2cCV6EPj/BCjbxcU2niHVVha1k+kaejkjSy9gXo03woUknGwTaRg1zTWtaMh/wDgX//EACsQAQABAwIEBQUBAQEAAAAAAAEAESExQVEQYXGBIJGhsfAwQMHR4fFQcP/aAAgBAQABPyH/AMGCqYD/AKtW6DtGLXZYP0Ibm5a/9DAyWRebBLc0GxwxgdKxnS30go1FGW636zOVOcAlRE/5I9QJg10RWI5t5kH2twBWgVZdkp5yi6JHGPjZCTzX7JZnrtcmVrN7uDdQdGZSgic/NmWMa7Y/4lTK8gmz8QqleGE9qKxHS8B1qdVI2Yr0R+x6XY58jrBQAGk9XBmV4E+MRS3cJzl52Yj95NEdEzn1HDM3SYDvkrw379KtAjT+14aYm7aGVf0E5+7vWL+WNqHIpEakerNddcHoAbeHHTz1h57UbkDa55Rmy+jCqF6ipE1aergbnyNmUgyh5QSVJZ0O/wB6gTQMzkhhLxzKihTVwTT7zC8bTs9Ib9ATDbt4cT/ExKgr1PCbQ+omHHoj1z6MRqU5/uUBFfhSJVe1ajgp02Hf7oGphB5vRFp6GvOOQXbEM679UqxaDyJg6tzx5xyVCW5doV9cRCgclVb+3FUR0fpDQLzWlcSnwmouNIg8lTpy4oSjKsSoibC8QKIJziNFjaNarkmyDCF6SqieWv3BNl9sVVTM4g+PLlEhoVmJN8pDQAGDwVB6r73/ABK/VTrpJTzlZSv5L1ugMLJUevCoWjeRNF5t1GkfCbBCKbQVuUacSmLSQ0rqyvuuuj8EdQFqZEvnwF/WpWBgt0YgRRM8Mq5TBLr66vtd+HpFVq5Znc9bD6TkPzHEIckFtRzg9dy9eGY2Dd/Bxo6X8xdFHYKNK12cNqi1+gmAacORCeRD8rUlLDR6dGfLhNO3DbIHFaQHVbtWkKuHZ5IIHFMrS6Z4kpDfb0cHIXXGlr6S3l1zGsAfGkcsrsRCo0TUgUWNLv8AZqn2N4ha7LN2+s9UE0leznH7QAUADhZsBof1KcNruOyRbe+V6QC8GdnGkzsi2MPRhfrUY7VRWp5OChmGIPlFJKEoma1gxFuBwOOqugy6tSwVoYugQbkeAmhZo4GmHVdIVuUip2lFKqq034ZWh3LRSoTcyTBgrcovh5jaDRtP9cvssVsQBONXYhOyihyN5hPo/Pgs1SwnvuRA87IfmdQmpfCcpm1632eOPjlA5/RMRBV7czK3Zn+DH+PPgUmPb1vD4XmWlptdrJRs8hXjzYHVpGkYr00HhKsqat0zHkd5bm/0ZnSJrNen2Fhu5yIFWhmJMuf0mPhn9cA/iqmkDshUGEeI8n02gUV/UQBapaYKks1eUS3lCLha3sgMj0tMT3LwAKBTw5hdplL6pszyzHaApqlnFe+kqXIlnMrsEfvDwCGJW72sH2BbXXDqx2c4ty4MVvs7k/y4fr4UiaqUtBY9UxlDTrAs93d4VAHVD0Gdwal7kD+Koa142SD3lWPyWXjqpvru5+odQWXpUbOZTF6aqBWaauIVAqq0pE06PXelL1Fq3HUhbg4gEEqM+XkZmGhXmOGWdB+t/qAwWd3aC8yU5OcoFLPgVUU/zUXU5ERCpk3GX1d4jUSYNpQfwp9gdZfR1gdvyIFFjQ78KMg3g7wYpkvt5RSZIUO5AAACx24V6m5FUUuRZBq9IxaMCCIJr9S5N/ocBshFeQIGLWn0CAAAWI5GBG7TwB2Vh35PKUKUVhE2q5dpSIvq7/ZPgqOkUuPslSj3gMgMKN0PFjaWveWHqVOTERFzPaVitc+m3q8EdJVZamzzMYrt782GOrK58KJwoYaG281D0Le5+53ZbB4VSu6E3Asu08wDv9ogIlnSPqnHKUda3Dv4mZr6TEGvkzRuUgA0S8Krow+jV/xBHCVWVQ45d5rDwppKCnfg24IDvsWxrNLu7+JgB4Cp71iQpVso46RLF7Wt5bo7CU3qy+rZG+xHLjsh2lQ3MymkniSlUczM8XUMBnA5xv6MmnRvOQrUNuhPXva2Cst6mjcxThanc5k2mKdSc9coWe8rFX1NvHkpGdZGnlGgrBWm8CgoWtmBTd0m3Ggo6jIU6Sn2bYHnj+ZTnX+saQ0p4SpMDc40L6ihEEqlg80ppl1ZZjls5ysEM/mg+LEbkZ3K0cilLLwBrV3bf5IJlD96f3PyBC3495SGktkq67y4L6IqBUTWNrg0fH1d7pQp3RLDwglSjeA+7ztMyKavdg41V2AgsWO3hAqoHOWmr2yqsrRXkcBFTDnB2qN3ErRmUjomrAlEcEGziXS/tpGfX0ZQvypLhB4bAP2y9NmNTwoDFIprqt3+eElRStTSCg2L24fG5HjN/f2RU6nvKSb+2c5qvPxYPqyi7Wx2mjrK9DxUCriW29vpLrU0CbZ6sGWToxijnWBFADkxVarWUdYGYv4V3PiAQEj7qnJxOf8AelN/BPg3+z1EubFj3mhu+8ni7YHnKDNwcPjcjx5cL8vlpL+DDstZDQYv0Q/SdubUeCqXrR2QA8Ck9qoG7+cZXTssTKzsMTV7SC0MONPAkVdUd0pJCIxDD6NAJI9190r5Ju0g+t5uPXNnec3YRleUoEFp1HIU3lkec0TzcRQ4+/G5Hj9DBr1PaZH4xPjNuFZXLrY+c98t/KV9HpUpK1tkO5J8OWlQuzXKDuxkGq89j5kuFjbWUYR46ESc5a3dmM1vWVIb9GlDY7dctYtWNOzBbLy1nedUqfCMG1bAMQPFZ88pLYc6nSI9ensLnDB8LQfPtw+NyPGrW3vgryRfSOx81hoGwJXnsCjN2fOV7JoeN9Q3lDVZQRiodocJVKXmqqPIlTwA23yAQNjHWfaP0h6AnOWzn6Y1BYnodMMRTa1vm0p7iryhksWwrpmLg3bUdoC6fmqZ6ICjham8RV8hw+NyPGqnsEuW09sDz4+mOsuN7mErSSc5PmzqJXyi2FwvC/8A8RWGcar1wPWf6OB9gKwn0DOhnSUuZU9IuS7JkeUOEDa0O8ugV1rMuXHtZeTDXt+/D43I8dZdHlBd9Et/hTxeiZh6uGpBILtw1zAdc9Lb2T4XR/WQ20bamwS1Ow8voXjyZZ1vEbvJ9Jft6+HxuR46y3T5w3/ikufhSvi9KzD1cOV9OzowzZ23A3ot+0+ALL9V9ilxhIDQgl+DUJUWtcuc0MfNm/GOo8Pp/Hgu831mfnpw+NyPHl8E7DWKqaTtVqQ1WnmOzwGcKvJ47CKiVabdXNqfx9W42dBXj3MdRMKus8mYU0v1JcLo9/C6Ps4a9/24FVH3dIW9Lpe0D6Koa149YeD43I8bZSOxN38K8A6ofTw5r5614VG2n0B42n7VPE5TZlilqRda1BuM/W8RzMJVpRWVb86vSnKCug+7BxSXtY5QKz971Gj+6+dTaVa1616U5cNVs186m3ANVbZPPTgTGi1XOvC2y2fWVl5w6SuBhvG1i3UeDqop5ys3b38FyT5+Bz+hK8Fa5vpLO58+Boub8fXpOvwfKWnwEGpUlVId5j+7WF0St3yuFC9XlKSbhwYkjg1VoR8kbKv26y0TQagu8LzoYLduEfG7J8TtHqYkJhn03K3cBfAbJ8btwfJbuFa76urSzwgyobFur1mR5rsiI1xyhJdgQtauOZL2dHv4KG79k63aeXC6ko1LKnpX3SjQ85rrwpxoesWbkcKXNq+Pol7SoOMPeUbJ7WUBbPbw5lXw7RAE1vFUO242LHygWRKUpwIJpVLN9I2n9pIi6I2UaY6Sk8KXTbJ8btDUvQo3xXvwz4DZE5LZlepBGW/C8+K3T/OgBCMHnpmxa6R1bsB0tVc87Ex/MRUvwRHyumEugntKcMZ7pUjC3ZxqwYNJRvKr38LJNi72hSsDV2xKQZXoTLOUJTx1OmFzhoCFOpBGTjmbQK9nw0g6KPUlxZt4U0rFUudHSVJ2Vf2cajjc1IeoAwEruKxqN2F4jLkIqM6GsqqdI7cClTVO0XOjVVFXtA7xDNMqCapwYqKJogNdzg1Vk10IrLL2ZRV6zDbHVTfGD2DWu8tg0L8qcBf0IwW9Wvia13vziRYOXHbymxO9n6NWjZw2ghEaJhgB2Kv7mqOp4FAqylWc9koVdh+x8uBvNeJggFp9BLS1b6Sgl5CXWk+sfisMLQAOgpR4YzrFNmtjoeFstDcyo4qLcqzbxwQCd4bPf6LBnRcO2vtiUd7R5ca2fQfVmQhjB3lOalSzW2lZbhq95cDoP1yZKBdlsujYlcK7LqyhVaaGOuqcjMtQHefg6HJ0SlWCiJZIwNtS/WDmPIIZhYKHbw9iPpD8bJwAi4VXr9Kl5Pnwsab0deh8KIRVjZg9Mpn5KSkU67vV14O3s7SsqXGg3gVqj9bXD92kzYfqxk6auhBKla692WMB9YlWtzh2B6zV+1AtfNGE7Q+u8tx+Im1juXfmCc2H2MSk/gO13iudZ85TA8G6p8qfSFex78Cb1D4gJwqlBobjHXvdR44ElCaGq2IFbz/l5yze8bkfVGeUESpc+ogcCsoPLzn0DsbRgPN2rL5R5azCVd8vgoVS+raWL2ubw1XLFfLKVtBPqC7WZQr6k4OkGqnYldNweXDlUTy+kKOBTzjOsjSZjrDljXySGdWjbguSVCm5LovH9HlHrXTlyERXbD8dk2hYMeXeU6j0fmPrPbBEEbP06soo9iPRTFTWk0VcMo4jw3z+wlduOXeI0FvoASrEeBEr5xy6aOS36QgW0wHFuTAgAAGJdLc6SwWz0ljYt7zbIu9vqUaDNoNtcuS9izYbTr16kPPUeFdzmmFPWYA63ddNhlfC3v3aS6+W6ym5ymQOv6RmjfWbS6V9K5A6jkOZQfwp4UBVoGsetLaw9g3bw212XSA9fUdoYsKjFESMs1oXeqlZzyYMBjDAWCLVnRvEuI358pZeS5cLt3e31HIVGzGo4ct5Ri5o3m/hw7TMRabw+9mGIBTcGV89xjeLlwRvWqj1Nkfx6vCWx2BVpVZ/FlnN+9Kb1TSCJUfq18XkEo5xoJh+bnF4jCyijAUI/mmH7MrcwVQ02D8wTlEGwcHr2IKvA9EB2sWG8SNdluPzfWTdp2jo7+83O8kyWzltEIVWefOBUqPChWDsOTvKVrdF0WNKA7A12Xm/zY6G425zOnF8BvFMsjR1oy9FGzmUcLuURanzJi55fQHqATVj5S2D0pdE5jMEq6rMGo2/+Osus1jToOZp3eq8QjNWj9kaUv4D+Q3T2zWjAZKBmFMbH7ZyEa6rNOGhtKEY1doBKx9fyIO0SnRm53kgG/PYnW4/uCARqOsuvqtBW5K6VOmW/eWT9vr7oszTd3kDoUdZ/JTvteF615ayt3rDrfxDKCxV6XJmWSb3TH9JgsihqDzlEnZLRjNtdCJ165jbici8ul3dzKqV/lNomrhae6VHJNjZp06zdY37B56Sge/13FJTZBfo1hoKg0anLgHx1p1ZkRuoljlECleedJ3+xoVzoxaWIuqM8pYlKLwbnnm247IQHRylOI6EL3BQNVma96uz1HWIcTKD3QUAtWmYq70NpQ3lDnbQKUrMGPUmgO1o/wCrgp/ogv7ZdjnAg1NOVrwMLm7hS7mUUOSv92UycVCgvLa5cN9Ib0Ups2Mq6JFNqQ/ZUOyu23C7H4CWu2ORL02eyGgqukorVl9nssYY6C5K4azltylMm3dx1HGsVMZ3Rfw2z/iUlMsNEHesZ71FzOWu3kee5hCWE6y/JP8ADEIXc0Skc6lwzllVO1FM8HWIgNFlV/UqmikG1p7lJQxiq55JQ1Yp0P5KmnyDaPEELpXtfqO07ewxqqhZ4gGVgu9o+Irv4JcX8Rwtrf6fa10rM8zhVdBVAfUH0SJXffigIlRyTrqB0PKKaaSp8vKpepphGhWwrWEHUH5yo/8ARaKFWtLe3KXIkNWrKG/p8jjf8HmTX2YKS1B0UmF/WpKfFpA2XlitO+ks/LkXrSrtbVNeOUHvLvVcs3hFXeZ8llqPyP29aDcjtx7yl0WaA7k14nwzEKV+pRliqfPEESolOBV4oAFij09oS6D1FUzOuR9E6iYdReQJzmvrTiNO1Vty0u40UagaSlcOjTA24UcXYUzFtVliGvlE6U+isyoCfoIVFTlLRdWMQytPOGNofb0Te9+MjMeRHZjpeEUOYS6VPliK6inxiaPdP1DrL4CooXzBM8XaVmjbHV4iKkEPbrHEGVac1jyl4u88QqkQPI820xQ6CZDz5WreVJ6fV+4wFMdOP9QmlOhjNEOpwt9jaLRd54hVUNdEWr5lmYLJ3esP9DPhH7mjb0lpA9WI2rH5iFlDuROO40if7qz2IRyz6XYpZ9bsu5duloVfLHnMXR4F6IvKae6ov6CGvG+XNa/eNggnOagfKVxDoTEeqpB6/MmzOVkb3qor/bDTfNglkcov6HNl9H3R2F2rAauMudSIaV5c3PzZk/ppw9zE1W+cFoAbf8MK3XfWAvX5Mdo5wFMNJTx57Mg3fiKNRR5Q6lPURX+JnV2twfoiy/dLlm9e7n/k3RPtG4XrwL8JWm5nneL1BTaXt9OkHhO8P9ZH5B5zPX0ygCD/AMC//8QAKxABAAIBAwMDBAMBAQEBAAAAAQARITFBUWFxkRCBoSCxwdEw4fBA8VBw/9oACAEBAAE/EP8A8G1vWTV//VMSaVHHcx5a1rEC8zRc9j+5bTQWvA7n/wBArM8LnxEFDyYAt92qPS4BBu2+0q1acHK94KENxqUwge3l+4EHTsTzpC6xojZ/8msxN1ohDY8B+7AE49LeMQmilaYH2IqtrbBSk0AtZTjXfX41lOm8HKvQ27wIAaQaHGNfzHwUcJLJVI7WploqX+m8RFEplmbzRFaZjcp8kerHaGkzC8mXh/8AiPLVxxd3aWIjgC3yxc0aq2sC2iUDWd0p5alAl8BX4l2w5AfiCp1xUPd3iZt+PybS/lVtDa94LCFAMQ9aOy/tFHMer33RftnG+4wGWq2H3cy7WeHD9y9QfVT4YxSXUPREpnJs8Nx76Gv81Ghk1DCdz/vNLqFiiul1HX0r1F6T+5gUNQwRwghxtD7COEv4I6EzTF8y7SdVWVIhuqjwQ2bbCj6Tc17B76xtpOlZ5JqFpF5K5S66yyrWpceLjEiuwK9tJZgf8G0ccWJUUMFiNVKUC6ODoeH/ALTRAtOxHyKNX7IQUnwcvE1h+cHaN4Qt10qo9iKg+sVT2EFFTglX2Jvk+dfpUCrQasNpZjHbQGfj6akLoP3mYf5X4blMCNMvtQBoFjT7DWZEjgv3QKwWUz2OSDTd0/aXFx3wf2f9XFdrde0VSn3wIOffdm2E+K0csoMNRz+kmRRavjDdlW8xmfbj1dDmpQ92X/QbvKlGpf8AdmJVEHoelkvsjXRv6CkCOP7EXrQq0qj6xQPkgd1jcBLXPgX1WvGoLGALb1nD2dpllS5T15IiEX4Gluj7xa8u+8INHVaPb/obXHbbrYxBoCqCrsE1BdnK8ooQj1afBHYRs9DYQKJUGh9G7PtU1XoMYx+x1xECkwsNw32udDqJgaJofQrAi3uRTrLSyS9WD1qrXLNBsQxt4iG0L1Bn3/mpAyrBgUra0bRL+VZs1qr6EJYr7eH8QruaW+x4Y6pFB1GCjY08xAKHG4dn9y811tNH/Kd+I46eWO3VLV3hxxv8PBLIVc6/uiCcctr3go1QBp4WGIMbeVr6ElrsDrewHrkAu5HDqbl+ToXQslyYNQwoXrQ3rANUmPQVBRw7sd6f2eHiuDN5GtsMm619/wBOv3HR3V5qMajKhr74UvGiN5wxaBWtR9Ud6QANVG83idhqGA1KDjV6gB4YxS87O6l2sMGY9+IfeizYl4D2D9X/AI889FcjiNrWtX/aR7YPo7+O3MpqACvjTrAohcl+8nTAwBQejMo6VKPzAgVwXHjJi14ftV8qbW/XAJ6ax5JhxzFZpAA3NneAuVF7KKrG/QBaA6sWtKqsREQ6TQGoTcht2YaHuHpT+fcjT8MFG2bkxVJl7SNlO6xhfRqBtKbKvo2ULdiExUF6iruCKIllZVt1eWIJSWQZoTqv1KqdnQLqbkHC1gnsdHpGKjr13rOkSxUm5Au6LN7Of+FQLUA3Zr2/eOWYbtUgVigSS/KLlvu/H0WGl0UvYwerdvQOptSEcKTboBTvFwbF7iD49dbrqt8awdHuVp+WYyp0LfmVBVdkh4JdynK0tPzILXy5n3/eNJbj90SArlt4Zpo2192k3xCAu66lelVdcY31wMahmOut6ll1ZetemOEyWnUdZTLRKfbw9ZuK8h4u0YKlx1mnEMl5W4/8G240v+LiACpoA3lO+Nm67CXpKXw6CAAAUGAI/rTGBCv2cvICO56728RlbI6j1JT6whB+NAHWM54BbQKGPpo72nd2i7Y9sHzrKLIZu/8ATK5b4FP3NbKbi3zKUhwFfRriXVtzQfJL5X2Bp4cy2QByrwfxOUoHjw6Sv75W/faYnCAyg1hreMavtr3Qb6EWNYUW5RuaRo8LqOz6Pmwog3cYQog/clzqGfAMo2pw+x/Ov2G+7E2y77dpu2aLvufaZEsMf4xM19Z8g+hnmr7tFOc1fvolA0xYPU2BoBuuDmXreIcHV/EPCt3GU6H7hAk99/IqsdlMnZlrvy7DsxgcDq6P0zR0GRydufVmOHKBqVij5AJxxET8FoLuq7pLIVKkRMPcvcgBgIjuRAJatP8ALJCWu0cGkMJUpy6rq8P814ufU9yb1LfA3ZRsVPhvFjnYl2N33+gawdchJQM14HZWYfNwlCzDmbTD+56QVZgg0H4JgXrZ+Dnv/wAFPrJh0fvtEI0HVV/TFUGjon6voMY/QDY9gvkYBy9NhNRMnDCwgAFAaA9K8d455PecyzbjclrWuFbtyE+1YG5HbEFibn8hriOU/wBZmV5WLwWE+whhjU8Y7sNoBQGxxCd0pRuqNWr+gQDHSR80EQCrhOXpBYVdvoPwdJm2Wvr/AE6f8QtxUrRiS8Ou/S/uM+Ppv0YGqvjaC/qNeuyG894DWay+KNqFQOzF5qhbubn8aoED/exuCLVjnlOCe52JbAClPF2IfaX3H6ehgbyYm5rSZeg1W/ePtAigpfog2zmOd/XMcFqbTQfohg+qarl/5CrIUosSZML5cuGJphybf2fVjpDh5bJBGql02XszwID4Y6pAExB2g66nP8IFHRv/ABcenlKsp+j/AKBEbADaDpR1mwp7H9vo8rQoVDLYqzgVfiCUNnR4eBQZ5BSB4V1xLA+bJuS96lvQLX2NveAMEx/AdD+UBR29T34jxD2APy3DwODoe2jBa1ubd+PqodOhAoIWHNTb/wAlGQcB0/SP6ijWXnJYfZr+CBQuhdabWk47jBdpgbfRNGWB/rEvaJWX+r5ikBVv8D1lMAYTZOGHgBM7n+n1oItEqCJSlDJy9GuWnSXtqEOTwRAAWdU/d9XKFVdQoLhW/YP2q12g/aYQ9kXAbhwCe5M2AK/CTyIL8v8AImCtValeXSVhdjaN7GtNu6xC4rxb+ojRnuH3Id3Y4eibyhp07v8A8O31AgDWOu57xBumO44faX5jaGHF61mVeOJg6HpB99rkXdufMD91bu160hQHQlclbSgYxCwLnox9RVxGHo8MPNRYGkg+q4xu/WNAoqPZmf6nYYdvH2WB+kGACUiWMOPri26zb0SlxuH8Ebrd/iNVlZgQOD6S841VRGkW5MeTDWCvL7Sv9mi+zo+nXMyqCvSEg9tWXrrobHYiNrX/AMMQeh6B6AoCsImsvG7LP22lJYNtXYZmRpUvgfxBwNzkeE2+mvpfBulGt5PKbMWOu/tliuGKaO7fB0bH0Zlb6MMC7cwkf7L0fMfWU1dUvul+6jwSdhzynSS8F/VWP18ehKQ5efjUwuCjfusq64s9USAC1Wql+Z4+dASWDsEBtJ6B8ayzdA/ZUvI+Ak6WUQliC5W4oAVm0OneBlH27fY2+p+IMiWMsb/my7O0wGieB9kmGOjf2OPf6BFLJ/o50ijVY74S3Kimhq3lxefq5h96Z/iOz6fOfWDN0j4iEF6GEof9HpbFXxKgnnb+8SCyYtys4v0ymK7pgTR/Hd1m3DxxS3QRKGdppzcUsO7+CC9S4eH+5YWPeP3Z0LsFX+/V87bJZLnrws9naNmvUw9neL0FvJd6/wAKhK2S4PK9X7MoCvRR0ZagwysD29XGYF/l3nIIL33+YY8bIByrggVgJuZy8uKzcoI1oNxvkQRBMj6VN2+yMWLm/wAPp859YsHUlR7/AAWK+MKBRcfaej+o4T4FMBfdKOpcQEW3vW5AZFKmgJryw75YFfZ8sQKAGVdoVtv7IkS65N1LqVMfG6VtfglC5vWr3d/rTJ2oP9UuW1Bqrs/uGwXiUvto+0pGd61O5t/DWM7WZOztL36NjaHZ3myalSn9y68hoHclwTIvcySym3H2yjEt9PBGZmv4pWzF13z4Rzd7jfth7oHiH0x/1Yy5eD93p859ZfxR8mXv/wBIS3j28p/nWIohLpsJCnYYLXZomApvWVJ+wLqrTCb1UuguJh5MLRfTtHKDd3H9iJDN3SwBWCJ0LTVpd0uNX8TF22Fkr8z5F+11/HT47LqdmWKrkJo7MtuwAmvc3nAvnKWzuWlYyEmdVyiiCDD1A3oGJFFiylgCzlr0/wBh6EsHL/Hp859Y/GU8XLNmvmycr+5X6jV3OfkiCyxqf4Gb5XyucWqEo/qEJa9gQuijT06N7gy6zYZyjpr2QcTaobIKez/wCtwGmm6f4FxqWxdNYZUtinlDYA26ucpZ30gjoyA0YgFoEG+iDWPV++TuTqAv8PT5z6zpE/sfidkgTGagHgfUsfC/JBXUb0e7GuLW6VQOBynK90D3GdVdkKn8w8gacrwTzIuTq/jSUD0+XRbP8A6sfxHa7fh+qvnnfdFutP2vp859Z/6CyVcsnhMy7fC+ocvM1YcF6M8DQ5defYYMsdcKKH5SB0xfy7a+hobrsEGpsnDX4PlhXj4Ne8vaXtjuRS4YELRsxpBsMfI4lptk+4fT879ob7B+qzgj8Ie+/M9PzX1iqLvBk3v9ibn0bCmAoEfCrSAO4MtcqkSt0Oz6Yx6GVrl+x62lqBY/tIfZYJDAenX+UoNDJo5PPqZoUycQyKNid8CMxuR0q82s0/eFsfp68D4Z06L+XpiYrbldAG7GhuNWPNg3ymMD0HzT4gtN2fCenzX1h6I1LuFbyRZGj8J9A1IZ5EH0GVV8UFB6U3teEZuvF8j6rqv26iXwsVx9VV7tWEK+MDQFj4Z/4B30bu5ZXaYSt1mrjaeaturvqyNN9FVHUhTrXxoZNO1kT+yz6FVU+K7MOPmbVvZt3h19PzIXlz+ie8HKqtYKv0amMpJXQDQRZrKCk3s/vLE2fuf6j2Ya82OPaA27F9BZrz8kH5mPcM+6D0G5S93ueizKB2oYegHJXwIc7b4F+lx5fwfX0ir7XiUM1LO6oU/RRrfQwDSxLE3IdeoG47I7Iy4z2p0RnYZQfoBselHlpR3ylltH5P0A3rmCK+7K9aQrRBQKOUDI8IEFW46yk0tsUsFDcTX60tFKESJ4UjanRhg8b9bl4rtviuCua5SzNslllKe81/kVlYhTLlswzkexNElZRPH7hKffXpsfoqJzf3BKuKn5eia88lE5NkmJ6q8vSDRbaak8r6JlCeOppKEOEL7Uel35fM/W5Exma3whuKt7OD41jHrTMAZbs+D9KARLHDA4Lu86i/UVuwAeSXbHiUu6CI83JC2Jr6J5y1HS5s04ImwlwxMFxZpKow67fxWlvpEubMNsRXsnX6FvYo0EVc6FDeF4UgXc9cto2ewANLrm8xTpBh27mDzBPNLmNYJgA2WwKO2kwJ0bHJ339prYlg1egRTxkB14du0odT8Wz2cTUp5Ld63ysB76suUpffZfTWeFTggU/CNiEi1SQBAC1aqCTtrvv9dCF936kqsS0loF/wCrIES+w3F1JZR8g8P01QxiIViW1+23piNlMA6WYWWbS9m5WdV65gld15JCRGoQB7EGDY0cC1i7NmDc6igcI4Zs6PLSrqXV4jAUNk1Up0j+RPQLVdSxYAo2JIcApTaqtNJ/ovxNLIyTU1ANhTc/0H4nVyKLsVcdSrbXL3ZRK3NWXsS4nYZOfO0ugYbZHnSMVGWlZfCPilKgtshfTSSZrl2JljX3TVhjT6UJ6YMzbYJR2HecHMXdg4b2CVLLpXV2/h10qw3cxkyLByQ1WWB0wessEINGy2B9CJAAtVwEEwILusZlrU9Dh/4X+s4vyoCUQoTAcHBDjDLp/wBvdiaI92D25g1Y6Bg7BKVEc58D8soCra2i96JRH9Ah/Z6Y26vtbErrn88fpZvJDq5Su0ABWrbNh1lILdfL1esv0toJl/TK5d3+E2ilI74niPvGP3TcxkvYPXB2bgikXJLhuEhL2vO5yEs61w6biUeFnImz/ONgKjsShI7bHM/uZNNgy8BxCwBu8vvzKN55su7KPvFNX3Wb1Rsb+dIjIqxVdajtqLE2YD4yj7CZTul/xoSrMIOn0qOQPkMorYDxPoGqCnXC67fxXUUUPIelYjTy0WCoahfB6GnpcNaQVIco/Ov8BgDcoF9Vs+jH2uaNWzL8R0xbn6huh2P81qqoQbuiG9A8054DocxKuGFMPB+pSYo6v1Eu+QNfKAHb3K+WVT0sFfiD1r0D7rgGr1Y0txC2O78I2MDp4CEVFB2nQA4VDWvV4HdYEqEsVYdAHqLvAY9lTdd5OCdYi2qz4fxNX2v8PS6h8RCouAugdrbPQWDqdhSRotdtk+mSHS1+I7sHe/8Au+U2hGA/0ywCr1X5IAUQsTNn8msuF1hNGq+/evsTELXLjaHLBbrAD3unfWI65lGV3dIKUOX7j9FPLsFs4OvMUcgwf9UTaAWKQ06qxAUCJSOSBXJzQ2WgdU6K3NMx8gqD533h7ycd1zK412iqa+KfxaooUDLSke8Iv5X9xL9wSp7r3hdoOA3fr0smrxTu6HbWIxFsb/4wp9WnFw6BOQUGjdMIaQ8T2SxidTPgcRwRVw69/aHyQsRwn8dvKAnjIvtGECoauTuwJl68Vz78srHN3Ve79JGz0B8DrM0xu+4JezGlNyPBDaAojfAkFinMnXr0BqoHdChp2KSsEoCQec0NoAABoE2Nejb+0ZKQYcf3gWd3926WcK1/T9tP5KZlVA2dmOoGs6x7QjyVEul+wP3faUCHZ+vTO3LWm/DKJsALOyuxGZVtLcsI7Zug5J2vdj4UpGi8yj31cz5/WVyWcrnshYw3Nx6m38Qyw6mlC3TSoLX1Dl6c9/pKsC1NBBEB40F7cEIEk53dJ+5awlgA/fysv/dXgYZ0N5VEXeEjqEK5UI/U21Be7UAdtDOwCMmOi3VLD243dw6QLcBomzmatrMBUB2bP5DmDod4AVtfC/cN3JjhfviBKQVnq/w9IyJVbsPJ1gSUsPHSOXOws1BCxgUcH7SZrf2iM6utTxbdV0nl5JoEiu2AOV4lpTrr92IbSeB9khoTi6v1AwkdEbH+UP3Fn34g9Gzr6v8ALEwepMIp0LjsAavQhSZABCscaO4wl820yccq12v7y3d4FUIugKD0ruDnl6BFrvVOpwHKzFQOjqpduXTYOIurK3q2P3/MXFXncXMqQDI7DmWUv/051gNC5AMqP20TYcOsBeOxPQvl9gQ03rYQ2bjCtM+SBlpo5VltjDBAtoHhFt0plQ56Yad0qSlhLNEi74DOzoxy+HAx7jK9b7541IKX3Bz41/gqM260QBFwMTyy2um2t7usdLVs5exBem5SjdgJS8ctIMd17Wm1QiY1a4FsepA0eQeci87jEAjjL4XOeYN/hpPFcOAG07EOBGwdA36sSZo7f8VsfYhjaMCYRr5pK/Q0H7/nTBSZ5366R+Ab8nJN0p/vOswYRKGq/wBqQg2zhqdBDJAsDhIOLyagyD3hQcwy79pDRu6y224Rxk7tvaFXbCABWijgkT4qr1/JyB5oe/ykzoEamTs6ksEcDs8mY7Yj/CsxCi1uWHsyp97Efib39mficj9v6Rf2/wBIj5i38kxlw7EfOsy1HnryyuG8NvLiV409b+ntKdS7hwhiAUiYbXu/wpFyCjrk0u1tOscLTqa4/sy4yNNRys9v2q76oPNzMF25OudfS5tP+rgigbKt8/olGSe9dXrM/Jq7BzBgZ13Fz/w1fo53xlJJX+ZeBVw5ckJLpUt+l8Mf3GRbbd6yGqrFJFqd7hX6A3eVd11YxbybakRlsJKZF1HiQIt5CUAqeViNAAVux8SWiXPhcoycvZUYVR/AP3mYR7n7IzQPb9p/6p+oPn3hW6r1T8wVHGUB8wm8NAW3a7jdNa7XCHQ3UHVzIhgwa+NVhXtcTta2DECmADZsY8YTaGskJ8L2nH/01juHE+iYweX/ABrpNoVg/wCrZaZTmbuzsR3qKBCGCWE16HQ/467QP+t6RuglI7TWgs278IgZFQps7Mv6q4PUZkJRZCrqyW5f1L3zVKgbQA3B82eK/AJoSpFXVzc/5Yy9KSnnbwzl+s1xY+iTLLjGoLALEcMWUCKvLf0TkClIEEekVMJFUFqlht0WLDckS8e9a0qZhv6fD/MXJnu1NAaBwJS4q+U2B9oFNNIujfZGXlia/ezfVpaKnBAcW9TpUNDBanm78TVx8QgwfA7eP+U8Kej/ABiCjZh+0NsNivOzBfmpXSCpKcBfUywKQsTtMihbs7wQgSQKFcZV3TCqFjDWWtdBd2Lbp9CKKRr6y8EnWfxMgmF42MNIrVha1OWiZOCf+F8314iHYSsHxF4aWV+1RjZswN99VawEIMluuqWXbE3qJu8e7hgnKhV1X0UC1omJ6Qm44u2VaBx7yvdPU3YeMRkrtPTiUlx8D/jH/PSOvYunmUiayemxgla2hSX2qE13RD7M1ADbB4gZ2f5qUi/4GSHnFojY+lBSBi1pQtjuhBXS0Mwn4cIrRjm3+XmV/wBDBZR/WqPoMFQx0oVVXKYdiUdS0pDEft7H9M85WgL1NEASAGqtVLtQbafOkWOHFg7rPzgPwXNgnSI8kbaAPSVo1eM40INqiAcxloKl5d3z/wA9UDd2OMGEp6IaFqeGVWL1o/FTE9fR+kzPmoZ8MurR3eEdalKrHvGm4d/zqW3lwcnc1+i/BVdALYYaorXguk5qClu1K1ZXLnV9aLus8+vXdy1LV67XhqwEp5PtN0phQ7PCFQAYGvgl0dcaeCaebsX5uarui4qxKuqtwh1mDwf9BeWNMQY3C0/iOGFeKfm5ZUI3D85lifwhBRs1lP5c+dZSW+68pavZC0+TWZn0yCo7JDBU3FPCLMw82fcg+oPaAzNdU/Ji96dAH2oWC+RhKgoDOEPuakBsJ/hmobavb8EGQLtSj5lMd9ASs9vy/rJjQjLlT8Eu6Ts4IJY7YeXWKra2vMIs2wuVykd2HwWxeidLfzKGd2oiNkNiq3x/2EL1qCyDWeRkeGJ0Nvr8axFUiPDidWHBw9yUAI5afDiFABux92kPva2A/JFNvYvzMwYuU+7EQ/xi/H5i4l7Bf1NKSZHB7O5Fr6Qj9IXUHSkoHvLHxUu7pVC+xmGsd9s8ax7OOOB7QFaC3iVC2t/11gdjkYHghUk0BR/8PMtsGB7y4EO18y1M5TD2d/RG0XI1AlCOkhPMJ9TZhoqkh5AOt8wzFe37MxdV2VPiKqrl3gFwcAWwMIOB/QSjQqVreX6/+QglIJwxZtXc/SIL0doH5nUQNyjgH7StQBu/s0ihN4WFeIw3WuC/diN0DyCvmoppp3/dGb6obfEbtzw8EFF2wf8A4F//2Q==" style="width:48px;height:48px;object-fit:contain;vertical-align:middle;margin-right:12px;"> Sistem Pendukung Keputusan Seleksi KIP Kuliah</h1>
    <p><b>Universitas Lembah Dempo</b> • Metode <i>Fuzzy Decision Support System (FDSS)</i> & Sistem Pakar Terstruktur</p>
</div>
""", unsafe_allow_html=True)

# ==============================================================================
# SIDEBAR: NAVIGASI & KONTROL REAL-TIME
# ==============================================================================
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/3135/3135715.png", width=68)
    if st.session_state.logged_in:
        role_color = {"admin": "#DC2626", "operator": "#2563EB", "pendaftar": "#059669"}.get(st.session_state.user_role, "#475569")
        st.markdown(f"<span class='role-badge' style='background:{role_color}; color:white;'>AKSES: {st.session_state.user_role.upper()}</span>", unsafe_allow_html=True)
        st.markdown(f"**{st.session_state.nama_lengkap}**")
        if st.button("🚪 Keluar (Logout)", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_role = "publik"
            st.session_state.username = ""
            st.session_state.nama_lengkap = "Pengunjung Publik"
            st.session_state.no_pendaftaran = None
            st.rerun()
    else:
        st.markdown("<span class='role-badge' style='background:#475569; color:white;'>AKSES: PUBLIKASI UMUM</span>", unsafe_allow_html=True)
        st.caption("Silakan login untuk mengakses portal Calon Pendaftar, Operator, atau Admin.")

    st.divider()
    nav_options = ["🌐 Publikasi Umum & Analitik Data"]
    if not st.session_state.logged_in:
        nav_options.append("🔐 Login / Registrasi Akun")
    elif st.session_state.user_role == "pendaftar":
        nav_options.append("🎓 Portal Calon Pendaftar KIP")
    elif st.session_state.user_role == "operator":
        nav_options.append("📋 Portal Operator Seleksi")
    elif st.session_state.user_role == "admin":
        nav_options.extend(["🛡️ Portal Administrator", "📋 Portal Operator Seleksi"])

    selected_portal = st.radio("Navigasi Antarmuka:", nav_options)

    st.divider()
    st.markdown("**⚡ Kontrol Sinkronisasi Real-Time**")
    live_auto_refresh = st.toggle("Aktifkan Auto-Refresh (Setiap 10 Detik)", value=False)
    if st.button("🔄 Sinkronkan Data Sekarang", use_container_width=True):
        st.session_state.last_sync = datetime.now().strftime("%H:%M:%S")
        st.rerun()
    st.caption(f"Engine: FDSS `v{cfg.get('version', cfg.get('identitas_sistem', {}).get('version', '4.1.0-UAS-FDSS'))}` | SQLite WAL Active")


# ==============================================================================
# PORTAL 1: PUBLIKASI UMUM & ANALITIK VISUAL MENDALAM
# ==============================================================================
if selected_portal == "🌐 Publikasi Umum & Analitik Data":
    conn = get_db_connection()
    df_pendaftar_pub = pd.read_sql_query("SELECT * FROM calon_pendaftar", conn)
    df_final_pub = pd.read_sql_query("SELECT * FROM penetapan_final ORDER BY indeks_fuzzy DESC", conn)
    conn.close()

    st.subheader("📢 Portal Informasi & Transparansi Seleksi KIP Kuliah")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f"<div class='kpi-card'><span>Total Pendaftar Masuk</span><h2>{len(df_pendaftar_pub)}</h2></div>", unsafe_allow_html=True)
    with k2:
        terverif = len(df_pendaftar_pub[df_pendaftar_pub["status_verifikasi"] == "Terverifikasi"]) if not df_pendaftar_pub.empty else 0
        st.markdown(f"<div class='kpi-card'><span>Berkas Terverifikasi</span><h2 style='color:#2563EB;'>{terverif}</h2></div>", unsafe_allow_html=True)
    with k3:
        ditetapkan = len(df_final_pub)
        st.markdown(f"<div class='kpi-card'><span>Penerima Ditetapkan SK</span><h2 style='color:#059669;'>{ditetapkan}</h2></div>", unsafe_allow_html=True)
    with k4:
        prodi_count = df_pendaftar_pub["prodi"].nunique() if not df_pendaftar_pub.empty else 0
        st.markdown(f"<div class='kpi-card'><span>Program Studi Terlibat</span><h2 style='color:#D97706;'>{prodi_count}</h2></div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    tab_sk, tab_grafik, tab_cek = st.tabs([
        "🏆 Pengumuman Hasil Penetapan Final (SK)",
        "📊 Visualisasi & Penjelasan Detail Analisis Data",
        "🔎 Cek Status Kelulusan Cepat"
    ])

    with tab_sk:
        st.markdown("#### Daftar Resmi Penerima Bantuan Pendidikan KIP Kuliah Universitas Lembah Dempo")
        if df_final_pub.empty:
            st.info("Pengumuman penetapan final SK Rektor belum dipublikasikan oleh Administrator.")
        else:
            df_tampil_sk = df_final_pub[["nomor_sk", "no_pendaftaran", "nama_siswa", "asal_sekolah", "prodi", "indeks_fuzzy", "status_penetapan", "tanggal_penetapan"]].copy()
            df_tampil_sk.insert(0, "No", range(1, len(df_tampil_sk) + 1))
            st.dataframe(df_tampil_sk, use_container_width=True, hide_index=True)

    with tab_grafik:
        if not df_pendaftar_pub.empty:
            conn_viz = get_db_connection()
            df_viz_full = pd.read_sql_query("""
                SELECT p.no_pendaftaran, p.nama_siswa, p.prodi, p.desil_dtsen, p.aktif_dtsen,
                       p.pekerjaan_ayah, p.penghasilan_ayah, p.kepemilikan_rumah, p.jumlah_tanggungan,
                       e.skor_pakar, e.indeks_fuzzy, e.kategori_keputusan, e.keterangan
                FROM calon_pendaftar p
                LEFT JOIN hasil_evaluasi_fdss e ON p.no_pendaftaran = e.no_pendaftaran
            """, conn_viz)
            conn_viz.close()

            st.markdown("#### 📈 Analitik Visual & Penjelasan Akademik Mendalam Metode FDSS")
            st.info("Setiap grafik dilengkapi **Interpretasi Statistik & Akademik Otomatis** yang diperbarui secara real-time mengikuti data terbaru yang masuk ke database.")

            total_n = len(df_viz_full)
            prodi_counts = df_viz_full["prodi"].value_counts()
            top_prodi = prodi_counts.index[0] if not prodi_counts.empty else "-"
            top_prodi_pct = round((prodi_counts.iloc[0] / total_n) * 100, 1) if not prodi_counts.empty else 0

            desil_counts = df_viz_full["desil_dtsen"].value_counts()
            top_desil = desil_counts.index[0] if not desil_counts.empty else "-"
            gugur_desil_n = len(df_viz_full[df_viz_full["kategori_keputusan"] == "TIDAK MEMENUHI SYARAT"])

            mean_fuzzy = round(df_viz_full["indeks_fuzzy"].mean(), 4)
            median_fuzzy = round(df_viz_full["indeks_fuzzy"].median(), 4)
            std_fuzzy = round(df_viz_full["indeks_fuzzy"].std(), 4) if total_n > 1 else 0.0
            layak_total = len(df_viz_full[df_viz_full["kategori_keputusan"].isin(["SANGAT LAYAK", "LAYAK"])])
            layak_pct = round((layak_total / total_n) * 100, 1)

            c_g1, c_g2 = st.columns(2)
            with c_g1:
                fig_prodi = px.pie(
                    df_viz_full, names="prodi", hole=0.48,
                    title="1. Proporsi Pendaftar Berdasarkan Program Studi",
                    color_discrete_sequence=px.colors.qualitative.Bold
                )
                fig_prodi.update_traces(textposition="inside", textinfo="percent+label")
                st.plotly_chart(fig_prodi, use_container_width=True)
                with st.expander("📖 Penjelasan Detail Grafik 1 (Sebaran Program Studi)", expanded=True):
                    st.markdown(r"""
                    * **Temuan Utama:** Dari total **{total_n} pendaftar**, Program Studi **{top_prodi}** memiliki konsentrasi peminat tertinggi sebesar **{prodi_counts.iloc[0]} mahasiswa ({top_prodi_pct}%)**.
                    * **Implikasi Alokasi Kuota:** Distribusi ini menjadi dasar pertimbangan bagi Wakil Rektor Bidang Kemahasiswaan dan Admin Seleksi dalam memproporsikan kuota penetapan final agar merata di seluruh program studi Universitas Lembah Dempo.
                    """)

            with c_g2:
                fig_desil = px.bar(
                    df_viz_full["desil_dtsen"].value_counts().reset_index(),
                    x="desil_dtsen", y="count", color="desil_dtsen", text_auto=True,
                    title="2. Sebaran Pendaftar Berdasarkan Kategori Desil DTSEN",
                    labels={"desil_dtsen": "Kategori Desil", "count": "Jumlah Mahasiswa"},
                    color_discrete_sequence=px.colors.sequential.Viridis
                )
                fig_desil.update_layout(showlegend=False)
                st.plotly_chart(fig_desil, use_container_width=True)
                with st.expander("📖 Penjelasan Detail Grafik 2 (Stratifikasi Desil DTSEN)", expanded=True):
                    st.markdown(f"""
                    * **Dominasi Stratifikasi:** Kelompok terbanyak berada pada kategori **{top_desil}** ({desil_counts.iloc[0]} pendaftar).
                    * **Filter Ketat Sistem Pakar:** Terdeteksi sebanyak **{gugur_desil_n} pendaftar** berada pada **Desil 5–10** yang secara otomatis diberikan status *Tidak Memenuhi Syarat (Gugur Mutlak)* sesuai regulasi prioritas kemiskinan ekstrem/rentan miskin.
                    """)

            c_g3, c_g4 = st.columns(2)
            with c_g3:
                fig_hist = px.histogram(
                    df_viz_full, x="indeks_fuzzy", color="kategori_keputusan", nbins=20,
                    title="3. Distribusi Indeks Kelayakan Fuzzy & Ambang Keputusan",
                    labels={"indeks_fuzzy": "Indeks Kelayakan Fuzzy (0.00 - 1.00)", "count": "Frekuensi"},
                    color_discrete_sequence=px.colors.qualitative.Prism
                )
                fig_hist.add_vline(x=cfg["fuzzy_membership"]["ambang_kategori"]["layak_min"], line_dash="dash", line_color="#DC2626", annotation_text="Batas Layak")
                fig_hist.add_vline(x=cfg["fuzzy_membership"]["ambang_kategori"]["sangat_layak_min"], line_dash="dot", line_color="#059669", annotation_text="Sangat Layak")
                st.plotly_chart(fig_hist, use_container_width=True)
                with st.expander("📖 Penjelasan Detail Grafik 3 (Statistik Defuzzifikasi)", expanded=True):
                    st.markdown(f"""
                    * **Ukuran Pemusatan & Sebaran:** Nilai rata-rata (*Mean*) Indeks Kelayakan Fuzzy seluruh pendaftar adalah **{mean_fuzzy}** dengan nilai tengah (*Median*) **{median_fuzzy}** dan simpangan baku (*Std. Dev*) **{std_fuzzy}**.
                    * **Tingkat Kelayakan:** Sebanyak **{layak_total} mahasiswa ({layak_pct}%)** melampaui garis ambang batas minimal kelayakan (`μ ≥ {cfg['fuzzy_membership']['ambang_kategori']['layak_min']}`), sedangkan pendaftar dengan indeks `0.00` merupakan kelompok yang tereliminasi pada tahap *crisp filtering* (Desil 5–10).
                    """)

            with c_g4:
                fig_sun = px.sunburst(
                    df_viz_full.fillna("Tidak Diketahui"),
                    path=["prodi", "kategori_keputusan", "desil_dtsen"],
                    title="4. Hirarki Pemetaan Prodi → Keputusan FDSS → Desil DTSEN",
                    color="indeks_fuzzy",
                    color_continuous_scale="RdYlGn"
                )
                st.plotly_chart(fig_sun, use_container_width=True)
                with st.expander("📖 Penjelasan Detail Grafik 4 (Audit Multi-Level Hierarki)", expanded=True):
                    st.markdown("""
                    * **Cara Membaca Diagram Sunburst:** Lingkaran terdalam merepresentasikan **Program Studi**, cincin tengah menunjukkan **Hasil Keputusan FDSS**, dan cincin terluar memvalidasi **Komposisi Desil DTSEN**.
                    * **Transparansi Keputusan:** Warna **hijau tua** menandakan konsentrasi kandidat dengan indeks kelayakan mendekati `1.00` (Desil 1–2 dengan kepemilikan KIP/KKS aktif), memastikan tidak ada anomali kelulusan pada desil tinggi.
                    """)

            c_g5, c_g6 = st.columns(2)
            with c_g5:
                fig_box = px.box(
                    df_viz_full, x="desil_dtsen", y="skor_pakar", color="desil_dtsen", points="all",
                    title="5. Analisis Sebaran & Outlier Skor Pakar per Kelompok Desil",
                    labels={"desil_dtsen": "Kelompok Desil DTSEN", "skor_pakar": "Total Skor Pakar (Poin)"}
                )
                fig_box.update_layout(showlegend=False)
                st.plotly_chart(fig_box, use_container_width=True)
                with st.expander("📖 Penjelasan Detail Grafik 5 (Analisis Box-Plot & Variansi)", expanded=True):
                    st.markdown("""
                    * **Daya Pembeda (*Discriminatory Power*):** Diagram *Box-Plot* membuktikan adanya pemisahan klaster skor yang tegas antar-Desil berkat suntikan bobot khusus (`Desil 1 = +150`, `Desil 2 = +100`, `Desil 3 = +70`, `Desil 4 = +30`).
                    * **Peran Variabel Pendukung:** Titik-titik *outlier* atas di dalam satu kelompok Desil yang sama menunjukkan pendaftar yang memiliki akumulasi skor tinggi dari variabel sekunder (kepemilikan KIP/KKS, penghasilan orang tua nol, serta kondisi rumah menumpang/sanitasi berbagi).
                    """)

            with c_g6:
                fig_mf = go.Figure()
                fig_mf.add_trace(go.Scatter(x=[0, 0.25, 0.40, 0.45], y=[1, 1, 0, 0], mode="lines", name="Kurang Layak", fill="tozeroy"))
                fig_mf.add_trace(go.Scatter(x=[0.35, 0.45, 0.55, 0.60], y=[0, 1, 1, 0], mode="lines", name="Dipertimbangkan", fill="tozeroy"))
                fig_mf.add_trace(go.Scatter(x=[0.50, 0.60, 0.75, 0.80], y=[0, 1, 1, 0], mode="lines", name="Layak", fill="tozeroy"))
                fig_mf.add_trace(go.Scatter(x=[0.70, 0.80, 1.0, 1.0], y=[0, 1, 1, 1], mode="lines", name="Sangat Layak", fill="tozeroy"))
                fig_mf.update_layout(
                    title="6. Kurva Derajat Keanggotaan Himpunan Fuzzy (Membership Function)",
                    xaxis_title="Domain Indeks Kelayakan (μ)",
                    yaxis_title="Derajat Keanggotaan [0, 1]",
                    legend=dict(orientation="h", y=-0.25)
                )
                st.plotly_chart(fig_mf, use_container_width=True)
                with st.expander("📖 Penjelasan Detail Grafik 6 (Model Matematis Fuzzy)", expanded=True):
                    st.markdown(r"""
                    * **Representasi Kurva Trapesium & Bahu:** Grafik ini memodelkan fungsi keanggotaan $\mu(x)$ yang mentransformasikan skor pakar (*crisp*) menjadi derajat keanggotaan linguistik pada rentang $[0, 1]$.
                    * **Zona Transisi (*Overlapping Region*):** Area perpotongan antar-kurva menangani ketidakpastian (*ambiguity*) pada batas nilai antar-kriteria sosial ekonomi, sehingga keputusan sistem lebih fleksibel dan adil dibandingkan sistem *cut-off* biner konvensional.
                    """)

            c_g7, c_g8 = st.columns(2)
            with c_g7:
                df_cross = df_viz_full.groupby(["penghasilan_ayah", "kategori_keputusan"]).size().reset_index(name="jumlah")
                fig_stack = px.bar(
                    df_cross, x="penghasilan_ayah", y="jumlah", color="kategori_keputusan", barmode="stack",
                    title="7. Analisis Komposisi Tingkat Penghasilan Ayah vs Keputusan FDSS",
                    labels={"penghasilan_ayah": "Kategori Penghasilan Ayah", "jumlah": "Jumlah Pendaftar"}
                )
                st.plotly_chart(fig_stack, use_container_width=True)
                with st.expander("📖 Penjelasan Detail Grafik 7 (Validasi Sensitivitas Ekonomi)", expanded=True):
                    st.markdown("""
                    * **Korelasi Tingkat Pendapatan:** Pendaftar dengan kategori orang tua *Tidak Berpenghasilan* atau *< Rp 1.000.000/bulan* mendominasi proporsi kategori **Sangat Layak** dan **Layak**.
                    * **Konsistensi Keadilan:** Sebaliknya, kelompok dengan penghasilan di atas Rp 2.500.000/bulan cenderung tergeser ke kategori *Dipertimbangkan* atau *Kurang Layak* kecuali memiliki faktor pemberat ekstrem (jumlah tanggungan > 6 jiwa atau tercatat aktif pada Desil 1 DTSEN).
                    """)

            with c_g8:
                fig_scatter = px.scatter(
                    df_viz_full, x="skor_pakar", y="indeks_fuzzy", color="kategori_keputusan",
                    size="skor_pakar", hover_data=["nama_siswa", "prodi", "desil_dtsen"],
                    title="8. Pemetaan Korelasi Skor Pakar (Crisp) vs Indeks Defuzzifikasi",
                    labels={"skor_pakar": "Total Skor Pakar (Poin)", "indeks_fuzzy": "Indeks Kelayakan Fuzzy"}
                )
                st.plotly_chart(fig_scatter, use_container_width=True)
                with st.expander("📖 Penjelasan Detail Grafik 8 (Verifikasi Linieritas & Veto Rule)", expanded=True):
                    st.markdown("""
                    * **Hubungan Monotonik Positif:** Untuk seluruh kandidat yang lolos validasi Desil (Desil 1–4), kenaikan total *Skor Pakar* berbanding lurus secara linier terhadap peningkatan *Indeks Kelayakan Fuzzy*.
                    * **Deteksi Anomali Veto Rule:** Titik-titik yang berada pada sumbu dasar (`Indeks Fuzzy = 0.00`) meskipun memiliki *Skor Pakar* di atas 200 poin merupakan bukti bekerjanya **Aturan Veto Mutlak** terhadap pendaftar Desil 5–10.
                    """)
        else:
            st.warning("Data pendaftar masih kosong.")

    with tab_cek:
        cari_no = st.text_input("Masukkan Nomor Pendaftaran KIP Anda:", placeholder="Contoh: KIP2026-0001")
        if st.button("🔍 Periksa Status Seleksi"):
            conn = get_db_connection()
            df_cek = pd.read_sql_query("""
                SELECT p.no_pendaftaran, p.nama_siswa, p.prodi, p.status_verifikasi,
                       e.skor_pakar, e.indeks_fuzzy, e.kategori_keputusan,
                       f.status_penetapan, f.nomor_sk
                FROM calon_pendaftar p
                LEFT JOIN hasil_evaluasi_fdss e ON p.no_pendaftaran = e.no_pendaftaran
                LEFT JOIN penetapan_final f ON p.no_pendaftaran = f.no_pendaftaran
                WHERE p.no_pendaftaran = ?
            """, conn, params=(cari_no.strip(),))
            conn.close()

            if df_cek.empty:
                st.error("Nomor pendaftaran tidak ditemukan dalam database.")
            else:
                r = df_cek.iloc[0]
                st.success(f"Ditemukan: **{r['nama_siswa']}** ({r['prodi']})")
                c_s1, c_s2, c_s3 = st.columns(3)
                c_s1.metric("Status Verifikasi Berkas", r["status_verifikasi"])
                c_s2.metric("Indeks Kelayakan FDSS", f"{r['indeks_fuzzy']} ({r['kategori_keputusan']})")
                c_s3.metric("Status Penetapan Final", r["status_penetapan"] if pd.notna(r["status_penetapan"]) else "Dalam Proses Seleksi")


# ==============================================================================
# PORTAL 2: LOGIN & REGISTRASI AKUN
# ==============================================================================
elif selected_portal == "🔐 Login / Registrasi Akun":
    col_l1, col_l2 = st.columns(2)
    with col_l1:
        st.subheader("🔑 Masuk ke Sistem")
        with st.form("form_login_sistem"):
            in_user = st.text_input("Username / Nomor Pendaftaran")
            in_pass = st.text_input("Password", type="password")
            btn_login = st.form_submit_button("Masuk Sekarang", use_container_width=True)

        if btn_login:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT username, nama_lengkap, role, no_pendaftaran, password_hash FROM users WHERE username = ?",
                        (in_user.strip(),))
            user_row = cur.fetchone()
            conn.close()

            if user_row and verifikasi_password(in_pass, user_row[4]):
                user_row = user_row[:4]
                st.session_state.logged_in = True
                st.session_state.username = user_row[0]
                st.session_state.nama_lengkap = user_row[1]
                st.session_state.user_role = user_row[2]
                st.session_state.no_pendaftaran = user_row[3]
                st.rerun()
            else:
                st.error("Username atau password salah.")

    with col_l2:
        st.subheader("📝 Buat Akun Calon Pendaftar Baru")
        with st.form("form_registrasi_pendaftar"):
            reg_nama = st.text_input("Nama Lengkap Sesuai Ijazah/KTP")
            reg_nik = st.text_input("NIK (16 Digit)")
            reg_pass = st.text_input("Buat Password Akun", type="password")
            btn_reg = st.form_submit_button("Daftar & Dapatkan Nomor Pendaftaran", use_container_width=True)

        if btn_reg:
            if not reg_nama.strip() or not reg_pass.strip():
                st.error("Nama lengkap dan password wajib diisi.")
            else:
                conn = get_db_connection()
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) FROM calon_pendaftar")
                urut = cur.fetchone()[0] + 1
                no_pend_baru = f"KIP2026-{str(urut).zfill(4)}"
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                cur.execute("""
                    INSERT INTO users (username, password_hash, nama_lengkap, role, no_pendaftaran, created_at)
                    VALUES (?, ?, ?, 'pendaftar', ?, ?)
                """, (no_pend_baru, hash_pwd(reg_pass), reg_nama.strip(), no_pend_baru, now_str))

                cur.execute("""
                    INSERT INTO calon_pendaftar (no_pendaftaran, nik, nama_siswa, status_verifikasi, updated_at)
                    VALUES (?, ?, ?, 'Belum Melengkapi Biodata', ?)
                """, (no_pend_baru, reg_nik.strip(), reg_nama.strip(), now_str))

                conn.commit()
                conn.close()
                st.success(f"Registrasi berhasil! Nomor Pendaftaran (Username) Anda: **{no_pend_baru}**. Silakan login di panel sebelah kiri.")


# ==============================================================================
# PORTAL 3: KHUSUS CALON PENDAFTAR KIP KULIAH
# ==============================================================================
elif selected_portal == "🎓 Portal Calon Pendaftar KIP":
    no_pend = st.session_state.no_pendaftaran
    st.subheader(f"🎓 Portal Mahasiswa Calon Penerima KIP Kuliah • ID: `{no_pend}`")

    conn = get_db_connection()
    df_me = pd.read_sql_query("SELECT * FROM calon_pendaftar WHERE no_pendaftaran = ?", conn, params=(no_pend,))
    df_eval_me = pd.read_sql_query("SELECT * FROM hasil_evaluasi_fdss WHERE no_pendaftaran = ?", conn, params=(no_pend,))
    df_sk_me = pd.read_sql_query("SELECT * FROM penetapan_final WHERE no_pendaftaran = ?", conn, params=(no_pend,))
    conn.close()

    me = df_me.iloc[0] if not df_me.empty else {}

    tab_biodata, tab_hasil_saya = st.tabs(["📝 Lengkapi / Perbarui Formulir KIP Kuliah", "📊 Hasil Evaluasi FDSS & Status SK Saya"])

    with tab_biodata:
        with st.form("form_lengkapi_kip"):
            c1, c2, c3 = st.columns(3)
            with c1:
                nama_s = st.text_input("Nama Lengkap", value=me.get("nama_siswa", st.session_state.nama_lengkap))
                nik_s = st.text_input("NIK", value=str(me.get("nik") or ""))
                sekolah_s = st.text_input("Asal Sekolah", value=str(me.get("asal_sekolah") or ""))
                prodi_s = st.selectbox("Pilihan Program Studi", ["Informatika", "Sistem Informasi", "Manajemen", "Akuntansi", "Bisnis Digital"])
                dtsen_s = st.selectbox("Status Aktif DTSEN", ["Aktif", "Tidak Aktif"])
                desil_s = st.selectbox("Desil DTSEN", ["Desil 1", "Desil 2", "Desil 3", "Desil 4", "Desil 5", "Desil 6", "Desil 7", "Desil 8", "Desil 9", "Desil 10", "Tidak Terdaftar"])
                kip_s = st.text_input("No. KIP (Isi '-' jika tidak ada)", value=str(me.get("no_kip") or "-"))
                kks_s = st.text_input("No. KKS (Isi '-' jika tidak ada)", value=str(me.get("no_kks") or "-"))

            with c2:
                pk_list = [
                    "Belum / Tidak Bekerja", "Ibu Rumah Tangga", "Buruh Harian Lepas", "Buruh Tani / Perkebunan",
                    "Buruh Nelayan / Perikanan", "Buruh Peternakan", "Pembantu Rumah Tangga",
                    "Tukang Gigi", "Tabib", "Paraji", "Mekanik", "Sopir", "Tukang Listrik", "Tukang Batu",
                    "Tukang Kayu", "Tukang Las / Pandai Besi", "Tukang Sol Sepatu", "Tukang Jahit",
                    "Tukang Cukur", "Penata Rambut", "Penata Rias", "Penata Busana", "Seniman",
                    "Ustadz / Mubaligh", "Perdagangan", "Pedagang", "Petani / Pekebun", "Peternak",
                    "Nelayan / Perikanan", "Industri", "Konstruksi", "Transportasi", "Guru", "Perawat",
                    "Bidan", "Karyawan Swasta", "Karyawan Honorer", "Tenaga Tata Usaha", "Operator",
                    "Wartawan", "Pensiunan"
                ]
                pk_ayah = st.selectbox("Pekerjaan Ayah", [p for p in pk_list if p != "Ibu Rumah Tangga"])
                pk_ibu = st.selectbox("Pekerjaan Ibu", pk_list)
                ph_opts = [
                    "Tidak Berpenghasilan", "< Rp 1.000.000 / bulan",
                    "Rp 1.000.000 – Rp 2.500.000 / bulan", "Rp 2.500.001 – Rp 4.000.000 / bulan",
                    "> Rp 4.000.000 / bulan"
                ]
                ph_ayah = st.selectbox("Tingkat Penghasilan Ayah", ph_opts)
                ph_ibu = st.selectbox("Tingkat Penghasilan Ibu", ph_opts)
                tanggungan_s = st.selectbox("Jumlah Tanggungan", [">6", "5", "4", "3", "2", "1"])
                prestasi_s = st.selectbox("Prestasi Siswa", ["Tingkat Nasional", "Tingkat Provinsi", "Tingkat Kabupaten/Kota", "Tingkat Sekolah", "Tidak Ada Prestasi"])

            with c3:
                rumah_s = st.selectbox("Kepemilikan Rumah", ["Bebas Sewa / Menumpang", "Kontrak / Sewa", "Milik Sendiri", "Rumah Dinas"])
                listrik_s = st.selectbox("Sumber Listrik", ["Tidak Ada Listrik", "Menumpang (Sambungan dari pihak lain)", "Genset / Mandiri", "PLN"])
                tanah_s = st.selectbox("Luas Tanah", ["Tidak Memiliki Tanah (0 M2)", "Sangat Sempit / Padat (< 50 M2)", "Sederhana / Standar Subsidi (50-100 M2)", "Menengah Luas (101-200 M2)", "Sangat Luas (> 200 M2)"])
                bangunan_s = st.selectbox("Sumber / Luas Bangunan", ["Sangat Sempit / Hunian Darurat (< 21 M2)", "Kecil / Standar MBR (21 - 36 M2)", "Sederhana Menengah (37-60 M2)", "Menengah Luas (61-100 M2)", "Besar (> 100 M2)"])
                air_s = st.selectbox("Sumber Air", ["Mata Air", "Sungai / Danau / Waduk", "Air Hujan", "Sumur Gali Terlindung", "Sumur Gali Tidak Terlindung", "Sumur Bor / Pompa Listrik", "Air Isi Ulang (Depot)", "Air Kemasan Bermerek", "Leding / PDAM"])
                mck_s = st.selectbox("MCK", ["Berbagi Pakai", "Kepemilikan Sendiri Diluar", "Kepemilikan Sendiri Didalam"])
                jarak_s = st.number_input("Jarak Pusat Kota (KM)", min_value=1.0, max_value=60.0, value=float(me.get("jarak_pusat_kota_km") or 10.0), step=0.5)

            btn_simpan_mhs = st.form_submit_button("💾 Simpan Data & Hitung Kelayakan FDSS Secara Real-Time", use_container_width=True)

        if btn_simpan_mhs:
            payload = {
                "Aktif DTSEN": dtsen_s, "Desil DTSEN": desil_s, "No. KIP": kip_s, "No. KKS": kks_s,
                "Pekerjaan Ayah": pk_ayah, "Pekerjaan Ibu": pk_ibu,
                "Penghasilan Ayah": ph_ayah, "Penghasilan Ibu": ph_ibu,
                "Kepemilikan Rumah": rumah_s, "Sumber Listrik": listrik_s,
                "Luas Tanah": tanah_s, "Luas Bangunan": bangunan_s,
                "Sumber Air": air_s, "MCK": mck_s,
                "Prestasi Siswa": prestasi_s, "Jumlah Tanggungan": tanggungan_s,
                "Jarak Pusat Kota (KM)": jarak_s
            }
            res = evaluate_applicant(payload, cfg)
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            conn = get_db_connection()
            conn.execute("""
                INSERT INTO calon_pendaftar (
                    no_pendaftaran, nik, nama_siswa, asal_sekolah, prodi, aktif_dtsen, desil_dtsen,
                    no_kip, no_kks, pekerjaan_ayah, pekerjaan_ibu, penghasilan_ayah, penghasilan_ibu,
                    kepemilikan_rumah, sumber_listrik, luas_tanah, luas_bangunan, sumber_air, mck,
                    prestasi_siswa, jumlah_tanggungan, jarak_pusat_kota_km, status_verifikasi, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Menunggu Verifikasi', ?)
                ON CONFLICT(no_pendaftaran) DO UPDATE SET
                    nik=excluded.nik, nama_siswa=excluded.nama_siswa, asal_sekolah=excluded.asal_sekolah,
                    prodi=excluded.prodi, aktif_dtsen=excluded.aktif_dtsen, desil_dtsen=excluded.desil_dtsen,
                    no_kip=excluded.no_kip, no_kks=excluded.no_kks, pekerjaan_ayah=excluded.pekerjaan_ayah,
                    pekerjaan_ibu=excluded.pekerjaan_ibu, penghasilan_ayah=excluded.penghasilan_ayah,
                    penghasilan_ibu=excluded.penghasilan_ibu, kepemilikan_rumah=excluded.kepemilikan_rumah,
                    sumber_listrik=excluded.sumber_listrik, luas_tanah=excluded.luas_tanah,
                    luas_bangunan=excluded.luas_bangunan, sumber_air=excluded.sumber_air, mck=excluded.mck,
                    prestasi_siswa=excluded.prestasi_siswa, jumlah_tanggungan=excluded.jumlah_tanggungan,
                    jarak_pusat_kota_km=excluded.jarak_pusat_kota_km, updated_at=excluded.updated_at
            """, (
                no_pend, nik_s, nama_s, sekolah_s, prodi_s, dtsen_s, desil_s, kip_s, kks_s,
                pk_ayah, pk_ibu, ph_ayah, ph_ibu, rumah_s, listrik_s, tanah_s, bangunan_s,
                air_s, mck_s, prestasi_s, tanggungan_s, jarak_s, now_str
            ))
            conn.execute("""
                INSERT OR REPLACE INTO hasil_evaluasi_fdss (
                    no_pendaftaran, skor_pakar, indeks_fuzzy, kategori_keputusan,
                    flag_gugur, flag_validasi_data, keterangan, rincian_json, evaluated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                no_pend, res["Skor_Pakar"], res["Indeks_Fuzzy"], res["Kategori_Keputusan"],
                1 if res["Flag_Gugur"] else 0,
                1 if res.get("Flag_Validasi_Data", False) else 0,
                res["Keterangan"], json.dumps(res["Detail_Poin"]), now_str
            ))
            conn.commit()
            conn.close()
            st.success("Data pendaftaran Anda telah tersimpan secara real-time di database dan dievaluasi oleh mesin FDSS!")
            st.rerun()

    with tab_hasil_saya:
        if df_eval_me.empty:
            st.info("Anda belum melengkapi biodata pengajuan KIP Kuliah.")
        else:
            ev = df_eval_me.iloc[0]
            col_m1, col_m2 = st.columns([1, 1.3])
            with col_m1:
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=float(ev["indeks_fuzzy"]),
                    domain={"x": [0, 1], "y": [0, 1]},
                    title={"text": f"Indeks Fuzzy ({ev['kategori_keputusan']})"},
                    gauge={
                        "axis": {"range": [0, 1]},
                        "bar": {"color": "#1E3E62"},
                        "steps": [
                            {"range": [0, 0.40], "color": "#FEE2E2"},
                            {"range": [0.40, 0.55], "color": "#FEF3C7"},
                            {"range": [0.55, 0.75], "color": "#DBEAFE"},
                            {"range": [0.75, 1.0], "color": "#D1FAE5"}
                        ]
                    }
                ))
                fig_gauge.update_layout(height=300, margin=dict(t=40, b=10))
                st.plotly_chart(fig_gauge, use_container_width=True)
                st.metric("Skor Pakar Total", f"{ev['skor_pakar']} Poin")
                st.info(f"**Status Verifikasi Operator:** {me.get('status_verifikasi', '-')}")

            with col_m2:
                rincian = json.loads(ev["rincian_json"])
                df_rad = pd.DataFrame({"Kriteria": list(rincian.keys()), "Poin": list(rincian.values())})
                fig_rad = px.line_polar(df_rad, r="Poin", theta="Kriteria", line_close=True, title="Profil Kontribusi Kriteria Anda")
                fig_rad.update_traces(fill="toself", line_color="#059669")
                fig_rad.update_layout(height=320)
                st.plotly_chart(fig_rad, use_container_width=True)

                dim_tertinggi = max(rincian, key=rincian.get) if rincian else "-"
                st.info(f"💡 **Diagnosis Otomatis Profil Anda:** Kontribusi bobot terbesar pada evaluasi Anda berasal dari dimensi **{dim_tertinggi}** ({rincian.get(dim_tertinggi, 0)} poin). Status validasi akhir: *{ev['keterangan']}*.")

            if not df_sk_me.empty:
                st.success(f"🎉 SELAMAT! Anda telah ditetapkan dalam SK Final Nomor **{df_sk_me.iloc[0]['nomor_sk']}** sebagai Penerima KIP Kuliah Universitas Lembah Dempo.")


# ==============================================================================
# PORTAL 4: KHUSUS OPERATOR SELEKSI
# ==============================================================================
elif selected_portal == "📋 Portal Operator Seleksi":
    st.subheader("📋 Portal Operator Verifikasi & Seleksi KIP Kuliah")
    tab_op1, tab_op2, tab_op3 = st.tabs([
        "✅ Verifikasi Berkas & Nominasi Calon Penerima",
        "📂 Import Massal Data Pendaftar (Excel)",
        "🏅 Daftar Calon Penerima Terverifikasi"
    ])

    with tab_op1:
        conn = get_db_connection()
        df_all_op = pd.read_sql_query("""
            SELECT p.no_pendaftaran, p.nama_siswa, p.asal_sekolah, p.prodi, p.desil_dtsen,
                  p.status_verifikasi, e.skor_pakar, e.indeks_fuzzy,
                  e.kategori_keputusan, e.flag_gugur, e.flag_validasi_data, e.peringkat_fdss
            FROM calon_pendaftar p
            LEFT JOIN hasil_evaluasi_fdss e
                ON p.no_pendaftaran = e.no_pendaftaran
            ORDER BY
                COALESCE(e.flag_gugur, 1) ASC,
                e.indeks_fuzzy DESC,
                e.skor_pakar DESC,
                p.no_pendaftaran ASC
        """, conn)
        conn.close()

        st.dataframe(df_all_op, use_container_width=True, hide_index=True)

        if not df_all_op.empty:
            st.markdown("#### Form Verifikasi & Nominasi Kandidat")
            c_op1, c_op2, c_op3 = st.columns([1.2, 1, 1.5])
            with c_op1:
                pilih_id = st.selectbox("Pilih Nomor Pendaftaran:", df_all_op["no_pendaftaran"].tolist())
            with c_op2:
                status_v = st.selectbox("Keputusan Verifikasi:", ["Terverifikasi", "Berkas Tidak Valid", "Menunggu Verifikasi"])
            with c_op3:
                catatan_v = st.text_input("Catatan Verifikasi Lapangan/Berkas:", value="Dokumen fisik & DTSEN sesuai")

            if st.button("💾 Simpan Verifikasi & Masukkan ke Calon Penerima", use_container_width=True):
                row_sel = df_all_op[df_all_op["no_pendaftaran"] == pilih_id].iloc[0]
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                conn = get_db_connection()
                conn.execute("UPDATE calon_pendaftar SET status_verifikasi = ?, catatan_operator = ?, updated_at = ? WHERE no_pendaftaran = ?",
                             (status_v, catatan_v, now_str, pilih_id))

                if (status_v == "Terverifikasi" and pd.notna(row_sel["flag_gugur"])
                    and int(row_sel["flag_gugur"]) == 0
                    and pd.notna(row_sel["flag_validasi_data"])
                    and int(row_sel["flag_validasi_data"]) == 0):


                    # Hitung posisi kandidat berdasarkan urutan FDSS
                    # Hanya kandidat valid dan dari program studi yang sama.
                    df_peringkat = df_all_op[
                        (pd.to_numeric(df_all_op["flag_gugur"], errors="coerce") == 0)
                        & (pd.to_numeric(df_all_op["flag_validasi_data"], errors="coerce").fillna(1) == 0)
                        & (df_all_op["prodi"] == row_sel["prodi"])
                    ].copy()

                    # Pastikan nilai penilaian bertipe numerik.
                    df_peringkat["indeks_fuzzy"] = pd.to_numeric(
                        df_peringkat["indeks_fuzzy"],
                        errors="coerce"
                    )

                    df_peringkat["skor_pakar"] = pd.to_numeric(
                        df_peringkat["skor_pakar"],
                        errors="coerce"
                    )

                    # Kandidat yang belum mempunyai hasil evaluasi tidak diberi peringkat.
                    df_peringkat = df_peringkat.dropna(
                        subset=["indeks_fuzzy", "skor_pakar"]
                    )

                    # Urutkan berdasarkan Indeks Fuzzy, Skor Pakar,
                    # kemudian Nomor Pendaftaran sebagai pengurutan tambahan.
                    df_peringkat = df_peringkat.sort_values(
                        by=["indeks_fuzzy", "skor_pakar", "no_pendaftaran"],
                        ascending=[False, False, True]
                    ).reset_index(drop=True)

                    # Peringkat menggunakan metode minimum.
                    # Kandidat dengan Indeks Fuzzy sama mendapatkan peringkat sama.
                    df_peringkat["peringkat_fdss"] = (
                        df_peringkat["indeks_fuzzy"]
                        .rank(method="min", ascending=False)
                        .astype(int)
                    )

                    # Pastikan kandidat yang sedang diproses memiliki peringkat.
                    baris_kandidat = df_peringkat[
                        df_peringkat["no_pendaftaran"] == pilih_id
                    ]

                    if baris_kandidat.empty:
                        conn.rollback()
                        conn.close()
                        st.error(
                            "Kandidat tidak dapat diberi peringkat karena "
                            "hasil evaluasi FDSS tidak tersedia atau tidak valid."
                        )
                        st.stop()

                    peringkat_kandidat = int(
                        baris_kandidat["peringkat_fdss"].iloc[0]
                    )

                    # Peringkat FDSS global: tie ditentukan oleh indeks fuzzy
                    # dan skor pakar sekaligus, mengikuti Tahap 5.
                    df_global = df_all_op[
                        (pd.to_numeric(df_all_op["flag_gugur"], errors="coerce") == 0)
                        & (pd.to_numeric(df_all_op["flag_validasi_data"], errors="coerce").fillna(1) == 0)
                    ].copy()
                    df_global["indeks_fuzzy"] = pd.to_numeric(df_global["indeks_fuzzy"], errors="coerce")
                    df_global["skor_pakar"] = pd.to_numeric(df_global["skor_pakar"], errors="coerce")
                    df_global = df_global.dropna(subset=["indeks_fuzzy", "skor_pakar"])
                    df_global = df_global.sort_values(
                        by=["indeks_fuzzy", "skor_pakar", "no_pendaftaran"],
                        ascending=[False, False, True]
                    ).reset_index(drop=True)
                    df_global["_posisi"] = range(1, len(df_global) + 1)
                    df_global["_peringkat_global"] = df_global.groupby(
                        ["indeks_fuzzy", "skor_pakar"], sort=False
                    )["_posisi"].transform("min").astype(int)
                    baris_global = df_global[df_global["no_pendaftaran"] == pilih_id]
                    if baris_global.empty:
                        conn.rollback()
                        conn.close()
                        st.error("Peringkat global FDSS belum tersedia. Jalankan evaluasi ulang terlebih dahulu.")
                        st.stop()
                    peringkat_global = int(baris_global["_peringkat_global"].iloc[0])

                    conn.execute("""
                        INSERT OR REPLACE INTO calon_penerima (
                            no_pendaftaran, nama_siswa, prodi, indeks_fuzzy,
                            peringkat_prodi, diverifikasi_oleh, tanggal_nominasi,
                            status_rekomendasi, peringkat_fdss
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Direkomendasikan', ?)
                    """, (
                        pilih_id,
                        row_sel["nama_siswa"],
                        row_sel["prodi"],
                        float(row_sel["indeks_fuzzy"]),
                        peringkat_kandidat,
                        st.session_state.username,
                        now_str,
                        peringkat_global
                    ))

                else:
                    conn.execute(
                        "DELETE FROM calon_penerima WHERE no_pendaftaran = ?",
                        (pilih_id,)
                )
                conn.commit()
                conn.close()
                st.success(f"Status verifikasi untuk {pilih_id} berhasil diperbarui secara real-time!")
                st.rerun()

    with tab_op2:
        up_file = st.file_uploader("Unggah File Excel Pendaftar (.xlsx)", type=["xlsx"])
        if up_file and st.button("🚀 Proses & Simpan Massal ke Database"):
            df_u = pd.read_excel(up_file)
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM calon_pendaftar")
            base_idx = cur.fetchone()[0]

            for i, r in df_u.iterrows():
                no_p = str(r.get("No_Pendaftaran", f"KIP2026-{str(base_idx + i + 1).zfill(4)}"))
                res = evaluate_applicant(r, cfg)
                col_b = "Luas Bangunan" if "Luas Bangunan" in r else "Sumber Bangunan"
                cur.execute("""
                    INSERT INTO calon_pendaftar (
                        no_pendaftaran, nik, nama_siswa, asal_sekolah, prodi, aktif_dtsen, desil_dtsen,
                        no_kip, no_kks, pekerjaan_ayah, pekerjaan_ibu, penghasilan_ayah, penghasilan_ibu,
                        kepemilikan_rumah, sumber_listrik, luas_tanah, luas_bangunan, sumber_air, mck,
                        prestasi_siswa, jumlah_tanggungan, jarak_pusat_kota_km, status_verifikasi, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Menunggu Verifikasi', ?)
                    ON CONFLICT(no_pendaftaran) DO UPDATE SET
                        nik=excluded.nik, nama_siswa=excluded.nama_siswa, asal_sekolah=excluded.asal_sekolah,
                        prodi=excluded.prodi, aktif_dtsen=excluded.aktif_dtsen, desil_dtsen=excluded.desil_dtsen,
                        no_kip=excluded.no_kip, no_kks=excluded.no_kks, pekerjaan_ayah=excluded.pekerjaan_ayah,
                        pekerjaan_ibu=excluded.pekerjaan_ibu, penghasilan_ayah=excluded.penghasilan_ayah,
                        penghasilan_ibu=excluded.penghasilan_ibu, kepemilikan_rumah=excluded.kepemilikan_rumah,
                        sumber_listrik=excluded.sumber_listrik, luas_tanah=excluded.luas_tanah,
                        luas_bangunan=excluded.luas_bangunan, sumber_air=excluded.sumber_air, mck=excluded.mck,
                        prestasi_siswa=excluded.prestasi_siswa, jumlah_tanggungan=excluded.jumlah_tanggungan,
                        jarak_pusat_kota_km=excluded.jarak_pusat_kota_km, updated_at=excluded.updated_at
                """, (
                    no_p, str(r.get("NIK", "-")), str(r.get("Nama Siswa", "-")), str(r.get("Asal Sekolah", "-")),
                    str(r.get("Pilihan Prodi 1", "-")), str(r.get("Aktif DTSEN", "-")), str(r.get("Desil DTSEN", "-")),
                    str(r.get("No. KIP", "-")), str(r.get("No. KKS", "-")), str(r.get("Pekerjaan Ayah", "-")),
                    str(r.get("Pekerjaan Ibu", "-")), str(r.get("Penghasilan Ayah", "-")), str(r.get("Penghasilan Ibu", "-")),
                    str(r.get("Kepemilikan Rumah", "-")), str(r.get("Sumber Listrik", "-")), str(r.get("Luas Tanah", "-")),
                    str(r.get(col_b, "-")), str(r.get("Sumber Air", "-")), str(r.get("MCK", "-")),
                    str(r.get("Prestasi Siswa", "-")), str(r.get("Jumlah Tanggungan", "-")),
                    pd.to_numeric(r.get("Jarak Pusat Kota (KM)", r.get("Jarak Pusat Kota", None)), errors="coerce"), now_str
                ))
                cur.execute("""
                    INSERT OR REPLACE INTO hasil_evaluasi_fdss (
                        no_pendaftaran, skor_pakar, indeks_fuzzy, kategori_keputusan,
                        flag_gugur, flag_validasi_data, keterangan, rincian_json, evaluated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    no_p, res["Skor_Pakar"], res["Indeks_Fuzzy"], res["Kategori_Keputusan"],
                    1 if res["Flag_Gugur"] else 0,
                    1 if res.get("Flag_Validasi_Data", False) else 0,
                    res["Keterangan"], json.dumps(res["Detail_Poin"]), now_str
                ))
            conn.commit()
            conn.close()
            st.success(f"Berhasil memproses {len(df_u)} pendaftar baru secara real-time!")
            st.rerun()

    with tab_op3:
        conn = get_db_connection()
        df_nom = pd.read_sql_query("SELECT * FROM calon_penerima ORDER BY indeks_fuzzy DESC", conn)
        conn.close()
        st.dataframe(df_nom, use_container_width=True, hide_index=True)

        if not df_nom.empty:
            fig_rank = px.bar(
                df_nom.head(20), x="indeks_fuzzy", y="nama_siswa", color="prodi", orientation="h",
                title="Top 20 Peringkat Kandidat Terverifikasi Berdasarkan Indeks Fuzzy",
                labels={"indeks_fuzzy": "Indeks Kelayakan Fuzzy", "nama_siswa": "Nama Kandidat"}
            )
            fig_rank.update_layout(yaxis=dict(autorange="reversed"), height=480)
            st.plotly_chart(fig_rank, use_container_width=True)


# ==============================================================================
# PORTAL 5: KHUSUS ADMINISTRATOR SISTEM
# ==============================================================================
elif selected_portal == "🛡️ Portal Administrator":
    st.subheader("🛡️ Portal Administrator Utama & Penetapan Final SK")
    tab_adm1, tab_adm2, tab_adm3, tab_adm4 = st.tabs([
        "📜 Penetapan Final Seleksi (SK Penerima)",
        "👥 Manajemen Akun (Admin/Operator/Mahasiswa)",
        "⚙️ Kalibrasi Bobot Pakar & Fuzzy",
        "🛡️ Safe-Update & Backup Database"
    ])

    with tab_adm1:
        st.markdown("#### Penetapan Resmi Penerima KIP Kuliah Berdasarkan Kuota")
        conn = get_db_connection()
        df_kandidat_siap = pd.read_sql_query("""
            SELECT c.no_pendaftaran, c.nama_siswa, p.asal_sekolah, c.prodi, c.indeks_fuzzy
            FROM calon_penerima c
            JOIN calon_pendaftar p ON c.no_pendaftaran = p.no_pendaftaran
            ORDER BY c.indeks_fuzzy DESC
        """, conn)
        conn.close()

        c_sk1, c_sk2 = st.columns(2)
        with c_sk1:
            nomor_sk_input = st.text_input("Nomor Surat Keputusan (SK) Rektor:", value="SK/042/UNIVED-KIP/2026")
        with c_sk2:
            kuota_input = st.number_input("Jumlah Kuota Penerima Ditetapkan:", min_value=1, max_value=500, value=min(10, max(1, len(df_kandidat_siap))))

        if st.button("🏅 Tetapkan & Publikasikan Hasil Final ke Portal Umum", use_container_width=True):
            if df_kandidat_siap.empty:
                st.warning("Belum ada calon penerima yang diverifikasi oleh Operator.")
            else:
                terpilih = df_kandidat_siap.head(int(kuota_input))
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                conn = get_db_connection()

                try:
                    conn.execute("BEGIN")

                    # Pertahankan penetapan SK yang sudah ada untuk pendaftar lain.
                    daftar_terpilih = [str(x) for x in terpilih["no_pendaftaran"].tolist()]
                    for no_lama in daftar_terpilih:
                        conn.execute("DELETE FROM penetapan_final WHERE no_pendaftaran = ?", (no_lama,))

                    for _, r in terpilih.iterrows():
                        conn.execute("""
                            INSERT INTO penetapan_final (
                                nomor_sk, no_pendaftaran, nama_siswa, asal_sekolah,
                                prodi, indeks_fuzzy, status_penetapan,
                                ditetapkan_oleh, tanggal_penetapan
                            ) VALUES (?, ?, ?, ?, ?, ?,
                                'DITETAPKAN SEBAGAI PENERIMA KIP KULIAH', ?, ?)
                        """, (
                            nomor_sk_input,
                            r["no_pendaftaran"],
                            r["nama_siswa"],
                            r["asal_sekolah"],
                            r["prodi"],
                            float(r["indeks_fuzzy"]),
                            st.session_state.username,
                            now_str
                        ))

                    jumlah_final = conn.execute(
                        "SELECT COUNT(*) FROM penetapan_final"
                    ).fetchone()[0]

                    if jumlah_final != len(terpilih):
                        raise RuntimeError("Jumlah penetapan final tidak sesuai.")

                    conn.commit()

                except Exception as e:
                    conn.rollback()
                    st.error(f"Penetapan SK gagal. Data sebelumnya tetap dipertahankan. Detail: {e}")
                    st.stop()

                finally:
                    conn.close()

                st.success(
                    f"Sebanyak {len(terpilih)} mahasiswa resmi ditetapkan "
                    f"dalam {nomor_sk_input}."
                )
                st.rerun()
                st.success(f"Sebanyak {len(terpilih)} mahasiswa resmi ditetapkan dalam {nomor_sk_input} secara real-time!")
                st.rerun()

    with tab_adm2:
        conn = get_db_connection()
        df_users = pd.read_sql_query("SELECT user_id, username, nama_lengkap, role, no_pendaftaran, created_at FROM users", conn)
        conn.close()
        st.dataframe(df_users, use_container_width=True, hide_index=True)

        with st.form("tambah_staf_form"):
            st.markdown("**Tambah Akun Operator / Admin Baru**")
            u_new = st.text_input("Username Baru")
            n_new = st.text_input("Nama Lengkap")
            r_new = st.selectbox("Peran (Role)", ["operator", "admin"])
            p_new = st.text_input("Password", type="password")
            if st.form_submit_button("Tambah Pengguna"):
                if u_new and p_new:
                    conn = get_db_connection()
                    conn.execute("INSERT OR IGNORE INTO users (username, password_hash, nama_lengkap, role, created_at) VALUES (?, ?, ?, ?, ?)",
                                 (u_new.strip(), hash_pwd(p_new), n_new.strip(), r_new, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                    conn.commit()
                    conn.close()
                    st.success("Akun staf berhasil ditambahkan!")
                    st.rerun()

    with tab_adm3:
        st.markdown("#### Parameter Bobot Pakar & Fungsi Keanggotaan Fuzzy")
        c_cfg1, c_cfg2 = st.columns(2)
        with c_cfg1:
            b_dtsen = st.number_input("Bobot Aktif DTSEN", value=int(cfg["bobot_khusus"]["aktif_dtsen"]))
            b_kip = st.number_input("Bobot No. KIP", value=int(cfg["bobot_khusus"]["no_kip"]))
            b_kks = st.number_input("Bobot No. KKS", value=int(cfg["bobot_khusus"]["no_kks"]))
            d1 = st.number_input("Bobot Desil 1", value=int(cfg["bobot_khusus"]["desil"]["1"]))
            d2 = st.number_input("Bobot Desil 2", value=int(cfg["bobot_khusus"]["desil"]["2"]))
            d3 = st.number_input("Bobot Desil 3", value=int(cfg["bobot_khusus"]["desil"]["3"]))
            d4 = st.number_input("Bobot Desil 4", value=int(cfg["bobot_khusus"]["desil"]["4"]))
        with c_cfg2:
            f_sl = st.slider("Batas Minimum Sangat Layak", 0.50, 0.95, float(cfg["fuzzy_membership"]["ambang_kategori"]["sangat_layak_min"]))
            f_l = st.slider("Batas Minimum Layak", 0.30, 0.80, float(cfg["fuzzy_membership"]["ambang_kategori"]["layak_min"]))
            f_d = st.slider("Batas Minimum Dipertimbangkan", 0.10, 0.60, float(cfg["fuzzy_membership"]["ambang_kategori"]["dipertimbangkan_min"]))

            urutan_fuzzy_valid = (
                0 <= f_d <= f_l <= f_sl <= 1
            )

            if not urutan_fuzzy_valid:
                st.error(
                    "Batas fuzzy tidak valid. Urutannya harus: "
                    "Dipertimbangkan ≤ Layak ≤ Sangat Layak."
                )

            if st.button(
                "🔄 Simpan Aturan & Hitung Ulang Seluruh Data (Tanpa Menghapus Data)",
                use_container_width=True
            ):
                if not urutan_fuzzy_valid:
                    st.error(
                        "Aturan tidak disimpan karena urutan batas fuzzy tidak valid."
                    )
                else:
                    cfg["bobot_khusus"]["aktif_dtsen"] = b_dtsen
                    cfg["bobot_khusus"]["no_kip"] = b_kip
                    cfg["bobot_khusus"]["no_kks"] = b_kks
                    cfg["bobot_khusus"]["desil"] = {
                        "1": d1,
                        "2": d2,
                        "3": d3,
                        "4": d4
                    }

                    cfg.setdefault("fuzzy_membership", {})

                    cfg["fuzzy_membership"].update({
                        "sangat_layak_min": f_sl,
                        "layak_min": f_l,
                        "dipertimbangkan_min": f_d
                    })

                    cfg.setdefault("identitas_sistem", {})["terakhir_diperbarui"] = datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                    cfg["last_updated"] = cfg["identitas_sistem"]["terakhir_diperbarui"]

                    # Backup database sebelum aturan baru diterapkan.
                    os.makedirs(os.path.join(os.path.dirname(DB_FILE), "..", "05_SISTEM_UPDATE_AMAN", "backup_otomatis"), exist_ok=True)
                    backup_name = "Backup_Sebelum_Update_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".db"
                    backup_path = os.path.join(os.path.dirname(DB_FILE), "..", "05_SISTEM_UPDATE_AMAN", "backup_otomatis", backup_name)
                    if os.path.exists(DB_FILE):
                        src_conn = sqlite3.connect(DB_FILE)
                        dst_conn = sqlite3.connect(backup_path)
                        src_conn.backup(dst_conn)
                        dst_conn.close()
                        src_conn.close()

                    versi_lama = str(cfg.get("identitas_sistem", {}).get("versi", "tidak diketahui"))
                    cfg.setdefault("identitas_sistem", {})["terakhir_diperbarui"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    cfg["last_updated"] = cfg["identitas_sistem"]["terakhir_diperbarui"]
                    konfigurasi_json = json.dumps(cfg, ensure_ascii=False, sort_keys=True)
                    hash_konfigurasi = hashlib.sha256(konfigurasi_json.encode("utf-8")).hexdigest()

                    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                        f.write(konfigurasi_json)

                    conn = get_db_connection()

                    try:
                        df_re = pd.read_sql_query(
                            "SELECT * FROM calon_pendaftar", conn
                        )

                        for _, r in df_re.iterrows():
                            mapped = {
                                "Aktif DTSEN": r["aktif_dtsen"],
                                "Desil DTSEN": r["desil_dtsen"],
                                "No. KIP": r["no_kip"],
                                "No. KKS": r["no_kks"],
                                "Pekerjaan Ayah": r["pekerjaan_ayah"],
                                "Pekerjaan Ibu": r["pekerjaan_ibu"],
                                "Penghasilan Ayah": r["penghasilan_ayah"],
                                "Penghasilan Ibu": r["penghasilan_ibu"],
                                "Kepemilikan Rumah": r["kepemilikan_rumah"],
                                "Sumber Listrik": r["sumber_listrik"],
                                "Luas Tanah": r["luas_tanah"],
                                "Luas Bangunan": r["luas_bangunan"],
                                "Sumber Air": r["sumber_air"],
                                "MCK": r["mck"],
                                "Prestasi Siswa": r["prestasi_siswa"],
                                "Jumlah Tanggungan": r["jumlah_tanggungan"],
                                "Jarak Pusat Kota (KM)": r["jarak_pusat_kota_km"]
                            }

                            res = evaluate_applicant(mapped, cfg)

                            conn.execute("""
                                INSERT INTO hasil_evaluasi_fdss (
                                    no_pendaftaran, skor_pakar, indeks_fuzzy, kategori_keputusan,
                                    flag_gugur, flag_validasi_data, keterangan, rincian_json, evaluated_at
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                                ON CONFLICT(no_pendaftaran) DO UPDATE SET
                                    skor_pakar=excluded.skor_pakar,
                                    indeks_fuzzy=excluded.indeks_fuzzy,
                                    kategori_keputusan=excluded.kategori_keputusan,
                                    flag_gugur=excluded.flag_gugur,
                                    flag_validasi_data=excluded.flag_validasi_data,
                                    keterangan=excluded.keterangan,
                                    rincian_json=excluded.rincian_json,
                                    evaluated_at=excluded.evaluated_at
                            """, (
                                r["no_pendaftaran"],
                                res["Skor_Pakar"],
                                res["Indeks_Fuzzy"],
                                res["Kategori_Keputusan"],
                                1 if res["Flag_Gugur"] else 0,
                                1 if res.get("Flag_Validasi_Data", False) else 0,
                                res["Keterangan"],
                                json.dumps(res["Detail_Poin"]),
                                cfg.get("last_updated", cfg.get("identitas_sistem", {}).get("terakhir_diperbarui", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                            ))

                        # Perbarui peringkat FDSS global sesuai Tahap 4/5:
                        # indeks fuzzy DESC, skor pakar DESC, nomor pendaftaran ASC.
                        conn.execute("""
                            UPDATE hasil_evaluasi_fdss
                            SET peringkat_fdss = 0
                            WHERE COALESCE(flag_gugur, 1) = 1
                               OR COALESCE(flag_validasi_data, 1) = 1
                        """)
                        df_rank_global = pd.read_sql_query("""
                            SELECT no_pendaftaran, indeks_fuzzy, skor_pakar
                            FROM hasil_evaluasi_fdss
                            WHERE COALESCE(flag_gugur, 1) = 0
                              AND COALESCE(flag_validasi_data, 1) = 0
                              AND indeks_fuzzy IS NOT NULL
                              AND skor_pakar IS NOT NULL
                        """, conn)
                        if not df_rank_global.empty:
                            df_rank_global["indeks_fuzzy"] = pd.to_numeric(df_rank_global["indeks_fuzzy"], errors="coerce")
                            df_rank_global["skor_pakar"] = pd.to_numeric(df_rank_global["skor_pakar"], errors="coerce")
                            df_rank_global = df_rank_global.dropna(subset=["indeks_fuzzy", "skor_pakar"])
                            df_rank_global = df_rank_global.sort_values(
                                by=["indeks_fuzzy", "skor_pakar", "no_pendaftaran"],
                                ascending=[False, False, True]
                            ).reset_index(drop=True)
                            df_rank_global["_posisi"] = range(1, len(df_rank_global) + 1)
                            df_rank_global["peringkat_fdss"] = df_rank_global.groupby(
                                ["indeks_fuzzy", "skor_pakar"], sort=False
                            )["_posisi"].transform("min").astype(int)
                            for _, item_rank in df_rank_global.iterrows():
                                conn.execute(
                                    "UPDATE hasil_evaluasi_fdss SET peringkat_fdss = ? WHERE no_pendaftaran = ?",
                                    (int(item_rank["peringkat_fdss"]), item_rank["no_pendaftaran"])
                                )

                        # ==================================================
                        # SINKRONISASI HASIL BATCH RE-EVALUATION
                        # DENGAN TABEL CALON_PENERIMA
                        # ==================================================

                        # Hapus nominasi yang tidak lagi memenuhi syarat.
                        conn.execute("""
                            DELETE FROM calon_penerima
                            WHERE no_pendaftaran NOT IN (
                                SELECT p.no_pendaftaran
                                FROM calon_pendaftar p
                                INNER JOIN hasil_evaluasi_fdss e
                                    ON p.no_pendaftaran = e.no_pendaftaran
                                WHERE p.status_verifikasi = 'Terverifikasi'
                                  AND COALESCE(e.flag_gugur, 1) = 0
                                  AND COALESCE(e.flag_validasi_data, 1) = 0
                                  AND e.indeks_fuzzy IS NOT NULL
                                  AND e.skor_pakar IS NOT NULL
                            )
                        """)

                        # Ambil nominasi yang masih valid.
                        df_nom_re = pd.read_sql_query("""
                            SELECT
                                c.no_pendaftaran,
                                c.prodi,
                                e.indeks_fuzzy,
                                e.skor_pakar,
                                e.peringkat_fdss
                            FROM calon_penerima c
                            INNER JOIN calon_pendaftar p
                                ON c.no_pendaftaran = p.no_pendaftaran
                            INNER JOIN hasil_evaluasi_fdss e
                                ON c.no_pendaftaran = e.no_pendaftaran
                            WHERE p.status_verifikasi = 'Terverifikasi'
                              AND COALESCE(e.flag_gugur, 1) = 0
                              AND COALESCE(e.flag_validasi_data, 1) = 0
                        """, conn)

                        # Perbarui nilai dan peringkat per program studi.
                        if not df_nom_re.empty:
                            df_nom_re["indeks_fuzzy"] = pd.to_numeric(
                                df_nom_re["indeks_fuzzy"],
                                errors="coerce"
                            )
                            df_nom_re["skor_pakar"] = pd.to_numeric(
                                df_nom_re["skor_pakar"],
                                errors="coerce"
                            )

                            df_nom_re = df_nom_re.dropna(
                                subset=["indeks_fuzzy", "skor_pakar"]
                            )

                            for prodi, grup in df_nom_re.groupby(
                                "prodi",
                                dropna=False
                            ):
                                grup = grup.sort_values(
                                    by=[
                                        "indeks_fuzzy",
                                        "skor_pakar",
                                        "no_pendaftaran"
                                    ],
                                    ascending=[False, False, True]
                                ).copy()

                                grup["peringkat_baru"] = (
                                    grup["indeks_fuzzy"]
                                    .rank(
                                        method="min",
                                        ascending=False
                                    )
                                    .astype(int)
                                )

                                for _, kandidat in grup.iterrows():
                                    conn.execute("""
                                        UPDATE calon_penerima
                                        SET indeks_fuzzy = ?,
                                            peringkat_prodi = ?,
                                            peringkat_fdss = ?
                                        WHERE no_pendaftaran = ?
                                    """, (
                                        float(kandidat["indeks_fuzzy"]),
                                        int(kandidat["peringkat_baru"]),
                                        int(kandidat["peringkat_fdss"]),
                                        kandidat["no_pendaftaran"]
                                    ))

                        conn.execute("""
                            INSERT INTO audit_rules (
                                waktu_perubahan, nama_pengguna, versi_lama, versi_baru,
                                hash_konfigurasi, keterangan
                            ) VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            cfg.get("last_updated", cfg.get("identitas_sistem", {}).get("terakhir_diperbarui", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))), st.session_state.username, versi_lama,
                            str(cfg.get("identitas_sistem", {}).get("versi", "4.1.0-UAS-FDSS")),
                            hash_konfigurasi, "Kalibrasi bobot dan evaluasi ulang seluruh pendaftar"
                        ))
                        conn.commit()
                        st.success(
                            "Proses evaluasi ulang selesai. "
                            "Namun, kesesuaian hasil FDSS masih perlu diuji."
                        )

                    except Exception as e:
                        conn.rollback()
                        st.error(f"Evaluasi ulang gagal: {e}")

                    finally:
                        conn.close()

    with tab_adm4:
        if os.path.exists(DB_FILE):
            with open(DB_FILE, "rb") as f_db:
                st.download_button("🛡️ Unduh Cadangan Penuh Database (.db)", data=f_db.read(), file_name=f"Backup_KIP_Unived_{datetime.now().strftime('%Y%m%d_%H%M')}.db", use_container_width=True)

        conn = get_db_connection()
        df_exp = pd.read_sql_query("""
            SELECT p.*, e.skor_pakar, e.indeks_fuzzy, e.kategori_keputusan, f.nomor_sk, f.status_penetapan
            FROM calon_pendaftar p
            LEFT JOIN hasil_evaluasi_fdss e ON p.no_pendaftaran = e.no_pendaftaran
            LEFT JOIN penetapan_final f ON p.no_pendaftaran = f.no_pendaftaran
        """, conn)
        conn.close()

        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df_exp.to_excel(writer, index=False, sheet_name="Database_Lengkap_KIP")
        st.download_button("📥 Ekspor Laporan Lengkap ke Excel (.xlsx)", data=buf.getvalue(), file_name=f"Laporan_Final_KIP_Unived_{datetime.now().strftime('%Y%m%d')}.xlsx", use_container_width=True)

# ==============================================================================
# AUTO-POLLING REAL-TIME LOOP (JIKA DIAKTIFKAN PENGGUNA)
# ==============================================================================
if live_auto_refresh:
    time.sleep(10)
    st.rerun()
