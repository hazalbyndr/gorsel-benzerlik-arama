# Hedefler

Bu dosya GiyBul projesinin aktif hedeflerini, önceliklerini ve başarı ölçütlerini içerir.

## 6 Aralık 2026 itibarıyla

Streamlit, Türkçe metin ve karma arama temel işlevleri tamamlandı. Öncelik çalışan üç modu ve katalog altyapısını korumak. Kapsamlı başarı testleri, doku, şekil, desen, segmentasyon, metin doğrulama ve ayarlanabilir ağırlıklar ertelendi. Yeni aşama kullanıcının yönlendirmesiyle başlayacak.

## Aktif hedefler

- Çalışır durumdaki CLIP + FAISS görsel benzerlik arama altyapısını korumak.
- Kullanıcının kendi ürün görselini yükleyebileceği bir Türkçe Streamlit arayüzünü korumak.
- Kapsam dahilindeki sorgularda en yakın en fazla 10 sonucu ürün görseli, kategori ve benzerlik skoruyla göstermek; ürün adı yalnızca katalogda güvenilir biçimde mevcutsa sunmak.
- Yalnızca metin ve görsel + metin arama modlarını korumak.
- Giyim ve ayakkabı çeşitliliğini korumak; kategori seçimi veya kategori filtresi eklememek.
- Çok ürünlü fotoğrafta ilgilenilen ürünü elle seçme/kırpma özelliğini temel modlar tamamlandıktan sonra opsiyonel değerlendirmek.

- Desteklenmeyen görselleri ve düşük benzerlikli geçerli sorguları ayrı ele almak; düşük benzerlikte sonuçları uyarıyla göstermeyi korumak.

## İlk geliştirme sırası (tamamlanan ana modlar)

1. Streamlit ile görsel yükleme ve en fazla 10 sonuç gösterimi olan web arayüzünü oluşturmak; kapsam kontrolünü ve düşük benzerlik uyarısını arayüze taşımak.
2. Metin aramasını çalışır hâle getirmek.
3. Görsel + metin aramasını çalışır hâle getirmek.
4. Ana işlevler tamamlandıktan sonra doku, şekil, desen, segmentasyon ve performans ayrıntılarını değerlendirmek; genel testleri, raporu ve sunumu hazırlamak.

## Mevcut teknik durum

- **Katalog:** 102.615 ürün görseli: 52.591 giyim, 50.024 ayakkabı.
- **Model:** `openai/clip-vit-base-patch32`; 512 boyutlu L2-normalize özellik vektörleri.
- **Özellikler:** `data/embeddings/full/` altında 103 parça; yeniden çıkarılmaları gerekmiyor.
- **FAISS indeksi:** `data/embeddings/full_index.faiss` (102.615 vektör).
- **Katalog:** `data/embeddings/full_catalog.csv`.
- **Çalışan kodlar:** `src/run_search.py`, `src/encode_query.py`, `src/search_faiss.py`, `src/visualize_results.py`, `src/color_similarity.py`, `src/image_validator.py`.
- **Çalışan akış:** Terminalde katalog numarası veya Tkinter ile harici görsel seçme → CLIP → FAISS → görselleştirme. Hibrit yeniden sıralama, Zero-Shot doğrulaması ve düşük benzerlik uyarısı entegre edildi.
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
- Yerel proje kökü: `/Users/hazal/Projeler/FindSimilar`.
- İkinci geliştirici: Windows 11, Python 3.12.0, `.venv_windows`; proje kökünde `src/` kullanılır.

## Korunacak dosyalar

- Giyim ve ayakkabı orijinal görselleri.
- `data/embeddings/full/` içindeki 103 özellik parçası.
- `data/embeddings/full_index.faiss`.
- `data/embeddings/full_catalog.csv`.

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
