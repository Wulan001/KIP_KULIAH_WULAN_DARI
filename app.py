
import os
import sqlite3
import hashlib
import hmac
import secrets
import json

from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st

from fdss_engine import load_rules


# ============================================================
# KONFIGURASI HALAMAN DAN TEMA
# ============================================================

st.set_page_config(
    page_title="SPK KIP Kuliah - FDSS",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# TAMBAHAN DESAIN UI SESUAI REFERENSI
# ============================================================

st.markdown("""
<style>
    .stApp {
        background: #FFFFFF;
    }

    [data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid #E5E7EB;
    }

    [data-testid="stSidebar"] * {
        color: #263445 !important;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #526174 !important;
    }

    [data-testid="stSidebar"] .stRadio label {
        color: #263445 !important;
    }

    [data-testid="stSidebar"] .stButton button {
        background: #FFFFFF;
        color: #263445 !important;
        border: 1px solid #D5DCE5;
        border-radius: 9px;
    }

    .hero {
        background: linear-gradient(110deg, #10243D, #28536C);
        border-left: 6px solid #F59E0B;
        padding: 30px;
        border-radius: 18px;
        color: white;
        margin: 15px 0 28px 0;
        box-shadow: 0 10px 25px rgba(0,0,0,.12);
    }

    .hero h1, .hero p {
        color: white !important;
    }

    .sync-badge {
        display: inline-block;
        background: rgba(0, 190, 130, .13);
        border: 1px solid #00B98A;
        color: #00B98A;
        padding: 6px 13px;
        border-radius: 30px;
        font-size: 11px;
        font-weight: 700;
        margin-bottom: 15px;
    }

    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #DCE5EF;
        border-radius: 14px;
        padding: 20px 15px;
        box-shadow: 0 3px 8px rgba(0,0,0,.04);
        min-height: 115px;
    }

    [data-testid="stMetricLabel"] {
        color: #526174;
        font-size: 12px;
    }

    [data-testid="stMetricValue"] {
        color: #23476B;
    }

    .stButton button {
        border-radius: 9px;
        font-weight: 600;
    }

    [data-testid="stForm"] {
        background: #FFFFFF;
        border: 1px solid #E3EAF2;
        border-radius: 13px;
        padding: 16px;
    }
</style>
""", unsafe_allow_html=True)



# ============================================================
# HEADER UTAMA
# ============================================================

if "last_sync" not in st.session_state:
    st.session_state.last_sync = None

sync_time = st.session_state.last_sync

if sync_time:
    sync_label = sync_time.strftime("%d %b %Y %H:%M:%S")
else:
    sync_label = "Belum ada sinkronisasi manual"

st.markdown(
    f"""
    <div class="hero">
        <div class="sync-badge">
            🟢 REAL-TIME DATABASE STATUS
            • Terakhir Sinkron: {sync_label}
        </div>

        <h1>🎓 Sistem Pendukung Keputusan Seleksi KIP Kuliah</h1>

        <p>
            <b>Universitas Lembah Dempo</b>
            · Metode <i>Fuzzy Decision Support System (FDSS)</i>
            & Sistem Pakar Terstruktur
        </p>
    </div>
    """,
    unsafe_allow_html=True
)



# ============================================================
# KONEKSI DATABASE
# ============================================================

ROOT = Path(__file__).resolve().parent

DB = Path(
    os.environ.get(
        "KIP_DB_PATH",
        str(ROOT / "data_kip_persisten.db")
    )
)

CFG_PATH = ROOT / "rules_config.json"


def connect(write=False):

    if not DB.is_file():
        raise FileNotFoundError(
            f"Database tidak ditemukan: {DB}"
        )

    mode = "rw" if write else "ro"

    con = sqlite3.connect(
        f"file:{DB.resolve().as_posix()}?mode={mode}",
        uri=True,
        timeout=20,
        check_same_thread=False
    )

    con.row_factory = sqlite3.Row

    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=20000")

    return con


def cols(con, table):

    return {
        r["name"]
        for r in con.execute(
            f'PRAGMA table_info("{table}")'
        )
    }


def tables():

    con = connect()

    try:
        return {
            r["name"]
            for r in con.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%'"
            )
        }

    finally:
        con.close()


def df_query(sql, params=()):

    con = connect()

    try:
        return pd.read_sql_query(
            sql,
            con,
            params=params
        )

    finally:
        con.close()


def count(table):

    if table not in tables():
        return 0

    con = connect()

    try:
        return con.execute(
            f'SELECT COUNT(*) FROM "{table}"'
        ).fetchone()[0]

    finally:
        con.close()


# ============================================================
# AUDIT TRAIL
# ============================================================

def audit(
    con,
    actor,
    action,
    table="",
    record="",
    old="",
    new="",
    note=""
):

    if "audit_trail" not in tables():
        return

    available = cols(con, "audit_trail")

    data = {
        "waktu_perubahan": datetime.now().isoformat(timespec="seconds"),
        "nama_pengguna": actor,
        "aktivitas": action,
        "tabel_terkait": table,
        "record_id": str(record),
        "nilai_lama": str(old),
        "nilai_baru": str(new),
        "keterangan": note
    }

    data = {
        k: v for k, v in data.items()
        if k in available
    }

    if data:

        names = list(data)

        con.execute(
            f'INSERT INTO audit_trail '
            f'({",".join(chr(34)+x+chr(34) for x in names)}) '
            f'VALUES ({",".join("?" for _ in names)})',
            list(data.values())
        )


# ============================================================
# KEAMANAN PASSWORD
# ============================================================

def hash_pwd(password):

    salt = secrets.token_bytes(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        260000
    )

    return salt.hex() + "$" + digest.hex()


def verify_pwd(password, stored):

    try:

        salt_hex, hash_hex = str(stored).split("$", 1)

        result = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            bytes.fromhex(salt_hex),
            260000
        )

        return hmac.compare_digest(
            result.hex(),
            hash_hex.lower()
        )

    except Exception:
        return False


def authenticate(username, password):

    con = connect()

    try:

        row = con.execute(
            """
            SELECT *
            FROM users
            WHERE lower(username)=lower(?)
            LIMIT 1
            """,
            (username,)
        ).fetchone()

        if not row:
            return None

        if not verify_pwd(
            password,
            row["password_hash"]
        ):
            return None

        return {
            "username": row["username"],
            "nama": row["nama_lengkap"],
            "role": str(row["role"]).lower(),
            "no_pendaftaran": row["no_pendaftaran"]
        }

    finally:
        con.close()


