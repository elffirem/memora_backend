# Memora Backend

Memora uygulaması için Flask tabanlı REST API backend servisi. Not alma, düzenleme ve AI ile özetleme özelliklerini sağlar.

## 🚀 Özellikler

- **Not Yönetimi**: CRUD operasyonları (Oluştur, Oku, Güncelle, Sil)
- **AI Özetleme**: Google Gemini AI ile not özetleme
- **Pin/Unpin**: Notları sabitleme özelliği
- **Kullanıcı Yönetimi**: Firebase Authentication ile entegrasyon
- **PostgreSQL**: Güvenli veri saklama
- **Docker**: Kolay deployment ve geliştirme

## 📋 Gereksinimler

- Python 3.11+
- PostgreSQL 15+
- Docker & Docker Compose
- Google Gemini API Key

## 🛠️ Kurulum

### Docker ile Kurulum (Önerilen)

1. **Projeyi klonlayın:**
```bash
git clone <repository-url>
cd memora_backend
```

2. **Environment dosyasını oluşturun:**
```bash
cp env.example .env
```

3. **`.env` dosyasını düzenleyin:**
```env
DATABASE_URL=postgresql://notesuser:notespass@postgres:5432/notesdb
FLASK_ENV=development
FLASK_DEBUG=True
GEMINI_API_KEY=your_gemini_api_key_here
```

4. **Docker container'ları başlatın:**
```bash
docker-compose up -d
```

5. **API'nin çalışıp çalışmadığını kontrol edin:**
```bash
curl http://localhost:8000/health
```

### Manuel Kurulum

1. **Sanal ortam oluşturun:**
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

2. **Bağımlılıkları yükleyin:**
```bash
pip install -r requirements.txt
```

3. **PostgreSQL'i başlatın ve veritabanını oluşturun:**
```sql
CREATE DATABASE notesdb;
CREATE USER notesuser WITH PASSWORD 'notespass';
GRANT ALL PRIVILEGES ON DATABASE notesdb TO notesuser;
```

4. **Uygulamayı başlatın:**
```bash
python app.py
```

## 📚 API Endpoints

### Health Check
```http
GET /health
```
API'nin sağlık durumunu kontrol eder.

### Not İşlemleri

#### Tüm notları getir
```http
GET /notes
Headers: X-User-ID: <user_id>
```

#### Yeni not oluştur
```http
POST /notes
Headers: X-User-ID: <user_id>
Content-Type: application/json

{
    "title": "Not başlığı",
    "content": "Not içeriği"
}
```

#### Not güncelle
```http
PUT /notes/<note_id>
Headers: X-User-ID: <user_id>
Content-Type: application/json

{
    "title": "Güncellenmiş başlık",
    "content": "Güncellenmiş içerik"
}
```

#### Not sil
```http
DELETE /notes/<note_id>
Headers: X-User-ID: <user_id>
```

#### Notu sabitle/sabitlemeyi kaldır
```http
PATCH /notes/<note_id>/toggle-pin
Headers: X-User-ID: <user_id>
```

#### Notu özetle (AI)
```http
POST /notes/<note_id>/summarize
Headers: X-User-ID: <user_id>
```

## 🤖 AI Özetleme

Bu proje Google Gemini AI kullanarak notları özetler. Özellik için:

1. [Google AI Studio](https://makersuite.google.com/app/apikey)'dan API key alın
2. `.env` dosyasına `GEMINI_API_KEY` olarak ekleyin
3. Not içeriği en az 10 karakter olmalıdır

## 🗄️ Veritabanı Şeması

### Notes Tablosu
```sql
CREATE TABLE note (
    id VARCHAR(36) PRIMARY KEY,
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    user_id VARCHAR(200) NOT NULL,
    is_pinned BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 🐳 Docker Yapılandırması

### docker-compose.yml
Proje iki servis içerir:
- **notes-api**: Flask uygulaması (Port 8000)
- **postgres**: PostgreSQL veritabanı (Port 5432)

### Faydalı Docker Komutları
```bash
# Container'ları başlat
docker-compose up -d

# Logları görüntüle
docker-compose logs -f notes-api

# Container'ları durdur
docker-compose down

# Veritabanını sıfırla
docker-compose down -v
docker-compose up -d
```

## 🔧 Geliştirme

### Kod Yapısı
```
memora_backend/
├── app.py              # Ana Flask uygulaması
├── requirements.txt    # Python bağımlılıkları
├── Dockerfile         # Docker yapılandırması
├── docker-compose.yml # Multi-container yapılandırması
├── .env              # Environment değişkenleri
├── env.example       # Environment örneği
└── README.md         # Bu dosya
```

### Yeni Özellik Ekleme
1. `app.py` dosyasına yeni endpoint ekleyin
2. Gerekirse veritabanı şemasını güncelleyin
3. Docker container'ını yeniden başlatın
4. API'yi test edin

## 🚨 Sorun Giderme

### Yaygın Sorunlar

**1. "Connection refused" hatası**
```bash
# PostgreSQL'in çalışıp çalışmadığını kontrol edin
docker-compose ps
```

**2. "Gemini API key not valid" hatası**
- `.env` dosyasında `GEMINI_API_KEY` olduğunu kontrol edin
- API key'in geçerli olduğunu doğrulayın

**3. "Note not found" hatası**
- User ID'nin doğru gönderildiğini kontrol edin
- Note ID'nin veritabanında bulunduğunu doğrulayın

**4. Database migration sorunları**
```bash
# Container'ı yeniden başlatın
docker-compose restart notes-api

# Veritabanını sıfırlayın
docker-compose down -v
docker-compose up -d
```

### Debug Modu
```bash
# Detaylı loglar için
docker-compose logs -f notes-api

# Container içinde komut çalıştırma
docker-compose exec notes-api python -c "from app import *; print('Debug')"
```

## 📝 Lisans

Bu proje MIT lisansı altında lisanslanmıştır.

## 🤝 Katkıda Bulunma

1. Bu repository'yi fork edin
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Değişikliklerinizi commit edin (`git commit -m 'Add amazing feature'`)
4. Branch'inizi push edin (`git push origin feature/amazing-feature`)
5. Pull Request oluşturun

## 📞 İletişim

Sorularınız için issue oluşturabilir veya doğrudan iletişime geçebilirsiniz.

---

**Not**: Production ortamında `FLASK_DEBUG=False` yapın ve güçlü şifreler kullanın.
