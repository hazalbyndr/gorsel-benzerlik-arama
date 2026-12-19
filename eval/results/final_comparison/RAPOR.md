# GiyBul: nihai model karşılaştırma raporu

> **Yayım notu:** Bu raporda anılan örnek ve deney görselleri (veri seti ürün fotoğraflarından ve gerçek fotoğraflardan türedikleri için) lisans ve gizlilik nedeniyle bu depoda yayımlanmamıştır; görsellere yapılan bağlantılar kaldırıldı. Raporun sayıları ve açıklamaları değişmemiştir.

CLIP, FashionCLIP, SigLIP2 ve Marqo-FashionSigLIP · Ölçüm tarihi: 17 Aralık 2026 · Apple M2 MacBook (16 GB)

## 1. Sonuç

**Ana arama modeli olarak FashionCLIP kullanılacaktır.**

- FashionCLIP, başlangıç modeli CLIP'e göre aynı ürünü bulmada açık biçimde daha başarılıdır (giyim, uygulama akışı, Hit@10: 0,450 → 0,632; ayakkabı: 0,193 → 0,443).
- **En yüksek arama başarısı FashionCLIP'te değil, çoğu testte Marqo-FashionSigLIP'tedir.**
- FashionCLIP bir denge tercihidir: CLIP ile aynı hız ve bellekte, SigLIP2 ve Marqo'dan belirgin biçimde hafiftir; uygulama akışında metin ve görsel + metin sonuçları onlara yakındır.

Bu rapordaki sayılar belirli test kümelerindeki oranlardır; sistemin genel doğruluk oranı değildir.

## 2. Amaç ve yöntem

**Amaç:** Kıyafet ve ayakkabı kataloğunda görselle, metinle ve ikisiyle birlikte arama için dört görsel-dil modelini aynı koşullarda karşılaştırmak.

**Yöntem:** Her model görselleri ve metinleri vektöre çevirir; FAISS `IndexFlatIP` en yakın vektörleri bulur (kosinüs benzerliği).

### 2.1 Ortak tutulan koşullar

| Koşul | Durum |
|---|---|
| Katalog | Dört modelde aynı 102.612 görsel. CLIP'in eski indeksindeki dosyası olmayan 3 kayıt çıkarıldı |
| Sorgular | Aynı sorgu görselleri; dört modele aynı İngilizce metin (Türkçe metin uygulamanın çevirisinden geçirildi) |
| Sıralama ve filtre | Aynı kod, aynı aday sayısı |
| Ürün türü tahmini | Dördünde de CLIP'ten (uygulamadaki gibi) |
| Metin ön işleme | Her modelin kendi biçimi: CLIP ve FashionCLIP 77 belirteç; SigLIP2 küçük harf, 64 belirteç; Marqo kendi ayrıştırıcısı |

**Tam eşit olmayan noktalar:** Uygulama akışındaki ağırlıklar ve tür eşikleri CLIP ailesine göre ayarlanmıştır; SigLIP2 ve Marqo için yeniden ayarlanmamıştır. Bu yüzden ham model sonuçları da ayrıca verilmiştir.

### 2.2 Değerlendirme koşulları

- **Ham:** modelin vektör sıralaması, ek işlem yok.
- **Uygulama:** görselde ilk 100 aday, renk/şekil/doku ile yeniden sıralama ve arka/yan görünüm filtresi; metin ve görsel + metinde uygulamanın `rank_query` sıralaması.

### 2.3 Testler ve ölçütler

| Test | Sorgu | Doğru sayılan |
|---|---|---|
| Görselden aynı ürün, giyim | 291 | Aynı ürünün başka fotoğrafı |
| Görselden aynı model, ayakkabı | 300 | Aynı modelin **başka rengi** |
| Açıklamadan ürün bulma | 200 | Açıklaması verilen ürün |
| Renk + tür metni | 96 | Katalog türü ve rengi |
| Görsel + metin (renk değiştirme) | 71 giyim, 60 ayakkabı | Görselin türü, metnin rengi |
| Gerçek fotoğraf | 34 kesim (21 fotoğraftan) | Seçilen parçanın türü |

