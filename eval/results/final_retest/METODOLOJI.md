# Metodoloji

Tarih: 20 Aralık 2026 · Kod: `giybul-final` (8d307eb) · Donanım: Apple M2 MacBook, 16 GB · Python 3.11 (`.venv`)

## 1. Kod ve veri kaynağı

- Arama kodu `FindSimilar-final` çalışma klasöründen (`giybul-final`, `src/` ve `app.py` dal `arayuz-b` ile birebir aynı; `git diff` boş). Ana klasörün `demo-hazirlik` dalı eskidir ve kullanılmadı.
- Veri, indeksler ve özellik tabloları ana klasörde (`GIYBUL_SHARED_ROOT`), **salt okunur**. Hiçbir embedding, indeks, katalog, özellik tablosu veya önceki rapor değiştirilmedi (dosya zaman damgaları: indeksler 22 Kasım–17 Aralık, özellik tabloları en geç 19 Aralık).
- Yeni embedding çıkarılmadı. Gerçek fotoğraf kırpmalarının vektörleri önceki çalışmadan (`eval/cache/marqo_compare.npz`, `final_comparison/vektorler.npz`) yeniden kullanıldı.
- Hiçbir algoritma ağırlığı veya eşik değiştirilmedi. Aşama analizinde (aşama 2) bileşen skorları uygulamanın kendi `image_ranking.image_similarity` formülüyle birleştirildi.

## 2. Katalog ve modeller

Dört modelin ortak kataloğu **102.612 görsel** (FashionCLIP, SigLIP2 ve Marqo kataloglarının `image_path` sırası birebir aynı; CLIP'in 102.615'lik indeksi bellekte aynı 102.612 satıra indirildi). Üç görselin dosyası diskte yok; bunlar tüm modellerde dışarıda. Tüm indeksler `IndexFlatIP` (kosinüs).

## 3. Sorgu grupları

