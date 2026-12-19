# Tıklayarak ürün seçmede renk uyumu ve renge duyarlı havuz (FashionCLIP)

> **Yayım notu:** Bu raporda anılan örnek ve deney görselleri (veri seti ürün fotoğraflarından ve gerçek fotoğraflardan türedikleri için) lisans ve gizlilik nedeniyle bu depoda yayımlanmamıştır; görsellere yapılan bağlantılar kaldırıldı. Raporun sayıları ve açıklamaları değişmemiştir.

Tarih: 18 Aralık 2026. Durum: dal `demo-hazirlik`, **commit edilmedi**, push yapılmadı. Yeni model veya embedding üretilmedi; segmentasyon maskesi ve kırpma kodu değişmedi.

## Sorun (mevcut sistemin nedenleri)
- Kırpık gerçek SegFormer maskesiyle kesiliyor (kod: `app.py` `crop_region`), ama renk, kırpığın piksellerinden 3 kümeli Lab histogramıyla ölçülüyordu. Bu ölçüm renk adı bilmiyor, parlaklığa duyarlı: bej sorguda gri 0,76, pembe 0,70, beyaz 0,50 puan aldı.
- Renk toplam puanda yalnızca %25 ve ön elemeden sonra devreye giriyordu; aday havuzu dardı (krem gömlek örneğinde en yakın 300 komşunun yalnızca 60'ı gömlek; katalogda 722 gömlekten yalnızca 35'i bej/krem baskın).

## Ne yapıldı (yalnızca "Ürün türünü aramaya kat" açıkken, yani tıklayarak seçme akışında)
1. **Renk uyumu** (`src/region_color.py`, `encode_text.py --region-color`): seçilen kırpığın mevcut FashionCLIP vektörü, `"a photo of a <renk> <tür>"` cümleleriyle 15 renkli dağılıma çevrilir. Aday ürünlerin dağılımı mevcut renk tablosundadır (`data/color_table_fc.npz`). İkisi, yakın renkleri kısmen sayan bir matrisle (bej-krem 0,8; krem-beyaz 0,6; kırmızı-bordo 0,6 …) karşılaştırılır. Uyum 0,25'in altındaysa (belirgin farklı renk ailesi) puan 0,12 düşer. Renk ağırlığı 0,25 → **0,15**.
2. **Renge duyarlı havuz**: aynı türde ve uyumu ≥ 0,5 olan ürünler **katalog genelinden** görsel benzerliğe göre eklenir, en çok **300** aday.
3. **Model/kesim/doku korunması**: görsel (FashionCLIP) ve şekil ağırlıkları aynı kaldı; bölge modunda doku (LBP/GLCM) terimi **0,08** ağırlıkla eklendi; farklı tür ürünlere 0,15 ceza uygulanır.
4. **Etiket hatası önlemi**: katalog alt türü bazen yanlış (ör. "sweaters" altında oxford gömlek). Genişletme ve tür eşleşmesinde, açıklama başka bir üst giyim türünü açıkça anıp hedefi anmıyorsa ürün hedef tür sayılmaz.
5. Kullanıcı metinde renk yazdıysa (ör. "siyah gömlek") bu mod devreye girmez; mevcut renk filtresi ve normal arama davranışı değişmedi.

Ayar seçimi (14 sorgu, otomatik ölçütle): renk ağırlığı 0,25'ten 0,15'e inince renk uyumu 0,886→0,865, görsel benzerlik 0,633→0,638. Doku 0,08: doku benzerliği 0,899→0,916. Bu ayarlar küçük örnekte seçildi, **deneyseldir**.

## Ölçüm düzeni
14 sorgu (kombin fotoğraflarından tıklanan gerçek kırpıklar): gömlek ×3 (krem, siyah, adaçayı yeşili), kazak ×3 (yeşil, pembe, beyaz), ceket ×2 (gri-bej blazer, siyah), pantolon ×2 (bej, lacivert), etek ×1 (kırmızı; kırpık bozuk), ayakkabı ×3 (lacivert, siyah, beyaz). Açık: 6, koyu: 5, diğer: 3. Üç varyant uygulamadaki gerçek adımlarla (encode_query → encode_text → search_hybrid) çalıştırıldı:
**Mevcut** · **Renk uyumu** (aşama 1) · **Renk uyumu + havuz** (aşama 1 + 2).

### Elle yargı (tek yargıç, kör A/B/C; ilk 10)
Renk = aynı renk ailesi (doğru / yakın: beyaz~krem, siyah~lacivert, bordo~kırmızı / yanlış). Kesim = model, yaka, kol yapısı, siluet kaynağa benziyor mu (uygun / kısmen / uzak). Kesim yargısı etek sorgusu için yapılmadı (kırpık bozuk): kesim sayıları 13 sorgu, 130 üründür.

| | Renk doğru | Renk yakın | Renk yanlış | Kesim uygun | Kesim kısmen |
|---|---|---|---|---|---|
| Mevcut | 67/140 (%48) | 43 | 30 (%21) | 86/130 (%66) | 43 |
| Renk uyumu | 79/140 (%56) | 50 | 11 (%8) | 80/130 (%62) | 49 |
| Renk uyumu + havuz | 102/140 (%73) | 36 | 2 (%1) | 73/130 (%56) | 56 |

Açık renkli kaynaklar (6): renk doğru %40 → %43 → %58, yanlış %27 → %8 → %3. Koyu kaynaklar (5): doğru %68 → %82 → %86, yanlış 0. Diğer canlı renkler (3): doğru %30 → %40 → %80, yanlış %47 → %20 → 0.

