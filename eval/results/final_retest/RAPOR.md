# GiyBul: nihai yeniden değerlendirme raporu

20 Aralık 2026 · `giybul-final` (8d307eb) · Apple M2, 16 GB · Yöntem ayrıntıları: `METODOLOJI.md` · Sunumda kullanılabilecek özet: `SUNUM_SONUCLARI.md`

Bu rapordaki her sayı bu çalışmada yeniden ölçülmüştür; önceki sonuçlar yeni sonuç olarak kullanılmamış, yalnız karşılaştırma için anılmıştır. Değerler belirli test kümelerindeki oranlardır, sistemin genel doğruluk oranı değildir. İnsan değerlendirmesi yapılmamıştır. Tahmini değer kullanılmamıştır.

## 0. Özet

1. **%82,1 → %63,2 düşüşü bir tanım farkıdır.** Ham sıralamada arka/yan görünümler de doğru sayılmış, uygulamada filtre bunları çıkarmıştı. Aynı tanımla uygulama, yalnız FAISS'ten giyimde daha iyi (Hit@10 0,593 → 0,647; yeni küme).
2. **Giyimde uygulamaya katkı verenler:** ön görünüm filtresi (anlamlı) ve renk (Hit@1'i artırıyor, Hit@10 farkı anlamlı değil). Doku ve şekil ölçülebilir katkı vermiyor.
3. **Ayakkabıda renk sinyali "aynı modelin başka rengi" testinde Hit@10'u 0,733'ten 0,460'a düşürüyor.** Bu testin amacına ters çalışıyor; "benzer renkli ürün" amacı için ayrıca insan değerlendirmesi gerekir.
4. **Dört model (yeni küme, uygulama koşulu):** Marqo giyimde en iyi (FashionCLIP'e göre +0,062 [+0,025, +0,100]); FashionCLIP ile SigLIP2 giyimde ayırt edilemiyor (+0,003 [−0,033, +0,037]); ayakkabıda SigLIP2 ve Marqo FashionCLIP'ten iyi, birbirlerinden ayırt edilemiyor; CLIP tüm testlerde belirgin geride.
5. **Maliyet:** FashionCLIP ile CLIP aynı hız ve bellekte; SigLIP2 ve Marqo kodlamada yaklaşık 2–3 kat bellek, toplu vektörlemede yaklaşık 3,4 kat yavaş, indeks 1,5 kat büyük.
6. **Uygulama bulgusu:** "bisiklet yaka" metni kapsam dışı sayılıyor (kelime "bisiklet" kapsam dışı listesinde); Türkçede bisiklet yaka çok yaygın bir ifade. Düzeltilmedi.
7. **FashionCLIP seçimi hâlâ savunulabilir bir denge tercihidir, en yüksek doğruluk tercihi değildir** (bkz. §9).

## 1. Ham model başarısı ile uygulama başarısı farkı
: %82,1 → %63,2 düşüşünün nedeni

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
 ve bağımsızlık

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


## 3. FashionCLIP aşama analizi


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


## 4. Dört model karşılaştırması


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


Ek tablolar (tüm koşullar ve her iki ilgili-ürün tanımı, %95 aralıklarla): `tablolar/asama1_tablolar.md`.

## 5. Görsel benzerlik özellikleri (aynı ürün kimliğinin ötesi)

Katalog etiketi olan özellikler için otomatik uyum (yeni küme, n=400+400; ilk 10'daki oran, %95 aralık). **Giyimde kategori uyumu yalnız giyim sonuçları döndüğü için 1,000 (bilgi vermez).**

| Küme | Koşul | Özellik | clip | fashionclip | siglip2 | marqo |
|---|---|---|---|---|---|---|
| giyim | ham | kategori | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] |
| giyim | ham | alt_kategori | 0.595 [0.566–0.623] | 0.720 [0.691–0.747] | 0.753 [0.726–0.780] | 0.775 [0.750–0.801] |
| giyim | ham | urun_turu | 0.613 [0.584–0.642] | 0.739 [0.712–0.765] | 0.770 [0.743–0.797] | 0.791 [0.765–0.816] |
| giyim | ham | ana_renk_etiket | 0.436 [0.411–0.462] | 0.530 [0.503–0.558] | 0.556 [0.529–0.583] | 0.589 [0.563–0.615] |
| giyim | ham | renk_paleti | 0.608 [0.599–0.617] | 0.634 [0.624–0.643] | 0.618 [0.608–0.628] | 0.634 [0.625–0.644] |
| giyim | uygulama | kategori | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] |
| giyim | uygulama | alt_kategori | 0.518 [0.490–0.545] | 0.630 [0.602–0.659] | 0.670 [0.642–0.698] | 0.686 [0.658–0.714] |
| giyim | uygulama | urun_turu | 0.537 [0.509–0.567] | 0.651 [0.624–0.678] | 0.693 [0.666–0.720] | 0.709 [0.681–0.736] |
| giyim | uygulama | ana_renk_etiket | 0.386 [0.360–0.412] | 0.428 [0.402–0.455] | 0.428 [0.403–0.453] | 0.452 [0.425–0.479] |
| giyim | uygulama | renk_paleti | 0.731 [0.722–0.740] | 0.724 [0.715–0.733] | 0.723 [0.713–0.732] | 0.720 [0.710–0.729] |
| ayakkabi | ham | kategori | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] |
| ayakkabi | ham | alt_kategori | 0.718 [0.688–0.748] | 0.811 [0.785–0.835] | 0.841 [0.818–0.863] | 0.839 [0.815–0.862] |
| ayakkabi | ham | urun_turu | 0.832 [0.806–0.857] | 0.887 [0.865–0.907] | 0.909 [0.890–0.926] | 0.907 [0.887–0.924] |
| ayakkabi | ham | renk_paleti | 0.645 [0.633–0.657] | 0.631 [0.618–0.644] | 0.601 [0.587–0.614] | 0.611 [0.598–0.625] |
| ayakkabi | uygulama | kategori | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] | 1.000 [1.000–1.000] |
| ayakkabi | uygulama | alt_kategori | 0.683 [0.651–0.713] | 0.786 [0.759–0.812] | 0.807 [0.782–0.833] | 0.809 [0.784–0.833] |
| ayakkabi | uygulama | urun_turu | 0.816 [0.788–0.842] | 0.873 [0.851–0.896] | 0.892 [0.871–0.911] | 0.892 [0.872–0.911] |
| ayakkabi | uygulama | renk_paleti | 0.779 [0.768–0.789] | 0.744 [0.733–0.755] | 0.740 [0.728–0.752] | 0.736 [0.725–0.747] |