| Küme | Seed | Kural |
|---|---|---|
| **Yeni** giyim | 2026 | En az 2 fotoğraflı ürün grubu; sorgu = grubun ön görünümü; önceki gruplar ve metin/hibrit sorgularında geçen görsellerin grupları dışlandı. 400 sorgu, 5 aday ön görünümde doğru ürünü olmadığı için atlandı. |
| **Yeni** ayakkabı | 2026 | En az 2 renk varyantı olan ürün grubu; sorgu rastgele bir varyant; 400 sorgu. |
| Eski giyim / ayakkabı | 42 | `final_comparison` ile aynı kural (yalnız aşama 2'de önceki sonucu yeniden üretmek için). |

Bağımsızlık: yeni kümenin ürün grupları eski kümelerle **çakışmaz** (giyim 0, ayakkabı 0). Aynı ürünün başka fotoğrafı iki küme arasında da bulunmaz. Kayda geçmemiş elle denemeler doğrulanamaz.

## 4. Doğru ürün tanımları

- **Aynı ürün (giyim):** `metadata.csv` `item_ID`'den türetilen ürün grubu. İki tanım ayrı raporlandı: **tüm görünümler** (ön, yan, arka, … doğru sayılır) ve **ön görünüm** (yalnız arka/yan olmayan görseller doğru sayılır, uygulamanın gösterebileceği sonuçlar).
- **Aynı ürün (ayakkabı):** aynı ürün klasörü + dosya adı öneki; başka renk varyantları doğru sayılır.
- Sorgunun kendisi sonuçlardan çıkarılır. Doğrulama: 9.600 (sorgu × model × koşul) listesinde sorgunun kendisi veya yinelenen sonuç **0**.

## 5. Koşullar

- **Ham:** modelin FAISS sıralaması (ilk 10).
- **Filtre:** ilk 100 aday + arka/yan görünüm filtresi.
- **Uygulama:** ilk 100 aday + `rerank_images` (0,75·model + 0,25·renk; doku ve şekil için 0,05'lik düzeltme) + arka/yan filtresi. Bu, `search_faiss.py` akışıdır.
- Aşama analizinde (yalnız FashionCLIP): yalnız FAISS, +renk, +renk+doku, +renk+şekil, tam; her biri filtreli ve filtresiz; havuz 20/50/100/200/500.

## 6. Metrikler

| Metrik | Tanım |
|---|---|
| Hit@k | İlk k sonuçta en az bir doğru ürün varsa 1, yoksa 0; sorgular üzerinde ortalama (k=1, 5, 10) |
| Recall@10 | (ilk 10'da bulunan doğru ürün sayısı) / (sorgunun tüm doğru ürün sayısı). Önceki raporlardaki `min(doğru sayısı, 10)` paydası bu veride aynı sonucu verir ama burada standart payda kullanıldı. |
| Precision@10 | (ilk 10'da bulunan doğru ürün sayısı) / 10. Sorgu başına 1–3 doğru ürün olduğu için üst sınırı 0,1–0,3'tür. |
| MRR | İlk doğru sonucun sırasının tersi (ilk 10 içinde; yoksa 0) |
| Ürün türü uyumu | İlk 10'da `fashion_catalog.matches_kind` ile sorgu ürününün türüne uyan oran |
| Ana renk uyumu | Katalog renk etiketi (metin) ortaklığı; ayakkabıda etiket olmadığı için yok |
| Renk paleti | Sorgu ile sonuç arasındaki piksel renk histogramı benzerliği (`color_similarity`) |
| Kategori / alt kategori | Katalog `category` ve `subcategory` eşleşmesi |

Ham sonuç dosyaları (`ham/`) her sorgu için ilk 10 sonucun katalog satırlarını içerir; tüm metrikler bu dosyalardan yeniden hesaplanabilir.

## 7. İstatistik

- %95 güven aralıkları: sorgular üzerinde bootstrap (10.000 yeniden örnekleme, seed 0; bazı tablolarda 5.000, ilgili betikte belirtildi). Modeller veya aşamalar arası farklar **eşleştirilmiş** bootstrap ile (aynı sorgular).
- Çoklu karşılaştırma düzeltmesi yapılmadı; aralığı sıfırı içeren farklar "anlamlı değil" sayıldı, sıfırı içermeyenler tek başına kesin üstünlük anlamına gelmez.

## 8. Hibrit ve metin testleri (aşama 4)

- **Zincir:** uygulamanın gerçek alt süreç zinciri (`encode_query.py`, `encode_text.py --compose-kind`, `search_hybrid.py` / `search_faiss.py` / `search_text.py`), her çağrıda geçici çıktı klasörü. Süre ölçümü bu çağrılardan alındı.
- **Kaynak görseller:** yeni sorgu kümesinden (seed 2026); değişiklik tarifleri (renk, desen, kol, yaka, tür, paça, ayakkabı topuk/konç, çoklu) elle ayarlanmadan rastgele seçildi (seed 2026). Kaynağın zaten istenen özelliği taşıdığı vakalar (açıklamaya göre) atıldı.
- **Başarı ölçütü (alt sınır):** renk = katalog renk etiketi; tür = `matches_kind`; kol, yaka, desen, paça = **ürün açıklamasında ilgili kelimenin geçmesi** (geçmemesi özelliğin olmadığı anlamına gelmez, bu yüzden gerçek başarı bundan yüksek olabilir); ayakkabı topuk/konç = katalog alt kategorisi.
- **Korunan özellik:** renk (rengi değiştirmeyen sorgularda) ve ürün türü (türü değiştirmeyen sorgularda); kaynak görselle aynı olma oranı. Karşılaştırma tabanı: aynı kaynağın yalnız görsel arama sonucu.
- Vaka sayıları küçüktür (8–12); aralıklar geniştir.

## 9. Performans (aşama 5)

- `olcum_maliyet.py` (önceki sürümün kopyası): kodlama ve arama **ayrı alt süreçlerde**, `/usr/bin/time -l` ile tepe bellek; kodlama CPU'da, 5 tekrar ortancası; arama 5 tekrar ortancası (indeks + katalog yükleme ve 100 FAISS sorgusu); toplu hız aynı 2.000 görsel, MPS, 32'lik gruplar, 3 tekrar ortancası.
- Soğuk = her çağrıda yeni süreç (uygulama da her aramada alt süreç başlatır). Sıcak değerler: model yüklendikten sonra kodlama ve yüklü indekste arama.
- Uygulama düzeyi süreler (`asama4b`) 88 görsel, 18+42 metin ve 90 hibrit çağrısından; segmentasyon `segment_clothes.py` ile 5 görsel × 2 tekrar.
- Ölçümler tek makinede, diğer yoğun iş çalışmadan, ardışık yapıldı. Pil/güç durumu kaydedilmedi. Windows ölçümü yapılmadı.

## 10. Bilinen sınırlamalar

- Otomatik doğru cevap katalog ürün kimliğidir: aynı ürün olmayan ama görsel olarak benzer sonuçlar "yanlış" sayılır; değerler görsel benzerliğin alt sınırıdır.
- Desen, doku ve silüet için güvenilir etiket yok; bu özelliklerde oran üretilmedi, insan değerlendirme sayfaları hazırlandı (puanlanmadı).
- Ağırlıklar ve eşikler CLIP ailesi üzerinde ayarlanmıştı; SigLIP2 ve Marqo için yeniden ayarlanmadı.
- Modellerin eğitim verisi ile test kataloğu çakışması kontrol edilmedi.
- Gerçek fotoğraf testi geliştirme sırasında kullanılan 21 fotoğraf / 34 kırpmadır; bağımsız değildir.
- Hibrit değişiklik testinde etiketler açıklama/katalog metnine dayanır; kol, yaka, desen ve paça başarısı gerçekte daha yüksek olabilir.
- Metin sorgusu "bisiklet yaka" uygulamada kapsam dışı sayılıyor (aşağıdaki Raporda bulgu); düzeltilmedi.
