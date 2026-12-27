
import os
import json
import sqlite3
import hashlib
import hmac
import secrets
import pandas as pd
import streamlit as st

from pathlib import Path
from datetime import datetime

from fdss_engine import load_rules


# ============================================================
# KONFIGURASI
# ============================================================

st.set_page_config(
    page_title="SPK KIP Kuliah FDSS",
    page_icon="🎓",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent

DB_FILE = Path(
    os.environ.get(
        "KIP_DB_PATH",
        str(BASE_DIR / "data_kip_persisten.db")
    )
)

CONFIG_FILE = BASE_DIR / "rules_config.json"

st.title("🎓 SPK KIP Kuliah")
st.subheader("Universitas Lembah Dempo")
st.caption("Fuzzy Decision Support System")


# ============================================================
# DATABASE
# ============================================================

def get_db_connection():
    if not DB_FILE.exists():
        raise FileNotFoundError(
            f"Database tidak ditemukan: {DB_FILE}"
        )

    conn = sqlite3.connect(
        str(DB_FILE),
        timeout=20,
        check_same_thread=False
    )

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def get_tables(conn):
    rows = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table'
        AND name NOT LIKE 'sqlite_%'
    """).fetchall()

    return [row["name"] for row in rows]


def table_exists(nama):
    conn = get_db_connection()

    try:
        return nama in get_tables(conn)
    finally:
        conn.close()


def count_table(nama):
    conn = get_db_connection()

    try:
        if nama not in get_tables(conn):
            return 0

        safe = nama.replace('"', '""')

        return conn.execute(
            f'SELECT COUNT(*) FROM "{safe}"'
        ).fetchone()[0]

    finally:
        conn.close()


def audit(conn, username, aktivitas, tabel, record_id, keterangan=""):
    if "audit_trail" not in get_tables(conn):
        return

    conn.execute("""
        INSERT INTO audit_trail (
            waktu_perubahan,
            nama_pengguna,
            aktivitas,
            tabel_terkait,
            record_id,
            keterangan
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(timespec="seconds"),
        username,
        aktivitas,
        tabel,
        str(record_id),
        keterangan
    ))


# ============================================================
# PASSWORD SESUAI TAHAP 5
# ============================================================

def hash_password(password):
    salt = secrets.token_bytes(16)

    hasil = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        260000
    )

    return salt.hex() + "$" + hasil.hex()


def verify_password(password, stored_hash):
    try:
        salt_hex, hash_hex = str(stored_hash).split("$", 1)

        salt = bytes.fromhex(salt_hex)

        hasil = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            260000
        )

        return hmac.compare_digest(
            hasil.hex(),
            hash_hex.lower()
        )

    except (ValueError, TypeError):
        return False


def autentikasi(username, password):
    conn = get_db_connection()

    try:
        row = conn.execute("""
            SELECT *
            FROM users
            WHERE username = ?
            LIMIT 1
        """, (username,)).fetchone()

        if row is None:
            return None

        if not verify_password(password, row["password_hash"]):
            return None

        return {
            "username": row["username"],
            "nama": row["nama_lengkap"],
            "role": str(row["role"]).lower().strip(),
            "no_pendaftaran": row["no_pendaftaran"]
        }

    finally:
        conn.close()


# ============================================================
# KONFIGURASI FDSS
# ============================================================

try:
    cfg = load_rules(CONFIG_FILE)
except Exception as exc:
    st.error(f"Konfigurasi gagal dibaca: {exc}")
    st.stop()


# ============================================================
# VALIDASI TABEL
# ============================================================

try:
    conn = get_db_connection()
    tables = get_tables(conn)
    conn.close()
except Exception as exc:
    st.error(f"Database gagal dibuka: {exc}")
    st.stop()


WAJIB = [
    "users",
    "calon_pendaftar",
    "hasil_evaluasi_fdss"
]

missing = [nama for nama in WAJIB if nama not in tables]

if missing:
    st.error(f"Tabel wajib tidak ditemukan: {missing}")
    st.stop()


# ============================================================
# SESSION LOGIN
# ============================================================

if "user" not in st.session_state:
    st.session_state.user = None


# ============================================================
# FUNGSI REGISTRASI PENDAFTAR
# ============================================================