- Desen, doku ve silüet için güvenilir etiket olmadığından **oran üretilmedi**. `ornekler/insan_degerlendirme/` altında 40 sorgu × 4 sistem (sistem adları karıştırılmış) için görsel sayfalar ve boş puanlama formu hazırlandı; puanlama yapılmadı.
- Uygulama sıralaması renk paleti benzerliğini artırıyor (giyim 0,634 → 0,724 FashionCLIP), ancak katalog renk etiketi uyumunu ve ürün türü uyumunu düşürüyor. Bu, renk sinyalinin görsel palete odaklanıp etiketli ana rengi ve türü zayıflattığına işaret eder; nedeni ayrıca incelenmedi.

## 6. Gerçek kullanıcı fotoğrafları (geliştirmede kullanıldı)

**Uyarı:** 21 fotoğraf / 34 kırpma geliştirme sırasında kullanılmıştır; bu bölüm bağımsız bir test değildir. Doğru ürün kimliği yoktur; yalnız ürün türü uyumu ve renk paleti ölçülür. Yeni gerçek fotoğraf testi yapılmadı.

Kırpma sayısı (yinelenenler çıkarıldıktan sonra): 34 / 36

| Koşul | Ölçüt | clip | fashionclip | siglip2 | marqo |
|---|---|---|---|---|---|
| ham | tur | 0.409 [0.291–0.529] | 0.538 [0.421–0.653] | 0.506 [0.391–0.627] | 0.491 [0.382–0.603] |
| ham | renk_palet | 0.517 [0.467–0.568] | 0.572 [0.524–0.620] | 0.556 [0.506–0.605] | 0.567 [0.519–0.615] |
| filtre | tur | 0.391 [0.282–0.512] | 0.506 [0.394–0.618] | 0.521 [0.400–0.647] | 0.471 [0.353–0.591] |
| filtre | renk_palet | 0.500 [0.448–0.553] | 0.559 [0.509–0.607] | 0.552 [0.504–0.597] | 0.562 [0.512–0.613] |
| uygulama | tur | 0.332 [0.226–0.447] | 0.500 [0.388–0.612] | 0.485 [0.371–0.597] | 0.415 [0.306–0.526] |
| uygulama | renk_palet | 0.689 [0.641–0.736] | 0.706 [0.659–0.752] | 0.713 [0.666–0.756] | 0.715 [0.666–0.758] |

