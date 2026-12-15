# Kararsızım - Proje Teknik Şartnamesi ve Geliştirme Planı

Bu belge, **Kararsızım** web uygulamasının prototip (MVP) sürümünü **Antigravity** kullanarak adım adım geliştirmek için hazırlanmış ana rehberdir.

---

## 1. Proje Özeti
* **Proje Adı:** Kararsızım
* **Amaç:** Kullanıcıların kararsız kaldıkları konularda (örn. *"Bugün sinemaya mı gitsem yoksa restorana mı?"*) hızlıca anket oluşturup diğer insanların fikirlerini alabildiği, topluluk odaklı bir oylama platformu.
* **Temel Yaklaşım:** Karmaşık teknolojilerden uzak, sade, hızlı çalışan ve adım adım geliştirilebilecek bir prototip (MVP) oluşturmak.

---

## 2. İş Kuralları ve Temel Özellikler
* **Takip Mekanizması Yoktur:** Platformdaki tüm anketler herkese açıktır. Ana sayfada tüm anketler en yeniden eskiye doğru listelenir.
* **Misafir Kullanıcılar (Üye Olmadan):**
  * Tüm anketleri görüntüleyebilir.
  * Anketlere oy verebilir (Aynı ankete üst üste oy vermeyi engellemek için basitçe `session` veya tarayıcı `cookie/localStorage` kontrolü kullanılır).
  * Anket oluşturamaz (Oluşturmak istediğinde giriş/kayıt sayfasına yönlendirilir).
* **Kayıtlı Kullanıcılar:**
  * Kayıt olurken **E-posta**, **Kullanıcı Adı** ve **Parola** belirler.
  * E-posta adresleri hiçbir yerde herkese açık olarak gösterilmez; anketlerde yalnızca **Kullanıcı Adı** görünür.
  * Yeni anket oluşturabilir.
* **Anket Kuralları:**
  * Bir soru metni zorunludur.
  * **En az 2, en fazla 5** seçenek eklenebilir.
  * Oy verildikten sonra anketin yüzdelik sonuçları ve toplam oy sayısı anında görüntülenir.

---

## 3. Teknoloji Yığını (Tech Stack)
* **Backend:** Python, Django
* **Veritabanı:** Supabase (PostgreSQL bağlantısı ile)
* **Frontend:** Ayrı bir framework yok. Aynı repo içerisinde Django Templates (HTML), saf CSS ve saf JavaScript (Vanilla JS).
* **Deployment:** Vercel (`vercel.json` ve statik dosyalar için `whitenoise` yapılandırması).

---

## 4. Veritabanı Tasarımı (Modeller)

