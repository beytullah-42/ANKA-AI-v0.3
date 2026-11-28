# Kararlar
- Python 3.12: OpenJarvis paketinin >=3.10,<3.14 koşulu nedeniyle.
- Eski veritabanına migration uygulanmadı; güvenli geriye dönüş için snapshot olarak korundu.
- Upstream kaynak arşivi özgün ZIP olarak tutuldu; OpenJarvis kodu yanlışlıkla farklı lisansla yeniden dağıtılmadı.
- Ağ: yalnızca loopback Ollama; uzak modele sessiz fallback yok.
- İlk UI gerçek sohbet yapar, fakat native Tauri değildir.