- **Hit@1 / Hit@10:** doğru sonucun ilk sırada / ilk 10'da olduğu sorguların oranı.
- **Recall@10:** ilk 10'da bulunan doğru görsel sayısı ÷ en fazla bulunabilecek sayı (en çok 10).
- **MRR:** ilk doğru sonucun sırasının tersinin ortalaması (ilk 10 içinde).
- **Tür / renk etiketi / ana renk:** ilk 10 sonucun katalog bilgisine uyan oranı. **Renk (piksel) ve palet:** görsellerdeki renklerin benzerliği.

Önceki raporlardaki sayılar farklı katalog, sorgu sayısı veya ölçüm yöntemiyle elde edildiği için bu tablolara karıştırılmamıştır. Giyimde 300 adaydan 9'unda gösterilebilir doğru görsel olmadığı için bu testte n=291'dir.

## 3. Modellerin teknik özellikleri

| Özellik | CLIP | FashionCLIP | SigLIP2 | Marqo-FashionSigLIP |
|---|---|---|---|---|
| Model adı | openai/clip-vit-base-patch32 | patrickjohncyh/fashion-clip | google/siglip2-base-patch16-224 | Marqo/marqo-fashionSigLIP |
| Görsel kodlayıcı | ViT-B/32 | ViT-B/32 | ViT-B/16 | ViT-B/16 |
| Eğitim odağı (yayıncı bilgisi) | Genel görsel-metin | CLIP'in moda verisiyle ince ayarı | Genel, çok dilli | SigLIP'in moda verisiyle ince ayarı |
| Parametre | 151,3 milyon | 151,3 milyon | 375,2 milyon | 203,2 milyon |
| Embedding boyutu | 512 | 512 | 768 | 768 |
| Yükleme | transformers | transformers | transformers | open_clip (ek paket) |

## 4. Sonuçlar

Kalın değer satırdaki en yüksek ortalamadır; tek başına anlamlı fark demek değildir (bkz. bölüm 6).

### 4.1 Görselle arama: aynı ürünü bulma

![Aynı ürün](grafik_ayni_urun.png)

| Test | Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|---|
| Giyim, ham | Hit@1 | 0,289 | 0,505 | 0,519 | **0,639** |
| | Hit@10 | 0,570 | 0,821 | 0,835 | **0,911** |
| | Recall@10 | 0,279 | 0,523 | 0,517 | **0,632** |
| | MRR | 0,373 | 0,605 | 0,615 | **0,739** |
| Giyim, uygulama | Hit@1 | 0,241 | 0,381 | 0,357 | **0,436** |
| | Hit@10 | 0,450 | 0,632 | 0,643 | **0,729** |
| | Recall@10 | 0,346 | 0,522 | 0,524 | **0,621** |
| | MRR | 0,301 | 0,461 | 0,444 | **0,531** |
| Ayakkabı, ham | Hit@1 | 0,130 | 0,353 | **0,483** | 0,420 |
| | Hit@10 | 0,350 | 0,703 | **0,847** | 0,820 |
| | Recall@10 | 0,263 | 0,589 | **0,771** | 0,741 |
| | MRR | 0,192 | 0,458 | **0,606** | 0,557 |
| Ayakkabı, uygulama | Hit@1 | 0,050 | 0,193 | 0,200 | **0,203** |
| | Hit@10 | 0,193 | 0,443 | 0,500 | **0,520** |
| | Recall@10 | 0,126 | 0,322 | 0,372 | **0,398** |
| | MRR | 0,085 | 0,257 | 0,287 | **0,294** |

- Giyimde Marqo dört ölçütte de en iyidir. FashionCLIP ile SigLIP2 arasında anlamlı fark yoktur.
- Ayakkabıda ham modelde SigLIP2 öndedir; FashionCLIP hem SigLIP2'nin hem Marqo'nun gerisindedir.
- Ayakkabıda uygulama akışı her modelde sonucu düşürür: sıralama benzer rengi öne alır, bu test ise başka renkteki eşi arar.
- Ham ve uygulama satırları doğrudan kıyaslanmamalıdır: uygulamada yalnız gösterilebilen (arka/yan olmayan) görseller doğru sayılır. Yalnız filtre uygulanmış ara koşul istatistik ekindedir (`gorsel_*_filtre`).

