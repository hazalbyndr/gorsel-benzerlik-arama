# Hedefler

Bu dosya GiyBul projesinin aktif hedeflerini, önceliklerini ve başarı ölçütlerini içerir.

## Aktif hedefler

- FashionCLIP + FAISS arama altyapısını korumak; eski CLIP sistemine dönüş ayarını çalışır tutmak.
- Sonraki aşama (ayrı ayrı): ayakkabı renk etiketi hatası ve hibrit aramadaki renk uyumsuzluğu.
- Streamlit arayüzünde görsel yükleme ve sonuç gösterimini koruyup test etmek.
- Kapsam dahilindeki sorgularda en yakın en fazla 10 sonucu ürün görseli, kategori ve benzerlik skoruyla göstermek; ürün adı yalnızca katalogda güvenilir biçimde mevcutsa sunmak.
- Türkçe metin ve görsel + metin modlarını gerçek katalog sorgularıyla doğrulamak.
- Giyim ve ayakkabı çeşitliliğini korumak; kategori seçimi veya kategori filtresi eklememek.
- Çok ürünlü fotoğrafta ilgilenilen ürünü elle seçme/kırpma özelliğini temel modlar tamamlandıktan sonra opsiyonel değerlendirmek.

- Desteklenmeyen görselleri ve düşük benzerlikli geçerli sorguları ayrı ele almak; düşük benzerlikte sonuçları uyarıyla göstermeyi korumak.

## Öncelik sırası

1. Görsel, metin ve görsel + metin akışlarını ortak katalogla doğrulamak.
2. **Version5:** Ürün maskesi ve maskeli CIELAB renk çıkarımı uygulandı. Ölçüm kapsamı ve sınırlılıklar proje özetinde tutulur.
3. **Version6:** LBP ve yönlü GLCM ile doku karşılaştırması, dış hat ve oran ile şekil karşılaştırması uygulandı. Bu ölçümler Version7 görsel aramasında adayları yeniden sıralamak için kullanılıyor.
4. **Version7:** Görsel aramanın FAISS adayları CLIP, renk, doku ve şekil skorlarıyla yeniden sıralanır. Önceki sürümle karşılaştırma kapsamı proje özetinde tutulur.
5. **Version8:** Karma arama, metin doğrulama, otomatik ürün türü, dinamik ağırlık, olumsuz ifadeler ve Türkçe moda sözlüğü tek sürümde uygulandı.
6. Genel testleri, raporu ve sunumu hazırlamak.

Bu sıra teknik bağımlılıklara göre önerilmiştir. Her önemli uygulama, kapsam onayından sonra yeni Masaüstü sürümünde yapılır.

## Mevcut teknik durum

- **Katalog:** 102.615 ürün görseli: 52.591 giyim, 50.024 ayakkabı.
- **Arama modeli:** `patrickjohncyh/fashion-clip` (512 boyut); kapsam doğrulaması ve tür tahmini `openai/clip-vit-base-patch32`. Ayar: `src/model_config.py`.
- **Eski CLIP özellikleri:** `data/embeddings/full/` altında 103 parça (geri dönüş için korunur).
- **Ana FAISS indeksi:** `data/embeddings/fashionclip/index.faiss` (102.612 vektör). Geri dönüş: `data/embeddings/full_index.faiss` (102.615).
- **Ana katalog dosyası:** `data/embeddings/fashionclip/catalog.csv`. Tam katalog: `data/embeddings/full_catalog.csv`.
- **Çalışan kodlar:** `src/run_search.py`, `src/encode_query.py`, `src/search_faiss.py`, `src/visualize_results.py`, `src/color_similarity.py`, `src/image_validator.py`.
- **Çalışan akış:** Streamlit (`app.py`) görsel, metin ve görsel + metin aramasını alt süreçlerle çalıştırır. Terminal akışı `src/run_search.py` ile sürer.
- **Test:** Windows üzerinde katalog ve harici görsel araması çalıştı. Renk modülü beş ürünle denendi; hibrit entegrasyon, kategori kontrolü ve düşük benzerlik uyarısı kullanıcı testlerinde başarılı oldu.
- **Teknik kısıt:** CLIP/PyTorch ve FAISS aynı süreçte `segmentation fault` oluşturabildiği için aşamalar ayrı Python süreçlerinde çalıştırılıyor; web arayüzünde de bu ayrım korunmalı.

## Başarı ölçütleri

- Giyim ve ayakkabı görsellerinde çalışan mevcut aramanın bozulmaması.
- Kullanıcının yüklediği görselle tüm katalogda arama yapabilmesi.
- Kapsam dışı görselde aramayı durdurmak veya belirsizlikte onay istemek; düşük benzerlikte uyarıyla en yakın sonuçları göstermek; web arayüzünde en fazla 10 ürünü sıralamak.
- Metin ve birleşik sorguların aynı katalogda sonuç üretebilmesi.
- Arama sırasında mevcut indeksin ve önceden çıkarılmış özelliklerin gereksiz yere yeniden oluşturulmaması.

## Geliştirme ortamı

- Birinci geliştirici — MacBook: Apple M2, 16 GB RAM.
- Python 3.11 ve `.venv`.
- İkinci geliştirici: Windows 11, Python 3.12.0, `.venv_windows`; proje kökünde `src/` kullanılır.

## Korunacak dosyalar

- Giyim ve ayakkabı orijinal görselleri.
- `data/embeddings/full/` içindeki 103 özellik parçası.
- `data/embeddings/full_index.faiss`.
- `data/embeddings/full_catalog.csv`.

## İleride yapılacak geliştirmeler

- Telefon fotoğraflarının EXIF yön bilgisi uygulanmıyor; fotoğraf yan dönebilir (`app.py`, yüklenen görselin açıldığı yer). 17 Aralık 2026'da kullanıcı kararıyla demo sonrasına bırakıldı.

## Zaman sınırları

- **Son teslim tarihi: 22 Aralık 2026.**
- Geliştirme, test ve teslim hazırlıkları bu tarihe kadar tamamlanacak.

## Tamamlanan veya geçerliliğini yitiren hedefler

- 2026-11-21: Başlangıçtaki 10.000–30.000 görsel hedefi genişletildi; toplam 102.615 geçerli görsel kataloglandı ve indekslendi.
- 2026-11-21: Çanta kategorisi ekleme hedefi iptal edildi.
- 2026-11-21: Veri seti doğrulama, CLIP özellik çıkarma ve FAISS indeksleme tamamlandı.
- 2026-11-21: Terminal tabanlı görsel arama, giyim ve ayakkabı örneklerinde başarıyla test edildi.
- 2026-11-21: Kategori seçimi eklememe kararı alındı.

- 2026-11-25: Windows kurulumu, harici görsel seçimi ve beş örnekle renk analizi prototip testleri tamamlandı.

- 2026-11-26: Hibrit arama, kapsam dışı görsel kontrolü ve düşük benzerlik uyarısı kullanıcı tarafından test edilip doğrulandı.

## İki kişilik geliştirme düzeni

- Proje iki kişi tarafından geliştirilecek.
- Python kodları ve sürümleri GitHub üzerinden paylaşılacak.
- Proje bağlamı ve kararları ChatGPT proje paylaşımı üzerinden ortak takip edilecek.
- İkinci geliştirici bir süre geliştirmeyi üstlenecek, ardından değişiklikleri ve güncel sürümü arkadaşına sunacak. Ayrıntılı kod öğrenimi sunum öncesine ertelendi.