# ============================================================
# VALIDASI DATABASE DAN KONFIGURASI
# ============================================================

try:

    T = tables()

    missing = {
        "users",
        "calon_pendaftar",
        "hasil_evaluasi_fdss"
    } - T

    if missing:
        raise RuntimeError(
            "Tabel wajib tidak ditemukan: "
            + ", ".join(sorted(missing))
        )

    CFG = load_rules(CFG_PATH)

except Exception as e:

    st.error(f"Persiapan aplikasi gagal: {e}")
    st.stop()


# ============================================================
# PORTAL PUBLIK
# ============================================================

def public_portal(section=None):

    
    # ========================================================
    # PORTAL INFORMASI PUBLIK
    # ========================================================

    st.markdown(
        "## 📢 Portal Informasi & Transparansi Seleksi KIP Kuliah"
    )

    st.caption(
        "Informasi transparansi seleksi KIP Kuliah "
        "Universitas Lembah Dempo."
    )

    
    # TOTAL PENDAFTAR
    total_pendaftar = count("calon_pendaftar")

    # BERKAS TERVERIFIKASI
    berkas_terverifikasi = 0

    con_check = connect()

    try:
        has_verification = (
            "status_verifikasi" in cols(
                con_check,
                "calon_pendaftar"
            )
        )
    finally:
        con_check.close()

    if has_verification:
        hasil_verifikasi = df_query("""
            SELECT COUNT(*) AS jumlah
            FROM calon_pendaftar
            WHERE LOWER(TRIM(status_verifikasi)) = 'terverifikasi'
        """)

        berkas_terverifikasi = int(
            hasil_verifikasi.iloc[0]["jumlah"]
        )

    # PENERIMA DITETAPKAN SK
    penerima_sk = 0

    if "penetapan_final" in T:
        con_check = connect()

        try:
            has_status = (
                "status_penetapan" in cols(
                    con_check,
                    "penetapan_final"
                )
            )
        finally:
            con_check.close()

        if has_status:
            hasil_sk = df_query("""
                SELECT COUNT(*) AS jumlah
                FROM penetapan_final
                WHERE UPPER(TRIM(status_penetapan)) = 'DITETAPKAN'
            """)

            penerima_sk = int(
                hasil_sk.iloc[0]["jumlah"]
            )

        # PROGRAM STUDI TERLIBAT
    program_studi = 0

    con_check = connect()

    try:
        has_prodi = (
            "prodi" in cols(
                con_check,
                "calon_pendaftar"
            )
        )
    finally:
        con_check.close()

    if has_prodi:
        hasil_prodi = df_query("""
            SELECT COUNT(DISTINCT TRIM(prodi)) AS jumlah
            FROM calon_pendaftar
            WHERE prodi IS NOT NULL
            AND TRIM(prodi) <> ''
        """)

        program_studi = int(
            hasil_prodi.iloc[0]["jumlah"]
        )
        
    # KARTU STATISTIK
    a, b, c, d = st.columns(4)

    a.metric("TOTAL PENDAFTAR MASUK", total_pendaftar)
    b.metric("BERKAS TERVERIFIKASI", berkas_terverifikasi)
    c.metric("PENERIMA DITETAPKAN SK", penerima_sk)
    d.metric("PROGRAM STUDI TERLIBAT", program_studi)

    # NAVIGASI INFORMASI PUBLIK
    x, y, z = st.columns([1.15, 1.15, 1])

    if x.button(
        "🏆 Pengumuman Hasil Penetapan Final (SK)",
        use_container_width=True
    ):
        st.session_state.public_section = "pengumuman"

    if y.button(
        "📊 Visualisasi & Penjelasan Detail Analisis Data",
        use_container_width=True
    ):
        st.session_state.public_section = "visualisasi"

    if z.button(
        "🔎 Cek Status Kelulusan Cepat",
        use_container_width=True
    ):
        st.session_state.public_section = "cek_status"

    section = st.session_state.get(
        "public_section",
        "pengumuman"
    )

    st.divider()

    # --------------------------------------------------------
    # MENU PENGUMUMAN
    # --------------------------------------------------------

    if section == "pengumuman":

        st.markdown(
            "### 📢 Pengumuman Hasil Penetapan Final SK"
        )

        if "penetapan_final" in T:

            try:

                result = df_query(
                    """
                    SELECT
                        nomor_sk,
                        no_pendaftaran,
                        nama_siswa,
                        prodi,
                        status_penetapan,
                        tanggal_penetapan
                    FROM penetapan_final
                    ORDER BY tanggal_penetapan DESC
                    """
                )

                if result.empty:
                    st.info(
                        "Belum ada data penetapan final yang dipublikasikan."
                    )

                else:
                    st.dataframe(
                        result,
                        use_container_width=True,
                        hide_index=True
                    )

            except Exception as e:
                st.warning(
                    f"Data pengumuman belum dapat dibaca: {e}"
                )

        else:
            st.info(
                "Tabel penetapan final belum tersedia."
            )

    # --------------------------------------------------------
    # MENU VISUALISASI
    # --------------------------------------------------------

    elif section == "visualisasi":

        st.markdown(
            "### 📊 Visualisasi dan Analisis Data"
        )

        try:

            ver = df_query(
                """
                SELECT
                    COALESCE(
                        NULLIF(TRIM(status_verifikasi),''),
                        'Belum diisi'
                    ) AS Status,
                    COUNT(*) AS Jumlah
                FROM calon_pendaftar
                GROUP BY Status
                """
            )

            if not ver.empty:

                st.markdown(
                    "**Status verifikasi pendaftar**"
                )

                st.bar_chart(
                    ver.set_index("Status")
                )

            dist = df_query(
                """
                SELECT
                    COALESCE(
                        NULLIF(TRIM(kategori_keputusan),''),
                        'Belum dikategorikan'
                    ) AS Kategori,
                    COUNT(*) AS Jumlah
                FROM hasil_evaluasi_fdss
                GROUP BY Kategori
                """
            )

            if not dist.empty:

                st.markdown(
                    "**Distribusi kategori hasil evaluasi FDSS**"
                )

                st.bar_chart(
                    dist.set_index("Kategori")
                )

            prodi = df_query(
                """
                SELECT
                    COALESCE(
                        NULLIF(TRIM(prodi),''),
                        'Belum diisi'
                    ) AS Prodi,
                    COUNT(*) AS Jumlah
                FROM calon_pendaftar
                GROUP BY Prodi
                ORDER BY Jumlah DESC
                """
            )

            if not prodi.empty:

                st.markdown(
                    "**Pendaftar berdasarkan program studi**"
                )

                st.bar_chart(
                    prodi.set_index("Prodi")
                )

        except Exception as e:

            st.warning(
                f"Visualisasi belum dapat dimuat: {e}"
            )

    # --------------------------------------------------------
    # MENU CEK STATUS
    # --------------------------------------------------------

    elif section == "cek_status":

        st.markdown(
            "### 🔎 Cek Status Kelulusan Cepat"
        )

        with st.form("public_status_check"):

            number = st.text_input(
                "Nomor pendaftaran"
            )

            check = st.form_submit_button(
                "Periksa status",
                use_container_width=True
            )

        if check:

            if not number.strip():

                st.warning(
                    "Masukkan nomor pendaftaran terlebih dahulu."
                )

            else:

                try:

                    found = df_query(
                        """
                        SELECT
                            p.no_pendaftaran,
                            p.nama_siswa,
                            p.status_verifikasi,
                            f.kategori_keputusan,
                            f.status_administratif,
                            f.flag_gugur
                        FROM calon_pendaftar p
                        LEFT JOIN hasil_evaluasi_fdss f
                        ON f.eval_id = (
                            SELECT MAX(e.eval_id)
                            FROM hasil_evaluasi_fdss e
                            WHERE e.no_pendaftaran=p.no_pendaftaran
                        )
                        WHERE p.no_pendaftaran=?
                        LIMIT 1
                        """,
                        (number.strip(),)
                    )

                    if found.empty:

                        st.error(
                            "Nomor pendaftaran tidak ditemukan."
                        )

                    else:

                        r = found.iloc[0]

                        st.success(
                            "Data pendaftaran ditemukan."
                        )

                        st.write(
                            "**Nama:**",
                            r.get("nama_siswa") or "—"
                        )

                        st.write(
                            "**Status verifikasi:**",
                            r.get("status_verifikasi")
                            or "Menunggu Verifikasi"
                        )

                        st.write(
                            "**Kategori evaluasi:**",
                            r.get("kategori_keputusan")
                            or "Belum tersedia"
                        )

                        st.write(
                            "**Status administratif:**",
                            r.get("status_administratif")
                            or "Belum ditentukan"
                        )

                        st.caption(
                            "Informasi ini merupakan status sistem, "
                            "bukan pengganti pengumuman resmi dalam SK."
                        )

                except Exception as e:

                    st.warning(
                        f"Status belum dapat diperiksa: {e}"
                    )

    st.caption(
        "SPK KIP Kuliah · Universitas Lembah Dempo"
    )


