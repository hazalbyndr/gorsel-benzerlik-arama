# GiyBul: görsel arama modeli karşılaştırması (CLIP, SigLIP2, FashionCLIP)

> **Yayım notu:** Bu raporda anılan örnek ve deney görselleri (veri seti ürün fotoğraflarından ve gerçek fotoğraflardan türedikleri için) lisans ve gizlilik nedeniyle bu depoda yayımlanmamıştır; görsellere yapılan bağlantılar kaldırıldı. Raporun sayıları ve açıklamaları değişmemiştir.

Deney tarihi: 16 Aralık 2026

## 1. Sonuç

- FashionCLIP ve SigLIP2, mevcut modelimiz CLIP'ten belirgin biçimde iyi.
- Aynı ürünü bulma testinde FashionCLIP ile SigLIP2 arasında ölçülebilir bir fark yok.
- FashionCLIP daha hızlı, daha az bellek kullanıyor ve CLIP ile aynı yapıda (512 boyut).
- **Öneri: tek model olarak FashionCLIP.**

## 2. Modeller

| Ad | Hugging Face kimliği | Vektör boyutu | Parametre |
|---|---|---|---|
| CLIP (mevcut) | openai/clip-vit-base-patch32 | 512 | 151 milyon |
| FashionCLIP | patrickjohncyh/fashion-clip | 512 | 151 milyon |
| SigLIP2 | google/siglip2-base-patch16-224 | 768 | 375 milyon |

Birleşim yöntemleri (FashionCLIP + SigLIP2):
- **RRF:** iki modelin sıralamaları sıra numarasına göre birleştirilir.
- **Norm. skor:** iki modelin benzerlik skorları aynı ölçeğe getirilip toplanır.

FashionCLIP, moda ürünleriyle yeniden eğitilmiş bir CLIP'tir. Model kartına göre eğitim verisi Farfetch ürünleridir. Kartta bizim veri kümelerimiz (DeepFashion, UT Zappos) geçmiyor.

## 3. Deney düzeni

- **Alt katalog:** 102.615 görsellik katalogdan 20.679 görsel. Tüm modeller aynı görselleri kullandı.
- **Aynı ürün testi:** 200 sorgu (seed 42). Doğru cevap, aynı ürünün diğer fotoğrafları (ürün kimliğinden).
- **Güven aralığı:** eşleştirilmiş bootstrap, 10.000 tekrar, %95. Aralık sıfırı içermiyorsa fark "anlamlı" sayıldı.
- **Metrikler:**
  - Hit@1: ilk sonuç doğru ürün mü?
  - Hit@10: ilk 10 sonuçta doğru ürün var mı?
  - Recall@10: aynı ürünün fotoğraflarının kaçı ilk 10'da?
  - MRR: ilk doğru sonuç ne kadar üstte?

## 4. Aynı ürünü bulma

### A) Tüm görünümler

| Yöntem | Hit@1 | Hit@10 | Recall@10 | MRR |
|---|---|---|---|---|
| CLIP | 0,440 | 0,740 | 0,424 | 0,538 |
| SigLIP2 | 0,665 | 0,915 | 0,662 | 0,758 |
| FashionCLIP | 0,650 | 0,910 | 0,664 | 0,743 |
| Birleşim, RRF | 0,660 | 0,905 | 0,675 | 0,758 |
| Birleşim, norm. skor | 0,660 | 0,910 | 0,696 | 0,763 |

### B) Arayüzde gösterilebilen görünümler (arka/yan elenmiş)

| Yöntem | Hit@1 | Hit@10 | Recall@10 | MRR |
|---|---|---|---|---|
| CLIP | 0,306 | 0,566 | 0,453 | 0,380 |
| SigLIP2 | 0,439 | 0,765 | 0,668 | 0,549 |
| FashionCLIP | 0,464 | 0,781 | 0,680 | 0,563 |
| Birleşim, RRF | 0,464 | 0,781 | 0,685 | 0,569 |
| Birleşim, norm. skor | 0,495 | 0,791 | 0,698 | 0,593 |

### Farklar (B tablosu, MRR)

| Karşılaştırma | Fark | %95 aralık | Anlamlı mı |
|---|---|---|---|
| FashionCLIP − CLIP | +0,183 | +0,125 … +0,242 | Evet |
| SigLIP2 − CLIP | +0,169 | +0,108 … +0,229 | Evet |
| FashionCLIP − SigLIP2 | +0,014 | −0,033 … +0,061 | Hayır |
| Norm. skor − SigLIP2 | +0,043 | +0,012 … +0,076 | Evet |
| Norm. skor − FashionCLIP | +0,029 | −0,002 … +0,062 | Hayır |

