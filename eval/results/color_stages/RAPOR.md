# Renk eşleştirme ve hibrit arama: A, A+B, A+B+C

Tarih: 17 Aralık 2026 · dal `demo-hazirlik` · FashionCLIP, embeddingler ve FAISS indeksi değişmedi.

## Aşamalar

| Aşama | Değişiklik |
|---|---|
| Başlangıç | `bb08661` commit'indeki kod |
| A | Kırmızı/bordo, beyaz/krem, mavi/lacivert, pembe/fuşya ayrı renk. Modele doğru İngilizce ad gidiyor. Yakın tonlar ilişkili; "olmayan" ifadesi yakın tonu da eliyor |
| A+B | Kademeli puan: düz tam renk 1,00 · çok renkli üründe ana renk 0,60 · düz yakın ton 0,35 · ikincil renk 0,25 · çok renklide yakın ton 0,15. Desenli, çok renkli veya iki renkli istekte çok renkli ürün cezalandırılmıyor |
| A+B+C | Hibritte varsayılan metin ağırlığı %50; kaydırıcı açık geliyor, kapatılınca eski otomatik ayar |

## Test yöntemi

- 30 sabit sorgu: 14 metin, 12 görsel + metin, 4 görsel. Kaynak görseller bütün aşamalarda aynı (`sorgular.json`).
- Her aşama kendi kod kopyasıyla (`kod/`), uygulamadaki gibi ayrı süreçlerde çalıştırıldı.
- **Baskın renk:** ilk 10 sonuç gözle puanlandı. Sonuçlar karışık sırayla ve aşama bilgisi olmadan gösterildi; katalog etiketi kullanılmadı (`renk_puanlari.json`). Puanlayan yapay zekâ asistanıdır (Claude); insan doğrulaması yapılmadı. Kırık beyaz gibi sınır tonlarda yorum farkı olabilir.
- **Ürün türü:** katalog türü. **Görsel benzerlik:** kaynak görselle CLIP kosinüsü ve siluet benzerliği.
- Anlamlılık: eşleştirilmiş bootstrap, %95 aralık. Sorgu sayısı küçük; çoklu karşılaştırma düzeltmesi yok.

## Sonuçlar

| Ölçüt (ilk 10 ortalaması) | Başlangıç | A | A+B | A+B+C |
|---|---|---|---|---|
| **Metin (14)** | | | | |
| Doğru baskın renk | 0,600 | 0,843 | 0,850 | 0,850 |
| İlk sonuç doğru renk | 0,643 | 0,857 | 0,786 | 0,786 |
| İlk 3'te doğru renk | 0,619 | 0,952 | 0,881 | 0,881 |
| Ürün türü | 1,000 | 1,000 | 0,986 | 0,986 |
| Sorgu süresi, ortanca (sn) | 3,6 | 3,6 | 3,7 | 3,7 |
| **Görsel + metin (12)** | | | | |
| Doğru baskın renk | 0,200 | 0,300 | 0,475 | **0,792** |
| İlk sonuç doğru renk | 0,333 | 0,500 | 0,667 | **0,917** |
| İlk 3'te doğru renk | 0,306 | 0,389 | 0,556 | **0,833** |
| Ürün türü | 0,700 | 0,692 | 0,692 | 0,675 |
| Kaynakla CLIP benzerliği | 0,859 | 0,852 | 0,834 | 0,821 |
| Siluet benzerliği (10 sorgu) | 0,783 | 0,776 | 0,754 | 0,738 |
| Sorgu süresi, ortanca (sn) | 7,4 | 7,4 | 7,3 | 7,3 |
| **Görsel (4)** | aynı | aynı | aynı | aynı |

Anlamlı farklar:
- **Metin:** A rengi anlamlı artırdı (+0,24). B'nin metinde anlamlı etkisi yok; ilk sıralarda ortalama düştü.
- **Görsel + metin:** A (+0,10), B (+0,18) ve C (+0,32) rengi anlamlı artırdı.
- **Görsel + metin, bedel:** CLIP benzerliği 0,859 → 0,821 ve siluet benzerliği 0,783 → 0,738; ikisi de anlamlı düşüş. CLIP benzerliği rengi de içerdiği için düşüşün bir kısmı beklenir; siluet renkten bağımsızdır.
- **Ürün türü:** anlamlı fark yok.
- **Görsel arama:** renk sözlüğünü kullanmadığı için sonuçlar aynı.

## Yakın renkler: ilk 10'da doğru renk