Aralıklar geniştir; modeller arasında anlamlı fark gösterilemez. CLIP'in tür uyumu en düşük görünüyor.

## 7. Güncel FashionCLIP uygulaması: görsel, metin ve hibrit modlar

Başarı ölçütleri etiket/açıklama tabanlı alt sınırlardır; vaka sayıları küçüktür (ayrıntı: `METODOLOJI.md` §8). Kaynaklar yeni sorgu kümesinden; geliştirmede kullanılan örnekler yoktur.

### Hibrit arama: istenen değişiklik ve korunan özellikler

| Değişiklik tipi | n | İstenen özellik (ilk 10 oranı) | Yalnız görsel (aynı kaynak) | İlk 10'da en az 1 | Renk korunması (hibrit / yalnız görsel) | Tür korunması (hibrit / yalnız görsel) | Başarısız çalışma |
|---|---|---|---|---|---|---|---|
| renk | 12 | 0.558 [0.392–0.725] | 0.033 [0.000–0.075] | 1.000 [1.000–1.000] | – | 0.367 [0.117–0.617] / 0.717 [0.567–0.842] | 0 |
| desen | 11 | 0.273 [0.109–0.464] | 0.018 [0.000–0.045] | 0.727 [0.455–1.000] | 0.390 [0.230–0.550] / 0.480 [0.300–0.680] | 0.545 [0.273–0.818] / 0.673 [0.491–0.845] | 0 |
| kol | 12 | 0.667 [0.492–0.817] | 0.167 [0.058–0.308] | 0.917 [0.750–1.000] | 0.236 [0.100–0.391] / 0.373 [0.255–0.518] | 0.592 [0.342–0.842] / 0.658 [0.483–0.817] | 0 |
| yaka | 8 | 0.250 [0.138–0.375] | 0.100 [0.025–0.175] | 1.000 [1.000–1.000] | 0.217 [0.083–0.383] / 0.300 [0.167–0.517] | 0.750 [0.375–1.000] / 0.825 [0.650–0.975] | 3 |
| tür | 12 | 0.742 [0.500–0.967] | 0.075 [0.000–0.175] | 0.833 [0.583–1.000] | 0.509 [0.336–0.700] / 0.600 [0.445–0.755] | – | 0 |
| paça | 10 | 0.210 [0.060–0.410] | 0.010 [0.000–0.030] | 0.600 [0.300–0.900] | 0.414 [0.257–0.571] / 0.371 [0.214–0.529] | 0.650 [0.410–0.860] / 0.570 [0.360–0.780] | 0 |
| ayakkabı topuk/konç | 9 | 0.622 [0.311–0.889] | 0.000 [0.000–0.000] | 0.667 [0.333–1.000] | – | – | 0 |
| çoklu (renk + kol) | 8 | 0.412 [0.150–0.700] | 0.038 [0.000–0.088] | 0.750 [0.375–1.000] | – | 0.575 [0.250–0.850] / 0.700 [0.500–0.875] | 0 |
| çoklu (renk + desen) | 8 | 0.350 [0.150–0.550] | 0.000 [0.000–0.000] | 0.750 [0.375–1.000] | – | 0.400 [0.200–0.613] / 0.650 [0.488–0.812] | 0 |

### Türkçe metinle arama

| Küme | n | İstenen özelliklerin tümünü sağlayan sonuç oranı (ilk 10) | İlk 10'da en az 1 | Başarısız çalışma |
|---|---|---|---|---|
| renk × tür (yeni bileşimler) | 6 | 0.367 [0.167–0.633] | 0.833 [0.500–1.000] | 0 |
| özellik cümleleri (giyim) | 8 | 0.663 [0.512–0.825] | 1.000 [1.000–1.000] | 0 |
| ayakkabı | 4 | 0.850 [0.625–1.000] | 1.000 [1.000–1.000] | 0 |
| renk × tür (ek: gri, bordo, lacivert, mor, kahverengi, turuncu) | 42 | 0.659 [0.541–0.771] | 0.952 [0.881–1.000] | 0 |

### Uygulama süreleri (saniye; her çağrı yeni alt süreçler; ilk çağrı ayrı)