### 4.2 Görselle arama: tür ve renk uyumu

| Test (uygulama akışı) | Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|---|
| Giyim | Ürün türü | 0,522 | 0,632 | 0,670 | **0,689** |
| | Renk etiketi | 0,437 | 0,470 | 0,474 | **0,509** |
| | Renk paleti | **0,730** | 0,727 | 0,726 | 0,727 |
| Ayakkabı | Ürün türü | 0,839 | 0,877 | **0,891** | 0,887 |
| | Renk paleti | **0,783** | 0,752 | 0,746 | 0,742 |

Ayakkabıda renk paleti benzerliğinde **CLIP, diğer üç modelden anlamlı biçimde yüksektir**. Palet ölçütü uygulamanın sıralamada kullandığı renk analiziyle aynıdır; bağımsız bir hakem değildir.

### 4.3 Metinle arama

![Metin ve görsel + metin](grafik_metin_hibrit.png)

| Test | Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|---|
| Açıklama → ürün, ham | Hit@1 | 0,025 | 0,100 | 0,085 | **0,175** |
| | Hit@10 | 0,130 | 0,350 | 0,260 | **0,465** |
| | Recall@10 | 0,037 | 0,147 | 0,113 | **0,228** |
| | MRR | 0,049 | 0,167 | 0,132 | **0,243** |
| Renk + tür, ham | Tür | 0,510 | 0,810 | **0,840** | 0,819 |
| | Renk (piksel) | 0,356 | 0,611 | 0,612 | **0,626** |
| Renk + tür, uygulama | Tür | 0,899 | **0,969** | 0,967 | **0,969** |
| | Renk (piksel) | 0,595 | **0,695** | 0,674 | 0,686 |

- Açıklamadan ürün bulmada Marqo açıkça en iyi, FashionCLIP ikincidir (SigLIP2'ye karşı Hit@10 farkı anlamlıdır).
- Kısa "renk + tür" aramasında uygulama akışında FashionCLIP, SigLIP2 ve Marqo arasında anlamlı fark yoktur.
- SigLIP2'nin açıklama sonucu önceki rapordan yüksektir (Hit@1 0,070 → 0,085): önceki testte İngilizce açıklamalar büyük harfleriyle verilmişti; bu testte modelin beklediği gibi küçük harf kullanıldı.

### 4.4 Görsel + metin

Ana koşul metin ağırlığının %50 olmasıdır.

| Test | Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|---|
| Giyim, %50 | Tür | 0,539 | 0,623 | 0,628 | **0,631** |
| | Renk etiketi | 0,370 | 0,407 | 0,414 | **0,415** |
| | Renk (piksel) | 0,310 | 0,383 | 0,358 | **0,385** |
| Ayakkabı, %50 | Tür | 0,655 | **0,720** | 0,698 | **0,720** |
| | Ana renk | 0,765 | **0,780** | 0,733 | 0,743 |
| | Renk (piksel) | 0,842 | **0,858** | 0,818 | 0,833 |
| Giyim, ham | Tür | 0,559 | 0,677 | 0,768 | **0,777** |
| | Renk (piksel) | 0,215 | **0,286** | 0,232 | 0,263 |
| Ayakkabı, ham | Tür | 0,738 | 0,825 | **0,862** | 0,855 |
| | Ana renk | **0,378** | 0,363 | 0,215 | 0,265 |

- %50 ağırlıkta FashionCLIP, SigLIP2 ve Marqo arasında anlamlı fark yoktur.
- Ham karışımda FashionCLIP metindeki rengi SigLIP2 ve (ayakkabıda) Marqo'dan daha iyi uygular; Marqo ve SigLIP2 ise ürün türünü daha iyi korur.
- Uygulamanın otomatik ağırlığı renk değiştirmede %50'den belirgin biçimde zayıftır (FashionCLIP giyim renk piksel 0,224; %50'de 0,383). Bu, model seçiminden bağımsız bir uygulama ayarıdır.

