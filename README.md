# Amazon TR Laptop Tracker

Bu proje, Amazon Türkiye üzerindeki dizüstü bilgisayar fiyatlarını ve özelliklerini takip etmek, verileri veritabanına kaydetmek ve analiz etmek amacıyla geliştirilmiş bir Python uygulamasıdır.

## Proje Amacı

Uygulama, Amazon üzerindeki laptop verilerini düzenli aralıklarla çekerek bir veritabanında toplar. Toplanan bu veriler üzerinden fiyat değişimlerini gözlemlemeyi, günlük raporlar oluşturmayı ve piyasa analizleri yapmayı sağlar.

## Dosya Yapısı ve İşlevleri

* **main.py**: Uygulamanın ana giriş noktasıdır. Veri çekme (scraping) ve temel iş akışını kontrol eder.
* **veri_tabani_ekleme.py**: Çekilen verilerin SQLite tabanlı `urunler.db` veritabanına işlenmesi ve kaydedilmesi süreçlerini yönetir.
* **analiz.py**: Veritabanındaki verileri kullanarak fiyat analizleri yapar ve istatistiksel raporlar üretir.
* **urunler.db**: Tüm ürün bilgilerinin ve geçmiş fiyat verilerinin saklandığı SQLite veritabanı dosyasıdır.
* **amazon_laptoplar.csv**: Çekilen ham verilerin CSV formatında yedeklendiği dosyadır.
* **raporlar/**: Günlük olarak üretilen analiz sonuçlarının ve fiyat değişim raporlarının saklandığı klasördür.

## Teknik Gereksinimler

Projenin çalışması için aşağıdaki Python kütüphanelerine ihtiyaç duyulmaktadır:
* Requests (Veri çekme işlemleri için)
* BeautifulSoup4 (HTML ayrıştırma için)
* Pandas (Veri analizi ve CSV işlemleri için)
* SQLite3 (Veritabanı yönetimi için)
* Openpyxl (Excel çıktıları için)

## Kullanım Talimatları

1.  Gerekli Python kütüphanelerini sisteminize yükleyin.
2.  `main.py` dosyasını çalıştırarak Amazon üzerindeki güncel verilerin çekilmesini ve veritabanına eklenmesini sağlayın.
3.  Veriler eklendikten sonra `analiz.py` dosyasını kullanarak `raporlar/` klasörü altında günlük fiyat değişim raporlarını oluşturabilirsiniz.
4.  Geçmiş verileri incelemek için `urunler.db` dosyasını bir SQLite görüntüleyici ile açabilir veya CSV dosyalarını kullanabilirsiniz.