# ============================================================
# REGISTRASI PENDAFTAR
# ============================================================

def register():

    st.subheader("Registrasi Pendaftar")

    with st.form("register"):

        name = st.text_input("Nama lengkap *")
        username = st.text_input("Username *")

        password = st.text_input(
            "Password (minimal 10 karakter) *",
            type="password"
        )

        confirm = st.text_input(
            "Ulangi password *",
            type="password"
        )

        school = st.text_input("Asal sekolah")
        program = st.text_input("Program studi")

        submit = st.form_submit_button(
            "Daftar"
        )

    if submit:

        if (
            not name.strip()
            or not username.strip()
            or len(password) < 10
        ):

            st.error(
                "Nama, username, dan password minimal 10 karakter wajib diisi."
            )
            return

        if password != confirm:

            st.error(
                "Konfirmasi password tidak sama."
            )
            return

        con = connect(True)

        try:

            if con.execute(
                "SELECT 1 FROM users WHERE lower(username)=lower(?)",
                (username.strip(),)
            ).fetchone():

                st.error(
                    "Username sudah digunakan."
                )
                return

            number = (
                "KIP"
                + datetime.now().strftime("%y%m%d%H%M%S")
                + secrets.token_hex(2).upper()
            )

            con.execute("BEGIN IMMEDIATE")

            con.execute(
                """
                INSERT INTO calon_pendaftar
                (
                    no_pendaftaran,
                    nama_siswa,
                    asal_sekolah,
                    prodi,
                    status_verifikasi,
                    catatan_operator,
                    updated_at
                )
                VALUES (?, ?, ?, ?, 'Menunggu Verifikasi', '', ?)
                """,
                (
                    number,
                    name.strip(),
                    school.strip(),
                    program.strip(),
                    datetime.now().isoformat(timespec="seconds")
                )
            )

            con.execute(
                """
                INSERT INTO users
                (
                    username,
                    password_hash,
                    nama_lengkap,
                    role,
                    no_pendaftaran,
                    created_at
                )
                VALUES (?, ?, ?, 'pendaftar', ?, ?)
                """,
                (
                    username.strip(),
                    hash_pwd(password),
                    name.strip(),
                    number,
                    datetime.now().isoformat(timespec="seconds")
                )
            )

            audit(
                con,
                username.strip(),
                "Registrasi pendaftar",
                "users",
                username.strip(),
                "",
                "pendaftar",
                "Registrasi melalui aplikasi"
            )

            con.commit()

            st.success(
                f"Registrasi berhasil. Nomor pendaftaran: {number}"
            )

        except Exception as e:

            con.rollback()

            st.error(
                f"Registrasi gagal: {e}"
            )

        finally:
            con.close()


# ============================================================
# LOGIN
# ============================================================

def login():

    st.header("🔐 Login Pengguna")

    with st.form("login"):

        u = st.text_input("Username")

        p = st.text_input(
            "Password",
            type="password"
        )

        ok = st.form_submit_button(
            "Masuk",
            use_container_width=True
        )

    if ok:

        user = authenticate(u.strip(), p) if u and p else None

        if user:

            st.session_state.user = user
            st.rerun()

        else:

            st.error(
                "Username atau password salah."
            )