Birleşimin FashionCLIP'e karşı tek anlamlı kazancı A tablosundaki Recall@10'dur (+0,031).

### Aday havuzu (ilk 100'de doğru ürün bulunma oranı / ürün fotoğraflarının kapsanma oranı)

| Model | İlk 100 |
|---|---|
| CLIP | 0,940 / 0,659 |
| SigLIP2 | 0,970 / 0,886 |
| FashionCLIP | 0,965 / 0,873 |
| FashionCLIP ∪ SigLIP2 | 0,980 / 0,919 |

## 5. Görünüş değişince ürünü bulma

Sorgu bir görünümden, hedef aynı ürünün başka görünümü; ilk 10'da bulunma oranı.

| Sorgu → hedef | CLIP | SigLIP2 | FashionCLIP | Norm. skor |
|---|---|---|---|---|
| Ön → yan | 0,461 | 0,745 | 0,703 | 0,739 |
| Ön → arka | 0,367 | 0,633 | 0,627 | 0,678 |
| Yan → ön | 0,461 | 0,697 | 0,655 | 0,709 |
| Arka → ön | 0,311 | 0,610 | 0,576 | 0,638 |

## 6. Giyim ve ayakkabı ayrı ayrı

İlk 10 sonucun sorguyla aynı alt kategoride olma oranı (her kategoride 200 sorgu).

| Yöntem | Giyim | Ayakkabı |
|---|---|---|
| CLIP | 0,571 | 0,693 |
| SigLIP2 | 0,713 | 0,782 |
| FashionCLIP | 0,668 | 0,774 |
| Birleşim, RRF | 0,700 | 0,781 |
| Birleşim, norm. skor | 0,707 | 0,783 |

- Giyimde SigLIP2, FashionCLIP'ten anlamlı biçimde iyi (+0,045).
- Ayakkabıda fark anlamlı değil.
- Hiçbir modelde giyim aramasına ayakkabı (veya tersi) karışmadı.

## 7. Metin araması (24 Türkçe senaryo)

Türkçe sorgu, mevcut sistemin çevirisiyle İngilizceye çevrildi. Üç ölçüt:
- **Tür:** ürün türü doğru mu?
- **Etiket:** tür doğru ve katalogdaki renk etiketi uyuyor mu?
- **Piksel:** tür doğru ve görselin gerçek rengi uyuyor mu?

| Yöntem | Tür | Etiket | Piksel |
|---|---|---|---|
| CLIP | 0,542 | 0,229 | 0,408 |
| FashionCLIP | 0,763 | 0,275 | 0,575 |
| SigLIP2 (İngilizce) | 0,783 | 0,325 | 0,567 |
| SigLIP2 (doğrudan Türkçe) | 0,717 | 0,233 | 0,471 |
| Birleşim, RRF | 0,796 | 0,304 | 0,604 |
| Birleşim, norm. skor | 0,800 | 0,308 | 0,608 |

- FashionCLIP ile SigLIP2 arasında anlamlı fark yok.
- SigLIP2'ye Türkçe vermek, çeviriden daha kötü sonuç verdi. Çeviri adımı korunmalı.

## 8. Hibrit arama (görsel + metin)

Ağırlıklar: %35 görsel, %65 metin. 12 senaryodan 11'i çalıştı; birinde uygun sorgu görseli bulunamadı ("sweaters / Olive").

| Yöntem | Tür | Etiket | Piksel |
|---|---|---|---|
| CLIP | 0,318 | 0,109 | 0,145 |
| FashionCLIP | 0,427 | 0,127 | 0,182 |
| SigLIP2 | 0,545 | 0,100 | 0,182 |
| Birleşim, RRF | 0,491 | 0,164 | 0,209 |
| Birleşim, norm. skor | 0,482 | 0,136 | 0,200 |

- Tür ölçütünde SigLIP2, FashionCLIP'ten anlamlı biçimde iyi (+0,118).
- Renk ölçütleri tüm modellerde düşük. Renk isteği yalnızca model değiştirerek çözülmüyor.

## 9. Gerçek fotoğraflar

İnsan üzerindeki fotoğraflardan kesilen 36 ürün bölgesi. CLIP'in getirdiği ilk 100 aday her modelle yeniden sıralandı. Ölçüt: ilk 10 sonucun türü, kesilen bölgenin türüyle uyuşuyor mu (doğru ürün bilinmiyor).