def registrasi_pendaftar(
    username,
    password,
    nama,
    sekolah,
    prodi
):
    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        duplikat = conn.execute("""
            SELECT user_id
            FROM users
            WHERE username = ?
        """, (username,)).fetchone()

        if duplikat:
            raise ValueError("Username sudah digunakan.")

        nomor = (
            "KIP"
            + datetime.now().strftime("%Y%m%d%H%M%S")
            + secrets.token_hex(2).upper()
        )

        conn.execute("""
            INSERT INTO calon_pendaftar (
                no_pendaftaran,
                nama_siswa,
                asal_sekolah,
                prodi,
                status_verifikasi,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            nomor,
            nama,
            sekolah,
            prodi,
            "Menunggu Verifikasi",
            datetime.now().isoformat(timespec="seconds")
        ))

        conn.execute("""
            INSERT INTO users (
                username,
                password_hash,
                nama_lengkap,
                role,
                no_pendaftaran,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            username,
            hash_password(password),
            nama,
            "pendaftar",
            nomor,
            datetime.now().isoformat(timespec="seconds")
        ))

        audit(
            conn,
            username,
            "Registrasi pendaftar",
            "calon_pendaftar",
            nomor
        )

        conn.commit()
        return nomor

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ============================================================
# PORTAL PUBLIK
# ============================================================

def portal_publik():
    st.header("🌐 Portal Publik")

    st.write(
        "Selamat datang di Sistem Pendukung Keputusan "
        "KIP Kuliah Universitas Lembah Dempo."
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Jumlah Pendaftar",
        count_table("calon_pendaftar")
    )

    c2.metric(
        "Jumlah Evaluasi",
        count_table("hasil_evaluasi_fdss")
    )

    c3.metric(
        "Jumlah Nominasi",
        count_table("calon_penerima")
        if table_exists("calon_penerima") else 0
    )

    st.info(
        "Informasi pribadi pendaftar hanya dapat diakses "
        "oleh pengguna yang memiliki hak akses."
    )


# ============================================================
# PORTAL PENDAFTAR
# ============================================================

