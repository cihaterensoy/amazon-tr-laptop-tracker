import sqlite3
from datetime import datetime




def tablo_olustur_once():
    conn = sqlite3.connect("urunler.db")
    cursor = conn.cursor()


    cursor.execute('''
    CREATE TABLE IF NOT EXISTS laptoplar (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        Link TEXT,
        Baslik TEXT,
        Fiyat REAL,
        Puan REAL,
        RAM INTEGER,
        SSD INTEGER,
        CPU TEXT,
        Tarih TEXT
    )
    ''')

    # Tarih indeksi oluştur
    cursor.execute('''
    CREATE INDEX IF NOT EXISTS idx_tarih ON laptoplar (Tarih)
    ''')

    conn.commit()
    conn.close()


# DataFrame'den verileri ekleme (Güncelleme ile)

def veri_ekle(df_deneme):
    bugun = datetime.today().strftime('%Y-%m-%d')

    with sqlite3.connect("urunler.db") as conn:
        cursor = conn.cursor()

        for index, row in df_deneme.iterrows():
            # Aynı link ve tarihte kayıt varsa güncelle, yoksa ekle
            cursor.execute('''
            INSERT OR REPLACE INTO laptoplar (Link, Baslik, Fiyat, Puan, RAM, SSD, CPU, Tarih)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                row.get('Link', 'N/A'),
                row.get('Baslik', 'N/A'),
                row.get('Fiyat'),
                row.get('Puan'),
                row.get('RAM'),
                row.get('SSD'),
                row.get('CPU', 'N/A'),
                bugun
            ))
        conn.commit()

        # Eklenen kayıt sayısını yazdır
        cursor.execute('SELECT COUNT(*) FROM laptoplar WHERE Tarih = ?', (bugun,))
        kayit_sayisi = cursor.fetchone()[0]
        print(f" {bugun} tarihine {kayit_sayisi} kayıt eklendi/güncellendi.")


#Tarihe göre veri çekme


def tarihe_gore_veri_cek(tarih=None):
    conn = sqlite3.connect("urunler.db")
    cursor = conn.cursor()

    if tarih:
        cursor.execute('SELECT * FROM laptoplar WHERE Tarih = ?', (tarih,))
    else:
        cursor.execute('SELECT * FROM laptoplar ORDER BY Tarih DESC LIMIT 100')

    veriler = cursor.fetchall()
    conn.close()
    return veriler