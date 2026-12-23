# Sunumda ve proje raporunda kullanılabilecek doğrulanmış sonuçlar

20 Aralık 2026 · Yeniden ölçüm · Kaynak: `RAPOR.md`, ham veriler `ham/`. Aşağıdakiler ölçülmüş değerlerdir; hepsi belirli test kümelerindeki oranlardır, **genel doğruluk oranı değildir**. Aralıklar %95 bootstrap aralığıdır.

## Kullanılabilir

### 1. Test düzeni
- 4 model (CLIP, FashionCLIP, SigLIP2, Marqo-FashionSigLIP), ortak katalog **102.612 görsel**, hepsinde `IndexFlatIP`.
- Yeni test grubu: seed 2026, **400 giyim + 400 ayakkabı** sorgusu; önceki test gruplarıyla ürün çakışması yok.
- Doğru sonuç = katalogda aynı ürün (giyim: ön görünümdeki aynı ürün; ayakkabı: aynı modelin başka rengi). Sorgunun kendisi sonuçlardan çıkarıldı.

### 2. Dört model, uygulama sıralaması, Hit@10 (yeni küme)

| | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| Giyim (n=400) | 0,453 | 0,647 | 0,650 | **0,710** |
| Ayakkabı (n=400) | 0,210 | 0,470 | 0,550 | 0,565 |

Anlamlı farklar (eşleştirilmiş %95 aralık sıfırı içermiyor): FashionCLIP > CLIP (her ikisinde); Marqo > FashionCLIP (giyim +0,062, ayakkabı +0,095); SigLIP2 > FashionCLIP (yalnız ayakkabı, +0,080). Anlamlı olmayan: FashionCLIP ≈ SigLIP2 (giyim), SigLIP2 ≈ Marqo (ayakkabı, uygulama).

Güvenle söylenebilecek cümle: "Dört modelin aynı katalog ve aynı sorgularla karşılaştırmasında CLIP belirgin biçimde geride; Marqo-FashionSigLIP giyimde en başarılı; FashionCLIP ve SigLIP2 giyimde ayırt edilemiyor."

### 3. Ham ve uygulama farkı
- "FashionCLIP giyimde ham Hit@10 %82,1, uygulama %63,2" farkı **farklı doğru-ürün tanımlarından** gelir (ham: tüm görünümler doğru; uygulama filtresi arka/yan görünümleri çıkarıyor). Eski kümede bu iki sayı yeniden üretildi.
- Aynı tanımla (yalnız ön görünüm doğru, yeni küme): yalnız FAISS 0,593 → uygulama 0,647 (+0,055 [+0,020, +0,092]).
- Uygulamadaki iyileşmeyi sağlayan ön görünüm filtresidir (+0,035 [+0,018, +0,055]). Renk, doku ve şekil için Hit@10'da anlamlı katkı gösterilemedi (renk Hit@1'i artırıyor).

### 4. Maliyet (ölçüldü, Apple M2 16 GB)

| | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| Parametre (milyon) | 151,3 | 151,3 | 375,2 | 203,2 |
| İndeks (MB) | 210 | 210 | 315 | 315 |
| Sorgu kodlama süreci, soğuk (sn) | 3,11 | 2,96 | 3,71 | 5,11 |
| Kodlama tepe belleği (GB) | 0,48 | 0,48 | 1,05 | 1,31 |
| FAISS arama (ms/sorgu) | 4,4 | 4,3 | 6,4 | 6,3 |
| Toplu vektörleme (görsel/sn, MPS) | 192 | 204 | 60 | 61 |

### 5. Güncel uygulama süreleri (alt süreç zinciri, ortanca)
Görsel arama 4,8 sn · Metin arama 3,5 sn · Hibrit arama 7,6 sn · Segmentasyon 3,6 sn. (Her çağrıda modeller yeniden yüklenir; kullanıcı ilk sonucu bu sürelerde görür.)

### 6. Hibrit arama
Yalnız görsel aramaya göre, istenen özelliği taşıyan sonuç oranı belirgin artıyor (örnekler, ilk 10, FashionCLIP uygulaması): renk 0,03 → 0,56; ürün türü 0,08 → 0,74; kol uzunluğu 0,17 → 0,67 (n=8–12 vaka; etiketler katalog/açıklama tabanlı alt sınırdır).

## Yalnız çekinceyle kullanılabilir (cümlede belirt)
- **Gerçek kullanıcı fotoğrafları:** geliştirme sırasında kullanılan 21 fotoğraf / 34 kırpma; ürün türü uyumu FashionCLIP 0,500, Marqo 0,415, SigLIP2 0,485, CLIP 0,332 (aralıklar geniş, modeller arası fark anlamlı gösterilemedi). "Bağımsız test" olarak sunulmamalı.
- **Ayakkabı testi:** "aynı modelin başka rengi" bulma testidir. Renk sinyali bu testte başarıyı düşürür (0,733 → 0,460); "benzer ürün bulma" başarısının ölçüsü değildir.
- **Hibrit tür ve renk korunması:** değişiklik isteyen sorgularda ürün türü korunması düşebiliyor (renk değişikliğinde 0,367; yalnız görselde 0,717). Sunumda "özellik değişikliği çalışıyor, ancak değişmemesi istenen özellikler bazen kayboluyor" biçiminde.
- **Metin aramasında** 42 yeni renk × tür bileşiminde sonuçların %65,9'u hem rengi hem türü sağlıyor, en az bir doğru sonucu olan sorgu oranı %95,2 (katalog etiketi; alt sınır).

## Kullanılmamalı
- Önceki raporlardaki ve bu çalışmadaki rakamları aynı tabloda karıştırmak.
- "En doğru model FashionCLIP" ifadesi: Marqo giyim ve ayakkabıda anlamlı biçimde önde, SigLIP2 ayakkabıda önde.
- "Sistem %X doğruluğa sahip" ifadesi: değerler test kümesi oranlarıdır.
- Desen, doku ve silüet için herhangi bir başarı oranı: **ölçülmedi** (insan değerlendirmesi hazırlandı, yapılmadı).
- Yeni gerçek fotoğraf başarısı, tam katalog vektörleme süresi, Windows süreleri: **ölçülmedi**.
- Hibritin başka modellerle başarısı: ölçülmedi.

## Dürüst model seçimi cümlesi (öneri)
"Ana modelimiz FashionCLIP'tir: CLIP'ten belirgin biçimde daha başarılı, onunla aynı hız ve bellekte; Marqo-FashionSigLIP ve SigLIP2 bazı testlerde daha yüksek benzerlik başarısı verse de belirgin biçimde daha fazla bellek, süre ve indeks boyutu gerektiriyor. Hibrit özellik tabloları FashionCLIP üzerine kurulduğu için altyapı uyumu da bu seçimi destekliyor."
