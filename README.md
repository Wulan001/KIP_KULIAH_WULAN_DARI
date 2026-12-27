# SPK KIP Kuliah - FDSS

Universitas Lembah Dempo

## Deskripsi

Aplikasi Sistem Pendukung Keputusan KIP Kuliah
menggunakan pendekatan Fuzzy Decision Support System.

## Portal

1. Portal Publik
2. Portal Pendaftar
3. Portal Operator
4. Portal Administrator

## File Aplikasi

- app.py
- fdss_engine.py
- rules_config.json
- requirements.txt

## Database

Database menggunakan database Tahap 5 yang sudah tersedia.

Lokasi database saat generator dijalankan:

`/content/drive/MyDrive/KIP-Kuliah/OUTPUT PENELITIAN/04_GITHUB_STREAMLIT_DEPLOY/data_kip_persisten.db`

Aplikasi tidak membuat database baru dan tidak menghapus
data atau trigger yang sudah tersedia.

## Menjalankan Aplikasi

Instal dependensi:

```bash
pip install -r requirements.txt
```

Atur lokasi database:

Linux:

```bash
export KIP_DB_PATH="/lokasi/database/data_kip_persisten.db"
```

Windows PowerShell:

```powershell
$env:KIP_DB_PATH="C:\lokasi\database\data_kip_persisten.db"
```

Jalankan:

```bash
streamlit run app.py
```

## Catatan Keamanan

- Jangan mengunggah database yang berisi NIK atau data pribadi ke repositori publik.
- Gunakan penyimpanan database persisten untuk deployment.
- Jangan menghapus trigger pengaman Tahap 5.
- Pastikan autentikasi kompatibel dengan format hash pada tabel users.
- Evaluasi resmi tetap menggunakan hasil Tahap 4 yang tersimpan.
