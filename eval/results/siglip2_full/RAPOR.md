# GiyBul: metin ve hibrit aramada CLIP, FashionCLIP, SigLIP2 (tam katalog)

Deney tarihi: 16 Aralık 2026. Önceki aşamalar: `../fashionclip/RAPOR.md` (alt katalog, üç model), `../fashionclip_full/RAPOR.md` (FashionCLIP tam indeks, görsel arama).

## 1. Sonuç

- FashionCLIP ve SigLIP2, metin aramasında CLIP'ten belirgin biçimde iyi.
- Uygulamanın gerçek arama kurallarıyla FashionCLIP ve SigLIP2 arasında **hiçbir kümede anlamlı fark yok**.
- SigLIP2'nin tek belirgin üstünlüğü: yalnız model koşulunda hibrit aramada ürün türü.
- FashionCLIP'in üstünlüğü: ürün açıklamasından aynı ürünü bulma.
- **Öneri: FashionCLIP.** Benzer başarı, daha az maliyet.

## 2. Koşullar

Üç modelin her biri 102.612 görsellik tam indekste aradı (CLIP'in eski indeksinde eksik 3 görsel sonuçlardan atlandı).

| Koşul | Açıklama |
|---|---|
| Model | Yalnız vektör araması + arka/yan filtresi. Hibrit: %35 görsel + %65 metin |
| Sistem | Uygulamanın arama kodu (`search_text.py`, `smart_search.py`) değiştirilmeden; yalnız indeks ve sorgu vektörü seçilen modelin. Ürün türü tahmini üçünde de CLIP'ten |

Türkçe sorgular uygulamanın kendi çevirisinden geçirildi ve üç modele aynı İngilizce metin verildi.

| Sorgu kümesi | Sayı | İçerik |
|---|---|---|
| metin_24 | 24 | El yapımı senaryolar |
| metin_96 | 96 | 16 ürün türü × 6 renk |
| hibrit_12 | 11 | El yapımı; bir senaryoda uygun sorgu görseli yok |
| hibrit_60 | 60 | 12 ürün türü × 5 renk; sorgu görseli rastgele |
| aciklama_200 | 200 | Ürün açıklaması → aynı ürün (İngilizce, yalnız giyim) |

Ölçütler (ilk 10 sonuç): **tür** = ürün türü doğru; **etiket** = tür + katalog renk etiketi; **piksel** = tür + görselin gerçek rengi. Ayakkabılarda renk etiketi olmadığı için etiket değeri düşük kalır.

`*` = %95 eşleştirilmiş bootstrap aralığı sıfırı içermiyor.

## 3. Metin araması

### metin_96 (en geniş metin kümesi)

| Koşul | Model | Tür | Etiket | Piksel |
|---|---|---|---|---|
| Model | CLIP | 0,523 | 0,123 | 0,362 |
| Model | FashionCLIP | 0,802 | 0,178 | 0,589 |
| Model | SigLIP2 | 0,829 | 0,183 | 0,594 |
| Model | SigLIP2, doğrudan Türkçe | 0,759 | 0,177 | 0,529 |
| Sistem | CLIP (mevcut) | 0,899 | 0,676 | 0,595 |
| Sistem | FashionCLIP | 0,969 | 0,676 | 0,695 |
| Sistem | SigLIP2 | 0,967 | 0,676 | 0,674 |

### metin_24

| Koşul | Model | Tür | Etiket | Piksel |
|---|---|---|---|---|
| Model | CLIP | 0,525 | 0,183 | 0,383 |
| Model | FashionCLIP | 0,825 | 0,275 | 0,658 |
| Model | SigLIP2 | 0,829 | 0,300 | 0,646 |
| Sistem | CLIP (mevcut) | 0,875 | 0,792 | 0,617 |
| Sistem | FashionCLIP | 0,967 | 0,792 | 0,729 |
| Sistem | SigLIP2 | 0,958 | 0,792 | 0,713 |

- FashionCLIP − CLIP (metin_96, sistem): tür +0,070*, piksel +0,100*.
- SigLIP2 − FashionCLIP: hiçbir metin ölçütünde anlamlı değil.
- SigLIP2'ye Türkçe doğrudan vermek çeviriden kötü (metin_96 tür −0,070*, piksel −0,065*). **Çeviri adımı korunmalı.**
- Sistem kuralları (renk etiketi, tür tercihi) her modeli ciddi biçimde yükseltiyor; kurallar kaldırılmamalı.

## 4. Hibrit arama

### hibrit_60

| Koşul | Model | Tür | Etiket | Piksel |
|---|---|---|---|---|
| Model | CLIP | 0,447 | 0,068 | 0,278 |
| Model | FashionCLIP | 0,603 | 0,102 | 0,382 |
| Model | SigLIP2 | 0,728 | 0,107 | 0,340 |
| Sistem | CLIP (mevcut) | 0,580 | 0,343 | 0,195 |
| Sistem | FashionCLIP | 0,630 | 0,378 | 0,230 |
| Sistem | SigLIP2 | 0,603 | 0,392 | 0,235 |

- Model koşulunda SigLIP2 tür ölçütünde FashionCLIP'ten iyi (+0,125*), piksel rengi ölçütünde fark anlamlı değil (−0,042).
- Sistem koşulunda bu üstünlük kayboluyor (−0,027).
- FashionCLIP − CLIP (sistem): tür +0,050*.

### hibrit_12

| Koşul | Model | Tür | Etiket | Piksel |
|---|---|---|---|---|
| Model | CLIP / FashionCLIP / SigLIP2 | 0,382 / 0,564 / 0,664 | 0,118 / 0,209 / 0,155 | 0,191 / 0,318 / 0,300 |
| Sistem | CLIP / FashionCLIP / SigLIP2 | 0,555 / 0,564 / 0,582 | 0,555 / 0,564 / 0,582 | 0,173 / 0,191 / 0,164 |

**Hibrit aramada renk hâlâ zayıf** (sistemde piksel ölçütü yaklaşık 0,2). Model değiştirmek bunu çözmüyor; sorun sıralama kurallarında veya görsel–metin birleştirmede.

## 5. Açıklamadan aynı ürünü bulma (200 sorgu)

| Model | Hit@1 | Hit@10 | MRR |
|---|---|---|---|
| CLIP | 0,025 | 0,130 | 0,049 |
| FashionCLIP | 0,100 | 0,350 | 0,167 |
| SigLIP2 | 0,070 | 0,225 | 0,116 |

FashionCLIP iki modelden de anlamlı biçimde iyi. Dikkat: açıklamalar uzundur ve kesilir (CLIP ve FashionCLIP 77, SigLIP2 64 belirteç); FashionCLIP zaten ürün açıklamalarıyla eğitilmiştir. Test bu yönden FashionCLIP'e yatkın olabilir.

## 6. Süre, bellek ve boyut (Apple M2, 16 GB)

| Ölçüm | CLIP | FashionCLIP | SigLIP2 |
|---|---|---|---|
| Vektör boyutu | 512 | 512 | 768 |
| İndeks boyutu | 210 MB | 210 MB | 315 MB |
| Vektörleme hızı (görsel/sn, yalnız model adımı) | 179 | 173 | 55 |
| Sorgu kodlama süreci (CPU; yükleme + 1 görsel + 1 metin) | 3,2 sn | 3,3 sn | 4,0 sn |
| Sorgu kodlama tepe belleği | 0,49 GB | 0,49 GB | 0,96 GB |
| Sistem arama adımı (ortanca, indeks yüklenmiş) | 0,46 sn | 0,56 sn | 0,61 sn |

Tam katalog vektörlemesi (gerçekleşen): FashionCLIP yaklaşık 7,5 dk (20.679 vektör hazırdı), tepe 1,9 GB. SigLIP2 yaklaşık 21 dk (31.189 vektör hazırdı; 71.423 yeni), tepe 4,3 GB.

SigLIP2 klasörü 635 MB, FashionCLIP klasörü 434 MB.

## 7. SigLIP2 indeks doğrulaması

102.612 vektör, 768 boyut; katalog sırası doğru; her dosya diskte; vektörler birim uzunlukta; bağımsız 200 örnekte en düşük kosinüs 0,9999998; kendini bulma %100. Eksik 3 görsel FashionCLIP ile aynı.

## 8. Model seçimi gerekçeleri

| Gerekçe | Dayanak |
|---|---|
| CLIP'ten iyi | Görsel arama (tam katalog), metin ve açıklama testleri |
| SigLIP2'den geri kalmıyor | Görsel aynı ürün (alt katalog) ve sistem koşulundaki metin/hibrit: anlamlı fark yok |
| Daha ucuz | İndeks 210/315 MB; sorgu belleği yarı; vektörleme yaklaşık 3 kat hızlı |
| Geçişi kolay | CLIP ile aynı boyut; `search_hybrid.py` içindeki 512 boyut denetimi değişmeden kalır |

SigLIP2'yi seçmek için gerekçe: hibrit aramada türü koruma önceliği ve sıralama ağırlıklarının SigLIP2'ye göre yeniden ayarlanması.

## 9. Sınırlılıklar

- **Sistem koşulu CLIP ölçeğine göre ayarlı.** Ağırlıklar ham kosinüse uygulanır. Metin–görsel kosinüs ortancası CLIP 0,33, FashionCLIP 0,35, SigLIP2 0,16. SigLIP2 bu yüzden dezavantajlı olabilir; yeniden ayarlanmış ağırlıklarla denenmedi.
- Metin ve hibrit testlerinde "doğru ürün" yok; tür ve renk uyumu ölçülür.
- hibrit_12 küçüktür (11).
- Çoklu karşılaştırma düzeltmesi yok.
- Gerçek kullanıcıların yazacağı serbest cümleler test edilmedi.
- Skorlar karşılaştırma içindir, sistemin doğruluk oranı değildir.

## 10. Uygulamaya geçmeden

1. Kapsam kontrolü ve tür tahmini CLIP'te kalsın (FashionCLIP gerçek kırpıklarda yanlış ret veriyor).
2. 0,65 düşük benzerlik eşiği yeniden belirlensin.
3. Metin kodlama ve görsel kodlama aynı modele (FashionCLIP) geçsin.
4. Hibrit renk zayıflığı ve renkli ayakkabı sorgusu ayrıca ele alınsın.

## 11. Tekrar çalıştırma

```
.venv/bin/python eval/embed_full_siglip2.py
.venv/bin/python eval/build_siglip2_index.py
.venv/bin/python eval/check_siglip2_index.py embed
.venv/bin/python eval/check_siglip2_index.py verify
.venv/bin/python eval/text_compare_prepare.py
.venv/bin/python eval/text_compare_search.py <clip|fashionclip|siglip2|siglip2tr>
.venv/bin/python eval/text_compare_report.py
.venv/bin/python eval/measure_query_process.py
```
