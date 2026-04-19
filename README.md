# saglik-ai
# Saglik AI - Yapay Zeka Destekli Cilt Analiz Sistemi

Turkiye'de dermatoloji hizmetlerine erisim kisitli olan bolgeler icin
gelistirilmis, yapay zeka destekli cilt on teshis sistemi.

## Motivasyon

Van gibi Dogu Anadolu sehirlerinde dermatolog sayisi cok az.
Hastalarin uzman doktora ulasabilmesi icin sehir disina cikmasi gerekiyor.
Bu proje, yapay zeka ile basit bir on degerlendirme yaparak
hastalarin zaman ve para kaybetmesini onlemeyi amacliyor.

## Ozellikler

- Fotograf yukle veya kamera ile canli analiz
- 5 farkli cilt hastaligi tespiti (Normal, Egzama, Sedef, Mantar, Melanom)
- Yas, cinsiyet ve vucut bolgesine gore risk hesaplama
- Bolge risk carpani (Yuz x1.2, Sirt x1.3 vs)
- Analiz gecmisi kaydetme
- Haftalik bolge bazli takip sistemi
- Van'daki dermatoloji uzmanlari listesi
- PDF analiz raporu olusturma

## Teknolojiler

- Python
- Flask (web framework)
- PyTorch + ResNet18 (yapay zeka modeli)
- Pillow (goruntu isleme)
- ReportLab (PDF rapor)

## Nasil Calistirilir

pip install flask torch torchvision pillow reportlab
python app.py

Tarayicida ac: http://127.0.0.1:5000

## Ekranlar

- Ana sayfa: Kisisel bilgiler + fotograf yukleme
- Analiz sonucu: Teshis + risk skoru + PDF rapor
- Gecmis: Tum analizlerin listesi
- Takip: Bolge bazli haftalik karsilastirma
- Doktorlar: Van'daki dermatoloji uzmanlari

## Onemli Uyari

Bu sistem yalnizca on degerlendirme amaclidir.
Kesin teshis icin mutlaka bir doktora basvurunuz.

## Gelistirici

Van dogumlu bir yazilim gelistirici olarak bu projeyi
kendi sehrimdeki saglik erisim sorununa cozum olarak gelistirdim.
MIT hedefli proje portfolyosu icin gelistirilmistir.
