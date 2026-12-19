# Otomatik ürün türü tanıma deneyi (17 Aralık 2026)

**Durum:** yalnız deney. Ana uygulamaya entegre edilmedi. Yeni model indirilmedi, yeni katalog embedding'i üretilmedi.

## Test kümesi
- **Üst giyim, 241 katalog görseli:** kazak 53, hırka 39, sweatshirt 42, tişört 61, gömlek 46. Katalog etiketi görülmeden elle etiketlendi (tek etiketleyici).
- **Diğer türler, 738 katalog görseli:** katalog etiketiyle, tür başına en fazla 60.
- **30 gerçek yükleme:** ayarlarda kullanılmadı. Üst giyimde yalnız kazak (9) ve gömlek (4) var; **tişört, sweatshirt ve hırka fotoğrafı yok.** Çoğu temiz ürün veya manken çekimi.
- Test ürünlerinin tüm fotoğrafları komşu havuzundan ve eğitimden çıkarıldı.

## Sonuçlar (doğru tür oranı)

| Yöntem | Tümü | 5 üst tür | Kazak | Hırka | Sweatshirt | Tişört | Gömlek | Gerçek |
|---|---|---|---|---|---|---|---|---|
| Şimdiki sistem | 0,39 | 0,37 | 0,42 | 0,49 | 0,14 | 0,13 | 0,74 | 18/30 |
| SegFormer sınıfı | 0,35 | 0,52 | 0,30 | 0,41 | 0,00 | 0,89 | 0,87 | 20/30 |
| CLIP, basit metin | 0,59 | 0,54 | 0,36 | 0,64 | 0,64 | 0,44 | 0,67 | 23/30 |
| CLIP, ayrıntılı metin | 0,66 | 0,66 | 0,51 | 0,79 | 0,64 | 0,64 | 0,78 | 25/30 |
| FashionCLIP, basit metin | 0,73 | 0,73 | 0,81 | 0,97 | 0,60 | 0,49 | 0,89 | 29/30 |
| **FashionCLIP, ayrıntılı metin** | 0,75 | 0,77 | **0,83** | 0,95 | 0,71 | 0,52 | 0,91 | **30/30** |
| Ağırlıklı komşu, katalog etiketi | 0,72 | 0,63 | 0,70 | 0,67 | 0,83 | 0,75 | 0,15 | 21/30 |
| Ağırlıklı komşu, temizlenmiş etiket | 0,76 | 0,78 | 0,75 | 0,79 | 0,74 | 0,84 | 0,74 | 27/30 |
| Doğrusal sınıflandırıcı, katalog etiketi | 0,72 | 0,57 | 0,79 | 0,36 | 0,86 | 0,67 | 0,11 | 21/30 |
| Doğrusal sınıflandırıcı, temizlenmiş etiket | 0,76 | 0,70 | 0,70 | 0,87 | 0,90 | 0,62 | 0,46 | 22/30 |
| SegFormer kırpık + doğrusal | 0,43 | 0,39 | 0,23 | 0,54 | 0,64 | 0,31 | 0,35 | 17/30 |
| SegFormer kırpık + komşu | 0,50 | 0,56 | 0,64 | 0,46 | 0,74 | 0,44 | 0,52 | 25/30 |
| Güven skorlarını birleştirme | **0,79** | **0,80** | 0,74 | 0,95 | **0,90** | 0,66 | 0,87 | 26/30 |

Kol, yaka, doku ve siluet özellikleri yalnız 5 üst tür arasında ölçüldü: 0,59 (SegFormer parçaları eklenince 0,71); gerçek fotoğraflarda 1/13 ve 3/13.

Şimdiki sistem sonuçların yaklaşık %30'unda tür atamıyor; düşük oranının büyük kısmı bundan.

## Bulgular
- **Katalog etiketleri gürültülü.** Net örneklerde "sweaters" kategorisinin yalnız %60'ı kazak (gömlek ve hırka karışmış).
- Ürün açıklamasındaki ilk ürün adıyla temizlemek el etiketine uyumu %80'den %87'ye çıkarıyor.
- FashionCLIP ayrıntılı metin, şimdiki sisteme göre +0,36 (%95 aralık 0,33–0,40). Komşu (temizlenmiş) yönteminden anlamlı farkı yok.
- Birleştirme genel sonuçta +0,04 daha iyi (anlamlı), üst giyimde farkı anlamlı değil; gerçek fotoğraflarda daha kötü ve daha karmaşık.
- Tişört hatalarının çoğu şort, pantolon veya etek: tam boy fotoğrafta alt giysi baskın çıkıyor. Bu katalog görsellerinde "doğru cevap" da tartışmalı.

