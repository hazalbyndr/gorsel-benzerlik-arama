# GiyBul: FashionCLIP tam katalog indeksi ve mevcut sistemle karşılaştırma

Deney tarihi: 16 Aralık 2026. Önceki aşama (20.679 görsellik alt katalogda CLIP / SigLIP2 / FashionCLIP): `../fashionclip/RAPOR.md`

## 1. Özet

- FashionCLIP indeksi 102.612 görselle kuruldu ve doğrulandı.
- Tam katalogda, aynı sıralama akışında aynı ürünü ilk 10'da bulma oranı 0,423'ten 0,617'ye çıktı.
- Canlı sorgu süresi ve bellek kullanımı hemen hemen aynı.
- **Ana uygulama henüz değiştirilmedi.** Geçişten önce kapsam kontrolü ve uyarı eşiği çözülmeli (bölüm 7).

## 2. Model seçiminin gerekçesi

| Gerekçe | Dayanak |
|---|---|
| CLIP'ten belirgin biçimde iyi | Alt katalog ve tam katalog testleri, bootstrap ile anlamlı |
| Aynı ürün testinde SigLIP2 ile aynı düzeyde | Alt katalog: MRR 0,563 / 0,549, fark anlamlı değil |
| Daha ucuz | Görsel/saniye 173 / 55; tepe bellek 1,7 / 3,5 GB |
| Geçişi kolay | CLIP ile aynı yapı ve vektör boyutu (512) |

Açık konu: metinsel ve hibrit aramada model seçimi **ayrıca değerlendirilecek**. Küçük alt katalog testinde SigLIP2 hibrit tür uyumunda daha iyiydi. SigLIP2 dosyaları ve önbelleği korunuyor.

## 3. Teknik kararlar

| Karar | Neden |
|---|---|
| Yeni dosyalar `data/embeddings/fashionclip/` altında | CLIP indeksi, kataloğu ve 103 parçası korunur |
| 1.000 görsellik 103 kayıt parçası, 32'lik gruplar | Kesilirse kaldığı yerden sürer |
| Parça önce geçici dosyaya yazılır, sonra adlandırılır | Yarım dosya tamamlanmış sayılmaz |
| Manifest: model sürümü ve katalog özeti | Farklı girdiyle yanlışlıkla devam edilmez |
| Alt katalogdaki 20.679 vektör yeniden kullanıldı | Aynı model ve ön işleme; gereksiz hesap yok |
| `IndexFlatIP` + birim vektör | Mevcut CLIP indeksiyle aynı yöntem (kosinüs, kesin arama) |
| Ayrı `catalog.csv` (102.612 satır, `full_position` sütunu) | Eksik 3 görsel dışarıda; "indeks sayısı = katalog satırı" kuralı bozulmaz |
| PyTorch ve FAISS ayrı süreçlerde | Daha önce görülen segmentation fault'u önlemek |

Eksik 3 görsel: `data/images/049131.jpg`, `data/shoes/images/Boots/Prewalker Boots/Kid Express/7246004.494.jpg`, `data/shoes/images/Boots/Ankle/adidas/8030969.3.jpg`. Eski CLIP indeksinde bu 3 kaydın vektörü duruyor; karşılaştırmada sonuçlardan çıkarıldılar.

## 4. İndeks doğrulaması

| Kontrol | Sonuç |
|---|---|
| Vektör sayısı = katalog satırı = 102.615 − 3 | Geçti |
| Katalog satırları aslıyla aynı sırada | Geçti |
| Katalogdaki her dosya diskte | Geçti |
| Vektörler sonlu ve birim uzunlukta | Geçti |
| 200 rastgele görselin yeniden hesaplanan vektörü (en düşük kosinüs) | 0,9999998 |
| Her örneğin kendini (ya da birebir aynı skorlu kopyasını) ilk sırada bulması | %100 |
| Kayıt parçasından devam etme | 2 parçada durduruldu, ikinci çalıştırma kalanı tamamladı |

## 5. Tam katalog karşılaştırması

200 sorgu (seed 42), bootstrap 10.000 tekrar. "Sistem" = adaylar + mevcut renk/doku/şekil sıralaması (kod değiştirilmeden) + arka/yan filtresi.

### A) Tüm görünümler doğru sayılır

| Akış | Hit@1 | Hit@10 | Recall@10 | MRR |
|---|---|---|---|---|
| CLIP, yalnız model | 0,295 | 0,575 | 0,287 | 0,380 |
| **CLIP, sistem (mevcut uygulama)** | 0,230 | 0,415 | 0,151 | 0,283 |
| FashionCLIP, yalnız model | 0,485 | 0,805 | 0,512 | 0,584 |
| FashionCLIP, sistem | 0,365 | 0,605 | 0,235 | 0,433 |

"Sistem" satırları burada düşük çıkar, çünkü arka/yan görünümler bilerek gizlenir ama bu tabloda doğru cevap sayılır. Kullanıcıya gösterilen sonuçlar için B tablosu esastır.

### B) Yalnız gösterilebilir görünümler doğru sayılır

| Akış | Hit@1 | Hit@10 | Recall@10 | MRR |
|---|---|---|---|---|
| CLIP, yalnız model + filtre | 0,133 | 0,398 | 0,298 | 0,217 |
| **CLIP, sistem (mevcut uygulama)** | 0,235 | 0,423 | 0,323 | 0,288 |
| FashionCLIP, yalnız model + filtre | 0,281 | 0,602 | 0,496 | 0,387 |
| **FashionCLIP, sistem** | 0,372 | 0,617 | 0,507 | 0,442 |

