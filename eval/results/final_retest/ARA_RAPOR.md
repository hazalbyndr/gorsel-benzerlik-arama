# Ara rapor: aşama 1 ve 2

Tarih: 20 Aralık 2026 · Kod: `giybul-final` (8d307eb) · Veri ve indeksler: ana klasör, salt okunur · Apple M2, 16 GB
Bu rapor ölçülmüş değerleri içerir. Hiçbir kod, ağırlık, indeks veya önceki rapor değiştirilmemiştir. Tahmini değer yoktur.

## 1. Ana sonuç: %82,1 → %63,2 düşüşünün nedeni

Önceki raporda iki sayı **farklı "doğru ürün" tanımlarıyla** hesaplanmıştı (`karsilastir.py`: ham koşulda `relevant`, filtre ve uygulama koşulunda `visible`).
Tanımı sabit tutunca düşüş **kaybolur, yön tersine döner**:

| FashionCLIP giyim, Hit@10 | Eski küme (seed 42, n=291) | Yeni küme (seed 2026, n=400) |
|---|---|---|
| Yalnız FAISS, **tüm görünümler doğru** (önceki rapordaki "ham") | **0,821** | 0,807 |
| Uygulama (tam yeniden sıralama + ön görünüm filtresi), **tüm görünümler doğru** (önceki rapordaki "uygulama") | **0,632** | 0,647 |
| Yalnız FAISS, **yalnız ön görünüm doğru** | 0,588 | 0,593 |
| Uygulama, **yalnız ön görünüm doğru** | 0,632 | 0,647 |