## Güven eşiği (FashionCLIP ayrıntılı)

| Eşik | Tür atanan (üst giyim) | Atananların doğruluğu | Gerçek fotoğrafta atanan |
|---|---|---|---|
| yok | %100 | %77 | 30/30 |
| 0,70 | %82 | %85 | 29/30 |
| 0,80 | %73 | %89 | 29/30 |
| 0,90 | %59 | %94 | 27/30 |

Olasılıklar aşırı kendinden emin (çoğu 1,00); doğruluk oranı olarak gösterilmemeli. FashionCLIP ile komşu yöntemi aynı türü söylediğinde (%69) doğruluk %91.

## Süre
- Tarif metinlerini kodlamak süreç başına 0,3 sn; bir kez hesaplanıp dosyada tutulursa ihmal edilebilir.
- Komşu araması 0,05 sn. SegFormer betiği süreç olarak toplam 5,3 sn.

## Öneri
FashionCLIP + ayrıntılı tür tarifleri, 0,70–0,80 güven eşiğiyle. Eşiğin altında tür zorlanmaz. En basit yöntem ve gerçek fotoğraflarda en iyisi. Entegrasyondan önce tişört, sweatshirt ve hırka için gerçek fotoğraf testi gerekiyor.

## Sınırlar
Tek etiketleyici; gerçek fotoğraf sayısı az; tarif metinleri tek seferde yazıldı, başka ifadeler denenmedi; süreler Apple M2'de ölçüldü.

## Yeniden üretme
`eval/type_recognition/` içinde sırayla: `kume.py`, `vektor_dok.py`, `cikar.py`, `olc.py`, `ek_analiz.py`, `esik.py`. `cache/` yaklaşık 414 MB (yeniden üretilebilir).

## Entegrasyon (18 Aralık 2026)
FashionCLIP + ayrıntılı tarifler hibrit aramaya bağlandı: `src/type_prompts.py` (tarifler), `encode_query.py` (olasılıkları `image_kind.json` içine `fc_probs` olarak yazar), `fashion_catalog.infer_kind(use_fashionclip=True)` (olasılık ≥ 0,80 ise türü kullanır; altında eski komşu/CLIP mantığı), `smart_search.rank_query` (yalnız burada açık). Kullanıcı metninde tür varsa o öncelikli (değişmedi). Kapatma anahtarı: `GIYBUL_FC_KIND=0`. Görsel-yalnız arama ve CLIP ayarı etkilenmez.

Ölçüm (`entegrasyon.py`; metin "desenli"; ilk 10 sonucun doğru türde olma oranı, deneysel):
- 30 gerçek yükleme: önce %83 → sonra %99.
- 13 yeni örnek (4 tişört, 4 sweatshirt, 4 hırka katalog görseli + test_tshirt.jpg): %51 → %58. Tek etiketleyici, küçük örnek.
- Yeni örneklerde hatalar: 1 sweatshirt görseli %92 güvenle "etek" bulundu (önce de 0/10 idi); 1 tişört şort (%64), 1 hırka ceket (%70), test_tshirt.jpg hırka (%29): eşik altında olduğu için zorlanmadı.
- Süre: arama adımı medyan 1,36 → 1,34 sn; encode_query'ye tarif kodlama ~0,3 sn eklenir (medyan toplam 3,5 sn).

## Tür kapısı + metne tür ekleme (18 Aralık 2026, deneme)
`src/kind_table.py`, `src/build_kind_table.py` (data/kind_table_fc.npz: katalog görsellerinin FashionCLIP tür olasılıkları; yeni embedding yok; `data/` git dışında, `python src/build_kind_table.py` ile yeniden üretilir), `smart_search.kind_gated_pool`, `encode_text.py --compose-kind` (app.py yalnız hibrit modda gönderir). Kaynak türü ≥ 0,80 ise tür kapısı (aday olasılığı ≥ 0,25 veya etiket aynı ve ≥ 0,05); değilse üst grup (≥ 0,80) kapısı; ikisi de yoksa kapı yok. Kullanıcı metinde tür yazarsa (tıklayarak seçme dahil) uygulanmaz. Kapatma: `GIYBUL_KIND_GATE=0`. Eşikler deneyseldir.
`kapi_deneme.py`, %50 metin, 6 sorgu (önce → sonra, ilk 10, tabloya göre tür): siyah gömlek + çizgili 10/10 gömlek → 10/10; karışık üst + çizgili 8 ayakkabı → 0; lacivert pantolon + beyaz 7 → 9 pantolon; kazak + çizgili 8 → 10 kazak; ceket + kürklü 6 → 8 ceket (hırka 4 → 2); krem gömlek + siyah 10 → 10. Süre ≈ aynı (4–5 sn). Sınırlar: pantolon sorgusunda yırtık kot ve bir tişört hâlâ var, kürklü ceket sorgusunda 1 kürksüz varsity ceket var; kaynak tasarımını koruma (görsel alt sınır) bu adımda yok.