| Sorgu | Başlangıç | A | A+B | A+B+C |
|---|---|---|---|---|
| kırmızı kazak ([görsel](gorseller/m01.jpg)) | 2 | 5 | 9 | 9 |
| bordo kazak ([görsel](gorseller/m02.jpg)) | 8 | 10 | 10 | 10 |
| kırmızı elbise ([görsel](gorseller/m03.jpg)) | 10 | 10 | 10 | 10 |
| bordo elbise ([görsel](gorseller/m04.jpg)) | 0 | 10 | 10 | 10 |
| beyaz pantolon ([görsel](gorseller/m05.jpg)) | 6 | 9 | 7 | 7 |
| krem pantolon ([görsel](gorseller/m06.jpg)) | 3 | 6 | 6 | 6 |
| mavi gömlek ([görsel](gorseller/m07.jpg)) | 9 | 10 | 10 | 10 |
| lacivert gömlek ([görsel](gorseller/m08.jpg)) | 1 | 10 | 7 | 7 |
| pembe etek ([görsel](gorseller/m09.jpg)) | 6 | 7 | 9 | 9 |
| fuşya etek ([görsel](gorseller/m10.jpg)) | 6 | 5 | 5 | 5 |
| bej ceket ([görsel](gorseller/m11.jpg)) | 9 | 9 | 9 | 9 |
| gri ceket ([görsel](gorseller/m12.jpg)) | 10 | 10 | 10 | 10 |
| kırmızı çizgili kazak ([görsel](gorseller/m13.jpg)) | 5 | 7 | 7 | 7 |
| beyaz spor ayakkabı ([görsel](gorseller/m14.jpg)) | 9 | 10 | 10 | 10 |
| görsel (kazak görseli) + kırmızı ([görsel](gorseller/h01.jpg)) | 0 | 2 | 6 | 8 |
| görsel (kazak görseli) + bordo ([görsel](gorseller/h02.jpg)) | 2 | 4 | 4 | 10 |
| görsel (pantolon görseli) + krem ([görsel](gorseller/h03.jpg)) | 0 | 1 | 3 | 5 |
| görsel (pantolon görseli) + beyaz ([görsel](gorseller/h04.jpg)) | 2 | 1 | 8 | 7 |
| görsel (gömlek) + lacivert ([görsel](gorseller/h05.jpg)) | 2 | 6 | 5 | 5 |
| görsel (gömlek) + mavi ([görsel](gorseller/h06.jpg)) | 5 | 5 | 8 | 10 |
| görsel (etek) + fuşya ([görsel](gorseller/h07.jpg)) | 0 | 3 | 3 | 5 |
| görsel (etek) + pembe ([görsel](gorseller/h08.jpg)) | 3 | 4 | 7 | 9 |
| görsel (ceket) + bej ([görsel](gorseller/h09.jpg)) | 0 | 0 | 1 | 6 |
| görsel (ceket) + gri ([görsel](gorseller/h10.jpg)) | 6 | 6 | 8 | 10 |
| görsel (spor ayakkabı) + beyaz ([görsel](gorseller/h11.jpg)) | 0 | 0 | 0 | 10 |
| görsel (spor ayakkabı) + kırmızı ([görsel](gorseller/h12.jpg)) | 4 | 4 | 4 | 10 |

Görsel sorgular (renk puanı yok): [g01](gorseller/g01.jpg), [g02](gorseller/g02.jpg), [g03](gorseller/g03.jpg), [g04](gorseller/g04.jpg).

## Test sırasında bulunan ve düzeltilen hata

İlk koşuda A, "Indigo" etiketini laciverte taşıyordu. Veri setinde bu etiket açık kot mavisi için de kullanılmış; B'de "lacivert gömlek" 10'da 2'ye düştü. Indigo maviye geri alındı ve etkilenen 4 sorgu yeniden çalıştırıldı (ilk koşu: `ozet_indigo_oncesi.json`). Bu düzeltme test sonucuna bakılarak yapıldı.

## Kalan sorunlar

- **B, yanlış tek renk etiketlerine daha çok güveniyor.** "Lacivert gömlek" A'da 10/10 iken A+B'de 7/10 (siyah çiçekli gömlekler "Navy" etiketli). "Beyaz pantolon" 9 → 7.
- **Krem, fuşya ve bej hâlâ zayıf** (6/10 ve altı). Katalog etiketleri ve pikselden renk ayrımı bu tonlarda güvenilir değil.
- **Bazı hibrit sorgularda ürün türü başlangıçtan beri yanlış:** kırpılmış kazak görselinden bluz, pantolon görselinden şort ve etek geliyor. Bu değişikliklerden kaynaklanmıyor.
- %50 ağırlık biçim benzerliğini bir miktar düşürüyor; kullanıcı kaydırıcıyla azaltabilir.
- D, E, F ve G uygulanmadı.

## Dosyalar ve yeniden üretme

`calistir.py` (arama), `sayfalar.py` (görseller), `degerlendir.py` (ölçüm) · `sorgular.json`, `sonuclar.json`, `renk_puanlari.json`, `puanlama_anahtari.json`, `ozet.json` · `gorseller/` · `kod/`
