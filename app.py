
import os
import json
import sqlite3
import hashlib
import hmac
import base64
import io
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st

from fdss_engine import load_rules

# ============================================================
# KONFIGURASI APLIKASI
# ============================================================

st.set_page_config(
    page_title="SPK KIP Kuliah - FDSS",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "rules_config.json"

# Database harus menunjuk ke database Tahap 5.
# Untuk deployment, atur variabel lingkungan KIP_DB_PATH
# ke lokasi database persisten yang benar.
DB_FILE = os.environ.get(
    "KIP_DB_PATH",
    str(BASE_DIR / "data_kip_persisten.db")
)

st.title("🎓 Sistem Pendukung Keputusan KIP Kuliah")
st.caption(
    "Universitas Lembah Dempo | "
    "Fuzzy Decision Support System"
)

# ============================================================
# KONEKSI DATABASE
# ============================================================

def get_db_connection():
    path = Path(DB_FILE)

    if not path.exists():
        raise FileNotFoundError(
            "Database tidak ditemukan. "
            "Atur KIP_DB_PATH ke database Tahap 5 yang benar."
        )

    conn = sqlite3.connect(
        f"file:{path.resolve().as_posix()}?mode=ro",
        uri=True,
        timeout=15,
        check_same_thread=False
    )

    conn.row_factory = sqlite3.Row
    return conn


def get_tables(conn):
    rows = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """).fetchall()

    return [row["name"] for row in rows]


def get_columns(conn, table):
    if table not in get_tables(conn):
        return []

    safe_table = table.replace('"', '""')

    rows = conn.execute(
        f'PRAGMA table_info("{safe_table}")'
    ).fetchall()

    return [row["name"] for row in rows]


def read_table(table, limit=10000):
    conn = get_db_connection()

    try:
        tables = get_tables(conn)

        if table not in tables:
            return pd.DataFrame()

        safe_table = table.replace('"', '""')

        return pd.read_sql_query(
            f'SELECT * FROM "{safe_table}" LIMIT ?',
            conn,
            params=(int(limit),)
        )

    finally:
        conn.close()


def count_table(table):
    conn = get_db_connection()

    try:
        if table not in get_tables(conn):
            return 0

        safe_table = table.replace('"', '""')

        return conn.execute(
            f'SELECT COUNT(*) FROM "{safe_table}"'
        ).fetchone()[0]

    finally:
        conn.close()


# ============================================================
# KONFIGURASI RULES
# ============================================================

@st.cache_data(ttl=30)
def get_config():
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            "rules_config.json tidak ditemukan."
        )

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


try:
    cfg = get_config()
except Exception as exc:
    st.error(f"Gagal membaca konfigurasi: {exc}")
    st.stop()


# ============================================================
# PEMERIKSAAN DATABASE
# ============================================================

try:
    conn = get_db_connection()
    tables = get_tables(conn)
    conn.close()
except Exception as exc:
    st.error(f"Koneksi database gagal: {exc}")
    st.info(
        "Pastikan KIP_DB_PATH menunjuk ke database Tahap 5 "
        "yang sudah berisi data."
    )
    st.stop()


TABLE_WAJIB = [
    "users",
    "calon_pendaftar",
    "hasil_evaluasi_fdss"
]

missing = [
    nama for nama in TABLE_WAJIB
    if nama not in tables
]

if missing:
    st.error(
        "Struktur database tidak sesuai dengan kebutuhan aplikasi. "
        f"Tabel yang tidak ditemukan: {missing}"
    )
    st.stop()


# ============================================================
# FUNGSI PEMERIKSAAN KOLOM
# ============================================================

def pilih_kolom(columns, kandidat):
    lower_map = {
        str(c).lower(): c for c in columns
    }

    for nama in kandidat:
        if nama.lower() in lower_map:
            return lower_map[nama.lower()]

    return None


# ============================================================
# AUTENTIKASI
# ============================================================

def verify_password(password_input, stored_hash):
    """
    Verifikasi password menggunakan SHA256 64 HEX.
    Sesuai dengan format seluruh akun database Tahap 5.
    """

    if not password_input or not stored_hash:
        return False

    calculated_hash = hashlib.sha256(
        password_input.encode("utf-8")
    ).hexdigest()

    return hmac.compare_digest(
        calculated_hash,
        str(stored_hash).strip().lower()
    )


def autentikasi(username, password):
    conn = get_db_connection()

    try:
        columns = get_columns(conn, "users")

        col_username = pilih_kolom(
            columns,
            ["username"]
        )

        col_password = pilih_kolom(
            columns,
            ["password_hash"]
        )

        col_role = pilih_kolom(
            columns,
            ["role"]
        )

        col_nama = pilih_kolom(
            columns,
            ["nama_lengkap"]
        )

        col_no_pendaftaran = pilih_kolom(
            columns,
            ["no_pendaftaran"]
        )

        if not col_username or not col_password or not col_role:
            st.error(
                "Struktur tabel users tidak sesuai."
            )
            return None

        query = """
            SELECT *
            FROM users
            WHERE username = ?
            LIMIT 1
        """

        row = conn.execute(
            query,
            (username,)
        ).fetchone()

        if row is None:
            return None

        # Verifikasi SHA256
        if not verify_password(
            password,
            row[col_password]
        ):
            return None

        nama = (
            row[col_nama]
            if col_nama else username
        )

        no_pendaftaran = (
            row[col_no_pendaftaran]
            if col_no_pendaftaran else None
        )

        return {
            "username": username,
            "nama": nama,
            "role": str(row[col_role]).lower().strip(),
            "no_pendaftaran": no_pendaftaran
        }

    finally:
        conn.close()

# ============================================================
# LOGIN DAN SESSION
# ============================================================

if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:

    st.subheader("Login Pengguna")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Masuk",
            use_container_width=True
        )

    if submitted:
        if not username or not password:
            st.warning("Username dan password harus diisi.")
        else:
            user = autentikasi(username.strip(), password)

            if user is None:
                st.error(
                    "Login gagal. Periksa username, password, "
                    "dan format hash pada database Tahap 5."
                )
            else:
                st.session_state.user = user
                st.rerun()

    st.divider()

    st.subheader("Portal Publik")
    st.write(
        "Informasi umum hasil seleksi KIP Kuliah "
        "dapat dilihat tanpa login."
    )

    # Ringkasan publik hanya menampilkan agregat.
    try:
        total_pendaftar = count_table("calon_pendaftar")
        total_evaluasi = count_table("hasil_evaluasi_fdss")

        c1, c2 = st.columns(2)

        c1.metric(
            "Jumlah Pendaftar",
            total_pendaftar
        )

        c2.metric(
            "Jumlah Evaluasi",
            total_evaluasi
        )

    except Exception as exc:
        st.warning(f"Ringkasan publik belum tersedia: {exc}")

    st.stop()


# ============================================================
# SESSION PENGGUNA
# ============================================================

user = st.session_state.user

st.sidebar.success(
    f"Login: {user['nama']}"
)

st.sidebar.caption(
    f"Role: {user['role']}"
)

if st.sidebar.button(
    "Keluar",
    use_container_width=True
):
    st.session_state.user = None
    st.rerun()


# ============================================================
# PEMETAAN ROLE
# ============================================================

role = user["role"]

ROLE_ADMIN = [
    "admin",
    "administrator",
    "superadmin"
]

ROLE_OPERATOR = [
    "operator",
    "petugas",
    "staff"
]

ROLE_PENDAFTAR = [
    "pendaftar",
    "calon_pendaftar",
    "user"
]


# ============================================================
# FUNGSI TAMPILAN DATA
# ============================================================

def tampilkan_tabel(table, judul):
    st.subheader(judul)

    try:
        df = read_table(table)

        if df.empty:
            st.info("Belum ada data.")
        else:
            st.caption(f"Jumlah baris ditampilkan: {len(df)}")
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

    except Exception as exc:
        st.error(f"Gagal membaca {table}: {exc}")


def download_csv(df, nama_file):
    if df is None or df.empty:
        st.info("Tidak ada data untuk diekspor.")
        return

    data = df.to_csv(
        index=False,
        encoding="utf-8-sig"
    )

    st.download_button(
        "Unduh CSV",
        data=data,
        file_name=nama_file,
        mime="text/csv"
    )


def tampilkan_ringkasan():
    nama_tabel = [
        "calon_pendaftar",
        "hasil_evaluasi_fdss",
        "calon_penerima",
        "penetapan_final"
    ]

    cols = st.columns(4)

    for i, table in enumerate(nama_tabel):
        if table in tables:
            jumlah = count_table(table)
        else:
            jumlah = 0

        cols[i].metric(
            table.replace("_", " ").title(),
            jumlah
        )


# ============================================================
# PORTAL PUBLIK
# ============================================================

def portal_publik():
    st.header("🌐 Portal Publik")

    st.write(
        "Portal informasi umum Sistem Pendukung Keputusan "
        "KIP Kuliah Universitas Lembah Dempo."
    )

    tampilkan_ringkasan()

    st.divider()

    st.subheader("Distribusi Hasil Evaluasi")

    df = read_table("hasil_evaluasi_fdss")

    if not df.empty:
        kolom_status = pilih_kolom(
            df.columns,
            [
                "Status_Kelayakan_Fuzzy",
                "status_kelayakan_fuzzy",
                "Keputusan_Akhir",
                "keputusan_akhir"
            ]
        )

        if kolom_status:
            distribusi = (
                df[kolom_status]
                .fillna("BELUM DIKETAHUI")
                .astype(str)
                .value_counts()
                .rename_axis("Kategori")
                .reset_index(name="Jumlah")
            )

            st.bar_chart(
                distribusi.set_index("Kategori")
            )

            st.dataframe(
                distribusi,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info(
                "Kolom kategori hasil evaluasi tidak ditemukan."
            )

    st.divider()

    st.subheader("Informasi Penetapan")

    if "penetapan_final" in tables:
        df_final = read_table("penetapan_final")

        st.metric(
            "Jumlah Data Penetapan",
            len(df_final)
        )

        st.caption(
            "Informasi rinci pendaftar tidak ditampilkan "
            "pada portal publik."
        )
    else:
        st.info("Tabel penetapan final belum tersedia.")


# ============================================================
# PORTAL PENDAFTAR
# ============================================================

def portal_pendaftar():
    st.header("🧑‍🎓 Portal Pendaftar")

    nomor = user.get("no_pendaftaran")

    if not nomor:
        st.warning(
            "Akun ini belum terhubung dengan nomor pendaftaran."
        )
        return

    conn = get_db_connection()

    try:
        # Ambil data milik akun yang sedang login.
        data = conn.execute("""
            SELECT *
            FROM calon_pendaftar
            WHERE no_pendaftaran = ?
            LIMIT 1
        """, (nomor,)).fetchone()

        if data is None:
            st.info(
                "Data pendaftaran untuk akun ini belum ditemukan."
            )
            return

        st.subheader("Data Pendaftaran")

        df_pendaftar = pd.DataFrame(
            [dict(data)]
        )

        st.dataframe(
            df_pendaftar,
            use_container_width=True,
            hide_index=True
        )

        # Ambil hasil evaluasi berdasarkan nomor pendaftaran.
        hasil = conn.execute("""
            SELECT
                skor_pakar,
                indeks_fuzzy,
                kategori_keputusan,
                flag_gugur,
                keterangan,
                status_administratif,
                evaluated_at
            FROM hasil_evaluasi_fdss
            WHERE no_pendaftaran = ?
            ORDER BY eval_id DESC
            LIMIT 1
        """, (nomor,)).fetchone()

        st.divider()
        st.subheader("Hasil Evaluasi FDSS")

        if hasil is None:
            st.info("Hasil evaluasi belum tersedia.")
        else:
            hasil_dict = dict(hasil)

            c1, c2 = st.columns(2)

            c1.metric(
                "Skor Pakar",
                hasil_dict["skor_pakar"]
                if hasil_dict["skor_pakar"] is not None
                else "-"
            )

            c2.metric(
                "Indeks Fuzzy",
                round(hasil_dict["indeks_fuzzy"], 2)
                if hasil_dict["indeks_fuzzy"] is not None
                else "-"
            )

            st.write(
                "**Kategori:**",
                hasil_dict["kategori_keputusan"] or "-"
            )

            st.write(
                "**Status Administratif:**",
                hasil_dict["status_administratif"] or "-"
            )

            st.write(
                "**Keterangan:**",
                hasil_dict["keterangan"] or "-"
            )

            if hasil_dict["flag_gugur"] == 1:
                st.error("Status administratif: GUGUR")
            else:
                st.success("Status administratif: MEMENUHI SYARAT")

    except Exception as exc:
        st.error(
            f"Gagal menampilkan data pendaftar: {exc}"
        )

    finally:
        conn.close()


# ============================================================
# PORTAL OPERATOR
# ============================================================

def portal_operator():
    st.header("🧑‍💼 Portal Operator")

    tab1, tab2, tab3 = st.tabs([
        "Data Pendaftar",
        "Hasil Evaluasi",
        "Dokumen"
    ])

    with tab1:
        tampilkan_tabel(
            "calon_pendaftar",
            "Data Calon Pendaftar"
        )

    with tab2:
        tampilkan_tabel(
            "hasil_evaluasi_fdss",
            "Hasil Evaluasi FDSS"
        )

    with tab3:
        if "dokumen_pendaftar" in tables:
            tampilkan_tabel(
                "dokumen_pendaftar",
                "Dokumen Pendaftar"
            )
        else:
            st.info(
                "Tabel dokumen_pendaftar belum ditemukan."
            )

    st.warning(
        "Portal operator pada versi aman ini bersifat baca. "
        "Perubahan data hanya boleh ditambahkan setelah "
        "struktur kolom dan aturan validasi database Tahap 5 "
        "diverifikasi."
    )


# ============================================================
# PORTAL ADMINISTRATOR
# ============================================================

def portal_admin():
    st.header("🛡️ Portal Administrator")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Dashboard",
        "Data Database",
        "Konfigurasi",
        "Audit",
        "Ekspor"
    ])

    with tab1:
        tampilkan_ringkasan()

        st.subheader("Status Database")

        st.write("Lokasi database:")
        st.code(DB_FILE)

        st.write("Daftar tabel:")
        st.dataframe(
            pd.DataFrame({
                "Nama Tabel": tables
            }),
            use_container_width=True,
            hide_index=True
        )

    with tab2:
        nama_tabel = st.selectbox(
            "Pilih tabel",
            options=tables
        )

        tampilkan_tabel(
            nama_tabel,
            f"Isi Tabel: {nama_tabel}"
        )

    with tab3:
        st.subheader("Konfigurasi Aturan FDSS")

        st.json(cfg)

        st.caption(
            "Konfigurasi ditampilkan sebagai referensi. "
            "Pengubahan aturan dan batch re-evaluasi belum "
            "diaktifkan pada versi aman ini agar tidak "
            "menghasilkan nilai berbeda dari Tahap 4."
        )

        config_bytes = json.dumps(
            cfg,
            ensure_ascii=False,
            indent=4
        ).encode("utf-8")

        st.download_button(
            "Unduh Konfigurasi JSON",
            data=config_bytes,
            file_name="rules_config.json",
            mime="application/json"
        )

    with tab4:
        st.subheader("Riwayat Audit")

        tabel_audit = [
            x for x in [
                "audit_trail",
                "audit_rules",
                "config_history"
            ]
            if x in tables
        ]

        if not tabel_audit:
            st.info("Tabel audit belum ditemukan.")
        else:
            for nama in tabel_audit:
                with st.expander(nama):
                    tampilkan_tabel(
                        nama,
                        f"Riwayat {nama}"
                    )

    with tab5:
        st.subheader("Ekspor Data")

        tabel_ekspor = [
            x for x in [
                "calon_pendaftar",
                "hasil_evaluasi_fdss",
                "calon_penerima",
                "penetapan_final"
            ]
            if x in tables
        ]

        for nama in tabel_ekspor:
            with st.expander(f"Ekspor {nama}"):
                df = read_table(nama)
                download_csv(
                    df,
                    f"{nama}.csv"
                )


# ============================================================
# ROUTING PORTAL BERDASARKAN ROLE
# ============================================================

st.sidebar.divider()
st.sidebar.subheader("Navigasi Portal")

if role in ROLE_ADMIN:
    pilihan = st.sidebar.radio(
        "Pilih Portal",
        [
            "Portal Publik",
            "Portal Administrator"
        ]
    )

    if pilihan == "Portal Publik":
        portal_publik()
    else:
        portal_admin()

elif role in ROLE_OPERATOR:
    pilihan = st.sidebar.radio(
        "Pilih Portal",
        [
            "Portal Publik",
            "Portal Operator"
        ]
    )

    if pilihan == "Portal Publik":
        portal_publik()
    else:
        portal_operator()

elif role in ROLE_PENDAFTAR:
    pilihan = st.sidebar.radio(
        "Pilih Portal",
        [
            "Portal Publik",
            "Portal Pendaftar"
        ]
    )

    if pilihan == "Portal Publik":
        portal_publik()
    else:
        portal_pendaftar()

else:
    st.error(
        "Role akun tidak dikenali. "
        "Hubungi administrator untuk pemeriksaan akun."
    )
    st.stop()


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "Sistem Pendukung Keputusan KIP Kuliah | "
    "FDSS | Universitas Lembah Dempo"
)

st.caption(
    f"Aplikasi dijalankan: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}"
)