### 4.5 Gerçek kullanıcı fotoğrafları

![Gerçek fotoğraf](grafik_gercek_foto.png)

| Koşul | Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|---|
| Ham | Tür | 0,409 | **0,538** | 0,506 | 0,491 |
| Uygulama | Tür | 0,332 | **0,500** | 0,485 | 0,415 |
| Uygulama | Renk paleti | 0,689 | 0,706 | 0,713 | **0,715** |

- Uygulama akışında FashionCLIP tür uyumunda Marqo'dan anlamlı biçimde yüksektir (+0,085). Ham modelde bu fark anlamlı değildir; küçük testten "FashionCLIP gerçek fotoğrafta üstündür" genellemesi yapılamaz.
- Dört modelde de sonuçlar katalog görsellerine göre belirgin biçimde zayıftır.

### 4.6 Hız, bellek ve depolama

![Maliyet](grafik_maliyet.png)

| Ölçüm | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| Sorgu vektörleme süreci (yükleme + 1 görsel + 1 metin) | 3,04 sn | 3,04 sn | 3,86 sn | 5,31 sn |
| Bunun kodlama kısmı | 0,066 sn | 0,067 sn | 0,129 sn | 0,093 sn |
| Vektörleme en yüksek bellek | 0,48 GB | 0,48 GB | 1,05 GB | 1,31 GB |
| FAISS araması (100 aday) | 4,3 ms | 4,3 ms | 6,5 ms | 6,5 ms |
| Arama süreci en yüksek bellek | 0,33 GB | 0,34 GB | 0,45 GB | 0,45 GB |
| Embedding boyutu | 512 | 512 | 768 | 768 |
| FAISS indeksi | 210 MB | 210 MB | 315 MB | 315 MB |
| Vektörleme hızı (görsel/sn) | 195 | 194 | 57 | 56 |
| Tam katalog süresi (**tahmin**) | ≈ 9 dk | ≈ 9 dk | ≈ 30 dk | ≈ 30 dk |

- Ölçümler: işlemci üzerinde sorgu kodlama (5 tekrarın ortancası); aramada 100 sorgu (5 tekrar); hız için aynı 2.000 görsel, Apple GPU (MPS), tek tekrar. Bilgisayar pildeydi.
- Tam katalog süresi ölçülen hızdan hesaplanmıştır. Gerçek çalışmalarda FashionCLIP ≈ 9,2 dk, Marqo ≈ 28,8 dk sürmüştür. SigLIP2 ve CLIP için baştan sona tek seferlik süre kaydı yoktur.
- Uygulamadaki toplam bekleme süresi bundan uzundur: kapsam kontrolü için CLIP de yüklenir ve sonuçlar yeniden sıralanır. CLIP ile FashionCLIP'li uygulamada görselle arama süresi önceki ölçümde aynı çıkmıştır (4,9 sn). SigLIP2 ve Marqo için uçtan uca süre bu koşullarda ölçülmemiştir.

## 5. Başarılı ve başarısız örnekler

Örnekler elle seçilmedi: her kategori için test sırasındaki **ilk** uygun sorgu alındı. Yeşil çerçeve doğru ürünü gösterir; her modelin ilk 5 sonucu çizilir.

### Giyim
*(Örnek görsel lisans ve gizlilik nedeniyle yayımlanmadı.)*

| Durum (ilk 10, 291 sorgu) | Sorgu sayısı |
|---|---|
| Dört model de buldu | 114 |
| Hiçbiri bulamadı | 67 |
| Yalnız Marqo buldu | 15 |
| Yalnız FashionCLIP buldu | 0 |
| FashionCLIP bulamadı, en az bir model buldu | 40 |

### Ayakkabı
*(Örnek görsel lisans ve gizlilik nedeniyle yayımlanmadı.)*