- Eski kümede %82,1 ve %63,2 aynen yeniden üretildi. Bu, ölçümün tekrarlanabilir olduğunu gösterir.
- **Neden:** Uygulama filtresi arka ve yan görünümleri sonuçtan çıkarır. "Tüm görünümler doğru" tanımında bu fotoğraflar doğru sayıldığı için filtre onları kaybettirir: filtresiz ilk 10'da arka/yan görünümde doğru ürünü olan sorgu sayısı 203/291 (eski) ve 291/400 (yeni); filtre sonrası 0 ve 1.
- Ön görünüm filtresi ön görünümdeki doğru ürünü elemez (ön görünümde doğru ürünü ilk 10'da olan sorgu: 176 → 184 eski, 238 → 259 yeni).
- **Aynı tanımla (yalnız ön görünüm) uygulama, yalnız FAISS'ten yüksek:** Hit@10 +0,055 [+0,020, +0,092] (yeni), +0,045 [−0,003, +0,093] (eski, aralık sıfırı içeriyor). Önceki rapordaki ham − uygulama farkı (eski küme +0,189 [+0,134, +0,244]) tanım farkından gelir; aynı tanımda fark yoktur veya uygulama lehinedir.
- Elenen ürün: aday havuzu 100'de ön görünümde doğru ürünü bulunan sorgu 314/400 (yeni), 231/291 (eski). Hit@10 bunun altında kalan kısım, FAISS'in doğru ürünü ilk 100'e getirememesidir (aşama 2, §3).

**Sunumda önerilen ifade:** "Ham sıralamayla uygulama sıralaması aynı ilgili ürün tanımıyla karşılaştırıldığında uygulama, giyimde Hit@10'u %59,3'ten %64,7'ye çıkarıyor (yeni küme). Önceki %82,1 → %63,2 düşüşü farklı doğru tanımlarının karşılaştırılmasından kaynaklanıyordu."

## 2. Yeni test grubu ve bağımsızlık

| Madde | Değer |
|---|---|
| Seed / hedef | 2026 / giyimde 400, ayakkabıda 400 sorgu |
| Geçerli sorgu | giyim 400 (5 aday ön görünümde doğru ürünü olmadığı için atlandı), ayakkabı 400 |
| Dışlanan ürün grupları | giyim 369 (seed 42 n=300, seed 1 n=20, metin/hibrit ve önceki sonuç dosyalarında sorgu olarak geçenler), ayakkabı 380 |
| Eski gruplarla ürün grubu çakışması | **0** (giyim ve ayakkabı); aynı ürüne ait farklı fotoğraf iki küme arasında da yok |
| Ortalama ilgili görsel / sorgu | giyim 3,10 (ön görünümde 1,43), ayakkabı 1,94 |
| Doğrulanamayan | Elle denenen ama hiçbir dosyada kaydı olmayan örnekler (arayüz denemeleri, `data/queries/` altındaki 133 yüklenmiş görsel katalogla eşlenmedi). **Bağımsızlık düzeyi: kayıtlı tüm önceki sorgulara göre tam, kayıtsız elle denemelere göre doğrulanamadı.** |
| Önceki geliştirmede kullanılan ağırlıklar | Renk 0,25, doku 0,05, şekil 0,05 önceki sorgu kümeleri üzerinde ayarlanmış olabilir; yeni küme bu ayara karşı bağımsız bir sınamadır. |

Alt kategori dağılımı `ham/yeni_sorgular.json` içinde.

## 3. Aşama 2: FashionCLIP aşama analizi (havuz 100; her satır bir önceki satırdan farkı)

### Giyim (yeni küme n=400; ilgili = yalnız ön görünüm; Hit@10 [%95 aralık])

| Aşama | Filtresiz | Ön görünüm filtreli |
|---|---|---|
| Yalnız FAISS | 0,593 [0,545–0,640] | 0,627 [0,580–0,675] |
| + renk | 0,620 [0,573–0,667] | 0,660 [0,613–0,705] |
| + renk + doku | 0,615 | 0,662 |
| + renk + şekil | 0,608 | 0,645 |
| Uygulama formülü (renk + doku + şekil) | 0,595 [0,545–0,642] | **0,647 [0,603–0,693]** |

Eşleştirilmiş farklar (`tablolar/asama2_eslesmis_farklar.md`):

- Renk eklemek: +0,028 [−0,007, +0,062] (yeni), +0,034 [−0,010, +0,082] (eski): **anlamlı değil**.
- Doku eklemek: −0,005 [−0,018, +0,007]; şekil eklemek: −0,013 [−0,030, +0,003]: **ölçülebilir katkı yok**.
- Yalnız ön görünüm filtresi: +0,035 [+0,018, +0,055] (yeni), +0,031 [+0,014, +0,052] (eski): **anlamlı iyileşme, en güvenilir katkı**.
- Hit@1 renk ekleyince belirgin artıyor (ön görünüm tanımı, filtresiz 0,185 → 0,240; filtreli 0,307 → 0,400).
- **Ürün türü uyumu** (ilk 10, sorgu türüyle aynı): yalnız FAISS 0,714 → renk eklenince 0,656 → uygulama 0,651. Renk sinyali ürün türü uyumunu **düşürüyor** (aralıklar ayrı).
- **Ürün türü önceliği:** Görsel aramada sıralamaya girmiyor. `search_faiss.py` türü yalnızca `infer_kind` ile etiketliyor. Bu yüzden ayrı bir aşama olarak ölçülemez; yukarıdaki tür uyumu ölçümü onun yerine geçmez.

### Ayakkabı (yeni küme n=400; ilgili = aynı modelin başka rengi; Hit@10)

| Aşama | Hit@10 [%95 aralık] |
|---|---|
| Yalnız FAISS | **0,733 [0,688–0,777]** |
| + renk | 0,460 [0,412–0,510] |
| + renk + doku | 0,458 |
| + renk + şekil | 0,468 |
| Uygulama formülü | 0,470 [0,420–0,520] |

- Renk eklemek Hit@10'u **−0,273 [−0,318, −0,228]** (yeni) ve −0,277 [−0,327, −0,227] (eski) değiştiriyor. Doku ve şekil etkisiz.
- Ön görünüm filtresi ayakkabıda etkisiz (tek görünüm).
- **Yorum (ölçülmemiş varsayım):** Bu testin doğru cevabı "aynı ürünün başka rengi". Renk benzerliği sorguyla aynı renkteki *başka* ürünleri öne çıkarır, ayrıca aynı ürünün farklı renklerini geriye iter. Yani bu düşüş, test tanımıyla renk sinyalinin zıt yönde çalışmasıyla uyumlu. "Görsel olarak benzer ürün bulma" amacı için kötü olduğu anlamına gelmez. Bunu ayırt edecek insan değerlendirmesi veya renk uyumu metriği aşama 3'te bakılacak.

### Aday havuzu büyüklüğü (Hit@10, uygulama = tam + filtre)

| Havuz | Giyim yeni (ön görünüm) | Giyim yeni (tüm görünüm) | Ayakkabı yeni |
|---|---|---|---|
| 20 | 0,640 | 0,665 | 0,537 |
| 50 | 0,647 | 0,647 | 0,477 |
| 100 | 0,647 | 0,647 | 0,470 |
| 200 | 0,640 | 0,640 | 0,465 |
| 500 | 0,640 | 0,640 | 0,465 |

- Giyimde havuzu 100'den büyütmek Hit@10'u iyileştirmiyor (0,647 → 0,640). 20'ye küçültmek de anlamlı kayıp yaratmıyor.
- Havuzda doğru ürünün bulunma üst sınırı: ilk 100'de giyim (ön görünüm) 0,785, ilk 500'de 0,900; ayakkabıda ilk 100'de 0,945. Havuz büyüdükçe doğru ürün havuza giriyor ama yeniden sıralama onu ilk 10'a taşıyamıyor.

## 4. Aşama 1: dört model, ortak 102.612 katalog, yeni küme (seed 2026)

Aynı sorgular, aynı katalog satırları ve aynı yeniden sıralama kodu; CLIP indeksi 102.612 satıra indirildi. Hepsi ölçüldü. Hit@k ve MRR için %95 bootstrap aralığı `tablolar/asama1_tablolar.md` içinde; Recall@10 = bulunan ilgili sayısı / toplam ilgili sayısı, Precision@10 = bulunan / 10 (ilgili sayısı 1–3 olduğu için üst sınırı 0,1–0,3).

### Giyim, uygulama koşulu, ilgili = yalnız ön görünüm (n=400)
| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0.235 [0.195–0.278] | 0.370 [0.323–0.417] | 0.383 [0.335–0.430] | 0.490 [0.440–0.540] |
| hit@5 | 0.400 [0.352–0.448] | 0.562 [0.515–0.610] | 0.578 [0.527–0.625] | 0.645 [0.598–0.690] |
| hit@10 | 0.453 [0.403–0.500] | 0.647 [0.600–0.695] | 0.650 [0.603–0.698] | 0.710 [0.665–0.755] |
| recall@10 | 0.382 [0.338–0.427] | 0.568 [0.525–0.612] | 0.566 [0.522–0.611] | 0.628 [0.585–0.672] |
| precision@10 | 0.053 [0.047–0.060] | 0.080 [0.073–0.087] | 0.081 [0.074–0.087] | 0.090 [0.083–0.097] |
| mrr | 0.301 [0.261–0.341] | 0.457 [0.414–0.500] | 0.469 [0.426–0.512] | 0.560 [0.516–0.604] |
| tur | 0.537 | 0.651 | 0.693 | 0.709 |
| renk_palet | 0.731 | 0.724 | 0.723 | 0.720 |
| renk_etiket | 0.386 | 0.428 | 0.428 | 0.452 |

### Giyim, ham koşul, ilgili = yalnız ön görünüm (n=400)
| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0.107 [0.077–0.138] | 0.185 [0.147–0.223] | 0.203 [0.165–0.242] | 0.275 [0.233–0.320] |
| hit@5 | 0.275 [0.233–0.318] | 0.505 [0.458–0.555] | 0.505 [0.457–0.555] | 0.632 [0.585–0.677] |
| hit@10 | 0.360 [0.315–0.407] | 0.593 [0.545–0.640] | 0.580 [0.532–0.627] | 0.698 [0.652–0.743] |
| recall@10 | 0.287 [0.247–0.327] | 0.505 [0.461–0.549] | 0.485 [0.441–0.529] | 0.595 [0.553–0.638] |
| precision@10 | 0.041 [0.035–0.047] | 0.072 [0.065–0.078] | 0.069 [0.062–0.075] | 0.085 [0.079–0.092] |
| mrr | 0.181 [0.151–0.213] | 0.312 [0.276–0.349] | 0.333 [0.296–0.371] | 0.415 [0.376–0.453] |
| tur | 0.613 | 0.739 | 0.770 | 0.791 |
| renk_palet | 0.608 | 0.634 | 0.618 | 0.634 |
| renk_etiket | 0.436 | 0.530 | 0.556 | 0.589 |

### Ayakkabı, uygulama koşulu (n=400)
| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0.077 [0.052–0.105] | 0.190 [0.152–0.228] | 0.210 [0.170–0.250] | 0.228 [0.188–0.270] |
| hit@5 | 0.147 [0.113–0.182] | 0.380 [0.333–0.427] | 0.468 [0.417–0.517] | 0.477 [0.430–0.527] |
| hit@10 | 0.210 [0.170–0.253] | 0.470 [0.422–0.520] | 0.550 [0.500–0.600] | 0.565 [0.517–0.613] |
| recall@10 | 0.144 [0.113–0.175] | 0.348 [0.306–0.391] | 0.426 [0.381–0.469] | 0.446 [0.403–0.489] |
| precision@10 | 0.024 [0.019–0.028] | 0.059 [0.052–0.066] | 0.073 [0.066–0.082] | 0.076 [0.068–0.084] |
| mrr | 0.110 [0.084–0.139] | 0.274 [0.237–0.313] | 0.313 [0.275–0.351] | 0.331 [0.294–0.370] |
| tur | 0.816 | 0.873 | 0.892 | 0.892 |
| renk_palet | 0.779 | 0.744 | 0.740 | 0.736 |
| renk_etiket | yok | yok | yok | yok |

### Ayakkabı, ham koşul (n=400)
| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0.190 [0.152–0.230] | 0.403 [0.355–0.450] | 0.540 [0.490–0.588] | 0.468 [0.420–0.515] |
| hit@5 | 0.350 [0.302–0.398] | 0.647 [0.600–0.693] | 0.787 [0.748–0.825] | 0.775 [0.735–0.815] |
| hit@10 | 0.425 [0.375–0.472] | 0.733 [0.688–0.777] | 0.885 [0.853–0.915] | 0.855 [0.820–0.887] |
| recall@10 | 0.314 [0.273–0.355] | 0.625 [0.582–0.667] | 0.806 [0.771–0.839] | 0.778 [0.742–0.813] |
| precision@10 | 0.052 [0.045–0.058] | 0.107 [0.098–0.116] | 0.142 [0.132–0.152] | 0.138 [0.128–0.148] |
| mrr | 0.253 [0.216–0.291] | 0.506 [0.465–0.549] | 0.647 [0.608–0.685] | 0.599 [0.559–0.637] |
| tur | 0.832 | 0.887 | 0.909 | 0.907 |
| renk_palet | 0.645 | 0.631 | 0.601 | 0.611 |
| renk_etiket | yok | yok | yok | yok |

Eşleştirilmiş Hit@10 farkları (giyimde ham satırları "tüm görünümler doğru", uygulama satırları "yalnız ön görünüm" tanımıyla; anahtar adlarındaki `tum`/`on` bunu gösterir. Tam tablo: `tablolar/asama1_ozet.json`):

| Karşılaştırma | Fark [%95] |
|---|---|
| giyim|ham|tum|hit@10|fashionclip-clip | +0.182 [+0.138, +0.228] |
| giyim|uygulama|on|hit@10|fashionclip-clip | +0.195 [+0.150, +0.240] |
| giyim|ham|tum|hit@10|siglip2-fashionclip | +0.018 [-0.013, +0.050] |
| giyim|uygulama|on|hit@10|siglip2-fashionclip | +0.003 [-0.033, +0.037] |
| giyim|ham|tum|hit@10|marqo-fashionclip | +0.105 [+0.072, +0.140] |
| giyim|uygulama|on|hit@10|marqo-fashionclip | +0.062 [+0.025, +0.100] |
| giyim|ham|tum|hit@10|marqo-siglip2 | +0.087 [+0.058, +0.120] |
| giyim|uygulama|on|hit@10|marqo-siglip2 | +0.060 [+0.030, +0.092] |
| ayakkabi|ham|ayni_urun|hit@10|fashionclip-clip | +0.307 [+0.263, +0.352] |
| ayakkabi|uygulama|ayni_urun|hit@10|fashionclip-clip | +0.260 [+0.217, +0.305] |
| ayakkabi|ham|ayni_urun|hit@10|siglip2-fashionclip | +0.152 [+0.113, +0.193] |
| ayakkabi|uygulama|ayni_urun|hit@10|siglip2-fashionclip | +0.080 [+0.050, +0.113] |
| ayakkabi|ham|ayni_urun|hit@10|marqo-fashionclip | +0.122 [+0.090, +0.158] |
| ayakkabi|uygulama|ayni_urun|hit@10|marqo-fashionclip | +0.095 [+0.062, +0.128] |
| ayakkabi|ham|ayni_urun|hit@10|marqo-siglip2 | -0.030 [-0.058, -0.003] |
| ayakkabi|uygulama|ayni_urun|hit@10|marqo-siglip2 | +0.015 [-0.013, +0.043] |

## 5. Güvenilirlik notları

- n=400 sorguyla Hit@10 aralığı yaklaşık ±0,045. Modeller arasında yakın farklar (örnek: giyimde FashionCLIP ve SigLIP2 uygulama koşulunda) anlamlı sayılmamalı. Anlamlılık için tablodaki eşleştirilmiş aralıklara bakıldı.
- Çoklu karşılaştırma düzeltmesi uygulanmadı.
- Otomatik doğru cevap = katalogdaki ürün kimliği. İnsan değerlendirmesi yok; "benzer ama başka ürün" sonuçlar yanlış sayılır, bu yüzden değerler görsel benzerliğin alt sınırıdır.
- Ayakkabıda renk etiketi katalogda yok; `renk_etiket` rapor edilmedi. Renk palet benzerliği piksel tabanlı.
- Ağırlıklar ve eşikler CLIP ailesine göre ayarlıydı; SigLIP2 ve Marqo için yeniden ayarlanmadı.

## 6. Sonraki adımlar

Aşama 3–7 (görsel benzerlik özellikleri, hibrit ve metin, gerçek fotoğraflar, performans, nihai raporlar) onay beklemeden sürüyor.

## 7. Dosyalar

`ham/` (ham sorgu sonuçları, günlükler), `tablolar/` (özet JSON ve Markdown), `kod/` (betikler). Tekrar için: `kod/yeni_sorgular.py` → `kod/asama1_dort_model.py` → `kod/ozetle_asama1.py`; `kod/asama2_fashionclip_asamalar.py`, `kod/eski_sorgular.py` → `kod/ozetle_asama2.py`, `kod/eslesmis_farklar_asama2.py`. Çalıştırma: ana klasörün `.venv` Python'u ile.
