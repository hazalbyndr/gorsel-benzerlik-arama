# Proje Özeti

Bu dosya projenin ne olduğunu, neden var olduğunu, kapsamını ve mevcut durumunu açıklar.

## Projenin adı

FindSimilar

## Kısa tanım

Kullanıcının yüklediği ürün görseline, yazdığı metin açıklamasına veya görsel ve metni birlikte kullanarak yaptığı sorguya uygun ürünleri, bir ürün görsel veri setinde arayan CLIP tabanlı web arayüzlü bir görsel benzerlik arama motoru. Giyim ve ayakkabı ürün gruplarını ve bunların alt kategorilerini kapsar. Çanta kategorisi kapsamdan çıkarılmıştır. Arama, ürünün birebir aynısını doğrulamaktan ziyade görsel açıdan benzer ürünleri bulmaya odaklanır.

## Ana amaç

Görsel üzerinden benzer ürünleri bulmayı sağlayan bir sistem geliştirmek; projeyi hem Görüntü İşleme dersi kapsamında sunmak hem de GitHub portföyünde sergilemek.

## Kapsama dahil olanlar

- Giyim ve ayakkabı ürünleri ile bunların çeşitli alt kategorilerinde görsel benzerlik araması.
- Kullanıcının yalnızca görsel, yalnızca metin veya görsel + metin kullanarak arama yapabileceği ve sonuçları görebileceği web arayüzü.
- Görsel + metin sorgularında, örneğin yüklenen kırmızı tişörte biçimce benzeyen mavi ürünleri veri setinden bulmaya yönelik özellik odaklı arama.
- Kullanıcının mevcut CLIP tabanlı benzerlik kodlarını koruyup önce inceleyerek adım adım geliştirmeye devam etme.
- Sonuçlarda ürün görseli, benzerlik skoru, ürün adı ve kategorisinin gösterilmesi.
- Giyim için `Marqo/deepfashion-inshop`, ayakkabı için UT Zappos50K veri setlerinin kullanılması.
- En yakın en fazla 10 ürünün azalan hibrit skor sırasıyla listelenmesi; kapsam dışı sorgularda kontrol, düşük benzerlikte uyarıyla sonuç gösterimi.
- Kategori filtresi olmadan giyim ve ayakkabı ürünlerinin tamamında arama yapılması.
- **Opsiyonel ek özellik (şimdilik zorunlu değil):** Kullanıcının çok ürünlü bir fotoğrafta ilgilendiği ürünü seçip yalnızca o ürüne benzer sonuçları araması. Üç temel arama modu çalışır hale getirildikten sonra, projenin ilerleyişine ve kalan zamana göre eklenip eklenmeyeceğine karar verilecek. İlk seçenek, ürünü kullanıcıya elle seçtirip görüntüyü kırpmaktır; otomatik nesne tespiti şu aşamada taahhüt edilmemiştir.

## Kapsam dışında kalanlar

- Kategoriye göre sonuç filtreleme özelliği.

## Mevcut durum

**26 Kasım 2026 itibarıyla CLIP + FAISS tabanlı katalog ve harici görsel araması Windows ortamında çalıştırıldı.** Web arayüzü, yalnızca metin ve görsel + metin arama modları henüz geliştirilmedi.

