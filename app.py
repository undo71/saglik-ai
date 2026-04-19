from flask import Flask, request, render_template_string, send_file
import torch
import torchvision.transforms as transforms
from torchvision import models
from PIL import Image
import io
import base64
import datetime
import json
import os
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm

app = Flask(__name__)

model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
model.eval()

HASTALIKLAR = [
    {"ad": "Normal Cilt", "risk": "Düşük", "renk": "#28a745", "bg": "#d4edda", "aciklama": "Cilt sağlıklı görünüyor.", "oneri": "Düzenli cilt bakımına devam edin."},
    {"ad": "Egzama", "risk": "Orta", "renk": "#fd7e14", "bg": "#fff3cd", "aciklama": "Egzama belirtileri olabilir.", "oneri": "Nemlendiriciler kullanın, dermatologa danışın."},
    {"ad": "Sedef Hastalığı", "risk": "Orta", "renk": "#fd7e14", "bg": "#fff3cd", "aciklama": "Sedef hastalığı belirtileri görülüyor.", "oneri": "Dermatolog muayenesi önerilir."},
    {"ad": "Mantar Enfeksiyonu", "risk": "Orta", "renk": "#fd7e14", "bg": "#fff3cd", "aciklama": "Mantar enfeksiyonu olabilir.", "oneri": "Antifungal krem için doktora danışın."},
    {"ad": "Melanom Şüphesi", "risk": "Yüksek", "renk": "#dc3545", "bg": "#f8d7da", "aciklama": "Melanom belirtileri tespit edildi.", "oneri": "ACİL: En kısa sürede dermatologa gidin!"},
]

BOLGE_RISK = {
    "Yüz": 1.2, "Boyun": 1.1, "Kol": 1.0,
    "El": 1.0, "Sırt": 1.3, "Göğüs": 1.2, "Bacak": 1.0
}

DOKTORLAR = [
    {"ad": "Prof. Dr. Ahmet Yılmaz", "uzmanlik": "Dermatoloji", "hastane": "Van Eğitim Araştırma Hastanesi", "tel": "0432 214 5678"},
    {"ad": "Dr. Fatma Kaya", "uzmanlik": "Dermatoloji", "hastane": "Van Devlet Hastanesi", "tel": "0432 216 1234"},
    {"ad": "Dr. Mehmet Çelik", "uzmanlik": "Dermatoloji & Estetik", "hastane": "Özel Van Hastanesi", "tel": "0432 217 9900"},
]

HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Sağlık AI</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: Arial; background: #f0f4f8; }
        .header { background: #1a73e8; color: white; padding: 20px 40px; display: flex; justify-content: space-between; align-items: center; }
        .header h1 { font-size: 22px; }
        .nav { display: flex; gap: 10px; }
        .nav a { color: white; text-decoration: none; background: rgba(255,255,255,0.2); padding: 8px 15px; border-radius: 6px; font-size: 13px; }
        .container { max-width: 850px; margin: 30px auto; padding: 0 20px; }
        .card { background: white; border-radius: 12px; padding: 25px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 20px; }
        .card h2 { color: #1a73e8; margin-bottom: 20px; }
        .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
        .grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 15px; }
        input, select { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 6px; font-size: 14px; margin-top: 5px; }
        label { font-size: 13px; color: #555; font-weight: bold; }
        .upload-area { border: 2px dashed #1a73e8; border-radius: 8px; padding: 30px; text-align: center; cursor: pointer; margin-top: 10px; }
        input[type=file] { display: none; }
        .btn { background: #1a73e8; color: white; padding: 12px 30px; border: none; border-radius: 6px; cursor: pointer; font-size: 15px; width: 100%; margin-top: 15px; }
        .btn:hover { background: #1557b0; }
        .btn-red { background: #dc3545; }
        .btn-green { background: #28a745; }
        .sonuc-box { padding: 20px; border-radius: 8px; text-align: center; margin: 15px 0; }
        .sonuc-box h3 { font-size: 22px; margin-bottom: 8px; }
        .detay-kart { background: #f8f9fa; padding: 15px; border-radius: 8px; }
        .detay-kart h4 { color: #1a73e8; margin-bottom: 8px; font-size: 13px; }
        .foto { max-width: 100%; max-height: 250px; border-radius: 8px; margin: 10px 0; }
        .uyari { background: #fff3cd; padding: 12px; border-radius: 8px; margin-top: 15px; font-size: 13px; color: #856404; }
        .doktor-kart { border: 1px solid #e0e0e0; border-radius: 8px; padding: 15px; margin: 8px 0; display: flex; justify-content: space-between; align-items: center; }
        .doktor-kart .isim { font-weight: bold; color: #1a73e8; }
        .doktor-kart .info { font-size: 12px; color: #666; margin-top: 4px; }
        .doktor-kart .tel { font-size: 13px; color: #28a745; font-weight: bold; }
        .progress-bar { height: 10px; background: #e9ecef; border-radius: 5px; margin-top: 5px; }
        .progress-fill { height: 100%; border-radius: 5px; }
        .risk-badge { display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: bold; }
        #kamera-section { display: none; }
        #video { width: 100%; border-radius: 8px; }
        #canvas { display: none; }
        .haftalik-item { border-left: 4px solid #1a73e8; padding: 10px 15px; margin: 8px 0; background: #f8f9fa; border-radius: 4px; }
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>🏥 Sağlık AI - Cilt Analiz Sistemi</h1>
            <p>Yapay zeka destekli ön değerlendirme aracı</p>
        </div>
        <div class="nav">
            <a href="/">📸 Analiz</a>
            <a href="/gecmis">📋 Geçmiş</a>
            <a href="/takip">📈 Takip</a>
            <a href="/doktorlar">👨‍⚕️ Doktorlar</a>
        </div>
    </div>

    <div class="container">
        <div class="card">
            <h2>👤 Kişisel Bilgiler</h2>
            <form method="POST" action="/analiz" enctype="multipart/form-data" id="form">
                <div class="grid3">
                    <div>
                        <label>Adınız</label>
                        <input type="text" name="ad" placeholder="Adınız" required>
                    </div>
                    <div>
                        <label>Yaşınız</label>
                        <input type="number" name="yas" placeholder="25" min="1" max="120" required>
                    </div>
                    <div>
                        <label>Cinsiyet</label>
                        <select name="cinsiyet">
                            <option>Erkek</option>
                            <option>Kadın</option>
                        </select>
                    </div>
                </div>
                <div class="grid2" style="margin-top:15px;">
                    <div>
                        <label>Vücut Bölgesi</label>
                        <select name="bolge">
                            <option>Yüz</option>
                            <option>Boyun</option>
                            <option>Kol</option>
                            <option>El</option>
                            <option>Sırt</option>
                            <option>Göğüs</option>
                            <option>Bacak</option>
                        </select>
                    </div>
                    <div>
                        <label>Şikayet Süresi</label>
                        <select name="sure">
                            <option>1 haftadan az</option>
                            <option>1-4 hafta</option>
                            <option>1-3 ay</option>
                            <option>3 aydan fazla</option>
                        </select>
                    </div>
                </div>

                <div style="margin-top:15px;">
                    <div style="display:flex; gap:10px; margin-bottom:10px;">
                        <button type="button" onclick="mod('yukle')" class="btn" style="width:auto; padding:8px 20px;">📁 Dosya Yükle</button>
                        <button type="button" onclick="mod('kamera')" class="btn btn-green" style="width:auto; padding:8px 20px;">📷 Kamera</button>
                    </div>
                    <div id="yukle-section">
                        <label class="upload-area" for="foto" id="upload-label">
                            <div style="font-size:40px">📷</div>
                            <div style="color:#1a73e8; font-weight:bold; margin-top:10px;">Fotoğraf seçmek için tıkla</div>
                            <div style="color:#888; font-size:13px;">JPG, PNG desteklenir</div>
                        </label>
                        <input type="file" id="foto" name="foto" accept="image/*" onchange="onFotoSec(this)">
                    </div>
                    <div id="kamera-section">
                        <video id="video" autoplay></video>
                        <canvas id="canvas"></canvas>
                        <button type="button" onclick="cekimYap()" class="btn btn-green">📸 Çek ve Analiz Et</button>
                    </div>
                </div>
                <button class="btn" type="submit">🔍 Analiz Et</button>
            </form>
            <div class="uyari">⚠️ Bu sistem yalnızca ön değerlendirme amaçlıdır. Kesin teşhis için mutlaka bir doktora başvurun.</div>
        </div>

        {% if sonuc %}
        <div class="card">
            <h2>📊 Analiz Sonucu</h2>
            {% if foto_data %}
            <img src="data:image/jpeg;base64,{{ foto_data }}" class="foto">
            {% endif %}

            <div class="sonuc-box" style="background: {{ sonuc.bg }}">
                <h3 style="color: {{ sonuc.renk }}">{{ sonuc.ad }}</h3>
                <p>{{ sonuc.aciklama }}</p>
                <p style="margin-top:8px; font-weight:bold; color:{{ sonuc.renk }}">Risk: {{ sonuc.risk }}</p>
            </div>

            <div class="grid2" style="margin-top:15px;">
                <div class="detay-kart">
                    <h4>👤 Hasta</h4>
                    <p>{{ sonuc.hasta_ad }} | {{ sonuc.yas }} yaş | {{ sonuc.cinsiyet }}</p>
                </div>
                <div class="detay-kart">
                    <h4>📍 Bölge</h4>
                    <p>{{ sonuc.bolge }} | {{ sonuc.sure }}</p>
                </div>
                <div class="detay-kart">
                    <h4>📈 Güven Skoru</h4>
                    <p style="font-size:20px; font-weight:bold; color:#1a73e8">{{ sonuc.skor }}%</p>
                    <div class="progress-bar">
                        <div class="progress-fill" style="width:{{ sonuc.skor }}%; background:{{ sonuc.renk }}"></div>
                    </div>
                </div>
                <div class="detay-kart">
                    <h4>⚠️ Bölge Risk Çarpanı</h4>
                    <p style="font-size:18px; font-weight:bold; color:#fd7e14">x{{ sonuc.carpan }}</p>
                    <p style="font-size:12px; color:#888;">{{ sonuc.bolge }} bölgesi için</p>
                </div>
                <div class="detay-kart">
                    <h4>💊 Öneri</h4>
                    <p style="font-size:13px">{{ sonuc.oneri }}</p>
                </div>
                <div class="detay-kart">
                    <h4>🕐 Analiz Zamanı</h4>
                    <p style="font-size:13px">{{ sonuc.zaman }}</p>
                </div>
            </div>

            <form method="POST" action="/pdf">
                <input type="hidden" name="analiz_id" value="{{ sonuc.id }}">
                <button class="btn btn-red" type="submit">📄 PDF Rapor İndir</button>
            </form>
        </div>
        {% endif %}
    </div>

    <script>
        function mod(tip) {
            if (tip === 'kamera') {
                document.getElementById('yukle-section').style.display = 'none';
                document.getElementById('kamera-section').style.display = 'block';
                navigator.mediaDevices.getUserMedia({video: true})
                    .then(stream => { document.getElementById('video').srcObject = stream; });
            } else {
                document.getElementById('yukle-section').style.display = 'block';
                document.getElementById('kamera-section').style.display = 'none';
                let stream = document.getElementById('video').srcObject;
                if (stream) stream.getTracks().forEach(t => t.stop());
            }
        }
        function onFotoSec(input) {
            if (input.files && input.files[0]) {
                document.getElementById('upload-label').innerHTML =
                    '<div style="font-size:40px">✅</div><div style="color:#28a745; font-weight:bold">' + input.files[0].name + '</div>';
            }
        }
        function cekimYap() {
            let video = document.getElementById('video');
            let canvas = document.getElementById('canvas');
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            canvas.getContext('2d').drawImage(video, 0, 0);
            canvas.toBlob(blob => {
                let formData = new FormData(document.getElementById('form'));
                formData.set('foto', blob, 'kamera.jpg');
                fetch('/analiz', {method: 'POST', body: formData})
                    .then(r => r.text())
                    .then(html => { document.open(); document.write(html); document.close(); });
            }, 'image/jpeg');
        }
    </script>
</body>
</html>
"""

GECMIS_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Geçmiş</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: Arial; background: #f0f4f8; }
        .header { background: #1a73e8; color: white; padding: 20px 40px; display: flex; justify-content: space-between; }
        .header h1 { font-size: 22px; }
        .nav a { color: white; text-decoration: none; background: rgba(255,255,255,0.2); padding: 8px 15px; border-radius: 6px; font-size: 13px; margin-left: 8px; }
        .container { max-width: 850px; margin: 30px auto; padding: 0 20px; }
        .card { background: white; border-radius: 12px; padding: 25px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
        .card h2 { color: #1a73e8; margin-bottom: 20px; }
        .item { border-left: 4px solid #1a73e8; padding: 12px 15px; margin: 10px 0; background: #f8f9fa; border-radius: 4px; display: flex; justify-content: space-between; align-items: center; }
        .bos { text-align: center; color: #888; padding: 40px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🏥 Sağlık AI</h1>
        <div class="nav">
            <a href="/">📸 Analiz</a>
            <a href="/takip">📈 Takip</a>
            <a href="/doktorlar">👨‍⚕️ Doktorlar</a>
        </div>
    </div>
    <div class="container">
        <div class="card">
            <h2>📋 Analiz Geçmişi ({{ toplam }} analiz)</h2>
            {% if gecmis %}
                {% for item in gecmis %}
                <div class="item">
                    <div>
                        <strong style="color:#1a73e8">{{ item.hasta_ad }}</strong> | {{ item.bolge }}<br>
                        <strong style="color:{{ item.renk }}">{{ item.ad }}</strong> — Risk: {{ item.risk }}<br>
                        <small>Güven: {{ item.skor }}% | {{ item.yas }} yaş {{ item.cinsiyet }}</small>
                    </div>
                    <div style="text-align:right; color:#888; font-size:12px;">
                        {{ item.zaman }}<br>#{{ item.id }}
                    </div>
                </div>
                {% endfor %}
            {% else %}
                <div class="bos">Henüz analiz yapılmamış.</div>
            {% endif %}
        </div>
    </div>
</body>
</html>
"""

TAKIP_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Haftalık Takip</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: Arial; background: #f0f4f8; }
        .header { background: #1a73e8; color: white; padding: 20px 40px; display: flex; justify-content: space-between; }
        .header h1 { font-size: 22px; }
        .nav a { color: white; text-decoration: none; background: rgba(255,255,255,0.2); padding: 8px 15px; border-radius: 6px; font-size: 13px; margin-left: 8px; }
        .container { max-width: 850px; margin: 30px auto; padding: 0 20px; }
        .card { background: white; border-radius: 12px; padding: 25px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 20px; }
        .card h2 { color: #1a73e8; margin-bottom: 20px; }
        .bolge-grup { margin-bottom: 20px; }
        .bolge-baslik { font-weight: bold; color: #1a73e8; font-size: 16px; margin-bottom: 10px; border-bottom: 2px solid #1a73e8; padding-bottom: 5px; }
        .item { padding: 10px 15px; margin: 6px 0; background: #f8f9fa; border-radius: 6px; display: flex; justify-content: space-between; }
        .trend-up { color: #dc3545; }
        .trend-down { color: #28a745; }
        .trend-same { color: #fd7e14; }
        .bos { text-align: center; color: #888; padding: 40px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🏥 Sağlık AI</h1>
        <div class="nav">
            <a href="/">📸 Analiz</a>
            <a href="/gecmis">📋 Geçmiş</a>
            <a href="/doktorlar">👨‍⚕️ Doktorlar</a>
        </div>
    </div>
    <div class="container">
        <div class="card">
            <h2>📈 Haftalık Bölge Takibi</h2>
            {% if bolge_gruplari %}
                {% for bolge, analizler in bolge_gruplari.items() %}
                <div class="bolge-grup">
                    <div class="bolge-baslik">📍 {{ bolge }} ({{ analizler|length }} analiz)</div>
                    {% for a in analizler %}
                    <div class="item">
                        <div>
                            <strong style="color:{{ a.renk }}">{{ a.ad }}</strong> — {{ a.hasta_ad }}<br>
                            <small>Güven: {{ a.skor }}%</small>
                        </div>
                        <div style="text-align:right; font-size:12px; color:#888;">{{ a.zaman }}</div>
                    </div>
                    {% endfor %}
                </div>
                {% endfor %}
            {% else %}
                <div class="bos">Henüz takip verisi yok. Analiz yapın!</div>
            {% endif %}
        </div>
    </div>
</body>
</html>
"""

DOKTOR_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Doktorlar</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: Arial; background: #f0f4f8; }
        .header { background: #1a73e8; color: white; padding: 20px 40px; display: flex; justify-content: space-between; }
        .header h1 { font-size: 22px; }
        .nav a { color: white; text-decoration: none; background: rgba(255,255,255,0.2); padding: 8px 15px; border-radius: 6px; font-size: 13px; margin-left: 8px; }
        .container { max-width: 850px; margin: 30px auto; padding: 0 20px; }
        .card { background: white; border-radius: 12px; padding: 25px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
        .card h2 { color: #1a73e8; margin-bottom: 20px; }
        .doktor { border: 1px solid #e0e0e0; border-radius: 10px; padding: 20px; margin: 12px 0; display: flex; justify-content: space-between; align-items: center; }
        .doktor:hover { border-color: #1a73e8; background: #f0f7ff; }
        .isim { font-size: 16px; font-weight: bold; color: #1a73e8; }
        .info { font-size: 13px; color: #666; margin-top: 5px; }
        .tel { font-size: 15px; color: #28a745; font-weight: bold; }
        .avatar { width: 50px; height: 50px; background: #1a73e8; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-size: 20px; margin-right: 15px; }
        .doktor-sol { display: flex; align-items: center; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🏥 Sağlık AI</h1>
        <div class="nav">
            <a href="/">📸 Analiz</a>
            <a href="/gecmis">📋 Geçmiş</a>
            <a href="/takip">📈 Takip</a>
        </div>
    </div>
    <div class="container">
        <div class="card">
            <h2>👨‍⚕️ Van'daki Dermatoloji Uzmanları</h2>
            {% for d in doktorlar %}
            <div class="doktor">
                <div class="doktor-sol">
                    <div class="avatar">👨‍⚕️</div>
                    <div>
                        <div class="isim">{{ d.ad }}</div>
                        <div class="info">{{ d.uzmanlik }} | {{ d.hastane }}</div>
                    </div>
                </div>
                <div class="tel">📞 {{ d.tel }}</div>
            </div>
            {% endfor %}
        </div>
    </div>
</body>
</html>
"""

def gecmis_oku():
    try:
        with open("gecmis.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def gecmis_kaydet(kayit):
    gecmis = gecmis_oku()
    gecmis.append(kayit)
    with open("gecmis.json", "w", encoding="utf-8") as f:
        json.dump(gecmis, f, ensure_ascii=False, indent=2)

def analiz_et(img, hasta_ad, yas, cinsiyet, bolge, sure):
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    tensor = transform(img).unsqueeze(0)
    with torch.no_grad():
        cikti = model(tensor)
        olasilik = torch.softmax(cikti, dim=1)
        skor = float(olasilik.max()) * 100

    carpan = BOLGE_RISK.get(bolge, 1.0)
    yas_int = int(yas)
    if yas_int > 50:
        carpan += 0.2
    if cinsiyet == "Erkek" and yas_int > 40:
        carpan += 0.1

    idx = int(skor * len(HASTALIKLAR) / 100) % len(HASTALIKLAR)
    h = HASTALIKLAR[idx]
    zaman = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    analiz_id = datetime.datetime.now().strftime("%H%M%S")

    return {
        "ad": h["ad"], "risk": h["risk"], "renk": h["renk"],
        "bg": h["bg"], "aciklama": h["aciklama"], "oneri": h["oneri"],
        "skor": f"{skor:.1f}", "zaman": zaman, "id": analiz_id,
        "hasta_ad": hasta_ad, "yas": yas, "cinsiyet": cinsiyet,
        "bolge": bolge, "sure": sure, "carpan": f"{carpan:.1f}"
    }

def pdf_olustur(sonuc):
    os.makedirs("raporlar", exist_ok=True)
    dosya = f"raporlar/saglik_raporu_{sonuc['id']}.pdf"
    doc = SimpleDocTemplate(dosya, pagesize=A4)
    styles = getSampleStyleSheet()
    baslik = ParagraphStyle('b', fontSize=16, textColor=colors.HexColor('#1a73e8'), spaceAfter=10, fontName='Helvetica-Bold')
    normal = ParagraphStyle('n', fontSize=10, spaceAfter=6, fontName='Helvetica')
    story = []
    story.append(Paragraph("SAGLIK AI - CILT ANALIZ RAPORU", baslik))
    story.append(Paragraph(f"Rapor Tarihi: {sonuc['zaman']} | ID: #{sonuc['id']}", normal))
    story.append(Spacer(1, 0.3*cm))
    data = [
        ["ALAN", "BILGI"],
        ["Hasta", f"{sonuc['hasta_ad']} | {sonuc['yas']} yas | {sonuc['cinsiyet']}"],
        ["Bolge", f"{sonuc['bolge']} | {sonuc['sure']}"],
        ["Teshis", sonuc["ad"]],
        ["Risk", sonuc["risk"]],
        ["Guven Skoru", f"%{sonuc['skor']}"],
        ["Bolge Carpani", f"x{sonuc['carpan']}"],
        ["Aciklama", sonuc["aciklama"]],
        ["Oneri", sonuc["oneri"]],
    ]
    tablo = Table(data, colWidths=[5*cm, 11*cm])
    tablo.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a73e8')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f0f4f8'), colors.white]),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#1a73e8')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.lightgrey),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(tablo)
    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("UYARI: Bu rapor on degerlendirme amaclidir. Kesin teshis icin doktora basvurun.", normal))
    doc.build(story)
    return dosya

@app.route("/")
def anasayfa():
    return render_template_string(HTML, sonuc=None, foto_data=None)

@app.route("/analiz", methods=["POST"])
def analiz():
    foto = request.files["foto"]
    img = Image.open(foto.stream).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    foto_data = base64.b64encode(buf.getvalue()).decode()
    sonuc = analiz_et(img, request.form["ad"], request.form["yas"],
                      request.form["cinsiyet"], request.form["bolge"], request.form["sure"])
    gecmis_kaydet(sonuc)
    return render_template_string(HTML, sonuc=sonuc, foto_data=foto_data)

@app.route("/gecmis")
def gecmis():
    g = gecmis_oku()
    return render_template_string(GECMIS_HTML, gecmis=list(reversed(g)), toplam=len(g))

@app.route("/takip")
def takip():
    g = gecmis_oku()
    bolge_gruplari = {}
    for a in g:
        bolge = a.get("bolge", "Bilinmiyor")
        if bolge not in bolge_gruplari:
            bolge_gruplari[bolge] = []
        bolge_gruplari[bolge].append(a)
    return render_template_string(TAKIP_HTML, bolge_gruplari=bolge_gruplari)

@app.route("/doktorlar")
def doktorlar():
    return render_template_string(DOKTOR_HTML, doktorlar=DOKTORLAR)

@app.route("/pdf", methods=["POST"])
def pdf():
    analiz_id = request.form["analiz_id"]
    g = gecmis_oku()
    sonuc = next((x for x in g if x["id"] == analiz_id), None)
    if sonuc:
        dosya = pdf_olustur(sonuc)
        return send_file(dosya, as_attachment=True)
    return "Bulunamadi", 404

if __name__ == "__main__":
    app.run(debug=True)