1. **User (Django'nun yerleşik `User` modeli veya özelleştirilmiş hali):**
   * `username` (Benzersiz - Ekranda görünecek)
   * `email` (Benzersiz - Gizli kalacak)
   * `password` (Hashlenmiş)

2. **Poll (Anket):**
   * `id` (Primary Key)
   * `author` (ForeignKey -> User)
   * `question` (CharField, max 255 karakter)
   * `created_at` (DateTimeField, auto_now_add=True)

3. **Choice (Seçenek):**
   * `id` (Primary Key)
   * `poll` (ForeignKey -> Poll, related_name='choices')
   * `text` (CharField, max 100 karakter)
   * `votes` (IntegerField, default=0)

4. **VoteRecord (Oy Takibi - Çift Oyu Önlemek İçin):**
   * `poll` (ForeignKey -> Poll)
   * `user` (ForeignKey -> User, null=True, blank=True)
   * `session_key` (CharField, null=True, blank=True - Misafir kullanıcılar için)
   * `created_at` (DateTimeField, auto_now_add=True)

---

## 5. Tasarım ve Arayüz (UI/UX) Rehberi
Genç kitleye hitap eden, modern, enerjik ama göz yormayan bir tasarım dili kullanılacaktır:
* **Arka Plan:** Açık ve temiz tonlar (`#F8FAFC` veya `#FFFFFF` kartlar).
* **Canlı Vurgu Renkleri:**
  * Ana Renk (Primary): Canlı İndigo / Mor (`#6366F1`)
  * İkincil Vurgu (Accent): Mercan / Pembe (`#F43F5E`) veya Nane Yeşili (`#10B981`)
  * Metinler: Koyu Arduvaz (`#0F172A`) ve ikincil metinler için Gri (`#64748B`).
* **Tipografi:** Modern sans-serif fontlar (Google Fonts: `Plus Jakarta Sans` veya `Inter`).
* **Bileşenler:** Yuvarlatılmış köşeler (`border-radius: 16px`), hafif gölgeler, oylama sonrası yumuşak geçişle dolan renkli ilerleme çubukları (progress bars) ve mobil uyumlu (responsive) kart yapısı.

---

## 6. Fazlara Bölünmüş Geliştirme Planı (Antigravity Promptları)

Aşağıdaki her bir fazı sırasıyla Antigravity'ye vererek ilerleyin. Bir faz tamamen test edilip çalışmadan diğerine geçmeyin.

---

### FAZ 1: Proje İskeleti, Veritabanı ve Modeller
**Hedef:** Django projesini kurmak, Supabase PostgreSQL bağlantısını yapmak ve veritabanı modellerini oluşturmak.

> **Antigravity Promptu:**
> "Python ve Django kullanarak 'kararsizim' adında bir web uygulaması başlat. Ayrı bir frontend framework'ü olmayacak, Django Templates ve statik dosyalar (HTML, CSS, Vanilla JS) kullanılacak.
> 1. Projeyi ve 'polls' adında bir Django uygulamasını oluştur.
> 2. Veritabanı için Supabase (PostgreSQL) bağlantısına hazır olacak şekilde `dj-database-url` ve `psycopg2-binary` kullanarak `settings.py` ayarlarını yap (lokal geliştirme için `.env` dosyasından `DATABASE_URL` okusun, yoksa geçici olarak SQLite'a düşsün).
> 3. `polls/models.py` içine `Poll` (author, question, created_at), `Choice` (poll, text, votes) ve çift oy kullanımını engellemek için `VoteRecord` (poll, user, session_key) modellerini yaz.
> 4. `requirements.txt` dosyasını oluştur ve migration işlemlerini hazırla."

---

### FAZ 2: Kullanıcı Sistemi (Kayıt, Giriş, Çıkış)
**Hedef:** E-posta, kullanıcı adı ve parola ile kayıt olma ve giriş yapma akışını tamamlamak.

> **Antigravity Promptu:**
> "Kararsızım projesi için kullanıcı kimlik doğrulama sistemini oluştur.
> 1. Kullanıcılar kayıt olurken `username` (benzersiz), `email` (benzersiz ve zorunlu) ve `password` girmeli.
> 2. Kayıt (`/register`), Giriş (`/login`) ve Çıkış (`/logout`) view'larını ve HTML şablonlarını oluştur.
> 3. Gizlilik kuralı: Kullanıcıların e-posta adresleri kesinlikle arayüzde veya anketlerde gösterilmeyecek, yalnızca `username` kullanılacak.
> 4. Üst menüde (navbar) giriş yapmamış kullanıcılar için 'Giriş Yap' ve 'Kayıt Ol' butonları, giriş yapmış kullanıcılar için kullanıcı adı, 'Anket Oluştur' ve 'Çıkış Yap' butonları yer alsın."

---

### FAZ 3: Anket Oluşturma, Listeleme ve Oylama Mantığı
**Hedef:** Sistemin ana işlevlerini (CRUD ve oylama) çalışır hale getirmek.

> **Antigravity Promptu:**
> "Anket oluşturma, listeleme ve oylama özelliklerini ekle:
> 1. **Ana Sayfa (`/`):** Takip mekanizması olmadan tüm anketleri en yeniden eskiye doğru listele. Her ankette soruyu, oluşturan kişinin `username` bilgisini ve seçenekleri göster.
> 2. **Anket Oluşturma (`/create`):** Sadece giriş yapmış kullanıcılar erişebilsin (`@login_required`). Kullanıcı bir soru ve **en az 2, en fazla 5** seçenek girebilsin. Arayüzde dinamik olarak '+ Seçenek Ekle' butonu ile 5'e kadar input eklenebilsin (Vanilla JS ile).
> 3. **Oylama (`/vote/<choice_id>`):** Hem giriş yapmış kullanıcılar hem de misafirler (üye olmayanlar) oy verebilsin. Misafirler için Django `request.session.session_key`, üyeler için `request.user` kullanarak aynı ankete birden fazla oy verilmesini engelle.
> 4. Kullanıcı bir ankete oy verdiyse, o anketin seçenekleri yerine her seçeneğin yüzdelik oranını ve toplam oy sayısını göster."

---

### FAZ 4: Arayüz (UI/UX) Tasarımı ve Dinamik Oylama
**Hedef:** Gençlere hitap eden modern, canlı ve sayfa yenilenmeden çalışan bir arayüz tasarlamak.

> **Antigravity Promptu:**
> "Uygulamanın tüm HTML ve CSS tasarımını baştan sona güzelleştir ve dinamikleştir:
> 1. Açık arka plan (`#F8FAFC`), beyaz kartlar, yuvarlatılmış köşeler ve canlı vurgu renkleri (İndigo `#6366F1`, Mercan `#F43F5E`, Nane `#10B981`) kullan. Google Fonts'tan 'Plus Jakarta Sans' fontunu ekle.
> 2. Tamamen mobil uyumlu (responsive) ve temiz bir tasarım yap.
> 3. Oylama işlemini Vanilla JavaScript (`fetch` API) ile asenkron hale getir; kullanıcı bir seçeneğe tıkladığında sayfa yenilenmeden oy kaydedilsin ve seçenekler yumuşak bir animasyonla yüzdelik barlara dönüşsün."

---

### FAZ 5: Vercel Deployment Hazırlığı
**Hedef:** Projeyi Vercel üzerinde sorunsuz yayınlanacak hale getirmek.

> **Antigravity Promptu:**
> "Projeyi Vercel'de yayınlamak için gerekli yapılandırmaları yap:
> 1. Statik dosyaların (CSS/JS) production ortamında sorunsuz sunulması için `whitenoise` paketini ekle ve `settings.py` içine yapılandır.
> 2. Proje kök dizinine Django için uygun `vercel.json` dosyasını oluştur.
> 3. `settings.py` dosyasında `ALLOWED_HOSTS` ayarını `.vercel.app` ve localhost'u destekleyecek şekilde güncelle, `DEBUG` değerini ortam değişkeninden (`env`) oku.
> 4. Vercel'e yüklerken eklemem gereken Environment Variables (`DATABASE_URL`, `SECRET_KEY`, `DEBUG`) listesini bana özetle."

---

## 7. Prototip Sonrası Gelecek Fikirler (İlerleyen Aşamalar)
Prototip canlıya alındıktan sonra eklenebilecek özellikler:
* Anketlere kategori/etiket ekleme (Yemek, Film, Moda, Kariyer vb.).
* Anketlerin altına kısa yorum yapabilme.
* Anketlere bitiş süresi (örn. 24 saat) koyabilme.
* Anketi link olarak kopyalayıp WhatsApp/Instagram'da paylaşma butonu.