# SPK KIP Kuliah FDSS
Universitas Lembah Dempo

## Menjalankan aplikasi

1. Install library:

   pip install -r requirements.txt

2. Jalankan aplikasi:

   streamlit run app.py

## File utama

- app.py
- fdss_engine.py
- rules_config.json
- requirements.txt

## Database

Aplikasi menggunakan SQLite.

File database lokal:
data_kip_persisten.db

Atur lokasi database melalui environment variable:
KIP_DB_PATH

Jangan unggah database yang berisi data pribadi ke repositori publik.

Penyimpanan lokal Streamlit Cloud tidak dijamin permanen.
