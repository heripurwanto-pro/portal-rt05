import sqlite3

DB_NAME = "portal_rt05.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Mengembalikan hasil sebagai dictionary-like object
    return conn

# 1. Ringkasan Dashboard RT
def ringkasan_rt():
    conn = get_connection()
    cursor = conn.cursor()
    
    total_rumah = cursor.execute("SELECT COUNT(*) FROM rumah").fetchone()[0]
    pribadi = cursor.execute("SELECT COUNT(*) FROM rumah WHERE status_hunian='Pribadi'").fetchone()[0]
    sewa = cursor.execute("SELECT COUNT(*) FROM rumah WHERE status_hunian='Sewa'").fetchone()[0]
    kosong = cursor.execute("SELECT COUNT(*) FROM rumah WHERE status_hunian='Kosong'").fetchone()[0]
    total_warga = cursor.execute("SELECT COUNT(*) FROM warga").fetchone()[0]
    
    print("\n==========================================")
    print("      DASHBOARD STATISTIK RT 05 / RW 12   ")
    print("==========================================")
    print(f" Total Unit Rumah     : {total_rumah} unit")
    print(f"   - Huni Pribadi     : {pribadi} unit")
    print(f"   - Huni Sewa/Kontrak: {sewa} unit")
    print(f"   - Rumah Kosong     : {kosong} unit")
    print(f" Total Kepala Keluarga: {total_warga} jiwa")
    print("------------------------------------------")
    
    # Sebaran per Blok
    print("\nSebaran Unit per Blok:")
    blok_data = cursor.execute("""
        SELECT blok, COUNT(*) as jumlah, 
               SUM(CASE WHEN status_hunian != 'Kosong' THEN 1 ELSE 0 END) as terisi
        FROM rumah GROUP BY blok ORDER BY blok
    """).fetchall()
    
    for row in blok_data:
        print(f" - Blok {row['blok']:<4} : {row['terisi']}/{row['jumlah']} Terisi")
        
    conn.close()

# 2. Pencarian Warga atau Rumah
def cari_warga_atau_rumah(keyword):
    conn = get_connection()
    cursor = conn.cursor()
    
    query = """
    SELECT r.id_kk, r.blok, r.no_rumah, r.status_hunian, r.koordinator_blok,
           w.id_warga, w.nama_lengkap, w.no_wa
    FROM rumah r
    LEFT JOIN warga w ON r.id_kk = w.id_kk
    WHERE r.blok LIKE ? OR r.no_rumah LIKE ? OR w.nama_lengkap LIKE ?
    """
    param = f"%{keyword}%"
    results = cursor.execute(query, (param, param, param)).fetchall()
    
    print(f"\n[HASIL PENCARIAN: '{keyword}'] ({len(results)} ditemukan):")
    print("-" * 75)
    print(f"{'ID KK':<8} | {'Blok/No':<10} | {'Status':<8} | {'Kepala Keluarga':<25} | {'No WA':<12}")
    print("-" * 75)
    
    for r in results:
        blok_no = f"{r['blok']}/{r['no_rumah']}"
        nama = r['nama_lengkap'] if r['nama_lengkap'] else "--- [KOSONG] ---"
        wa = r['no_wa'] if r['no_wa'] else "-"
        print(f"{r['id_kk']:<8} | {blok_no:<10} | {r['status_hunian']:<8} | {nama:<25} | {wa:<12}")
        
    conn.close()

# 3. Update Nomor WhatsApp Warga
def update_no_wa(id_warga, no_wa_baru):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE warga SET no_wa = ? WHERE id_warga = ?", (no_wa_baru, id_warga))
    conn.commit()
    
    if cursor.rowcount > 0:
        print(f"\n[SUKSES] Nomor WA warga '{id_warga}' berhasil diupdate menjadi: {no_wa_baru}")
    else:
        print(f"\n[GAGAL] ID Warga '{id_warga}' tidak ditemukan.")
        
    conn.close()

# ==========================================
# EKSEKUSI DEMO SCRIPT
# ==========================================
if __name__ == "__main__":
    # 1. Tampilkan Dashboard Statistik
    ringkasan_rt()
    
    # 2. Coba Cari Berdasarkan Blok (misal: Blok C11)
    cari_warga_atau_rumah("C11")
    
    # 3. Contoh Update Nomor WA Warga Pertama (WRG_001)
    update_no_wa("WRG_001", "6281234567890")