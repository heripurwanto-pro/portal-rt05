from flask import Flask, render_template, request, redirect, url_for, send_file
import sqlite3
import pandas as pd
import io

app = Flask(__name__)
DB_NAME = "portal_rt05.db"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------------------------------------
# 1. HALAMAN UTAMA (BERANDA)
# ---------------------------------------------------------
@app.route('/')
def home():
    return render_template('home.html', page='home')


# ---------------------------------------------------------
# 2. MENU: TENTANG KAMI
# ---------------------------------------------------------
@app.route('/profil')
def profil():
    return render_template('profil.html', page='profil')

@app.route('/geografis')
def geografis():
    return render_template('geografis.html', page='geografis')

@app.route('/visi-misi')
def visi_misi():
    return render_template('visi_misi.html', page='visi_misi')

@app.route('/struktur')
def struktur():
    return render_template('struktur.html', page='struktur')

@app.route('/pengurus')
def pengurus():
    return render_template('pengurus.html', page='pengurus')


# ---------------------------------------------------------
# 3. MENU: LAYANAN
# ---------------------------------------------------------
@app.route('/layanan/administrasi')
def layanan_administrasi():
    return render_template('layanan_administrasi.html', page='layanan_administrasi')

@app.route('/layanan/keamanan')
def layanan_keamanan():
    return render_template('layanan_keamanan.html', page='layanan_keamanan')

@app.route('/layanan/kebersihan')
def layanan_kebersihan():
    return render_template('layanan_kebersihan.html', page='layanan_kebersihan')


# ---------------------------------------------------------
# 4. MENU: INFORMASI
# ---------------------------------------------------------
@app.route('/kegiatan')
def kegiatan():
    return render_template('kegiatan.html', page='kegiatan')

@app.route('/pengumuman')
def pengumuman():
    return render_template('pengumuman.html', page='pengumuman')

@app.route('/galeri')
def galeri():
    return render_template('galeri.html', page='galeri')

@app.route('/data-warga', methods=['GET'])
def data_warga():
    keyword = request.args.get('q', '')
    conn = get_db_connection()
    cursor = conn.cursor()

    # Ringkasan Statistik Kartu Atas
    stats = {
        'total_rumah': cursor.execute("SELECT COUNT(*) FROM rumah").fetchone()[0],
        'pribadi': cursor.execute("SELECT COUNT(*) FROM rumah WHERE status_hunian='Pribadi'").fetchone()[0],
        'sewa': cursor.execute("SELECT COUNT(*) FROM rumah WHERE status_hunian='Sewa'").fetchone()[0],
        'kosong': cursor.execute("SELECT COUNT(*) FROM rumah WHERE status_hunian='Kosong'").fetchone()[0],
    }

    # Data Grafik Hunian per Blok
    blok_data = cursor.execute("""
        SELECT blok, 
               SUM(CASE WHEN status_hunian != 'Kosong' THEN 1 ELSE 0 END) as terisi,
               SUM(CASE WHEN status_hunian = 'Kosong' THEN 1 ELSE 0 END) as kosong
        FROM rumah GROUP BY blok ORDER BY blok
    """).fetchall()

    chart_labels = [row['blok'] for row in blok_data]
    chart_terisi = [row['terisi'] for row in blok_data]
    chart_kosong = [row['kosong'] for row in blok_data]

    # Query Pencarian Warga
    query = """
    SELECT r.id_kk, r.blok, r.no_rumah, r.status_hunian, r.koordinator_blok,
           w.nama_lengkap, w.no_wa
    FROM rumah r
    LEFT JOIN warga w ON r.id_kk = w.id_kk
    WHERE r.blok LIKE ? OR r.no_rumah LIKE ? OR w.nama_lengkap LIKE ?
    ORDER BY r.blok, CAST(r.no_rumah AS INTEGER)
    """
    param = f"%{keyword}%"
    hasil_cari = cursor.execute(query, (param, param, param)).fetchall()
    conn.close()

    return render_template(
        'data_warga.html', 
        page='data_warga',
        stats=stats, 
        hasil_cari=hasil_cari, 
        keyword=keyword,
        chart_labels=chart_labels,
        chart_terisi=chart_terisi,
        chart_kosong=chart_kosong
    )


# ---------------------------------------------------------
# 5. MENU: HUBUNGI KAMI
# ---------------------------------------------------------
@app.route('/kontak')
def kontak():
    return render_template('kontak.html', page='kontak')


# ---------------------------------------------------------
# 6. RUTE PROSES UPDATE & EXPORT DATA
# ---------------------------------------------------------
@app.route('/update', methods=['POST'])
def update():
    id_kk = request.form['id_kk']
    status_hunian = request.form['status_hunian']
    nama_lengkap = request.form['nama_lengkap'].strip()
    no_wa = request.form['no_wa'].strip()
    keyword_asal = request.form.get('keyword_asal', '')

    conn = get_db_connection()
    cursor = conn.cursor()

    # Update status hunian rumah
    cursor.execute("UPDATE rumah SET status_hunian = ? WHERE id_kk = ?", (status_hunian, id_kk))

    # Cek keberadaan data warga
    warga = cursor.execute("SELECT * FROM warga WHERE id_kk = ?", (id_kk,)).fetchone()

    if status_hunian == 'Kosong':
        if warga:
            cursor.execute("DELETE FROM warga WHERE id_kk = ?", (id_kk,))
    else:
        if warga:
            cursor.execute("UPDATE warga SET nama_lengkap = ?, no_wa = ? WHERE id_kk = ?", (nama_lengkap, no_wa, id_kk))
        else:
            cursor.execute("INSERT INTO warga (id_kk, nama_lengkap, no_wa) VALUES (?, ?, ?)", (id_kk, nama_lengkap, no_wa))

    conn.commit()
    conn.close()

    return redirect(url_for('data_warga', q=keyword_asal))

@app.route('/export')
def export():
    conn = get_db_connection()
    query = """
    SELECT r.id_kk AS [ID KK], r.blok AS [Blok], r.no_rumah AS [No Rumah], 
           r.status_hunian AS [Status Hunian], w.nama_lengkap AS [Nama Kepala Keluarga], 
           w.no_wa AS [No WhatsApp], r.koordinator_blok AS [Koordinator Blok]
    FROM rumah r
    LEFT JOIN warga w ON r.id_kk = w.id_kk
    ORDER BY r.blok, CAST(r.no_rumah AS INTEGER)
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Data Warga RT05')
    output.seek(0)

    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name='Laporan_Data_Warga_RT05.xlsx'
    )


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=False)