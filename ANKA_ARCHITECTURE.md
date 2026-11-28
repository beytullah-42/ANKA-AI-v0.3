# Mimari

Tarayıcı tabanlı yerel arayüz -> Python stdlib ThreadingHTTPServer (127.0.0.1) -> Ollama localhost HTTP; yeni sohbet DB -> kullanıcı uygulama verisi dizini (`%LOCALAPPDATA%\ANKA-AI\anka.db`).
Mevcut eski ANKA DB -> `legacy_backups` içinde salt-okunur incelenir ve `anka.migration` ile güvenle aktarılır.
Hafıza ve Bağlam Motoru -> `anka/context.py` Türkçe harf normalizasyonu ve sınırlı, sezgisel ek indirgeme ile ilgili kayıtları anahtar sözcük tabanlı sıralar; anlamsal arama değildir.
Ajan Motoru ve Araç İzin Sistemi -> `anka/agent/` altında modülerleştirilmiştir:
- `permissions.py`: Güvenli statik araçlar ve proje yolu kontrolleri. Dosya yolu kontrolü OS sandbox değildir.
- `coding_agent.py`: AST tabanlı statik inceleme ve adım adım açıklama sağlar. Keyfi kod çalıştırma OS düzeyinde izolasyon olmadığı için kapalıdır.
- `tools.py`: Merkezi araç kayıt defteri.
- `jarvis.py`: OpenJarvis kurulu/arşiv mevcut durumunu raporlar; OpenJarvis ajan API'si entegre değildir. Çalışan yerel araçlar ANKA'ya aittir.
`anka/live_data.py` hava durumu sorularında Open-Meteo'dan güncel veri alır (varsayılan şehir: Osmaniye; `ANKA_WEATHER_LOCATION` ile değiştirilebilir). Genel web ve futbol skor/sonuç araması You.com'un ücretsiz, anahtarsız MCP profili (`https://api.you.com/mcp?profile=free`) üzerinden yapılır; resmî plana göre günde 100 sorgu sınırı vardır, sınırsız değildir. Dış çağrılar yalnızca ilgili kullanıcı isteğinde yapılır; hava durumu için şehir adı, arama için kullanıcının sorgusu You.com'a gönderilir.

Platform dizini `anka/platform.py` ile soyutlanır.

İsteğe bağlı masaüstü entegrasyonu `integrations/pygpt/` altındadır. PyGPT ayrı
kurulur; başlatıcı PyGPT profilindeki `benim-anka` modelini yerel
`/v1/chat/completions` uç noktasına yönlendirir. İstekler ANKA'nın Türkçe kimliği,
ilgili hafıza bağlamı ve düşünce metni filtresiyle işlenir. PyGPT konuşma geçmişi
ANKA DB'sine kopyalanmaz; hafıza kaydı salt okunur kalır. PyGPT'nin etkin sohbet
modeli `benim-anka`, profili `ANKA` adı ve kimlik yönergesiyle yapılandırılır. Sunucu, istemcinin
gönderdiği persona talimatlarından sonra yetkili ANKA sistem istemini ekler;
PyGPT'nin genel asistan metni ANKA kimliğini değiştiremez.

## Ses ve proje panosu (ilk arayüz dilimi)
- `web/index.html` tarayıcı/işletim sistemi Web Speech API destekliyorsa Türkçe ses tanıma, tek seferlik sesle mesaj ve isteğe bağlı yanıt okuma sunar. “Konuş” modu dinle → 2,5 saniyelik konuşma sonu sessizliğini bekle → mesajı gönder → yanıtı seslendir → yeniden dinle döngüsünü kullanıcı durdurana kadar sürdürür. Hoparlörün kendi sesinin mikrofondan yeni kullanıcı mesajı sayılıp döngü başlatmasını önlemek için ANKA konuşurken ses tanıma durdurulur. Kullanıcı yanıt sürerken sözünü kesmek isterse “Sözümü kes” düğmesine basar; TTS durur ve mikrofon sonra açılır. Kısa duraklamalarda tanıma oturumu devam ettirilir; tarayıcı son metni kesinleştirmediyse bekleyen ara metin kullanılır. Desteklenmeyen tarayıcılarda kapalıdır.
- Konuşma modu yalnızca açıkça başlatıldığında mikrofonu etkinleştirir; mikrofon izni gerekir. Tarayıcı/OS sağlayıcısına bağlıdır ve ses tanıma bazı ortamlarda çevrimiçi bir servis kullanarak sesi cihaz dışına gönderebilir. Offline değildir; kullanıcı “Durdur” ile modu kapatabilir.
- Proje/görev panosu yalnızca eski veritabanından içe aktarılmış `legacy_projects` ve `legacy_tasks` kayıtlarını okur. API'nin mevcut 200 kayıt sınırı nedeniyle listedeki görevlerin tamamlanma durumunu hesaplar; bu ekran kayıtları değiştirmez veya yeni görev oluşturmaz.
- Tauri masaüstü kabuğu ve yerel uygulama paketleri bu aşamada henüz ekli değildir. Tauri derleme doğrulaması için Rust/Cargo ve platforma özgü sistem bağımlılıkları gerekir.