- FashionCLIP sistemi ile mevcut sistem farkı dört metrikte de anlamlı (MRR +0,153).
- Mevcut renk/doku sıralaması FashionCLIP'e de yarıyor: ilk sırayı iyileştiriyor (Hit@1 +0,092), Hit@10'u değiştirmiyor. **Sıralama korunmalı.**

### Aday havuzu (doğru ürünün adaylar arasında olma oranı)

| Aday sayısı | 50 | 100 | 200 | 500 |
|---|---|---|---|---|
| CLIP | 0,760 | 0,810 | 0,855 | 0,940 |
| FashionCLIP | 0,915 | 0,935 | 0,955 | 0,965 |

### Alt kategori uyumu (ilk 10, her kategoride 200 sorgu)

| | CLIP | FashionCLIP |
|---|---|---|
| Giyim | 0,589 | 0,709 |
| Ayakkabı | 0,733 | 0,815 |

İki fark da anlamlı. Giyim ve ayakkabı birbirine hiç karışmadı.

### Görünüş değişince ürünü bulma (ilk 10)

| Sorgu → hedef | CLIP | FashionCLIP |
|---|---|---|
| Ön → yan | 0,364 | 0,600 |
| Ön → arka | 0,232 | 0,469 |
| Yan → ön | 0,345 | 0,564 |
| Arka → ön | 0,192 | 0,486 |

### Gerçek fotoğraflar (36 ürün bölgesi)

Her model kendi tam indeksinde bağımsız aradı. Ölçüt tür uyumudur; doğru ürün bilinmiyor.

| Akış | Tür uyumu |
|---|---|
| Mevcut sistem | 0,342 |
| CLIP, yalnız model + filtre | 0,406 |
| FashionCLIP, yalnız model + filtre | 0,528 |
| FashionCLIP, sistem | 0,519 |

FashionCLIP sistemi mevcut sistemden anlamlı biçimde iyi (+0,178). Görsel örnekler: `real_photos/`.

## 6. Süre, bellek ve boyut (Apple M2, 16 GB)

| Ölçüm | CLIP | FashionCLIP |
|---|---|---|
| Canlı sorgu, toplam (ortanca) | 5,16 sn | 5,47 sn |
| – sorgu kodlama süreci | 3,02 sn | 2,91 sn |
| – arama ve sıralama süreci | 2,23 sn | 2,42 sn |
| Tepe bellek (süreç başına) | 0,42 GB | 0,42 GB |
| Saf FAISS araması | 4,5 ms | 4,5 ms |
| İndeks boyutu | 210,2 MB | 210,1 MB |

Canlı ölçüm: uygulamanın `encode_query.py` ve `search_faiss.py` betikleri, 6 gerçek kırpık × 2 tekrar. FashionCLIP'te bir kırpık reddedildiği için 10, CLIP'te 12 ölçüm var. Modeller yerel önbellekten yüklendi.

Tam katalog vektörleme: yaklaşık 7,5 dakika (20.679 vektör önbellekten), tepe bellek 1,9 GB. Yeni klasör 434 MB.

## 7. Uygulamaya geçmeden çözülmesi gerekenler

### 7.1 Kapsam kontrolü (kıyafet/ayakkabı mı?)

Tüm test görselleri kapsam içindedir; her ret yanlış rettir.

| Set | CLIP kesin ret / belirsiz | FashionCLIP kesin ret / belirsiz |
|---|---|---|
| 36 gerçek kırpık | 0 / 2 | **3 / 3** |
| 200 katalog görseli | 0 / 0 | 0 / 0 |

Öneri: kapsam kontrolü ve tür tahmini CLIP'te kalsın, yalnız arama vektörü FashionCLIP olsun. Bedeli: sorgu sürecinde iki model yüklenir (süre ve bellek artışı henüz ölçülmedi). Kapsam dışı görsellerin (araba, yiyecek) reddi FashionCLIP ile test edilmedi.

### 7.2 Düşük benzerlik uyarısı

0,65 eşiği CLIP skorlarına göre seçilmişti. FashionCLIP skorları daha düşük (canlı testte ortanca 0,68 / 0,84), bu yüzden 10 sorgunun 4'ünde uyarı çıktı. Eşik yeniden belirlenmeli.

### 7.3 Metin ve hibrit arama

Uygulama arama indeksini üç akışta ortak kullanır. İndeks değişirse metin vektörü de FashionCLIP ile üretilmeli. Bu akışlar ayrıca değerlendirilecek; o zamana kadar görsel arama ayrı geçirilecekse metin/hibrit CLIP indeksinde kalmalı.

## 8. Sınırlılıklar

- "Aynı ürün" testi fiilen yalnız giyimi ölçer; ayakkabıda ürün başına tek görsel var.
- Sorgular çoğunlukla stüdyo fotoğrafıdır; gerçek fotoğraf testi küçüktür (36).
- Bootstrap karşılaştırmalarında çoklu test düzeltmesi yok.
- Canlı süre ölçümü az sayıda sorguya dayanır.
- Skorlar karşılaştırma içindir, sistemin doğruluk oranı değildir.
- FashionCLIP'in eğitim verisinde DeepFashion veya UT Zappos model kartında geçmiyor; tam olarak doğrulanamadı.

## 9. Tekrar çalıştırma

```
.venv/bin/python eval/embed_full_fashionclip.py
.venv/bin/python eval/build_fashionclip_index.py
.venv/bin/python eval/check_fashionclip_vectors.py
.venv/bin/python eval/evaluate_fashionclip_full.py
.venv/bin/python eval/live_fashionclip.py
.venv/bin/python eval/check_scope_fashionclip.py
```

Ham sonuçlar: `full_comparison.json`, `live.json`, `scope_check.json`, `eval.log`, `embed.log`.