| Durum (ilk 10, 300 sorgu) | Sorgu sayısı |
|---|---|
| Dört model de buldu | 57 |
| Hiçbiri bulamadı | 134 |
| Yalnız Marqo buldu | 10 |
| Yalnız FashionCLIP buldu | 4 |
| FashionCLIP bulamadı, en az bir model buldu | 33 |

Ayakkabıda "yalnız Marqo" ve "FashionCLIP bulamadı" kurallarının ilk örneği aynı sorgudur.

### Gerçek fotoğraflar
*(Örnek görsel lisans ve gizlilik nedeniyle yayımlanmadı.)*

34 kesimin 3'ünde dört model de iyi (tür uyumu ≥ 0,8), 9'unda dört model de kötüdür (≤ 0,2). FashionCLIP'in Marqo'dan en az 0,5 önde olduğu 1 kesim vardır; tersi yoktur. Bu testte "doğru ürün" bilinmediği için çerçeve çizilmemiştir.

## 6. İstatistiksel anlamlılık

Aynı sorgular üzerinde eşleştirilmiş bootstrap (10.000 tekrar) kullanıldı. Farkın %95 güven aralığı sıfırı içermiyorsa "anlamlı" denildi. Bütün ikili karşılaştırmalar [ISTATISTIK.md](ISTATISTIK.md) dosyasındadır.

FashionCLIP açısından öne çıkan farklar (fark = FashionCLIP − diğer model):

| Karşılaştırma | Sonuç |
|---|---|
| CLIP'e karşı, giyim Hit@10 (uygulama) | +0,182, anlamlı |
| CLIP'e karşı, ayakkabı Hit@10 (uygulama) | +0,250, anlamlı |
| Marqo'ya karşı, giyim Hit@10 (uygulama) | −0,096, anlamlı |
| Marqo'ya karşı, ayakkabı Hit@10 (uygulama) | −0,077, anlamlı |
| Marqo'ya karşı, açıklama Hit@10 | −0,115, anlamlı |
| SigLIP2'ye karşı, giyim Hit@10 (uygulama) | anlamlı değil |
| SigLIP2'ye karşı, ayakkabı Hit@10 (uygulama) | −0,057, anlamlı |
| SigLIP2'ye karşı, açıklama Hit@10 | +0,090, anlamlı |
| Marqo'ya karşı, gerçek fotoğraf türü (uygulama) | +0,085, anlamlı |

Çoklu karşılaştırma düzeltmesi yapılmadı; sınıra yakın farklar tek başına kanıt sayılmamalıdır.

## 7. Modellerin avantaj ve dezavantajları

| Model | Avantaj | Dezavantaj |
|---|---|---|
| **CLIP** | Hafif ve hızlı; ayakkabıda renk paleti benzerliği en yüksek; kapsam kontrolünde kullanılmaya devam ediyor | Aynı ürünü bulma ve metin aramasında belirgin biçimde en zayıf |
| **FashionCLIP** | CLIP kadar hafif; CLIP'ten çok daha başarılı; küçük indeks; ham karışımda metindeki rengi iyi uyguluyor | Aynı ürün ve açıklama aramasında Marqo'nun, ayakkabıda ayrıca SigLIP2'nin gerisinde |
| **SigLIP2** | Ayakkabıda ham aynı model bulmada en iyi; ürün türü uyumu güçlü; çok dilli | En çok parametre; yavaş katalog vektörleme; açıklama aramasında FashionCLIP'in gerisinde |
| **Marqo-FashionSigLIP** | Aynı ürün ve açıklama aramasında genel olarak en iyi | En yüksek bellek ve en uzun sorgu süreci; ek kütüphane gerektiriyor; gerçek fotoğraf tür uyumunda FashionCLIP'in gerisinde |

## 8. FashionCLIP'i seçme gerekçeleri