| Mod | n | toplam ortanca | toplam min–maks | görsel kodlama | metin kodlama | arama | ilk çağrı |
|---|---|---|---|---|---|---|---|
| gorsel | 88 | 4.79 | 4.44–8.64 | 3.30 | – | 1.46 | 8.64 |
| metin | 18 | 3.51 | 3.35–4.19 | – | 2.53 | 0.84 | 3.53 |
| hibrit | 90 | 7.55 | 6.97–10.37 | 3.29 | 2.58 | 1.49 | 7.58 |

Bulgular:
- Hibrit arama, istenen özelliği yalnız görsel aramaya göre her tipte belirgin biçimde artırıyor (renk 0,03 → 0,56; tür 0,08 → 0,74; kol 0,17 → 0,67).
- **Tür ve renk korunması her zaman yüksek değil:** renk değişikliğinde sonuçların ürün türü korunması 0,367 (yalnız görselde 0,717); desen ve çoklu değişikliklerde de düşüyor. Değişmesi istenmeyen özellik (özellikle tür) kısmen kayboluyor.
- Yaka (0,25) ve paça (0,21) en zayıf alanlar; açıklama tabanlı etiket alt sınır olduğu için gerçek oran daha yüksek olabilir, bu ayrılamadı.
- **"bisiklet yaka" kapsam dışı sayılıyor:** yaka vakalarının 3'ü (11 vakadan) bu nedenle çalışmadı ve oranlara dahil edilmedi. `src/query_intent.py` `OUTSIDE` listesinde "bisiklet" var. Düzeltme yapılmadı (kod değişikliği kapsam dışı).
- Metin aramasında 42 yeni renk × tür bileşiminde sonuçların %65,9'u hem rengi hem türü sağlıyor; en az bir sonuç sağlayan sorgu oranı %95,2.
- Uygulama süreleri (alt süreç zinciri, her çağrıda yeni süreç): görsel arama ortanca 4,79 sn, metin 3,51 sn, hibrit 7,55 sn. Segmentasyon süreci ortanca 3.60 sn (10 çağrı; her çağrı modeli yeniden yükler).

## 8. Performans

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| Parametre (milyon) | 151.3 | 151.3 | 375.2 | 203.2 |
| İndeks dosyası (MB) | 210 | 210 | 315 | 315 |
| Sorgu kodlama süreci, soğuk (model yükleme dahil, sn) | 3.11 | 2.96 | 3.71 | 5.11 |
| … model yükleme (sn) | 2.56 | 2.49 | 3.17 | 4.64 |
| … yüklendikten sonra 1 görsel + 1 metin kodlama (sn) | 0.067 | 0.065 | 0.123 | 0.087 |
| Kodlama tepe belleği (GB) | 0.48 | 0.48 | 1.05 | 1.31 |
| FAISS arama, yüklü indeks (ms / sorgu, 100 komşu) | 4.39 | 4.30 | 6.35 | 6.34 |
| İndeks + katalog yükleme (sn) | 0.37 | 0.36 | 0.38 | 0.38 |
| Arama süreci tepe belleği (GB) | 0.33 | 0.34 | 0.45 | 0.45 |
| Toplu görsel vektörleme hızı (görsel/sn, MPS, 3 tekrar ortancası) | 192 | 204 | 60 | 61 |

- Bu tablo önceki `final_comparison/maliyet.json` ile uyumludur (kodlama süreci 3,04 / 3,04 / 3,86 / 5,31 sn eskisi; şimdi 3,11 / 2,96 / 3,71 / 5,11 sn).
- Yeni ölçümde toplu hız FashionCLIP 204, SigLIP2 60, Marqo 61 görsel/sn (eskisi 194 / 57 / 56). Önceki ölçümde 1 tekrar vardı; şimdi 3.
- CLIP'in arama ölçümü 102.615'lik eski indeksle yapılmıştır; diğerleri 102.612.
- Tam katalog vektörleme süresi **bu çalışmada ölçülmedi** (embedding yeniden çıkarılmadı).

## 9. FashionCLIP seçimi: tarafsız değerlendirme

