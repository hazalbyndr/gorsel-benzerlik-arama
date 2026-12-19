# Renk filtresi raporu (FashionCLIP tabanlı)

> **Yayım notu:** Bu raporda anılan örnek ve deney görselleri (veri seti ürün fotoğraflarından ve gerçek fotoğraflardan türedikleri için) lisans ve gizlilik nedeniyle bu depoda yayımlanmamıştır; görsellere yapılan bağlantılar kaldırıldı. Raporun sayıları ve açıklamaları değişmemiştir.

Tarih: 18 Aralık 2026. Durum: dal `demo-hazirlik`, **commit edilmedi**, push yapılmadı.

## Ne yapıldı
- `src/build_color_table.py` mevcut FashionCLIP vektörlerinden 102.612 görsel × 15 renk olasılık tablosu üretir (`data/color_table_fc.npz`, 1,4 MB, ~7 sn). Yeni model/embedding yok, indeksler değişmedi.
- Sıkı filtre yalnız kırmızı, sarı, yeşil, mavi, mor, turuncu. Siyah, beyaz, bej, krem, pembe, bordo filtreye **alınmadı** (eski puanlama davranışı sürüyor).
- Renk "baskın" sayılma eşiği: olasılık ≥ 0,7 ve en yüksek renk hedef renk.
- Havuz genişletme: ilk adaylar 10'dan azsa tüm katalogdaki doğrulanmış ürünler görsel benzerliğe göre sıralanır, en çok 300 alınır. Yanlış renkle doldurma yok; 10'dan az ve 0 sonuç arayüzde açıklamayla gösterilir.
- Filtre açıkken sıralama görsel + metin + biçim benzerliğiyle yapılır; renk puanı ayrıca eklenmez.

## Yöntem seçimi (elle yargı, ~190 erkek görseli, 6 canlı renk)
| Yöntem | Kesinlik | Duyarlılık |
|---|---|---|
| Katalog etiketi | 0,22 | 0,28 |
| FashionCLIP sıfır-atış | 0,86 | 0,95 |
| Piksel tablosu | 0,71 | 0,70 |
| FashionCLIP + piksel | 0,98 | 0,65 |

Neden etiket kötü: DeepFashion renk etiketi ürün düzeyinde; bir ürünün tüm renk varyantları aynı etiketi taşıyor.

## Kadın giyim ve ayakkabı doğrulaması (12 renk, eşik 0,5'te)
Genel kesinlik 0,83, duyarlılık 0,97 (giyim 0,85/0,96; ayakkabı 0,81/0,97).
Siyah 1,00 · beyaz 1,00 · kırmızı 1,00 · mavi 1,00 · pembe 0,85 · yeşil 0,87 · bej 0,78 · krem 0,78 · turuncu 0,71 · sarı 0,67 (ayakkabıda 0,38, siyah-sarı çok renkli) · bordo 0,64 (kadında 0,33) · mor 0,64 (kadında 0,40).
Bu yüzden bordo, bej, krem, pembe henüz sıkı filtrede değil. Duyarlılık şişkin: havuzda az sayıda "ramak kala" ürün vardı.

## Katalog ürün türü etiketi hatasının etkisi
Elle etiketlenmiş 241 üst giyimde 47'sinde tür etiketi yanlıştı. Bu 47'nin %96'sında renk kararı doğru türle aynı çıktı (yalnız 2 değişiklik). Renk tahmini tür hatasından neredeyse etkilenmiyor.

## 24 sorguda önce/sonra
Aynı 4 görsel (ceket, kazak, pantolon, ayakkabı), aynı komut, metin ağırlığı %50. 18 renk sorgusu + 6 kontrol sorgusu (kürklü, deri ×3, uzun kollu, beyaz).

**Renk doğruluğu (ilk 10, kör A/B elle yargı):**
| | Doğru | Belirsiz | Yanlış |
|---|---|---|---|
| Önce | 59/180 (%33) | 29 | 92 (%51) |
| Sonra | 132/172 (%77) | 31 | 9 (%5) |

"Belirsiz": çok renkli, krem/açık ton gibi karar verilemeyenler. Sorgu bazlı döküm: `karsilastirma_ciktisi.txt`. Kör sayfalar: `gorseller/kor_0..5.png`, anahtar: `cache/kor_anahtar.json`.

**Sonuç sayısı:** 17 sorguda 10 → 10. "ceket + sarı" 10 → **2** (katalogda zaten yalnız 2 sarı ceket doğrulandı; önceki 10'un yalnız 3'ü sarıydı).

**Görsel benzerlik (ilk 10 ortalaması):** renk sorgularında FashionCLIP kosinüs 0,573 → 0,541, biçim 0,724 → 0,699. Yani benzerlik biraz düştü; bu beklenen bedel (yanlış renkte ama şekli yakın ürünler elendi). Kontrol sorguları: 0,556 → 0,556 ve 0,694 → 0,694.

**Kürklü / deri / uzun kollu / beyaz:** 6 kontrol sorgusunun hepsinde ilk 10 aynı sırada, değişmedi (beyaz sıkı renk değil).

**Süre:** ölçümde toplam medyan 8,62 → 7,23 sn, arama adımı 1,70 → 1,37 sn. Filtre ölçülebilir süre eklemedi; farkın büyük kısmı iki çalıştırma arasındaki sistem yükünden gelir. Süreyi kazanç olarak okumayın.

## Sınırlar (dürüstlük notu)
- Elle yargıları tek kişi (ben) verdim; kör yapıldı ama bağımsız ikinci yargıç yok. Yargılar doğruluk oranı değil, deneysel göstergedir.
- Örnekler küçük; 0,7 eşiği aynı küçük örneklerde seçildi. Erkek örneği yalnız ilk 4.000 katalog görseli.
- Kazak fotoğrafı sorgusunda tür çıkarılmadığı için ceket/pantolon da geliyor; bu ayrı ürün türü tanıma işi (`eval/type_recognition/RAPOR.md`), entegre edilmedi.
- Tablo `data/` altında ve git dışında: başka bilgisayarda `python src/build_color_table.py` (~7 sn). Katalog değişirse yeniden üretilmeli. Tabloda olmayan ürün filtre açıkken dışarıda kalır; tablo yoksa/yarımsa eski davranış sürer.
- Yarım kalan piksel tablosu (`data/color_table.npz`) ve piksel deneyi (`eval/color_filter/piksel/`) silinmedi.
- Mor ve turuncuda hâlâ hata var ("ceket mor" 10'un 3'ü yanlış, "ceket turuncu" 4'ü).