1. **Başlangıca göre büyük kazanım:** aynı ürünü bulma ve açıklama aramasında CLIP'ten anlamlı biçimde yüksek.
2. **Aynı maliyet:** CLIP ile aynı mimari; hız, bellek ve indeks boyutu artmadan geçiş yapıldı.
3. **Hafiflik:** Marqo'ya göre vektörleme belleği 0,48 / 1,31 GB, sorgu süreci 3,0 / 5,3 sn, indeks 210 / 315 MB, katalog vektörleme ≈ 9 / 30 dk.
4. **Uygulama akışında yakın sonuç:** renk + tür metni ve %50 görsel + metin aramalarında SigLIP2 ve Marqo ile anlamlı fark yok.
5. **Kolay kurulum:** mevcut `transformers` kütüphanesiyle çalışıyor; uygulamaya alınmış ve denenmiş durumda.

**Kabul edilen bedel:** Marqo seçilseydi aynı ürünü bulma ve açıklama aramasında daha yüksek sonuç alınacaktı. Öncelik yalnız arama başarısı olsaydı bu rapor Marqo'yu işaret ederdi.

## 9. Sınırlılıklar

- Doğrular katalog bilgisinden otomatik belirlendi; insanlar "benzer mi" diye puanlamadı.
- Ayakkabı testi aynı modelin başka rengini arar; görsel benzerliğin tamamını ölçmez.
- Renk etiketleri eksik veya gürültülü olabilir; renk paleti ölçütü uygulamanın kendi renk analizine dayanır.
- Gerçek fotoğraf testi küçüktür (21 fotoğraftan 34 kesim); kesimler birbirinden bağımsız değildir.
- Metin sorguları kalıpla üretildi veya katalog açıklamasından alındı; gerçek kullanıcı cümleleri değildir.
- Uygulamanın ağırlık ve eşikleri SigLIP2 ve Marqo için ayarlanmadı.
- Modellerin eğitim verisinin test kataloğuyla örtüşüp örtüşmediği kontrol edilmedi.
- Süre ve bellek tek bilgisayarda ölçüldü; Windows ortamında ölçüm yapılmadı.
- Bu rapor ince ayar (fine-tuning) veya daha büyük model sürümlerini kapsamaz.

## 10. Sunum için kısa metinler

**Amaç:** "Dört görsel-dil modelini 102.612 kıyafet ve ayakkabı görselinde aynı koşullarda karşılaştırdık."

**Ana sonuç:** "FashionCLIP'e geçmek, giyimde aynı ürünü ilk 10'da bulma oranımızı test kümemizde yüzde 45'ten yüzde 63'e, ayakkabıda yüzde 19'dan yüzde 44'e çıkardı; hız ve bellek değişmedi."

**Dürüst karşılaştırma:** "En yüksek arama başarısını çoğu testte Marqo-FashionSigLIP verdi. Biz FashionCLIP'i seçtik, çünkü yaklaşık üçte bir bellekle çalışıyor, sorgu süreci daha kısa ve metinli aramalarda benzer sonuç veriyor."

**Metin ve görsel birlikte:** "Metnin ağırlığı yüzde 50 olduğunda FashionCLIP, SigLIP2 ve Marqo arasında anlamlı fark bulmadık."

**Sınır:** "Bu sayılar kendi test kümemizdeki sonuçlardır, genel doğruluk oranı değildir. Gerçek kullanıcı fotoğraflarında bütün modeller zorlanıyor."

## 11. Dosyalar ve yeniden üretme

| Dosya | İçerik |
|---|---|
| `hazirla_vektorler.py`, `vektorler.npz` | Metin sorgu vektörleri |
| `karsilastir.py`, `ozet.json`, `sorgu_sonuclari.json` | Ortak test ve sorgu bazında sonuçlar |
| `olcum_maliyet.py`, `maliyet.json` | Süre, bellek, boyut |
| `tablolar.py`, `ISTATISTIK.md` | Bütün ortalamalar ve güven aralıkları |
| `gorseller.py`, `grafik_*.png`, `ornek_*.png`, `ornek_sayimlari.json` | Grafikler ve örnekler |

Testler `eval/cache/` altındaki hazır sorgu ve vektör dosyalarını da kullanır. Uygulama kodu, indeksler ve önceki deney sonuçları değiştirilmemiştir.
