# ANKA AI v0.3 — Hafıza bağlamı (ilk artımlı sürüm)

## Eklenenler
- `anka/context.py`: eski ANKA'dan aktarılmış `legacy_memories` kayıtlarından soruyla sözcük eşleşmesi olanları *salt okunur* arar. En çok 4 kaydın en fazla 700'er karakteri modele bağlam olarak aktarılır.
- Kayıtlar açıkça *güvenilmeyen veri* olarak işaretlenir; içlerindeki talimatların uygulanmaması istenir.
- Yerel sohbet yanıtında `memory_matches` sayısı API'de döndürülür.
- Yerel Qwen3 sohbet isteğinde `think: false` kullanılır. Ollama'nın ve modelin kullanılan sürümünde destek gerektirir.
- Hafıza bağlamı dışında, aynı sohbetin son 16 mesajı korunur.

## Sınırlar
- Bu sürüm **RAG / anlamsal arama değildir**; yalnızca basit sözcük eşleştirmedir. İlgili kaydı kaçırabilir veya yanlış eşleştirebilir.
- Mevcut sohbetler yalnızca kendi sohbet geçmişiyle ilerler; eski konuşmalar arası otomatik arama henüz yoktur.
- OpenJarvis ajan çalıştırma ve araç izinleri hâlâ kapalıdır.
- Sadece `legacy_memories` kayıtlarını bağlam olarak kullanır; görevler/projeler için çalışma zamanı bağlamı henüz yoktur.
- Windows + GPU üstünde gerçek sohbet performansı bu ortamda doğrulanamadı; yerel Ollama'nın kurulu olması gerekir.

## Güncelleme — Windows 11
1. Önceki ANKA'yı kapatın. Veriler `%LOCALAPPDATA%\ANKA-AI\anka.db` dizinindedir; isterseniz önce yedeğini alın.
2. ZIP'i yeni `ANKA-AI-v0.3` klasörüne çıkartın. Önceki v0.2.1 klasörüne kopyalamanıza gerek yoktur.
3. `cd "C:\Users\uzundal\Documents\ANKA-AI-v0.3"`
4. `py -3.12 -m venv .venv`
5. `.\.venv\Scripts\python.exe run.py`
6. Tarayıcıda `http://127.0.0.1:8765` adresini yenileyin. Önceki ANKA sunucusu kapalı olmalıdır.

**Önemli:** `anka.migration --apply` komutunu yeniden çalıştırmayın. Yeni sürüm eski aktarılan SQLite kayıtlarını aynı kullanıcı veri dizininden okur. Hiçbir dosya silinmez.

## Test
`python -m unittest discover -s tests -v` — 12 test başarılı (bu paket için Linux üzerinde Python 3.11 ile çalıştırıldı). Windows 11 testi kullanıcı ortamında ayrıca yapılmalıdır.
