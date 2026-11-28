# Göç raporu
Eski ANKA dosyaları `legacy_backups/` içine içerikleri değiştirilmeden kopyalandı. Eski üretim DB üzerinde ALTER/UPDATE/DELETE uygulanmadı. `anka/legacy.py` only read-only bağlantı açar. Yeni arayüz ayrı ve sıfırdan oluşturulan veritabanını kullanır. Mevcut konuşmaların, projelerin, görevlerin yeni uygulamaya aktarılması sonraki fazdadır. Dönüşümün tamamlandığı iddia edilmez.

## v0.2 içe aktarma tasarımı

`python -m anka.migration` yalnızca önizleme; `python -m anka.migration --apply` açık uygulamadır. Eski DB salt okunur açılır. Kaynak SQL tutarlılığı `PRAGMA integrity_check` ile incelenir. Kaynak kayıtlarından oluşturulan anlık görüntünün SHA256 özeti kullanılarak aynı sürümün iki kez alınması engellenir. Her kaynak tablosunun bütün satırları ve sütunları ilgili `legacy_*` tablosunda `raw_json` olarak tutulur. Eski konuşma kimlikleri yeni kimliklere eşlenir. Kaynak veritabanının SHA256 mantıksal özeti transferden sonra testte karşılaştırıldı.

Risk: Kaynakta ileride farklı bir sürüm oluşursa ve o sürüm ayrıca içe aktarılırsa aynı mesajlar yeni kimliklerle yeniden eklenebilir. Bu sürüm yalnızca aynı kaynak anlık görüntüsü için idempotenttir.