# ============================================================
# SESSION DAN SIDEBAR
# ============================================================

if "user" not in st.session_state:
    st.session_state.user = None

if "public_section" not in st.session_state:
    st.session_state.public_section = "pengumuman"


with st.sidebar:

    st.markdown("## 🎓 UNIVED")

    st.markdown(
        "### Akses Publikasi Umum"
    )

    st.caption(
        "Silakan login untuk mengakses portal calon pendaftar, operator, ataupun admin."
    )

    st.divider()

    public_nav = st.radio(
        "Navigasi",
        [
            "📣 Publikasi Umum",
            "📊 Analitik Data"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    if st.session_state.user is None:

        with st.expander(
            "🔐 Login Pengguna",
            expanded=False
        ):

            with st.form("sidebar_login"):

                su = st.text_input(
                    "Username",
                    key="sidebar_username"
                )

                sp = st.text_input(
                    "Password",
                    type="password",
                    key="sidebar_password"
                )

                login_now = st.form_submit_button(
                    "Masuk",
                    use_container_width=True
                )

            if login_now:

                signed = (
                    authenticate(su.strip(), sp)
                    if su and sp else None
                )

                if signed:

                    st.session_state.user = signed
                    st.rerun()

                else:

                    st.error(
                        "Username atau password salah."
                    )

        with st.expander(
            "📝 Registrasi Pendaftar"
        ):

            register()

    else:

        st.success(
            "Login: " + st.session_state.user["nama"]
        )

        st.caption(
            "Peran: " + st.session_state.user["role"]
        )

        if st.button(
            "Keluar",
            use_container_width=True
        ):

            st.session_state.user = None
            st.rerun()

    st.divider()

    st.markdown(
        "### 🔄 Sinkronisasi Data"
    )

    auto_refresh = st.toggle(
        "Auto-refresh setiap 10 detik",
        value=False
    )

    if st.button(
        "🔄 Sinkronkan Data Sekarang",
        use_container_width=True
    ):

        st.rerun()

    if auto_refresh:

        try:

            from streamlit_autorefresh import st_autorefresh

            st_autorefresh(
                interval=10000,
                key="kip_auto_refresh"
            )

        except Exception:

            st.caption(
                "Auto-refresh belum aktif. "
                "Pasang streamlit-autorefresh melalui requirements.txt."
            )


# ============================================================
# TAMPILAN PUBLIK SEBELUM LOGIN
# ============================================================

if st.session_state.user is None:

    if public_nav == "📊 Analitik Data":
        st.session_state.public_section = "visualisasi"

    public_portal(
        st.session_state.public_section
    )

    st.stop()


U = st.session_state.user
R = U["role"]


# ============================================================
# PORTAL PENDAFTAR
# ============================================================

def applicant_portal():

    st.header("🧑‍🎓 Portal Pendaftar")

    number = U.get("no_pendaftaran")

    if not number:

        st.warning(
            "Akun belum terhubung dengan nomor pendaftaran."
        )
        return

    con = connect()

    try:

        p = con.execute(
            """
            SELECT *
            FROM calon_pendaftar
            WHERE no_pendaftaran=?
            """,
            (number,)
        ).fetchone()

        if not p:

            st.warning(
                "Data pendaftaran tidak ditemukan."
            )
            return

        p = dict(p)

        st.metric(
            "Nomor Pendaftaran",
            number
        )

        st.metric(
            "Status Verifikasi",
            p.get("status_verifikasi") or "Menunggu Verifikasi"
        )

        st.write(
            "**Nama:**",
            p.get("nama_siswa", "-")
        )

        if p.get("catatan_operator"):

            st.info(
                "Catatan operator: " + p["catatan_operator"]
            )

        with st.expander(
            "Lengkapi / perbarui biodata"
        ):

            with st.form("biodata"):

                school = st.text_input(
                    "Asal sekolah",
                    p.get("asal_sekolah") or ""
                )

                program = st.text_input(
                    "Program studi",
                    p.get("prodi") or ""
                )

                dtsen = st.text_input(
                    "Status aktif DTSEN",
                    p.get("aktif_dtsen") or ""
                )

                desil = st.text_input(
                    "Desil DTSEN",
                    p.get("desil_dtsen") or ""
                )

                kip = st.text_input(
                    "Nomor KIP",
                    p.get("no_kip") or ""
                )

                kks = st.text_input(
                    "Nomor KKS",
                    p.get("no_kks") or ""
                )

                father = st.text_input(
                    "Pekerjaan ayah",
                    p.get("pekerjaan_ayah") or ""
                )

                mother = st.text_input(
                    "Pekerjaan ibu",
                    p.get("pekerjaan_ibu") or ""
                )

                income_f = st.text_input(
                    "Penghasilan ayah",
                    p.get("penghasilan_ayah") or ""
                )

                income_m = st.text_input(
                    "Penghasilan ibu",
                    p.get("penghasilan_ibu") or ""
                )

                house = st.text_input(
                    "Kepemilikan rumah",
                    p.get("kepemilikan_rumah") or ""
                )

                electricity = st.text_input(
                    "Sumber listrik",
                    p.get("sumber_listrik") or ""
                )

                land = st.text_input(
                    "Luas tanah",
                    p.get("luas_tanah") or ""
                )

                building = st.text_input(
                    "Luas bangunan",
                    p.get("luas_bangunan") or ""
                )

                water = st.text_input(
                    "Sumber air",
                    p.get("sumber_air") or ""
                )

                mck = st.text_input(
                    "MCK",
                    p.get("mck") or ""
                )

                achievement = st.text_input(
                    "Prestasi siswa",
                    p.get("prestasi_siswa") or ""
                )

                dependents = st.text_input(
                    "Jumlah tanggungan",
                    p.get("jumlah_tanggungan") or ""
                )

                save = st.form_submit_button(
                    "Simpan biodata"
                )

            if save:

                if p.get("status_verifikasi") == "Terverifikasi":

                    st.warning(
                        "Data sudah diverifikasi. Hubungi operator untuk koreksi."
                    )

                else:

                    w = connect(True)

                    try:

                        w.execute(
                            """
                            UPDATE calon_pendaftar
                            SET
                                asal_sekolah=?,
                                prodi=?,
                                aktif_dtsen=?,
                                desil_dtsen=?,
                                no_kip=?,
                                no_kks=?,
                                pekerjaan_ayah=?,
                                pekerjaan_ibu=?,
                                penghasilan_ayah=?,
                                penghasilan_ibu=?,
                                kepemilikan_rumah=?,
                                sumber_listrik=?,
                                luas_tanah=?,
                                luas_bangunan=?,
                                sumber_air=?,
                                mck=?,
                                prestasi_siswa=?,
                                jumlah_tanggungan=?,
                                updated_at=?
                            WHERE no_pendaftaran=?
                            """,
                            (
                                school,
                                program,
                                dtsen,
                                desil,
                                kip,
                                kks,
                                father,
                                mother,
                                income_f,
                                income_m,
                                house,
                                electricity,
                                land,
                                building,
                                water,
                                mck,
                                achievement,
                                dependents,
                                datetime.now().isoformat(timespec="seconds"),
                                number
                            )
                        )

                        audit(
                            w,
                            U["username"],
                            "Memperbarui biodata",
                            "calon_pendaftar",
                            number,
                            "",
                            "Biodata diperbarui",
                            "Portal pendaftar"
                        )

                        w.commit()

                        st.success(
                            "Biodata disimpan."
                        )

                        st.rerun()

                    except Exception as e:

                        w.rollback()

                        st.error(
                            f"Gagal menyimpan: {e}"
                        )

                    finally:
                        w.close()

        if "dokumen_pendaftar" in T:

            st.subheader(
                "Unggah dokumen"
            )

            with st.form("upload"):

                kind = st.selectbox(
                    "Jenis dokumen",
                    [
                        "Kartu Keluarga",
                        "KTP/KIA",
                        "Rapor",
                        "Surat Keterangan",
                        "Lainnya"
                    ]
                )

                file = st.file_uploader(
                    "Pilih PDF/JPG/PNG",
                    type=["pdf", "jpg", "jpeg", "png"]
                )

                up = st.form_submit_button(
                    "Unggah"
                )

            if up:

                if not file:

                    st.warning("Pilih file.")

                elif file.size > 5 * 1024 * 1024:

                    st.error(
                        "Ukuran maksimal 5 MB."
                    )

                else:

                    w = connect(True)

                    try:

                        w.execute(
                            """
                            INSERT INTO dokumen_pendaftar
                            (
                                no_pendaftaran,
                                nama_dokumen,
                                nama_file,
                                tipe_file,
                                isi_file,
                                waktu_upload
                            )
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                number,
                                kind,
                                file.name,
                                file.type,
                                sqlite3.Binary(file.getvalue()),
                                datetime.now().isoformat(timespec="seconds")
                            )
                        )

                        audit(
                            w,
                            U["username"],
                            "Mengunggah dokumen",
                            "dokumen_pendaftar",
                            number,
                            "",
                            file.name,
                            kind
                        )

                        w.commit()

                        st.success(
                            "Dokumen berhasil diunggah."
                        )

                    except Exception as e:

                        w.rollback()

                        st.error(
                            f"Unggah gagal: {e}"
                        )

                    finally:
                        w.close()

            docs = df_query(
                """
                SELECT
                    dokumen_id,
                    nama_dokumen,
                    nama_file,
                    waktu_upload
                FROM dokumen_pendaftar
                WHERE no_pendaftaran=?
                """,
                (number,)
            )

            st.dataframe(
                docs,
                use_container_width=True,
                hide_index=True
            )

        ev = con.execute(
            """
            SELECT
                skor_pakar,
                indeks_fuzzy,
                kategori_keputusan,
                status_administratif,
                flag_gugur,
                keterangan,
                evaluated_at
            FROM hasil_evaluasi_fdss
            WHERE no_pendaftaran=?
            ORDER BY eval_id DESC
            LIMIT 1
            """,
            (number,)
        ).fetchone()

        st.subheader(
            "Hasil Evaluasi FDSS"
        )

        if ev:

            e = dict(ev)

            a, b = st.columns(2)

            a.metric(
                "Skor Pakar",
                e.get("skor_pakar")
                if e.get("skor_pakar") is not None else "-"
            )

            b.metric(
                "Indeks Fuzzy",
                f"{e['indeks_fuzzy']:.4f}"
                if e.get("indeks_fuzzy") is not None else "-"
            )

            st.write(
                "**Kategori:**",
                e.get("kategori_keputusan") or "-"
            )

            st.write(
                "**Status administratif:**",
                e.get("status_administratif") or "Belum ditentukan"
            )

            st.write(
                "**Keterangan:**",
                e.get("keterangan") or "-"
            )

        else:

            st.info(
                "Hasil evaluasi belum tersedia."
            )

    finally:
        con.close()


# ============================================================
# PORTAL OPERATOR
# ============================================================

def operator_portal():

    st.header("🧑‍💼 Portal Operator")

    tabs = st.tabs([
        "Verifikasi",
        "Nominasi",
        "Dokumen"
    ])

    with tabs[0]:

        d = df_query(
            """
            SELECT
                no_pendaftaran,
                nama_siswa,
                asal_sekolah,
                prodi,
                status_verifikasi,
                catatan_operator
            FROM calon_pendaftar
            ORDER BY nama_siswa
            """
        )

        st.dataframe(
            d,
            use_container_width=True,
            hide_index=True
        )

        if not d.empty:

            number = st.selectbox(
                "Pilih pendaftar",
                d.no_pendaftaran.astype(str).tolist()
            )

            current = d[
                d.no_pendaftaran.astype(str) == number
            ].iloc[0]

            with st.form("verify"):

                status = st.selectbox(
                    "Status",
                    [
                        "Menunggu Verifikasi",
                        "Terverifikasi",
                        "Perlu Perbaikan",
                        "Tidak Terverifikasi"
                    ]
                )

                note = st.text_area(
                    "Catatan operator",
                    value=current.catatan_operator or ""
                )

                save = st.form_submit_button(
                    "Simpan verifikasi"
                )

            if save:

                w = connect(True)

                try:

                    old = w.execute(
                        """
                        SELECT status_verifikasi
                        FROM calon_pendaftar
                        WHERE no_pendaftaran=?
                        """,
                        (number,)
                    ).fetchone()

                    w.execute(
                        """
                        UPDATE calon_pendaftar
                        SET
                            status_verifikasi=?,
                            catatan_operator=?,
                            updated_at=?
                        WHERE no_pendaftaran=?
                        """,
                        (
                            status,
                            note,
                            datetime.now().isoformat(timespec="seconds"),
                            number
                        )
                    )

                    audit(
                        w,
                        U["username"],
                        "Verifikasi pendaftar",
                        "calon_pendaftar",
                        number,
                        old["status_verifikasi"] if old else "",
                        status,
                        note
                    )

                    w.commit()

                    st.success(
                        "Verifikasi tersimpan."
                    )

                    st.rerun()

                except Exception as e:

                    w.rollback()

                    st.error(
                        f"Gagal: {e}"
                    )

                finally:
                    w.close()

    with tabs[1]:

        if "calon_penerima" not in T:

            st.warning(
                "Tabel calon_penerima tidak tersedia."
            )

        else:

            eligible = df_query(
                """
                SELECT
                    p.no_pendaftaran,
                    p.nama_siswa,
                    p.prodi,
                    e.indeks_fuzzy,
                    e.status_administratif,
                    e.flag_gugur
                FROM calon_pendaftar p
                JOIN hasil_evaluasi_fdss e
                    ON e.eval_id = (
                        SELECT MAX(x.eval_id)
                        FROM hasil_evaluasi_fdss x
                        WHERE x.no_pendaftaran=p.no_pendaftaran
                    )
                WHERE COALESCE(e.flag_gugur,1)=0
                  AND COALESCE(e.status_administratif,'')<>''
                  AND UPPER(e.status_administratif) NOT LIKE '%GUGUR%'
                  AND UPPER(e.status_administratif)<>'BELUM DITENTUKAN'
                ORDER BY e.indeks_fuzzy DESC
                """
            )

            st.dataframe(
                eligible,
                use_container_width=True,
                hide_index=True
            )

            if not eligible.empty:

                number = st.selectbox(
                    "Calon untuk dinominasikan",
                    eligible.no_pendaftaran.astype(str).tolist()
                )

                if st.button("Simpan nominasi"):

                    w = connect(True)

                    try:

                        r = w.execute(
                            """
                            SELECT
                                p.nama_siswa,
                                p.prodi,
                                e.indeks_fuzzy
                            FROM calon_pendaftar p
                            JOIN hasil_evaluasi_fdss e
                                ON e.eval_id = (
                                    SELECT MAX(x.eval_id)
                                    FROM hasil_evaluasi_fdss x
                                    WHERE x.no_pendaftaran=p.no_pendaftaran
                                )
                            WHERE p.no_pendaftaran=?
                              AND COALESCE(e.flag_gugur,1)=0
                              AND COALESCE(e.status_administratif,'')<>''
                              AND UPPER(e.status_administratif) NOT LIKE '%GUGUR%'
                              AND UPPER(e.status_administratif)<>'BELUM DITENTUKAN'
                            """,
                            (number,)
                        ).fetchone()

                        if not r:

                            st.error(
                                "Calon tidak memenuhi syarat."
                            )

                        else:

                            old = w.execute(
                                """
                                SELECT nominasi_id
                                FROM calon_penerima
                                WHERE no_pendaftaran=?
                                LIMIT 1
                                """,
                                (number,)
                            ).fetchone()

                            now = datetime.now().isoformat(timespec="seconds")

                            if old:

                                w.execute(
                                    """
                                    UPDATE calon_penerima
                                    SET
                                        nama_siswa=?,
                                        prodi=?,
                                        indeks_fuzzy=?,
                                        diverifikasi_oleh=?,
                                        tanggal_nominasi=?,
                                        status_rekomendasi=?
                                    WHERE nominasi_id=?
                                    """,
                                    (
                                        r["nama_siswa"],
                                        r["prodi"],
                                        r["indeks_fuzzy"],
                                        U["username"],
                                        now,
                                        "Menunggu Verifikasi",
                                        old["nominasi_id"]
                                    )
                                )

                                rec = old["nominasi_id"]

                            else:

                                cur = w.execute(
                                    """
                                    INSERT INTO calon_penerima
                                    (
                                        no_pendaftaran,
                                        nama_siswa,
                                        prodi,
                                        indeks_fuzzy,
                                        diverifikasi_oleh,
                                        tanggal_nominasi,
                                        status_rekomendasi
                                    )
                                    VALUES (?, ?, ?, ?, ?, ?, ?)
                                    """,
                                    (
                                        number,
                                        r["nama_siswa"],
                                        r["prodi"],
                                        r["indeks_fuzzy"],
                                        U["username"],
                                        now,
                                        "Menunggu Verifikasi"
                                    )
                                )

                                rec = cur.lastrowid

                            audit(
                                w,
                                U["username"],
                                "Nominasi calon penerima",
                                "calon_penerima",
                                rec,
                                "",
                                number,
                                ""
                            )

                            w.commit()

                            st.success(
                                "Nominasi disimpan."
                            )

                            st.rerun()

                    except Exception as e:

                        w.rollback()

                        st.error(
                            f"Nominasi gagal (periksa trigger): {e}"
                        )

                    finally:
                        w.close()

            st.subheader(
                "Daftar nominasi"
            )

            st.dataframe(
                df_query(
                    """
                    SELECT
                        nominasi_id,
                        no_pendaftaran,
                        nama_siswa,
                        prodi,
                        indeks_fuzzy,
                        status_rekomendasi
                    FROM calon_penerima
                    """
                ),
                use_container_width=True,
                hide_index=True
            )

    with tabs[2]:

        if "dokumen_pendaftar" in T:

            docs = df_query(
                """
                SELECT
                    dokumen_id,
                    no_pendaftaran,
                    nama_dokumen,
                    nama_file,
                    tipe_file,
                    waktu_upload
                FROM dokumen_pendaftar
                """
            )

            st.dataframe(
                docs,
                use_container_width=True,
                hide_index=True
            )

            if not docs.empty:

                did = st.selectbox(
                    "Pilih dokumen",
                    docs.dokumen_id.astype(int).tolist()
                )

                if st.button(
                    "Muat dokumen untuk unduh"
                ):

                    w = connect()

                    try:

                        f = w.execute(
                            """
                            SELECT
                                nama_file,
                                tipe_file,
                                isi_file
                            FROM dokumen_pendaftar
                            WHERE dokumen_id=?
                            """,
                            (int(did),)
                        ).fetchone()

                        if f:

                            st.download_button(
                                "Unduh dokumen",
                                bytes(f["isi_file"]),
                                f["nama_file"],
                                f["tipe_file"] or "application/octet-stream"
                            )

                    finally:
                        w.close()

        else:

            st.info(
                "Tabel dokumen tidak tersedia."
            )


# ============================================================
# PORTAL ADMINISTRATOR
# ============================================================

def admin_portal():

    st.header("🛡️ Portal Administrator")

    tabs = st.tabs([
        "Dashboard",
        "Kelola Akun",
        "Penetapan Final",
        "Audit & Aturan",
        "Ekspor & Backup"
    ])

    with tabs[0]:

        a, b, c, d = st.columns(4)

        for col, label, table in [
            (a, "Pendaftar", "calon_pendaftar"),
            (b, "Evaluasi", "hasil_evaluasi_fdss"),
            (c, "Nominasi", "calon_penerima"),
            (d, "Penetapan", "penetapan_final")
        ]:

            col.metric(
                label,
                count(table)
            )

        try:

            stat = df_query(
                """
                SELECT
                    COALESCE(status_verifikasi,'Kosong') Status,
                    COUNT(*) Jumlah
                FROM calon_pendaftar
                GROUP BY status_verifikasi
                """
            )

            if not stat.empty:
                st.bar_chart(
                    stat.set_index("Status")
                )

        except Exception:
            pass

    with tabs[1]:

        st.subheader(
            "Buat akun admin/operator"
        )

        with st.form("new_account"):

            name = st.text_input("Nama lengkap")
            username = st.text_input("Username baru")

            password = st.text_input(
                "Password minimal 10 karakter",
                type="password"
            )

            role = st.selectbox(
                "Role",
                ["operator", "admin"]
            )

            create = st.form_submit_button(
                "Buat akun"
            )

        if create:

            if (
                not name.strip()
                or not username.strip()
                or len(password) < 10
            ):

                st.error(
                    "Lengkapi data dan gunakan password minimal 10 karakter."
                )

            else:

                w = connect(True)

                try:

                    if w.execute(
                        "SELECT 1 FROM users WHERE lower(username)=lower(?)",
                        (username.strip(),)
                    ).fetchone():

                        st.error(
                            "Username sudah digunakan."
                        )

                    else:

                        cur = w.execute(
                            """
                            INSERT INTO users
                            (
                                username,
                                password_hash,
                                nama_lengkap,
                                role,
                                no_pendaftaran,
                                created_at
                            )
                            VALUES (?, ?, ?, ?, NULL, ?)
                            """,
                            (
                                username.strip(),
                                hash_pwd(password),
                                name.strip(),
                                role,
                                datetime.now().isoformat(timespec="seconds")
                            )
                        )

                        audit(
                            w,
                            U["username"],
                            "Membuat akun",
                            "users",
                            cur.lastrowid,
                            "",
                            role,
                            ""
                        )

                        w.commit()

                        st.success(
                            "Akun berhasil dibuat."
                        )

                except Exception as e:

                    w.rollback()

                    st.error(
                        f"Gagal membuat akun: {e}"
                    )

                finally:
                    w.close()

        st.dataframe(
            df_query(
                """
                SELECT
                    user_id,
                    username,
                    nama_lengkap,
                    role,
                    no_pendaftaran,
                    created_at
                FROM users
                """
            ),
            use_container_width=True,
            hide_index=True
        )

    with tabs[2]:

        if not {
            "calon_penerima",
            "penetapan_final"
        }.issubset(T):

            st.warning(
                "Tabel nominasi atau penetapan tidak tersedia."
            )

        else:

            nominees = df_query(
                """
                SELECT
                    no_pendaftaran,
                    nama_siswa,
                    prodi,
                    indeks_fuzzy
                FROM calon_penerima
                ORDER BY indeks_fuzzy DESC
                """
            )

            st.dataframe(
                nominees,
                use_container_width=True,
                hide_index=True
            )

            if not nominees.empty:

                number = st.selectbox(
                    "Pilih calon",
                    nominees.no_pendaftaran.astype(str).tolist()
                )

                row = nominees[
                    nominees.no_pendaftaran.astype(str) == number
                ].iloc[0]

                with st.form("final_form"):

                    sk = st.text_input("Nomor SK")

                    status = st.selectbox(
                        "Status penetapan",
                        [
                            "Ditetapkan",
                            "Cadangan",
                            "Tidak Ditetapkan"
                        ]
                    )

                    save = st.form_submit_button(
                        "Simpan penetapan"
                    )

                if save:

                    if not sk.strip():

                        st.error(
                            "Nomor SK wajib diisi."
                        )

                    else:

                        w = connect(True)

                        try:

                            ev = w.execute(
                                """
                                SELECT
                                    flag_gugur,
                                    status_administratif
                                FROM hasil_evaluasi_fdss
                                WHERE no_pendaftaran=?
                                ORDER BY eval_id DESC
                                LIMIT 1
                                """,
                                (number,)
                            ).fetchone()

                            if (
                                not ev
                                or ev["flag_gugur"] != 0
                                or not ev["status_administratif"]
                                or "GUGUR" in str(
                                    ev["status_administratif"]
                                ).upper()
                                or str(
                                    ev["status_administratif"]
                                ).upper() == "BELUM DITENTUKAN"
                            ):

                                st.error(
                                    "Pendaftar tidak memenuhi syarat menurut evaluasi terbaru."
                                )

                            else:

                                old = w.execute(
                                    """
                                    SELECT sk_id
                                    FROM penetapan_final
                                    WHERE no_pendaftaran=?
                                    LIMIT 1
                                    """,
                                    (number,)
                                ).fetchone()

                                now = datetime.now().isoformat(timespec="seconds")

                                if old:

                                    w.execute(
                                        """
                                        UPDATE penetapan_final
                                        SET
                                            nomor_sk=?,
                                            nama_siswa=?,
                                            prodi=?,
                                            indeks_fuzzy=?,
                                            status_penetapan=?,
                                            ditetapkan_oleh=?,
                                            tanggal_penetapan=?
                                        WHERE sk_id=?
                                        """,
                                        (
                                            sk.strip(),
                                            row.nama_siswa,
                                            row.prodi,
                                            row.indeks_fuzzy,
                                            status,
                                            U["username"],
                                            now,
                                            old["sk_id"]
                                        )
                                    )

                                    rec = old["sk_id"]

                                else:

                                    cur = w.execute(
                                        """
                                        INSERT INTO penetapan_final
                                        (
                                            nomor_sk,
                                            no_pendaftaran,
                                            nama_siswa,
                                            prodi,
                                            indeks_fuzzy,
                                            status_penetapan,
                                            ditetapkan_oleh,
                                            tanggal_penetapan
                                        )
                                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                        """,
                                        (
                                            sk.strip(),
                                            number,
                                            row.nama_siswa,
                                            row.prodi,
                                            row.indeks_fuzzy,
                                            status,
                                            U["username"],
                                            now
                                        )
                                    )

                                    rec = cur.lastrowid

                                audit(
                                    w,
                                    U["username"],
                                    "Penetapan final",
                                    "penetapan_final",
                                    rec,
                                    "",
                                    status,
                                    sk.strip()
                                )

                                w.commit()

                                st.success(
                                    "Penetapan berhasil disimpan."
                                )

                                st.rerun()

                        except Exception as e:

                            w.rollback()

                            st.error(
                                f"Penetapan gagal (periksa trigger): {e}"
                            )

                        finally:
                            w.close()

            st.subheader(
                "Riwayat penetapan"
            )

            st.dataframe(
                df_query(
                    """
                    SELECT
                        sk_id,
                        nomor_sk,
                        no_pendaftaran,
                        nama_siswa,
                        prodi,
                        indeks_fuzzy,
                        status_penetapan,
                        ditetapkan_oleh,
                        tanggal_penetapan
                    FROM penetapan_final
                    """
                ),
                use_container_width=True,
                hide_index=True
            )

    with tabs[3]:

        for table in [
            "audit_trail",
            "audit_rules",
            "config_history"
        ]:

            if table in T:

                with st.expander(table):

                    st.dataframe(
                        df_query(
                            f'SELECT * FROM "{table}" LIMIT 1000'
                        ),
                        use_container_width=True,
                        hide_index=True
                    )

        st.subheader(
            "Konfigurasi rules"
        )

        st.json(CFG)

        st.download_button(
            "Unduh rules_config.json",
            json.dumps(CFG, ensure_ascii=False, indent=2),
            "rules_config.json",
            "application/json"
        )

    with tabs[4]:

        export = {
            "calon_pendaftar": [
                "no_pendaftaran",
                "nama_siswa",
                "asal_sekolah",
                "prodi",
                "status_verifikasi",
                "catatan_operator"
            ],
            "hasil_evaluasi_fdss": [
                "eval_id",
                "no_pendaftaran",
                "skor_pakar",
                "indeks_fuzzy",
                "kategori_keputusan",
                "status_administratif",
                "flag_gugur",
                "keterangan",
                "evaluated_at"
            ],
            "calon_penerima": [
                "nominasi_id",
                "no_pendaftaran",
                "nama_siswa",
                "prodi",
                "indeks_fuzzy",
                "peringkat_prodi",
                "status_rekomendasi"
            ],
            "penetapan_final": [
                "sk_id",
                "nomor_sk",
                "no_pendaftaran",
                "nama_siswa",
                "asal_sekolah",
                "prodi",
                "indeks_fuzzy",
                "status_penetapan",
                "ditetapkan_oleh",
                "tanggal_penetapan"
            ]
        }

        for table, fields in export.items():

            if table in T:

                with st.expander(
                    "Ekspor " + table
                ):

                    con = connect()

                    try:
                        available = set(fields) & cols(con, table)

                    finally:
                        con.close()

                    if available:

                        selected = [
                            x for x in fields
                            if x in available
                        ]

                        d = df_query(
                            f'SELECT {",".join(chr(34)+x+chr(34) for x in selected)} '
                            f'FROM "{table}"'
                        )

                        st.download_button(
                            "Unduh CSV",
                            d.to_csv(index=False).encode("utf-8-sig"),
                            table + ".csv",
                            "text/csv"
                        )

        st.warning(
            "Backup database berisi data pribadi. "
            "Simpan secara privat, jangan unggah ke GitHub."
        )

        if st.button("Siapkan backup SQLite"):

            source = connect()
            target = sqlite3.connect(":memory:")

            source.backup(target)

            payload = target.serialize()

            target.close()
            source.close()

            st.download_button(
                "Unduh file backup",
                payload,
                f"backup_kip_{datetime.now():%Y%m%d_%H%M%S}.db",
                "application/x-sqlite3"
            )


# ============================================================
# NAVIGASI PORTAL BERDASARKAN ROLE
# ============================================================

st.markdown(
    "### 🧭 Portal Pengguna"
)

if R in ("admin", "administrator", "superadmin"):

    page = st.radio(
        "Pilih halaman",
        [
            "Portal Administrator",
            "Publikasi Umum"
        ],
        horizontal=True,
        label_visibility="collapsed"
    )

    if page == "Portal Administrator":
        admin_portal()
    else:
        public_portal(st.session_state.public_section)

elif R in ("operator", "petugas", "staff"):

    page = st.radio(
        "Pilih halaman",
        [
            "Portal Operator",
            "Publikasi Umum"
        ],
        horizontal=True,
        label_visibility="collapsed"
    )

    if page == "Portal Operator":
        operator_portal()
    else:
        public_portal(st.session_state.public_section)

elif R in ("pendaftar", "calon_pendaftar", "user"):

    page = st.radio(
        "Pilih halaman",
        [
            "Portal Pendaftar",
            "Publikasi Umum"
        ],
        horizontal=True,
        label_visibility="collapsed"
    )

    if page == "Portal Pendaftar":
        applicant_portal()
    else:
        public_portal(st.session_state.public_section)

else:

    st.error(
        "Peran akun tidak dikenali. Hubungi administrator."
    )


st.divider()

st.caption(
    "SPK KIP Kuliah | FDSS | Universitas Lembah Dempo"
)
