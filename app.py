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
    <h1>🎓 Sistem Pendukung Keputusan Seleksi KIP Kuliah</h1>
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