## 3. adım: özellik kapısı ve vektör aritmetiği (18 Aralık 2026, deneme; commit edilmedi)
`src/attributes.py` (istenen renk/desen/malzeme, kapı), `src/build_attribute_table.py` (data/attribute_table_fc.npz: desen 5, malzeme 7 değer; ürün türüne özel cümleler; mevcut embedding'lerden), `smart_search.attribute_gated_pool`, `encode_text.save_composed_vector` + `search_hybrid.load_composed_vector`. Kapı: `GIYBUL_ATTR_GATE` (varsayılan açık); aritmetik: `GIYBUL_ATTR_ARITH=1` (varsayılan kapalı), `GIYBUL_ATTR_ALPHA` (1,0). Eşikler deneyseldir (desen/malzeme 0,45; renk 0,50).
`ozellik_deneme.py`, 7 sorgu, %50 metin, V0 = b22b2eb, V1 = kapı, V2 = kapı + aritmetik. Görseller: `gorseller_ozellik/`. Elle bakış (tek yargıç, ilk 10): istenen özelliğe uyum — krem gömlek + siyah: V0 5/10 → V1 10/10 → V2 10/10; diğer 6 sorguda üç sürüm benzer (9–10/10). Kapı, kürklü ceket sorgusundaki kürksüz varsity ceketi eledi. Tür uyumu (tablo): V1 krem gömlek + siyahta 10 → 8 (uzun hırka, kadın bluzu girdi; kapı gevşek). Kaynak benzerliği (ort. kosinüs): V0 0,58 / V1 0,58 / V2 0,57, fark yok. Sonuç sayısı: hep 10; "mor kürklü"de 6 (V0 ile aynı). Süre medyan ≈ 4,5–4,9 sn, üç sürümde aynı (renk istenen sorguda +~1 sn dalgalanma gözlendi).
Vektör aritmetiği: belirgin fayda yok. Siyah gömlek + çizgili'de siyah-beyaz çizgili gömlek çıktı (iyi); lacivert pantolon + beyaz'da yırtık kadın kotu sayısı 2 → 3 (kötü); diğerlerinde fark yok → varsayılan kapalı, entegre edilmedi.

### Karar (18 Aralık 2026, kullanıcı onayıyla)
V1 (özellik kapısı) varsayılan açık; vektör aritmetiği (V2) varsayılan **kapalı** ve entegre edilmedi. Gerekçe: kaynağa benzerlik ölçüsünde fark yok (0,58 / 0,58 / 0,57); istenen özelliğe uyumda V2'nin V1'e katkısı yok (krem gömlek + siyah: ikisi de 10/10); lacivert pantolon + beyaz'da yırtık kadın kotu sayısı 2 → 3; mavi kazak + kırmızıda tür uyumu 9 → 8; yalnız siyah gömlek + çizgili'de siyah-beyaz çizgili gömlek çıkardı. Ek karmaşıklık (ek dosya, bayat vektör denetimi, ~0,3 sn metin kodlama) belirgin fayda sağlamadığı için tercih edilmedi. Kod ve deney betiği korunur (`GIYBUL_ATTR_ARITH=1`, `GIYBUL_ATTR_ALPHA`); yalnız α = 1,0 denendi.
Arayüz: uygun ürün yoksa "Aradığın özelliklerde (renk, desen veya malzeme) bu ürüne uygun ürün bulunamadı. Başka bir özellik deneyebilirsin."; 10'dan azsa "Aradığın özelliklerde yalnızca N ürün bulundu. Liste alakasız ürünlerle tamamlanmadı." (AppTest ile hatasız görüntülendi; "mor kürklü çizgili" ve "turuncu saten kareli" sorguları 0 sonuç verdi, hata çıkmadı).
