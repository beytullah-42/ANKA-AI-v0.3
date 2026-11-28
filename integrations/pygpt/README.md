# PyGPT masaüstü entegrasyonu (ilk aşama)

Bu isteğe bağlı entegrasyon PyGPT'nin masaüstü uygulamasını kullanır; mevcut
ANKA web arayüzünü, veritabanını ve Ollama tabanlı çalışma biçimini değiştirmez.
PyGPT'nin normal sohbet modu OpenAI uyumlu Chat Completions API'si kullandığından,
başlatıcı `benim-anka` modelinin yerel API adresini PyGPT profilinde ayarlar.
Sohbetler ANKA'nın yerel API'si, kimlik istemi, hafıza bağlamı ve düşünce metni
filtresinden geçer. ANKA hafıza aracı da PyGPT'de ayrıca ve açıkça çağrılabilir.
PyGPT'nin dosya/RAG, ajan, MCP, ek sağlayıcı ve ses özellikleri PyGPT tarafından sunulur.
PyGPT arayüz etiketi, etkin sohbet modeli ve sohbet istemi de ANKA olarak ayarlanır; sunucu,
PyGPT'nin gönderdiği persona istemiyle çelişse bile ANKA kimliğini son sistem
talimatı olarak uygular.

## Kurulum

PyGPT 2.9.1 ve bağımlılıkları ayrı sanal ortama kurulur. Paket kapsamı büyük
olduğundan PyGPT için ayrı bir sanal ortam kullanılır; ANKA'nın `.venv` ortamı
ve temel `requirements.txt` dosyası değiştirilmez:

```powershell
python -m venv .venv-pygpt
.\.venv-pygpt\Scripts\python.exe -m pip install -r integrations\pygpt\requirements.txt
```

Ardından ANKA sunucusu bir terminalde başlatılır:

```powershell
.\.venv\Scripts\python.exe run.py --no-browser
```

Başka bir terminalde, proje kökünden PyGPT başlatılır:

```powershell
.\.venv-pygpt\Scripts\python.exe integrations\pygpt\custom_launcher.py
```

Eklentiyi PyGPT'nin Add-on yöneticisiyle kurmak isterseniz `integrations\pygpt\anka_memory`
dizinini yerel eklenti olarak içe aktarın; ardından PyGPT'yi yeniden başlatın.

## Gizlilik ve güvenlik sınırları

- Adaptör ve eklenti yalnızca `127.0.0.1:8765` üzerindeki ANKA sunucusuna bağlanır;
  hedef adres yapılandırılabilir değildir.
- PyGPT'nin normal sohbet bağlantısı `/v1/chat/completions` üzerinden yapılır.
  Başlatıcı PyGPT profilindeki `benim-anka` modeline `127.0.0.1:8765/v1`
  adresini atar; Ollama'ya doğrudan sohbet isteği gönderilmez.
  LlamaIndex tabanlı özellikler adaptörün `/api/agent/answer` uç noktasını kullanır.
- Başlatıcı sohbet modelini `benim-anka` seçer, etkin sohbet profilinin adını
  `ANKA` yapar ve kimlik yönergesini mevcut profil talimatlarını koruyarak ekler.
  ANKA sunucusu da kendi kimlik istemini her model isteğinde PyGPT'nin persona
  talimatlarından sonra uygular.
- PyGPT sohbet geçmişi ANKA veritabanına yazılmaz; ANKA yalnızca ilgili hafıza
  kayıtlarını okur.
- Yalnızca sorguyla eşleşen hafıza kayıtları yerel ANKA modelinin bağlamına eklenir;
  tüm hafıza veya eski ANKA konuşmaları aktarılmaz.
- Bulut sağlayıcısı seçilirse ANKA'nın korumalı Ollama adaptörü kullanılmaz.
  PyGPT'de bulut modeliyle `anka_search_memory` aracı çağrıldığında arama sorgusu
  ve dönen kayıtlar seçilen sağlayıcıya gönderilebilir. Hassas hafıza için yerel
  ANKA modelini kullanın.
- Bu entegrasyon PyGPT'nin Python/OS, dosya yazma veya bilgisayar kontrolü gibi
  yeteneklerini ANKA'ya açmaz. Bu özellikleri etkinleştirmek ANKA'nın mevcut
  güvenlik sınırlarının dışında kalır.
- PyGPT'nin MIT lisanslı açık kaynak uygulaması ve üçüncü taraf bağımlılıkları
  ayrı kurulur; bu dizin PyGPT kaynak kodunu çoğaltmaz.
- PyGPT kullanıcı profili, başka bir klasör seçilmediyse
  `%LOCALAPPDATA%\ANKA-AI\PyGPT` altında tutulur; ANKA'nın uygulama verisiyle
  karışmaz.