| Kriter | Bulgu (bu çalışma) |
|---|---|
| CLIP'e karşı | FashionCLIP giyimde Hit@10 +0,195 [+0,150, +0,240], ayakkabıda +0,260 [+0,217, +0,305] (uygulama); aynı hız ve bellek. Net üstünlük. |
| Marqo'ya karşı doğruluk | Marqo giyimde +0,062 [+0,025, +0,100], ayakkabıda +0,095 [+0,062, +0,128] (Hit@10, uygulama). Marqo anlamlı biçimde daha başarılı. |
| SigLIP2'ye karşı | Giyimde fark yok (+0,003 [−0,033, +0,037]); ayakkabıda SigLIP2 +0,080 [+0,050, +0,113] önde. |
| Maliyet | Kodlama süreci 3,0 sn / 0,48 GB (FashionCLIP) — 5,1 sn / 1,31 GB (Marqo); indeks 210 — 315 MB; toplu vektörleme 204 — 61 görsel/sn. |
| Gerçek fotoğraf | Modeller arasında anlamlı fark yok (n=34, geliştirmede kullanıldı). |
| Hibrit sistem bağımlılığı | Özellik tabloları (`feature_table_fc.npz`, `kind_table_fc.npz`, `attribute_table_fc.npz`) FashionCLIP vektörlerinden çıkarıldı; başka modele geçmek bu tabloların yeniden üretimini gerektirir. Başka modelle hibrit sorgu **test edilmedi**. |

**Değerlendirme:** Saf görsel benzerlik doğruluğu için Marqo-FashionSigLIP daha iyi bir seçimdir ve fark istatistiksel olarak anlamlıdır. FashionCLIP; CLIP'ten belirgin biçimde iyi, hafif ve mevcut hibrit/özellik altyapısıyla bütünleşik olduğu için savunulabilir bir denge tercihidir, ancak "en başarılı model" olarak sunulmamalıdır. Seçimin gerekçesi doğruluk değil, doğruluk–maliyet–altyapı dengesidir. Başka modelle uygulamanın hibrit ve metin akışlarının aynı başarıyı verip vermediği ölçülmedi.

## 10. Önceki raporlarla farklar

| Değer (FashionCLIP giyim, Hit@10, tüm görünüm tanımı) | Önceki (`final_comparison`, seed 42, n=291) | Bu çalışma, yeni küme (seed 2026, n=400) | Bu çalışma, eski küme yeniden |
|---|---|---|---|
| Yalnız FAISS ("ham") | 0,821 | 0,807 | 0,821 |
| Uygulama | 0,632 | 0,647 | 0,632 |

- Eski kümede önceki iki sayı **birebir yeniden üretildi**; farkın kaynağı farklı küme (sorgu seçimi) ve sorgu sayısıdır. Yeni küme sayıları önceki aralıklar içindedir.
- Dört model sıralaması (CLIP < FashionCLIP ≈ SigLIP2 < Marqo giyimde; CLIP < FashionCLIP < SigLIP2 ≈ Marqo ayakkabıda) önceki raporla aynı yönde. Küçük farklar (±0,02) örneklem değişimine bağlıdır.
- Önceki raporda "uygulama" ve "ham" satırları farklı tanımlarla hesaplanmıştı (§1); bu çalışmada iki tanım ayrı verildi.

## 11. Yapılmayanlar ve sınırlamalar

- İnsan değerlendirmesi yapılmadı (hazırlandı). Desen, doku, silüet doğruluk oranı üretilmedi.
- Yeni (geliştirmede kullanılmamış) gerçek fotoğraf testi yapılmadı.
- Tam katalog vektörleme süresi, SigLIP2 ve Marqo'nun uygulama düzeyinde uçtan uca süresi, Windows ölçümü yapılmadı.
- Hibrit ve metin testleri yalnız FashionCLIP uygulamasında yapıldı; dört model hibritte karşılaştırılmadı.
- Ağırlıklar (renk 0,25, doku/şekil 0,05) değiştirilmedi ve yeni ağırlık denenmedi.
- Diğer sınırlamalar: `METODOLOJI.md` §10.

## 12. Dosyalar

| Klasör | İçerik |
|---|---|
| `ham/` | Ham sorgu sonuçları (JSON), günlükler, yeni sorgu tanımları |
| `tablolar/` | Özet JSON ve Markdown tabloları |
| `grafikler/` | 4 grafik (dört model Hit@10, aşama etkisi, hibrit değişiklik, süre/bellek) |
| `ornekler/` | Başarılı ve başarısız arama örnekleri (FashionCLIP), insan değerlendirme sayfaları (puanlanmadı) |
| `kod/` | Tüm betikler (ana klasörün `.venv` Python'u ile) |
