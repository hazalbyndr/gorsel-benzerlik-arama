# Görsel + metin aramasında metnin etkisi (16 Aralık 2026)

**Soru:** Metnin ağırlığı ne olmalı; sonuç FashionCLIP ve SigLIP2'de değişiyor mu?

**Yöntem:** 71 "kıyafet fotoğrafı + renk adı" sorgusu, ilk 10 sonuç, iki model kendi indeksiyle ve aynı sıralama kurallarıyla (CLIP ürün türü ipucu dahil). "Benzerlik" hakemi CLIP'tir. Betik: `eval/measure_text_weight.py`; sayılar ve güven aralıkları: `summary.json`.

| Ağırlık | FC tür | FC etiket rengi | FC piksel rengi | FC benzerlik | S2 tür | S2 etiket rengi | S2 piksel rengi | S2 benzerlik |
|---|---|---|---|---|---|---|---|---|
| otomatik | 0,621 | 0,407 | 0,224 | 0,872 | 0,627 | 0,418 | 0,237 | 0,869 |
| %40 | 0,618 | 0,403 | 0,320* | 0,865* | 0,631 | 0,418 | 0,318* | 0,865* |
| %50 | 0,623 | 0,407 | 0,383* | 0,856* | 0,628 | 0,414 | 0,362* | 0,858* |
| %60 | 0,594 | 0,401 | 0,404* | 0,848* | 0,549* | 0,404 | 0,365* | 0,828* |
| %70 | 0,565* | 0,393 | 0,414* | 0,838* | 0,475* | 0,392* | 0,341* | 0,803* |
| %100 | 0,403* | 0,330* | 0,301 | 0,765* | 0,341* | 0,335* | 0,242 | 0,724* |

\* Aynı modelin otomatik ayarından farkın %95 bootstrap güven aralığı sıfırı içermiyor.

**Bulgular**
- %50'de piksel rengi otomatik ayara göre yükseliyor; ürün türü ve etiket rengi değişmiyor; benzerlik az düşüyor.
- %100 her iki modelde ürün türünü ve benzerliği belirgin düşürüyor.
- Otomatik, %40 ve %50'de iki model arasında tür ve renkte anlamlı fark yok. %60 ve üstünde FashionCLIP tür ve benzerlikte daha iyi.

**Sınırlar:** Yalnız kıyafet (ayakkabı yok) ve yalnız renk değiştirme sorguları. Ağırlık aynı sorgular üzerinde seçildi. Skorlar doğruluk oranı değil, bu ölçüm kümesindeki oranlardır. CLIP ürün türü ipucu olmadan yapılan ilk koşu SigLIP2'yi türde önde gösteriyordu; uygulamayı yansıtmadığı için kullanılmadı.

## Ayakkabı (16 Aralık 2026)

**Yöntem:** 60 sorgu (spor ayakkabı, bot, topuklu, babet, loafer; her birinden 12 katalog görseli + görselde olmayan bir renk adı, seed 42). Renk için bakılan aday sayısı 70 ve 300. Betik: `eval/measure_text_weight_shoes.py`; sayılar: `shoes/summary.json`.

| Aday : ağırlık | FC tür | FC ana renk | FC benzerlik | S2 tür | S2 ana renk | S2 benzerlik |
|---|---|---|---|---|---|---|
| 70 : otomatik | 0,748 | 0,410 | 0,925 | 0,750 | 0,432 | 0,917 |
| 70 : %50 | 0,720 | 0,780 | 0,898 | 0,720 | 0,700 | 0,893 |
| 70 : %70 | 0,618 | 0,947 | 0,872 | 0,538 | 0,895 | 0,822 |
| 70 : %100 | 0,335 | 0,973 | 0,785 | 0,072 | 0,848 | 0,645 |
| 300 : otomatik | 0,675 | 0,812 | 0,892 | 0,675 | 0,705 | 0,892 |
| 300 : %50 | 0,623 | 0,912 | 0,877 | 0,663 | 0,788 | 0,880 |

Arama süresi (FashionCLIP, ortanca, 10 sorgu): 70 adayda 0,42 sn, 300 adayda 1,84 sn (model yükleme hariç).

**Bulgular**
- 70 aday + %50, ana renk uyumunu otomatiğe göre 0,41'den 0,78'e çıkarıyor; tür farkı anlamlı değil.
- 300 aday rengi daha da artırıyor ama türü anlamlı biçimde düşürüyor ve yavaşlatıyor. %50 kullanılırsa gerek görülmedi.
- %50'de FashionCLIP renkte SigLIP2'den anlamlı biçimde iyi; tür aynı.

**Sınırlar:** Renk ölçütleri sıralamanın kullandığı piksel paletiyle aynı yöntemden gelir, renk ağırlığı yüksek ayarları kayırabilir. Katalog tür etiketlerinde hata var (ör. "Flats" altında topuklu sandalet). Ayar, ölçüldüğü sorgular üzerinde seçildi.