**Önemli:** renk hızla düzeldi ama kesim uyumu elle yargıda düştü (%66 → %62 → %56). Havuz genişletme, rengi tutturan ama yakın çekim / farklı pozlu veya slim-bol kesim gibi daha uzak ürünleri de getiriyor. Otomatik göstergeler (aşağıda) bu düşüşü göstermiyor; yargılar tek kişiden ve fark 130 üründe 13 ürün kadar. Bu, bir kesim kaybı olduğunu düşündürüyor, ölçülmüş kesin değer değil.

### Otomatik ölçütler (14 sorgu ortalaması)
| | Tür etiketi uyumu | Renk uyumu (tablo)* | Farklı aileden ürün | FashionCLIP görsel kosinüs | Siluet | Doku (LBP/GLCM) |
|---|---|---|---|---|---|---|
| Mevcut | 140/140 | 0,630 | 27 | 0,648 | 0,719 | 0,901 |
| Renk uyumu | 140/140 | 0,788 | 0 | 0,637 | 0,724 | 0,898 |
| Renk uyumu + havuz | 140/140 | 0,864 | 0 | 0,635 | 0,724 | 0,908 |

\* Renk uyumu aynı yöntemin kendi ölçütüdür (döngüsel); doğruluk kanıtı değil. Tür uyumu katalog etiketine dayanır ve etiketler gürültülü; elle bakışta yalnızca mevcut sistemde bir sonuç gerçekte başka türdü (kazak sorgusunda beyaz gömlek); son kodda bu hata görülmedi.

### Sorgu süreleri (üç alt süreç, soğuk başlangıç dahil)
| | Toplam medyan | Toplam en yüksek | Arama adımı medyan | Arama adımı en yüksek |
|---|---|---|---|---|
| Mevcut | 7,7 sn | 10,5 | 2,14 | 2,88 |
| Renk uyumu | 7,6 sn | 8,6 | 1,98 | 3,00 |
| Renk uyumu + havuz | 7,4 sn | 11,0 | 1,78 | 5,16 |

Ek maliyet ölçülmedi; tek yavaş değer (5,2 sn, kazak_beyaz) o çalıştırmadaki sistem yüküyle birlikte. Süre farkını kazanç olarak okumayın.

## Önce/sonra görselleri
- `eval/region_color/gorseller/<sorgu>.png`: üç varyant etiketli (kırmızı çerçeve = katalog etiketine göre farklı tür).
- `eval/region_color/gorseller/kor_0..6.png`: elle yargıda kullanılan kör sayfalar; anahtar `kor_anahtar.json`; yargılar `yargilar.py`.
- Ham sonuçlar: `sonuc.json`, `metrikler.json`, `metrikler.txt`.

## Sınırlar
- Tek yargıç, 14 sorgu; ayarlar aynı sorgularda seçildi. Bu doğruluk oranı değil, deneysel göstergedir.
- Katalogda çok sayıda krem/bej gömlek yok; en iyi sonuç bile çoğunlukla beyazdır ("yakın" sayıldı). Gri-bej blazerde en uyumlu ürünler griydi.
- Etek kırpığı segmentasyondan bozuk geldi; yalnızca renk için kullanılabildi. Segmentasyon maskesine dokunulmadı.
- Tablo bütün fotoğrafın rengini ölçer; modelin başka kıyafeti sonucu etkileyebilir (bej pantolonlu model gibi).
- Yalnızca "ürün türünü aramaya kat" açıkken çalışır; kutu kapatılırsa (düz görsel arama) eski yol sürer.
- Katalog türü etiketi kuralı yalnızca ust giyim (gömlek, bluz, kazak, tişört, ceket, sweatshirt, hırka) için çalışır.
- Tarayıcıda tıklayarak uçtan uca denenmedi; uygulamadaki çağrı biçimi aynı alt süreç komutlarıyla çalıştırıldı ve uygulamanın yüklenmesi test edildi.

## Tur 2 (18 Aralık 2026): kesim kaybını azaltma alternatifleri

Yöntem: 14 sorgu, tek yargıç (kör, numaralı sayfalar), "tam havuz"dan farklı ürünler yargılandı. Deneysel; doğruluk oranı değildir.

| Yöntem | Renk doğru | Renk yanlış | Kesim uygun |
|---|---|---|---|
| mevcut sistem (once) | %48 | %21 | %66 |
| full (renk + havuz, **seçilen**) | %73 | %1 | %56 |
| floor (görsel alt sınır, marj 0.06) | %70 | %3 | %58 |
| balanced (görsel ağırlık 0.25) | %69 | %3 | %56 |
| balanced 0.40 | %64 | %6 | %59 |
| floor + balanced 0.3 | %66 | %5 | %61 |
| full + siluet ağırlığı 0.3 | ~%70 | ~%4 | ~%55 |

Lazy (yalnız yetersizse genişlet): varsayılan eşikte "score" ile aynı listeleri verdi (11/14); sıkı eşikler yalnız otomatik ölçüldü, elle yargılanmadı.

Yeni 7 kombin fotoğrafı (ayar dışı, yalnız renk yargılandı, 70 ürün): once doğru/yakın %66, yanlış %34; full %94 / %6; floor06 %87 / %13.

Sonuç: hiçbir alternatif kesimi renk kaybetmeden anlamlı artırmadı (fark birkaç ürün; gürültü düzeyinde). Floor yeni sorgularda renk kaybettirdi. Varsayılan `full` korundu. Diğer modlar env/bayrakla denenebilir kalır. Tarayıcıdan uçtan uca test yapılmadı (Playwright kurulumu kapsam dışı bırakıldı).
