# AGENTS.md — Kararsızım

Bu dosya, **Kararsızım** web uygulaması üzerinde çalışan yapay zeka ajanları ve geliştiriciler için mimari özet, çalışma komutları ve proje kurallarını içerir.

## 1. Proje Özeti

**Kararsızım**, kullanıcıların kararsız kaldıkları konularda hızlıca anket oluşturup topluluktan oy alabildiği, sade ve mobil uyumlu bir oylama platformudur. Ayrıntılı ürün gereksinimleri ve faz planı `docs/karars_z_m_proje_plan_ve_geli_tirme_rehberi.md` dosyasındadır.

## 2. Teknoloji Yığını

* **Backend:** Python 3.12 (`.venv`), Django 5.2
* **Frontend:** Ayrı bir JS framework'ü yok — Django Templates (HTML), saf CSS ve Vanilla JavaScript (`fetch` API)
* **Veritabanı:** Supabase PostgreSQL (`dj-database-url`, `psycopg2-binary`); `.env` içinde `DATABASE_URL` tanımlı değilse lokal geliştirmede SQLite (`db.sqlite3`) kullanılır
* **Deployment:** Vercel (`whitenoise`, `vercel.json`)

## 3. Proje Yapısı

```text
kararsizim/
├── docs/                # Teknik şartname ve faz rehberi
├── kararsizim/          # Django ayarları (settings.py, urls.py, wsgi.py)
├── polls/               # Ana uygulama (models, views, forms, backends, urls, admin, tests)
├── templates/           # Django HTML şablonları (base.html, polls/, registration/)
├── static/              # Saf CSS (css/) ve Vanilla JS (js/)
├── manage.py
├── requirements.txt
├── .env.example         # Ortam değişkenleri şablonu (.env gitignored)
└── AGENTS.md
```

## 4. Geliştirme Komutları (Windows PowerShell)

Tüm komutları proje kök dizininde `.venv` sanal ortamı üzerinden çalıştırın:

```powershell
# Geliştirme sunucusunu başlat
.\.venv\Scripts\python.exe manage.py runserver

# Sistem ve yapılandırma kontrolü
.\.venv\Scripts\python.exe manage.py check

# Migration oluştur ve uygula
.\.venv\Scripts\python.exe manage.py makemigrations
.\.venv\Scripts\python.exe manage.py migrate

# Testleri çalıştır
.\.venv\Scripts\python.exe manage.py test polls
```

