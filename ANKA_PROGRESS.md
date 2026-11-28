# ANKA ilerleme — v0.3 Güncellemesi

- Faz 1 (Kaynak Analizi ve Proje Başlangıcı): TAMAMLANDI. Eski ANKA ve OpenJarvis mimarisi incelendi, sıfırdan güvenli modüler çekirdek ve SQLite altyapısı kuruldu.
- Faz 2 (Eski ANKA Hafızasının Aktarımı ve Akıllı Bağlam Entegrasyonu): TAMAMLANDI.
  - 29 mesaj, 4 temel hafıza kaydı ve görevler SQLite'a aktarıldı.
  - Türkçe kök analizi (stemming), harf katlama (İ/I, ığüşöç) ve niyet eşleme ile modelin hafıza kayıtlarını, kullanıcı kimliğini (Uzundal) ve Python öğrenme tercihlerini otomatik kullanması sağlandı.
  - Cevaplarda kullanılan hafıza kayıtları arayüzde görsel rozetle kullanıcıya gösteriliyor.
- Faz 3 (ANKA Yerel Kod Araçları ve OpenJarvis Durumunun Netleştirilmesi): AKTİF / İLK ARTIRIM TAMAMLANDI.
  - ANKA yerel araçları statik Python kod incelemesi ve adım adım açıklama sunar. Bu, OpenJarvis API entegrasyonu değildir; OpenJarvis kurulu görünse bile köprü üzerinden çağrılmaz.
  - OS düzeyinde izolasyon olmadığı için keyfi kod çalıştırma API ve arayüzde kapatıldı. Kullanıcı onayı tek başına sandbox yerine geçmez.
  - Koleksiyon içeriği DOM `textContent` ile gösterilir; statik sayaçlar API'den gerçek kayıt sayılarını alır.
  - Hafıza araması Türkçe harf normalizasyonu ve sınırlı ek indirgeme ile sıralama yapar; semantik arama değildir.
  - İstenen güncel veriler için hava durumu Open-Meteo'dan, genel web sonuçları You.com ücretsiz anahtarsız MCP profilinden alınır (resmî sınır: 100 arama/gün; sınırsız değildir). Osmaniye varsayılan konumdur; ilgili şehir veya arama sorgusu dış servise iletilir.
  - Süper Lig ve benzeri futbol ligi son maç/skor soruları You.com aramasına yönlendirilir; servis erişilemiyorsa ANKA güncel skor uydurmak yerine hatayı gösterir.
  - Araç Kayıt Defteri (`anka/agent/tools.py`): 4 statik/okuma aracı etkin; keyfi kod çalıştırma aracı engelli olarak listelenir.
  - OpenJarvis durum denetimi (`anka/jarvis.py`): Kurulu olma durumu raporlanır, gerçek API entegrasyonu etkin değildir.
- Kullanıcı Deneyimi ve Türkçe Dil Yeteneği İyileştirmeleri:
  - Türkçe dilbilgisi, kurallı cümle yapısı (özne-nesne-yüklem) ve imla (-de/-da, -mi, -ki) için derin sistem istemi ve optimize sıcaklık (`0.6`) ayarlandı.
  - Sohbet ekranında `Enter` doğrudan mesaj gönderecek, `Shift + Enter` ise yeni satır oluşturacak şekilde güncellendi.
  - 50 otomatik birim ve entegrasyon testi başarılı (yerel Windows Python sanal ortamı; PyGPT köprü testleri dahil).
- Sırada:
  - Faz 4: Profesyonel masaüstü uygulaması (Tauri) ve sesli iletişim (Türkçe STT/TTS).
  - Faz 5: Fine-tuning laboratuvarı ve kurulum paketleri.

## Faz 4 ilk arayüz artımı
- Sohbet alanına Türkçe karşılıklı sesli konuşma modu eklendi: ANKA ilk tanınan cümlecikte göndermek yerine 2,5 saniyelik sessizlikle konuşma sonunu algılar; kısa duraklamalarda dinlemeyi sürdürür. Kendi sesinin mikrofondan geri beslenmesini önlemek için yanıtı seslendirirken STT durur; kullanıcı “Sözümü kes” düğmesine basarsa TTS durdurulur ve mikrofon açılır. Yanıt bitince otomatik tekrar dinler; tarayıcı finalleştirmese bile ara metni gönderir.
- Konuşma modu açıkça başlatılır ve mikrofon izni ister. Tarayıcı/OS desteğine bağlıdır; sesin çevrimiçi işlenebileceği belirtilir. Bu aşama offline STT/TTS sağlamaz.
- Proje/Görev panosu, içe aktarılmış salt okunur kayıtları ve son 200 kayıt içindeki görev durumlarından hesaplanan ilerlemeyi gösterir. Yeni proje/görev yönetimi henüz yoktur.
- Tauri kabuğu ve Windows/Linux paketleri henüz doğrulanmadı. Mevcut geliştirme ortamında Rust/Cargo bulunmuyor; bu nedenle native uygulama derlemesi sonraki aşamadır.

## PyGPT masaüstü entegrasyonu — ilk aşama
- PyGPT ayrı ve isteğe bağlı masaüstü uygulaması olarak konumlandırıldı; ANKA'nın mevcut çekirdeği ve web arayüzü korunur.
- `integrations/pygpt/` PyGPT 2.9.1 için isteğe bağlı başlatıcı, yerel OpenAI uyumlu sohbet API'si ve hafıza eklentisi içerir. Başlatıcı PyGPT'nin normal sohbet modunu `benim-anka` modelinde sabitler, etkin sohbet adını ANKA yapar ve sunucu kimlik istemini her zaman PyGPT isteminden sonra uygular.
- PyGPT'nin genel sistem isteminin yerel modeli kendi markasıyla tanıtabildiği doğrulandı; ANKA kimliği artık Ollama'ya giden isteklerde zorunlu son sistem mesajıdır.
- PyGPT'nin mesaj geçmişini ANKA veritabanına yazmadan işleyen, rol/içerik/geçmiş boyutu doğrulamalı yerel sohbet uç noktası eklendi. Hafıza araması uç noktası ayrıca yalnızca okuma yapar.
- PyGPT'nin bağımlılıkları temel ANKA bağımlılıklarına eklenmedi. PyGPT dosya/RAG, ajan, MCP, sağlayıcı ve ses özellikleri PyGPT uygulamasında kullanılabilir.
- PyGPT'nin Python/OS çalıştırma ve bilgisayar kontrolü gibi yüksek yetkili araçları mevcut ANKA güvenlik sınırlarının dışında kalır ve bu entegrasyon tarafından ANKA'ya açılmaz.
