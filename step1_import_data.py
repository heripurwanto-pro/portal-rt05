import sqlite3
import pandas as pd
import re

# ==========================================
# 1. BACA FILE EXCEL
# ==========================================
excel_file = 'DBMS_Warga_RT05.xlsx'
print(f"1. Membaca data dari {excel_file}...")

try:
    df = pd.read_excel(excel_file, sheet_name='DATA_WARGA')
    print(f"   -> Berhasil membaca {len(df)} baris data.")
except Exception as e:
    print(f"   [ERROR] Gagal membaca Excel: {e}")
    exit()

# ==========================================
# 2. DATA CLEANING & NORMALISASI (MENGGUNAKAN id_kk)
# ==========================================
print("2. Membersihkan dan menormalisasi data...")

data_rumah = []
data_warga = []
seen_kk = set()

for index, row in df.iterrows():
    # Ambil ID_KK dari Excel
    raw_kk = str(row['ID_KK']).strip().upper() if pd.notnull(row['ID_KK']) else ""
    
    # Penanganan duplikasi ID_KK agar tetap unik per unit rumah (Format: KK001, KK002, dst.)
    if raw_kk in seen_kk or not raw_kk:
        id_kk = f"KK{index + 1:03d}"
    else:
        id_kk = raw_kk
    seen_kk.add(id_kk)

    blok = str(row['Blok']).strip().upper()
    no_rumah = str(row['No_Rumah']).strip()
    alamat = str(row['Alamat']).strip()
    rt = int(row['RT'])
    rw = int(row['RW'])
    koordinator = str(row['Koordinator_Blok']).strip()
    keterangan_raw = str(row['Keterangan']) if pd.notnull(row['Keterangan']) else ""
    
    nama_raw = str(row['Nama_Kepala_Keluarga']) if pd.notnull(row['Nama_Kepala_Keluarga']) else ""
    status_hunian_raw = str(row['Status_Hunian']).strip().capitalize()

    # Deteksi Rumah Kosong / Standby
    is_kosong = False
    if "kosong" in nama_raw.lower() or "standby" in nama_raw.lower() or "rumah kosong" in keterangan_raw.lower():
        is_kosong = True

    if is_kosong:
        status_hunian = "Kosong"
        nama_kepala = None
        keterangan = keterangan_raw if keterangan_raw else "Rumah Belum Dihuni / Kosong"
    else:
        status_hunian = status_hunian_raw
        # Bersihkan nama dari keterangan dalam kurung jika ada
        nama_kepala = re.sub(r'\s*\([^)]*\)', '', nama_raw).strip()
        keterangan = keterangan_raw if keterangan_raw != "nan" and keterangan_raw != "" else None

    # Simpan ke list data_rumah menggunakan id_kk
    data_rumah.append((
        id_kk, blok, no_rumah, alamat, rt, rw, status_hunian, koordinator, keterangan
    ))

    # Jika rumah ada penghuninya, daftarkan Kepala Keluarga ke tabel warga
    if nama_kepala:
        id_warga = f"WRG_{index + 1:03d}"
        data_warga.append((
            id_warga, id_kk, nama_kepala, "Kepala Keluarga", None, "Belum_Aktif"
        ))

# ==========================================
# 3. BUAT DATABASE SQLITE & TABEL
# ==========================================
db_name = "portal_rt05.db"
print(f"3. Membuat database '{db_name}'...")

conn = sqlite3.connect(db_name)
cursor = conn.cursor()

# Aktifkan fitur Foreign Key
cursor.execute("PRAGMA foreign_keys = ON;")

# Tabel 1: Data Rumah / Hunian (Primary Key: id_kk)
cursor.execute("""
CREATE TABLE IF NOT EXISTS rumah (
    id_kk TEXT PRIMARY KEY,
    blok TEXT NOT NULL,
    no_rumah TEXT NOT NULL,
    alamat TEXT NOT NULL,
    rt INTEGER NOT NULL,
    rw INTEGER NOT NULL,
    status_hunian TEXT CHECK(status_hunian IN ('Pribadi', 'Sewa', 'Kosong')) NOT NULL,
    koordinator_blok TEXT,
    keterangan TEXT
);
""")

# Tabel 2: Data Warga / Penghuni (Foreign Key: id_kk)
cursor.execute("""
CREATE TABLE IF NOT EXISTS warga (
    id_warga TEXT PRIMARY KEY,
    id_kk TEXT NOT NULL,
    nama_lengkap TEXT NOT NULL,
    peran_keluarga TEXT DEFAULT 'Kepala Keluarga',
    no_wa TEXT,
    status_akun TEXT DEFAULT 'Belum_Aktif',
    FOREIGN KEY (id_kk) REFERENCES rumah (id_kk) ON DELETE CASCADE
);
""")

# ==========================================
# 4. INSERT DATA KE DATABASE
# ==========================================
print("4. Mengisi data ke tabel database...")

cursor.executemany("""
INSERT OR REPLACE INTO rumah 
(id_kk, blok, no_rumah, alamat, rt, rw, status_hunian, koordinator_blok, keterangan)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
""", data_rumah)

cursor.executemany("""
INSERT OR REPLACE INTO warga 
(id_warga, id_kk, nama_lengkap, peran_keluarga, no_wa, status_akun)
VALUES (?, ?, ?, ?, ?, ?);
""", data_warga)

conn.commit()
conn.close()

print("\n[SUKSES] Data berhasil di-import!")
print(f"   -> Total KK/Rumah dimasukkan : {len(data_rumah)} unit")
print(f"   -> Total Kepala Keluarga     : {len(data_warga)} jiwa")
print(f"   -> File database terbuat     : {db_name}")