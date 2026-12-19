# Deney ve değerlendirme klasörü

Bu klasör GiyBul'un model karşılaştırma, renk, ürün türü ve özellik deneylerinin **betiklerini, raporlarını ve özet sonuçlarını** içerir. Raporlar `RAPOR.md` dosyalarıdır; dört modelin (CLIP, FashionCLIP, SigLIP2, Marqo-FashionSigLIP) karşılaştırması `results/final_comparison/RAPOR.md` içindedir.

## Bu depoda bulunmayanlar

Betikleri yeniden çalıştırmak için gerekli veya raporlarda anılan şunlar yayımlanmadı:

- **Deney ve örnek görselleri** (`ornek_*.png`, `gorseller*/`, arayüz ekran görüntüleri): veri seti görsellerinden (DeepFashion, UT Zappos50K) ve gerçek fotoğraflardan türediği için; yeniden dağıtım izni doğrulanmadı. Raporlardaki bu görsellere giden bağlantılar kaldırılmış, ilgili raporlara yayım notu eklenmiştir. Yalnızca performans grafikleri (`results/final_comparison/grafik_*.png`) vardır.
- **Veri, embedding, indeks, model ağırlıkları** ve `eval/cache/` altındaki ara dosyalar.
- **Büyük ham çıktılar** (500 KB üstü JSON'lar, ör. `final_comparison/sorgu_sonuclari.json`) ve gerçek fotoğraf sonuç dökümü (`marqo_full/real_results.json`).
- **Eski kod kopyaları** (`color_filter/once_src/`, `results/color_stages/kod/`, `results/integration/before_code/`): karşılaştırma koşularında kullanılan eski `src` kopyaları.

## Bağımlılıklar

Uygulamanın `requirements.txt` dosyasına ek olarak yalnızca değerlendirme betikleri için gerekenler `eval/requirements.txt` içindedir (`pandas`, `websockets`, `open_clip_torch`). `open_clip_torch` geliştirme ortamında kurulu değildi; Marqo betikleri için sürüm doğrulanmadı. Raporlardaki görsel bağlantıları kaldırıldı ve ilgili raporlara yayım notu eklendi.

Dolayısıyla bu klasördeki bazı betikler (özellikle görsel üreten veya eski kod kopyasını çalıştıranlar) yerel veriyle ve eksik dosyalar tamamlanmadan çalışmaz. Sayılar ilgili raporlardan okunmalıdır; bunlar belirli test kümelerindeki oranlardır, genel doğruluk oranı değildir.