- **Toplam katalog:** 102.615 görsel; 52.591 giyim (`Marqo/deepfashion-inshop`) ve 50.024 geçerli ayakkabı (UT Zappos50K).
- **Görsel özellikleri:** CLIP `openai/clip-vit-base-patch32` ile 512 boyutlu, L2-normalize edilmiş vektörler. Önceden hesaplanmış özellikler `data/embeddings/full/` altında 103 parça halinde saklanıyor; yeniden çıkarılmaları gerekmiyor.
- **Arama indeksi:** `data/embeddings/full_index.faiss` dosyasında 102.615 vektör; karşılık gelen kayıtlar `data/embeddings/full_catalog.csv` dosyasında.
- **Çalışan arama akışı:** Terminalden katalog ürün numarası giriliyor veya Tkinter ile harici görsel seçiliyor; CLIP ile sorgu vektörü çıkarılıyor, FAISS ile adaylar bulunuyor ve sonuçlar görselleştiriliyor. Hibrit arama, kategori kontrolü ve düşük benzerlik uyarısı kullanıcı tarafından doğrulandı.
- **Çalışan kaynak dosyalar:** `src/run_search.py`, `src/encode_query.py`, `src/search_faiss.py`, `src/visualize_results.py`, `src/color_similarity.py`, `src/image_validator.py`.
- **Süreç ayrımı:** PyTorch/CLIP ve FAISS aynı Python sürecinde kullanıldığında karşılaşılan `segmentation fault` nedeniyle sorgu kodlama, arama ve görselleştirme `subprocess` üzerinden ayrı Python süreçlerinde yürütülüyor.
- **Çıktılar:** `data/embeddings/query_vector.npy`, `data/embeddings/search_results.json`, `data/embeddings/search_results.png`. Sonuçlarda görsel ve benzerlik skoru bulunuyor; katalogdaki kategori/metadata alanları JSON'a aktarılıyor.
- **Doğrulama:** Hem giyim hem ayakkabı sorguları başarıyla çalıştırıldı. Arama tüm katalogda yapılıyor; kategori seçimi veya kategori filtresi eklenmiyor.
- **Sıradaki geliştirmeler:** Streamlit web arayüzü, ardından metin ve görsel + metin arama modları.
- **Korunacak veriler:** Orijinal görseller, 103 özellik parçası, FAISS indeksi ve katalog dosyası silinmeyecek veya gereksiz yere yeniden oluşturulmayacak.

## 25 Kasım geliştirmeleri ve doğrulama durumu

- `src/run_search.py`: Tkinter dosya seçici, katalog/harici görsel/çıkış menüsü. Harici görsel araması başarıyla çalıştırıldı.
- `src/color_similarity.py`: OpenCV, NumPy ve Pillow ile renk analizi. V1 tüm görselde HSV histogramı, V2 merkezi ROI ve H/S histogramı, V3 merkezi ROI + CIELAB + 3 kümeli K-Means. V3, iki yönlü ağırlıklı en yakın renk mesafesini `exp(-mesafe/25)` ile skora dönüştürüyor. Fonksiyon adları eski testle uyumluluk için korunuyor.
- `tests/test_color_similarity.py`: Son aramanın JSON çıktısından bağımsız renk testi. Mavi kazak, siyah kazak, beyaz elbise, desenli gömlek ve ayakkabı ile denendi. V3 mavi kazakta beklenen 3. ve 4. adayları renk sırasının başına taşıdı; siyah kazakta beyaz aday düşük skor aldı. Desenli örnekte uygun renkli adayın ilk 10 içinde bulunmaması bir sınırlılık. Beş örnek genel doğruluk kanıtı değildir.
- `src/search_faiss.py`: Deneysel hibrit yeniden sıralama eklendi: 100 aday, %75 ham CLIP/FAISS skoru + %25 renk skoru, ilk 10 sonuç. `clip_score`, `color_score` ve nihai `score` alanları. Girinti hatası giderildi ve `py_compile` başarılı bildirildi; uçtan uca çalışma testi 26 Kasım’da kullanıcı tarafından başarılı bildirildi. FAISS metriği ve skor kalibrasyonu kontrol edilmedi.
- Sabit ROI ürün segmentasyonu değildir; arka plan, açı, ışık, desen ve ürün konumu sonuçları etkileyebilir. Doku/şekil analizi ve ayrıntılı optimizasyon ertelendi.
## 26 Kasım geliştirmeleri ve doğrulama durumu