> **Not:** `requirements.txt` dosyasını güncellerken UTF-8 BOM eklememeye dikkat edin (`Out-File -Encoding utf8` PowerShell 5.1'de BOM ekler).

## 5. İş Kuralları ve Mimari İlkeler

* **Gizlilik (Kritik):** Kullanıcıların `email` adresleri arayüzde, anket kartlarında veya herkese açık sayfalarda **kesinlikle gösterilmez**. Ekranda yalnızca `username` görünür.
* **Kimlik Doğrulama:**
  * Kayıt sırasında `username` (benzersiz), `email` (benzersiz ve zorunlu) ve `password` istenir.
  * Giriş hem `username` hem de `email` ile yapılabilir.
  * Çıkış işlemi POST isteğiyle yapılır.
* **Anket Kuralları:**
  * Takip mekanizması yoktur; tüm anketler herkese açıktır ve ana sayfada en yeniden eskiye (`-created_at`) sıralanır.
  * Yalnızca giriş yapmış kullanıcılar anket oluşturabilir (`@login_required`).
  * Her ankette 1 soru (en fazla 255 karakter) ve **en az 2, en fazla 5** seçenek (her biri en fazla 100 karakter) bulunur.
  * Anket sahibi kendi anketini silebilir (MVP'de düzenleme yoktur).
* **Oylama ve Çift Oy Engeli:**
  * Hem kayıtlı kullanıcılar (`request.user`) hem misafirler (`request.session.session_key`) oy verebilir.
  * `polls.models.VoteRecord` üzerindeki koşullu `UniqueConstraint` kuralları `(poll, user)` ve `(poll, session_key)` için veritabanı seviyesinde çift oyu engeller.
  * Oy sayısı güncellemelerinde yarış koşulunu önlemek için `transaction.atomic()` ve `F("votes") + 1` kullanın.
* **Veritabanı & Supabase Uyumluluğu:**
  * `DATABASE_URL` tanımlı olduğunda `conn_max_age=0`, `ssl_require=True` ve `DISABLE_SERVER_SIDE_CURSORS=True` ayarları Supabase Transaction/Session Pooler ve Vercel serverless uyumluluğu için korunmalıdır.
  * `.env` dosyasını veya gizli anahtarları asla repoya commit etmeyin.

## 6. Arayüz (UI/UX) Rehberi

* **Font:** `Plus Jakarta Sans` (Google Fonts)
* **Renk Paleti:**
  * Arka plan: `#F8FAFC`, kartlar: `#FFFFFF` (`border-radius: 16px`, hafif gölge)
  * Ana renk (Primary): İndigo `#6366F1`
  * İkincil vurgular: Mercan `#F43F5E`, Nane Yeşili `#10B981`
  * Metinler: `#0F172A` (ana), `#64748B` (ikincil)
* **Dinamiklik:** Mobil uyumlu (responsive) tasarım; oylama işlemi Vanilla JS `fetch` API (CSRF token ile) üzerinden sayfa yenilenmeden çalışır ve yumuşak animasyonlu yüzdelik ilerleme çubuklarına dönüşür.

## 7. Çalışma ve Doğrulama Kuralları

* Projeyi dokümandaki 5 faza uygun şekilde adım adım geliştirin; her faz sonunda kullanıcı onayı alın.
* Kod değişikliklerinden sonra `manage.py check` ve `manage.py test` komutlarını çalıştırıp tüm testlerin geçtiğini doğrulayın.
* Yeni model/şema değişikliklerinde migration dosyalarını mutlaka üretin ve kontrol edin.

## 8. Güncel Durum ve Devir Notu (Faz 5 / Deployment Başlangıcı)

* **Tamamlanan Fazlar:** Faz 1 (Proje iskeleti, Supabase bağlantısı, modeller), Faz 2 (Kullanıcı adı veya e-posta ile giriş, kayıt, çıkış, gizlilik kuralı, navbar), Faz 3 (Anket oluşturma 2–5 seçenek, listeleme, üye/misafir oylama + çift oy engeli, sahip silme), Faz 4 (Responsive UI/UX, Vanilla JS `fetch` ile sayfa yenilenmeden animasyonlu oylama, silme modalı, toast bildirimleri).
* **Hazır Altyapı & Statik Dosyalar:**
  * Supabase projesi: `kararsizim` (`ref: yekuegionrlzhkdlkycp`, bölge: `eu-central-1`), tüm migration'lar (`polls.0001_initial` dahil 19 migration) uygulandı.
  * Lokal `.env` içinde `DATABASE_URL` (Supabase Transaction Pooler `6543`) bağlı ve `DEBUG=False` ile doğrulandı.
  * `whitenoise==6.12.0` (`WhiteNoiseMiddleware`, `CompressedStaticFilesStorage`, `WHITENOISE_USE_FINDERS = True`), `STATIC_URL = "/static/"` ve özel `templates/404.html` eklendi.
  * `settings.py` içinde `manage.py test` çalışırken otomatik izole SQLite kullanılacak şekilde ayarlandı (`16/16` test geçiyor).
  * GitHub uzak deposu: `https://github.com/gokturkakinozsoy/Kararsizim.git` (`master` dalı güncel).
* **Sıradaki Adım — Faz 5 (Vercel Deployment):**
  1. `kararsizim/settings.py` içine `ALLOWED_HOSTS` (`.vercel.app`, `VERCEL_URL`), `CSRF_TRUSTED_ORIGINS` (`https://*.vercel.app`) ve `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")` ekle.
  2. `kararsizim/wsgi.py` içine `app = application` ekle ve proje köküne `vercel.json` (`regions: ["fra1"]`, `functions: { "kararsizim/wsgi.py": { "maxDuration": 30 } }`) oluştur.
  3. Vercel'de `DATABASE_URL`, `SECRET_KEY`, `DEBUG=False` ortam değişkenlerini tanımlayıp yayına al.
  4. *(Önerilen güvenlik adımı)*: Canlıya almadan önce Supabase `public` şemasındaki 13 tabloda RLS'yi aç (Django `postgres` rolüyle bağlandığı için etkilenmez, dış Data API erişimini kapatır).