| Yöntem | Tür uyumu |
|---|---|
| Mevcut sistem (CLIP + renk/doku sıralaması) | 0,342 |
| CLIP (yalnız model) | 0,406 |
| FashionCLIP | 0,481 |
| SigLIP2 | 0,514 |
| Birleşim, RRF | 0,506 |
| Birleşim, norm. skor | 0,519 |

- FashionCLIP ve SigLIP2, CLIP'ten anlamlı biçimde iyi.
- FashionCLIP ile SigLIP2 arasında anlamlı fark yok.
- Mevcut sistemin ek sıralaması bu testte yalnız CLIP'ten düşük çıktı. Yeni modele geçince ayrıca gözden geçirilmeli.

Görsel örnekler: `real_photos/` klasörü. İyi bir sunum örneği `real_photos/erkek-ofis-k_1.png` (gömlek sorgusunda mevcut sistem çoğunlukla tişört getiriyor, FashionCLIP ve SigLIP2 gömlek getiriyor).

## 10. Süre ve bellek (Apple M2, 16 GB)

| Ölçüm | CLIP | FashionCLIP | SigLIP2 |
|---|---|---|---|
| Model yükleme | 0,9 sn | 1,0 sn | 2,7 sn |
| Görsel/saniye (32'lik grup) | 179 | 173 | 55 |
| Tek görsel vektörü | 18,5 ms | 16,8 ms | 27,9 ms |
| Tek metin vektörü | 7,9 ms | 8,3 ms | 12,4 ms |
| Tepe bellek | 1,7 GB | 1,7 GB | 3,5 GB |
| Tam katalog vektörleme (tahmin) | 10 dk | 10 dk | 31 dk |
| Tam indeks boyutu (tahmin) | 210 MB | 210 MB | 315 MB |

Bu süreler yalnızca model adımını ölçer. Uygulamadaki toplam arama süresi (alt süreçler, model yükleme, renk analizi) daha uzundur.

## 11. Model seçimi

**FashionCLIP öneriliyor.**

- Aynı ürünü bulmada SigLIP2 ile aynı düzeyde.
- Yaklaşık 3 kat hızlı vektörleme, yarı bellek.
- CLIP ile aynı boyut ve yapı; mevcut koda geçişi en kolay seçenek.

Karşı argümanlar:
- SigLIP2 giyim alt kategorisinde ve hibrit tür uyumunda daha iyi.
- Birleşim bazı ölçütlerde küçük kazanç sağlıyor, ama iki model, iki indeks ve yaklaşık 3,5 GB ve üzeri bellek gerektiriyor.

## 12. Sınırlılıklar

- Alt katalog tam katalogdan küçük olduğu için sayılar tam katalogdakinden yüksek çıkar. Yöntemler arası fark yorumlanmalı.
- "Aynı ürün" testi fiilen yalnızca giyimi ölçer; ayakkabıda ürün başına tek görsel var.
- Metin (24), hibrit (11) ve gerçek fotoğraf (36) testleri küçüktür.
- Çok sayıda karşılaştırma yapıldı ve düzeltme uygulanmadı; sınırdaki "anlamlı" farklar temkinli okunmalı.
- Metin ve hibrit testleri yalnız modeli ölçer; uygulamadaki tür tercihi ve renk analizi yoktur.
- Bu skorlar karşılaştırma içindir, sistemin doğruluk oranı değildir.

## 13. Geçiş yapılırsa gerekenler

1. FashionCLIP ile tam katalog vektörlerini ve **ayrı** bir FAISS indeksi oluşturmak (eski CLIP indeksi korunur).
2. Sorgu vektörünü aynı modelle üretmek.
3. Kapsam dışı görsel kontrolü ve 0,65 uyarı eşiğini yeniden ayarlamak (CLIP skorlarına göre belirlenmişti).
4. Renk/doku sıralamasını yeni modelle yeniden ölçmek.

Ayrı bir sorun: "beyaz spor ayakkabı" gibi renkli ayakkabı aramaları, ayakkabılarda renk etiketi olmadığı için giyim getiriyor. Model değişikliği bunu tek başına çözmez.

## 14. Tekrar çalıştırma

```
.venv/bin/python eval/embed_fashionclip.py
.venv/bin/python eval/evaluate_fashionclip.py
.venv/bin/python eval/fashionclip_text_real.py
.venv/bin/python eval/measure_fashionclip.py <clip|fashionclip|siglip2>
```

Ham sonuçlar bu klasörde: `subcatalog.json`, `text_hybrid_real.json`, `olcum_*.json`.