def portal_pendaftar():
    st.header("🧑‍🎓 Portal Pendaftar")

    nomor = user.get("no_pendaftaran")

    if not nomor:
        st.warning("Akun belum terhubung dengan nomor pendaftaran.")
        return

    conn = get_db_connection()

    try:
        data = conn.execute("""
            SELECT
                no_pendaftaran,
                nama_siswa,
                asal_sekolah,
                prodi,
                status_verifikasi,
                catatan_operator
            FROM calon_pendaftar
            WHERE no_pendaftaran = ?
        """, (nomor,)).fetchone()

        if data is None:
            st.warning("Data pendaftaran tidak ditemukan.")
            return

        st.subheader("Informasi Pendaftaran")

        st.write("**Nomor Pendaftaran:**", data["no_pendaftaran"])
        st.write("**Nama:**", data["nama_siswa"])
        st.write("**Asal Sekolah:**", data["asal_sekolah"] or "-")
        st.write("**Program Studi:**", data["prodi"] or "-")
        st.write("**Status Verifikasi:**", data["status_verifikasi"])
        st.write("**Catatan Operator:**", data["catatan_operator"] or "-")

        st.divider()
        st.subheader("Hasil Evaluasi FDSS")

        hasil = conn.execute("""
            SELECT
                skor_pakar,
                indeks_fuzzy,
                kategori_keputusan,
                status_administratif,
                keterangan,
                evaluated_at
            FROM hasil_evaluasi_fdss
            WHERE no_pendaftaran = ?
            ORDER BY eval_id DESC
            LIMIT 1
        """, (nomor,)).fetchone()

        if hasil is None:
            st.info("Hasil evaluasi belum tersedia.")
        else:
            c1, c2 = st.columns(2)

            c1.metric(
                "Skor Pakar",
                hasil["skor_pakar"]
                if hasil["skor_pakar"] is not None else "-"
            )

            c2.metric(
                "Indeks Fuzzy",
                round(hasil["indeks_fuzzy"], 3)
                if hasil["indeks_fuzzy"] is not None else "-"
            )

            st.write(
                "**Kategori Keputusan:**",
                hasil["kategori_keputusan"] or "-"
            )

            st.write(
                "**Status Administratif:**",
                hasil["status_administratif"] or "-"
            )

            st.write(
                "**Keterangan:**",
                hasil["keterangan"] or "-"
            )

        # Upload dokumen
        if "dokumen_pendaftar" in tables:
            st.divider()
            st.subheader("Upload Dokumen")

            file_upload = st.file_uploader(
                "Pilih dokumen (maksimal 5 MB)",
                type=["pdf", "jpg", "jpeg", "png"]
            )

            nama_dokumen = st.text_input("Nama/Jenis Dokumen")

            if st.button("Upload Dokumen"):
                if file_upload is None or not nama_dokumen.strip():
                    st.warning("Lengkapi jenis dokumen dan pilih file.")
                elif len(file_upload.getvalue()) > 5 * 1024 * 1024:
                    st.error("Ukuran file melebihi 5 MB.")
                else:
                    try:
                        conn.execute("""
                            INSERT INTO dokumen_pendaftar (
                                no_pendaftaran,
                                nama_dokumen,
                                nama_file,
                                tipe_file,
                                isi_file,
                                waktu_upload
                            )
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            nomor,
                            nama_dokumen.strip(),
                            file_upload.name,
                            file_upload.type,
                            sqlite3.Binary(file_upload.getvalue()),
                            datetime.now().isoformat(timespec="seconds")
                        ))

                        audit(
                            conn,
                            user["username"],
                            "Upload dokumen",
                            "dokumen_pendaftar",
                            nomor
                        )

                        conn.commit()
                        st.success("Dokumen berhasil diunggah.")
                        st.rerun()

                    except Exception as exc:
                        conn.rollback()
                        st.error(f"Upload gagal: {exc}")

    finally:
        conn.close()


# ============================================================
# PORTAL OPERATOR
# ============================================================

def portal_operator():
    st.header("🧑‍💼 Portal Operator")

    tab1, tab2, tab3 = st.tabs([
        "Data Pendaftar",
        "Verifikasi",
        "Dokumen"
    ])

    with tab1:
        conn = get_db_connection()

        try:
            df = pd.read_sql_query("""
                SELECT
                    no_pendaftaran,
                    nama_siswa,
                    asal_sekolah,
                    prodi,
                    status_verifikasi,
                    updated_at
                FROM calon_pendaftar
                ORDER BY nama_siswa
            """, conn)

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )
        finally:
            conn.close()

    with tab2:
        conn = get_db_connection()

        try:
            daftar = conn.execute("""
                SELECT no_pendaftaran, nama_siswa, status_verifikasi
                FROM calon_pendaftar
                ORDER BY nama_siswa
            """).fetchall()
        finally:
            conn.close()

        if daftar:
            pilihan = st.selectbox(
                "Pilih pendaftar",
                daftar,
                format_func=lambda x:
                    f"{x['no_pendaftaran']} - {x['nama_siswa']}"
            )

            status = st.selectbox(
                "Status verifikasi",
                [
                    "Menunggu Verifikasi",
                    "Terverifikasi",
                    "Perlu Perbaikan"
                ]
            )

            catatan = st.text_area("Catatan operator")

            if st.button("Simpan Verifikasi"):
                conn = get_db_connection()

                try:
                    conn.execute("""
                        UPDATE calon_pendaftar
                        SET
                            status_verifikasi = ?,
                            catatan_operator = ?,
                            updated_at = ?
                        WHERE no_pendaftaran = ?
                    """, (
                        status,
                        catatan,
                        datetime.now().isoformat(timespec="seconds"),
                        pilihan["no_pendaftaran"]
                    ))

                    audit(
                        conn,
                        user["username"],
                        "Perubahan status verifikasi",
                        "calon_pendaftar",
                        pilihan["no_pendaftaran"],
                        status
                    )

                    conn.commit()
                    st.success("Status verifikasi berhasil diperbarui.")
                    st.rerun()

                except Exception as exc:
                    conn.rollback()
                    st.error(f"Gagal menyimpan: {exc}")

                finally:
                    conn.close()
        else:
            st.info("Belum ada data pendaftar.")

    with tab3:
        if "dokumen_pendaftar" not in tables:
            st.info("Tabel dokumen belum tersedia.")
        else:
            conn = get_db_connection()

            try:
                dokumen = pd.read_sql_query("""
                    SELECT
                        dokumen_id,
                        no_pendaftaran,
                        nama_dokumen,
                        nama_file,
                        tipe_file,
                        waktu_upload
                    FROM dokumen_pendaftar
                    ORDER BY dokumen_id DESC
                """, conn)

                st.dataframe(
                    dokumen,
                    use_container_width=True,
                    hide_index=True
                )

                if not dokumen.empty:
                    id_dokumen = st.selectbox(
                        "Pilih ID dokumen untuk diunduh",
                        dokumen["dokumen_id"].tolist()
                    )

                    file_row = conn.execute("""
                        SELECT nama_file, tipe_file, isi_file
                        FROM dokumen_pendaftar
                        WHERE dokumen_id = ?
                    """, (id_dokumen,)).fetchone()

                    if file_row:
                        st.download_button(
                            "Unduh Dokumen",
                            data=file_row["isi_file"],
                            file_name=file_row["nama_file"],
                            mime=file_row["tipe_file"] or
                                 "application/octet-stream"
                        )

            finally:
                conn.close()


# ============================================================
# PORTAL ADMINISTRATOR
# ============================================================

def portal_admin():
    st.header("🛡️ Portal Administrator")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Dashboard",
        "Nominasi",
        "Penetapan Final",
        "Audit dan Konfigurasi"
    ])

    # --------------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------------

    with tab1:
        nama_tabel = [
            "calon_pendaftar",
            "hasil_evaluasi_fdss",
            "calon_penerima",
            "penetapan_final"
        ]

        kolom = st.columns(4)

        for area, nama in zip(kolom, nama_tabel):
            area.metric(
                nama.replace("_", " ").title(),
                count_table(nama) if table_exists(nama) else 0
            )

        conn = get_db_connection()

        try:
            df = pd.read_sql_query("""
                SELECT
                    no_pendaftaran,
                    nama_siswa,
                    prodi,
                    status_verifikasi
                FROM calon_pendaftar
                ORDER BY nama_siswa
            """, conn)

            st.subheader("Ringkasan Pendaftar")
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )
        finally:
            conn.close()

    # --------------------------------------------------------
    # NOMINASI
    # --------------------------------------------------------

    with tab2:
        st.subheader("Pengelolaan Nominasi Penerima")

        if not table_exists("calon_penerima"):
            st.warning("Tabel calon_penerima tidak ditemukan.")
        else:
            conn = get_db_connection()

            try:
                kandidat = conn.execute("""
                    SELECT
                        p.no_pendaftaran,
                        p.nama_siswa,
                        p.prodi,
                        h.indeks_fuzzy,
                        h.status_administratif,
                        h.flag_gugur
                    FROM calon_pendaftar p
                    JOIN hasil_evaluasi_fdss h
                        ON p.no_pendaftaran = h.no_pendaftaran
                    WHERE COALESCE(h.flag_gugur, 1) = 0
                      AND h.status_administratif IS NOT NULL
                      AND TRIM(h.status_administratif) != ''
                      AND UPPER(h.status_administratif)
                          NOT LIKE '%GUGUR%'
                      AND UPPER(h.status_administratif)
                          != 'BELUM DITENTUKAN'
                    ORDER BY h.indeks_fuzzy DESC
                """).fetchall()

                sudah = {
                    row["no_pendaftaran"]
                    for row in conn.execute("""
                        SELECT no_pendaftaran
                        FROM calon_penerima
                    """).fetchall()
                }

                kandidat_baru = [
                    row for row in kandidat
                    if row["no_pendaftaran"] not in sudah
                ]

                st.write(
                    f"Jumlah kandidat yang memenuhi pemeriksaan: "
                    f"{len(kandidat_baru)}"
                )

                if kandidat_baru:
                    pilihan = st.selectbox(
                        "Pilih kandidat",
                        kandidat_baru,
                        format_func=lambda x:
                            f"{x['no_pendaftaran']} - "
                            f"{x['nama_siswa']} "
                            f"(Indeks: {x['indeks_fuzzy']})"
                    )

                    if st.button("Tetapkan sebagai Nominasi"):
                        try:
                            conn.execute("""
                                INSERT INTO calon_penerima (
                                    no_pendaftaran,
                                    nama_siswa,
                                    prodi,
                                    indeks_fuzzy,
                                    diverifikasi_oleh,
                                    tanggal_nominasi,
                                    status_rekomendasi
                                )
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                            """, (
                                pilihan["no_pendaftaran"],
                                pilihan["nama_siswa"],
                                pilihan["prodi"],
                                pilihan["indeks_fuzzy"],
                                user["username"],
                                datetime.now().isoformat(timespec="seconds"),
                                "Menunggu Verifikasi"
                            ))

                            audit(
                                conn,
                                user["username"],
                                "Penambahan nominasi",
                                "calon_penerima",
                                pilihan["no_pendaftaran"]
                            )

                            conn.commit()
                            st.success("Nominasi berhasil disimpan.")
                            st.rerun()

                        except Exception as exc:
                            conn.rollback()
                            st.error(
                                "Nominasi gagal disimpan. "
                                "Periksa kelayakan evaluasi dan aturan database. "
                                f"Detail: {exc}"
                            )

                else:
                    st.info(
                        "Tidak ada kandidat baru yang memenuhi "
                        "pemeriksaan nominasi."
                    )

                st.divider()
                st.subheader("Daftar Nominasi")

                df_nom = pd.read_sql_query("""
                    SELECT
                        no_pendaftaran,
                        nama_siswa,
                        prodi,
                        indeks_fuzzy,
                        diverifikasi_oleh,
                        tanggal_nominasi,
                        status_rekomendasi
                    FROM calon_penerima
                    ORDER BY indeks_fuzzy DESC
                """, conn)

                st.dataframe(
                    df_nom,
                    use_container_width=True,
                    hide_index=True
                )

            finally:
                conn.close()

    # --------------------------------------------------------
    # PENETAPAN FINAL
    # --------------------------------------------------------

    with tab3:
        st.subheader("Penetapan Penerima Final")

        if not table_exists("penetapan_final"):
            st.warning("Tabel penetapan_final tidak ditemukan.")
        elif not table_exists("calon_penerima"):
            st.warning("Tabel calon_penerima tidak ditemukan.")
        else:
            conn = get_db_connection()

            try:
                kandidat_final = conn.execute("""
                    SELECT
                        n.no_pendaftaran,
                        n.nama_siswa,
                        n.prodi,
                        n.indeks_fuzzy
                    FROM calon_penerima n
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM penetapan_final f
                        WHERE f.no_pendaftaran = n.no_pendaftaran
                    )
                    ORDER BY n.indeks_fuzzy DESC
                """).fetchall()

                if kandidat_final:
                    pilihan_final = st.selectbox(
                        "Pilih calon penerima",
                        kandidat_final,
                        format_func=lambda x:
                            f"{x['no_pendaftaran']} - {x['nama_siswa']}"
                    )

                    nomor_sk = st.text_input("Nomor SK")

                    if st.button("Simpan Penetapan Final"):
                        if not nomor_sk.strip():
                            st.warning("Nomor SK harus diisi.")
                        else:
                            try:
                                conn.execute("""
                                    INSERT INTO penetapan_final (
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
                                """, (
                                    nomor_sk.strip(),
                                    pilihan_final["no_pendaftaran"],
                                    pilihan_final["nama_siswa"],
                                    pilihan_final["prodi"],
                                    pilihan_final["indeks_fuzzy"],
                                    "Ditetapkan",
                                    user["username"],
                                    datetime.now().isoformat(timespec="seconds")
                                ))

                                audit(
                                    conn,
                                    user["username"],
                                    "Penetapan final",
                                    "penetapan_final",
                                    pilihan_final["no_pendaftaran"],
                                    nomor_sk.strip()
                                )

                                conn.commit()
                                st.success("Penetapan final berhasil disimpan.")
                                st.rerun()

                            except Exception as exc:
                                conn.rollback()
                                st.error(f"Penetapan gagal: {exc}")

                else:
                    st.info(
                        "Belum ada nominasi baru yang dapat ditetapkan."
                    )

                st.divider()
                st.subheader("Daftar Penetapan Final")

                df_final = pd.read_sql_query("""
                    SELECT
                        nomor_sk,
                        no_pendaftaran,
                        nama_siswa,
                        prodi,
                        indeks_fuzzy,
                        status_penetapan,
                        ditetapkan_oleh,
                        tanggal_penetapan
                    FROM penetapan_final
                    ORDER BY sk_id DESC
                """, conn)

                st.dataframe(
                    df_final,
                    use_container_width=True,
                    hide_index=True
                )

            finally:
                conn.close()

    # --------------------------------------------------------
    # AUDIT DAN KONFIGURASI
    # --------------------------------------------------------

    with tab4:
        st.subheader("Konfigurasi FDSS")
        st.json(cfg)

        st.download_button(
            "Unduh Konfigurasi JSON",
            data=json.dumps(
                cfg,
                ensure_ascii=False,
                indent=4
            ),
            file_name="rules_config.json",
            mime="application/json"
        )

        st.divider()
        st.subheader("Audit Trail")

        if table_exists("audit_trail"):
            conn = get_db_connection()

            try:
                df_audit = pd.read_sql_query("""
                    SELECT
                        waktu_perubahan,
                        nama_pengguna,
                        aktivitas,
                        tabel_terkait,
                        record_id,
                        keterangan
                    FROM audit_trail
                    ORDER BY audit_id DESC
                    LIMIT 500
                """, conn)

                st.dataframe(
                    df_audit,
                    use_container_width=True,
                    hide_index=True
                )
            finally:
                conn.close()

        if table_exists("audit_rules"):
            with st.expander("Riwayat Audit Aturan"):
                conn = get_db_connection()

                try:
                    df_rules = pd.read_sql_query("""
                        SELECT *
                        FROM audit_rules
                        ORDER BY audit_id DESC
                        LIMIT 200
                    """, conn)

                    st.dataframe(
                        df_rules,
                        use_container_width=True,
                        hide_index=True
                    )
                finally:
                    conn.close()

        if table_exists("config_history"):
            with st.expander("Riwayat Konfigurasi"):
                conn = get_db_connection()

                try:
                    df_config = pd.read_sql_query("""
                        SELECT *
                        FROM config_history
                        ORDER BY config_id DESC
                        LIMIT 200
                    """, conn)

                    st.dataframe(
                        df_config,
                        use_container_width=True,
                        hide_index=True
                    )
                finally:
                    conn.close()


# ============================================================
# TAMPILAN LOGIN
# ============================================================

if st.session_state.user is None:

    tab_login, tab_daftar = st.tabs([
        "Login",
        "Registrasi Pendaftar"
    ])

    with tab_login:
        st.header("Login Pengguna")

        with st.form("form_login"):
            username = st.text_input("Username")
            password = st.text_input(
                "Password",
                type="password"
            )

            masuk = st.form_submit_button(
                "Masuk",
                use_container_width=True
            )

        if masuk:
            if not username or not password:
                st.warning("Username dan password harus diisi.")
            else:
                akun = autentikasi(username.strip(), password)

                if akun:
                    st.session_state.user = akun
                    st.rerun()
                else:
                    st.error("Username atau password salah.")

    with tab_daftar:
        st.header("Registrasi Akun Pendaftar")

        with st.form("form_registrasi"):
            nama = st.text_input("Nama lengkap")
            sekolah = st.text_input("Asal sekolah")
            prodi = st.text_input("Program studi")
            username_baru = st.text_input("Buat username")
            password_baru = st.text_input(
                "Buat password",
                type="password"
            )
            konfirmasi = st.text_input(
                "Konfirmasi password",
                type="password"
            )

            daftar = st.form_submit_button(
                "Daftar",
                use_container_width=True
            )

        if daftar:
            if not all([
                nama.strip(),
                sekolah.strip(),
                prodi.strip(),
                username_baru.strip(),
                password_baru
            ]):
                st.warning("Semua kolom harus diisi.")
            elif len(password_baru) < 10:
                st.warning("Gunakan password minimal 10 karakter.")
            elif password_baru != konfirmasi:
                st.error("Konfirmasi password tidak sama.")
            else:
                try:
                    nomor = registrasi_pendaftar(
                        username_baru.strip(),
                        password_baru,
                        nama.strip(),
                        sekolah.strip(),
                        prodi.strip()
                    )

                    st.success(
                        "Registrasi berhasil. "
                        f"Nomor pendaftaran: {nomor}"
                    )

                except Exception as exc:
                    st.error(f"Registrasi gagal: {exc}")

    st.divider()
    portal_publik()
    st.stop()


# ============================================================
# SESSION PENGGUNA
# ============================================================

user = st.session_state.user
role = user["role"]

st.sidebar.success(f"Pengguna: {user['nama']}")
st.sidebar.caption(f"Role: {role}")

if st.sidebar.button("Keluar"):
    st.session_state.user = None
    st.rerun()

st.sidebar.divider()


# ============================================================
# ROUTING MULTI-PORTAL
# ============================================================

if role == "admin":

    pilihan = st.sidebar.radio(
        "Navigasi Administrator",
        [
            "Portal Publik",
            "Portal Administrator"
        ]
    )

    if pilihan == "Portal Publik":
        portal_publik()
    else:
        portal_admin()

elif role == "operator":

    pilihan = st.sidebar.radio(
        "Navigasi Operator",
        [
            "Portal Publik",
            "Portal Operator"
        ]
    )

    if pilihan == "Portal Publik":
        portal_publik()
    else:
        portal_operator()

elif role == "pendaftar":

    pilihan = st.sidebar.radio(
        "Navigasi Pendaftar",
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
    st.error("Role akun tidak dikenali.")


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "SPK KIP Kuliah | FDSS | Universitas Lembah Dempo"
)

st.caption(
    "Aplikasi Sistem Pendukung Keputusan KIP Kuliah"
)