- Hibrit aramanın çalıştığı kullanıcı tarafından doğrulandı. Araba ve lahana sorguları kontrol eklenmeden önce alakasız ayakkabılar getirdi. Hibrit ilk 10 içinde gözlenen maksimum ham skorlar sırasıyla 0.579 ve 0.705; tüm 100 adayın maksimumu ölçülmedi.
- `src/image_validator.py`: mevcut CLIP modeliyle 8 desteklenen ve 10 desteklenmeyen İngilizce açıklama üzerinden Zero-Shot sınıflandırma. `tests/test_image_validator.py` bağımsız test için eklendi.
- `src/encode_query.py`: kapsam dışı en iyi etiket ve güven >= 0.70 ise çıkış kodu 2; daha düşük güvenle kapsam dışı etiket geldiğinde kullanıcıya devam sorusu. Desteklenen en iyi etiket doğrudan kabul edilir. `src/run_search.py` çıkış kodu 2'yi yakalayıp aramayı durdurur. Lahana ve araba reddedildi, ekoseli gömlek kabul edildi (kullanıcı bildirimi).
- `src/search_faiss.py`: hibrit öncesinde adaylar arasındaki maksimum ham skor `best_clip_score`; 0.65 altında `low_similarity=True`. Sonuçlar elenmez. JSON'a iki alan eklenir. Uyarı: “Aradığınız ürüne yüksek benzerlik gösteren bir ürün bulunamadı. Kataloğumuzdaki en yakın ürünler aşağıda listelenmiştir.”
- Uyarı, geçici 0.99 eşiği ile başarıyla test edildi; 0.65'e geri alınması istendi, geri alındığı ayrıca doğrulanmadı. 0.65 ve 0.70 kalibre edilmiş eşikler değildir. FAISS metrik tipi ayrıca doğrulanmadı.
- Web arayüzü henüz geliştirilmedi; Streamlit kurulumu da doğrulanmadı. Web entegrasyonunda terminal `input()` onayı yerine arayüz onayı kullanılmalı; reddedilen sorgunun önceki JSON/PNG çıktısını göstermemesi sağlanmalı. Sabit çıktı dosyaları nedeniyle eşzamanlı sorgular ayrıca ele alınmalı.
- GitHub'da yalnız kod ve bağlam paylaşılacak; veri ve sanal ortamlar yerel kalacak. Güncel yerel kodlar ve GitHub durumu doğrudan incelenmedi; sonuçlar kullanıcı test bildirimlerine dayanır.

## Önemli konumlar

- Yerel proje kökü (kullanıcının Mac'i): `/Users/hazal/Projeler/FindSimilar`
- Giyim: `data/images/`, `data/metadata.csv`, indirme kodu `src/dataset.py`
- Ayakkabı orijinal görselleri: `data/shoes/ut-zap50k-images/`
- Ayakkabı orijinal metadata: `data/shoes/ut-zap50k-data/meta-data.csv` ve `image-path.mat`
- Ayakkabı hazırlanan metadata: `data/shoes/metadata.csv`, hazırlama kodu `src/prepare_shoes.py`
- Birinci geliştirici: Python 3.11 sanal ortamı `.venv`, Apple M2 / 16 GB RAM
- İkinci geliştirici: Windows 11, Python 3.12.0, `.venv_windows`; ana `src/` klasörü. PyTorch, Transformers, FAISS-CPU, NumPy, Pillow, Matplotlib ve OpenCV kuruldu; Tkinter çalışıyor.
- Not: Bu dosya yolları kullanıcının yerel bilgisayarına aittir; bu oturumda yerel proje dosyalarına doğrudan erişim yoktur.


## Mevcut aramayı çalıştırma

Proje kökünde sanal ortam etkinleştirildikten sonra:

```bash
python src/run_search.py
```

Program 1 ile katalogdan, 2 ile dosya seçme penceresinden görsel seçer; 0 ile çıkar. Web arayüzü henüz yoktur.

Windows üzerinde sanal ortamı ayrıca etkinleştirmeden proje kökünden:

```cmd
.venv_windows\Scripts\python.exe src/run_search.py
.venv_windows\Scripts\python.exe tests/test_color_similarity.py
.venv_windows\Scripts\python.exe -m py_compile src/search_faiss.py
```

Renk testi, son arama çıktısını kullanır; hibrit entegrasyon sonrasında `score` artık hibrit skoru ifade edebileceğinden ham CLIP için `clip_score` alanı kullanılmalıdır (eski çıktılarda `score`). Bu test betiği güncellemesi henüz yapılmadı.
