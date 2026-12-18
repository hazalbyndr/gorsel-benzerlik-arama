# Proje Özeti

Bu dosya projenin ne olduğunu, neden var olduğunu, kapsamını ve mevcut durumunu açıklar.

## Projenin adı

GiyBul. İlk geliştirme kaynağı GiyBul-Version2, ortak veri kaynağı orijinal FindSimilar klasörüdür.

## Kısa tanım

Kullanıcının yüklediği ürün görseline, yazdığı metin açıklamasına veya görsel ve metni birlikte kullanarak yaptığı sorguya uygun ürünleri, bir ürün görsel veri setinde arayan FashionCLIP tabanlı (kapsam doğrulaması CLIP ile) web arayüzlü bir görsel benzerlik arama motoru. Giyim ve ayakkabı ürün gruplarını ve bunların alt kategorilerini kapsar. Çanta kategorisi kapsamdan çıkarılmıştır. Arama, ürünün birebir aynısını doğrulamaktan ziyade görsel açıdan benzer ürünleri bulmaya odaklanır.

## Ana amaç

Görsel üzerinden benzer ürünleri bulmayı sağlayan bir sistem geliştirmek; projeyi hem Görüntü İşleme dersi kapsamında sunmak hem de GitHub portföyünde sergilemek.

## Kapsama dahil olanlar

- Giyim ve ayakkabı ürünleri ile bunların çeşitli alt kategorilerinde görsel benzerlik araması.
- Kullanıcının yalnızca görsel, yalnızca metin veya görsel + metin kullanarak arama yapabileceği ve sonuçları görebileceği web arayüzü.
- Görsel + metin sorgularında, örneğin yüklenen kırmızı tişörte biçimce benzeyen mavi ürünleri veri setinden bulmaya yönelik özellik odaklı arama.
- Kullanıcının mevcut CLIP tabanlı benzerlik kodlarını koruyup önce inceleyerek adım adım geliştirmeye devam etme.
- Sonuçlarda ürün görseli, benzerlik skoru, ürün adı ve kategorisinin gösterilmesi.
- Giyim için `Marqo/deepfashion-inshop`, ayakkabı için UT Zappos50K veri setlerinin kullanılması.
- En yakın en fazla 10 ürünün azalan hibrit skor sırasıyla listelenmesi; kapsam dışı sorgularda kontrol, düşük benzerlikte uyarıyla sonuç gösterimi.
- Kategori filtresi olmadan giyim ve ayakkabı ürünlerinin tamamında arama yapılması.
- **Opsiyonel ek özellik (şimdilik zorunlu değil):** Kullanıcının çok ürünlü bir fotoğrafta ilgilendiği ürünü seçip yalnızca o ürüne benzer sonuçları araması. Üç temel arama modu çalışır hale getirildikten sonra, projenin ilerleyişine ve kalan zamana göre eklenip eklenmeyeceğine karar verilecek. İlk seçenek, ürünü kullanıcıya elle seçtirip görüntüyü kırpmaktır; otomatik nesne tespiti şu aşamada taahhüt edilmemiştir.

## Kapsam dışında kalanlar

- Kategoriye göre sonuç filtreleme özelliği.

## Mevcut durum

### Ana arama modeli: FashionCLIP (16 Aralık 2026)

Görsel, metin ve görsel + metin aramaları FashionCLIP ve kendi indeksiyle (`data/embeddings/fashionclip/`, 102.612 görsel) çalışır. Kıyafet/ayakkabı doğrulaması ve ürün türü tahmini CLIP'te kalır. Ayar `src/model_config.py` dosyasındadır; `GIYBUL_SEARCH_MODEL=clip` eski sisteme döner. Bölütleme, renk analizi, görünüş filtresi ve yeniden sıralama değişmedi. Arayüz bu değişiklikte yeniden tasarlanmadı. Ayrıntı ve ölçümler: `eval/results/integration/RAPOR.md`.

Bilinen açık sorunlar: ayakkabılarda renk etiketi olmadığı için renkli ayakkabı aramaları giyim getirebiliyor; hibrit aramada renk uyumu zayıf.

### Yeni arayüz (19 Aralık 2026)

`arayuz-b` dalında Streamlit arayüzü siyah-beyaz, minimal ve editoryal bir tasarımla yenilendi (`ui/giybul.css`, `static/giybul/`, `.streamlit/config.toml`). Ana sayfada başlık, bütünleşik arama çubuğu ve örnek aramalar; arama sonrası solda referans görsel ve kontroller (metnin etkisi, fotoğraftan ürün seç), sağda dört sütunlu sonuçlar bulunur. Arama, tür tanıma, özellik kapıları, segmentasyon ve çevrim dışı çalışma değişmedi. Eski arayüz `demo-hazirlik` dalındadır. Kurulum ve çalıştırma README'dedir.

### Renk eşleştirme (17 Aralık 2026)

Kırmızı/bordo, beyaz/krem, mavi/lacivert ve pembe/fuşya ayrı renklerdir; yakın tonlar kademeli ve daha düşük puan alır (`src/query_intent.py`, `src/fashion_catalog.py`). Ölçüm ve kalan sorunlar: `eval/results/color_stages/RAPOR.md`. Katalog renk etiketleri güvenilir değildir; tek başına doğruluk ölçütü olarak kullanılmaz.

### Renk filtresi (18 Aralık 2026)

Katalog renk etiketleri ürün düzeyindedir (bir ürünün tüm renk varyantları aynı etiketi taşır); "kırmızı" yazınca sarı ceket gelmesinin kökü budur. Çözüm: mevcut FashionCLIP vektörlerinden "a photo of a <renk> <tür>" istemleriyle 15 renk olasılık tablosu (`src/build_color_table.py`, `src/color_check.py`). Yeni model veya embedding üretilmedi, indeksler değişmedi.

- **Sıkı filtre yalnız** kırmızı, sarı, yeşil, mavi, mor, turuncu. Siyah, beyaz, bej, krem, pembe, bordo filtreye alınmadı (kadın giyim/ayakkabı doğrulamasında bordo ~%64, mor ~%64, ayakkabıda sarı %38 kesinlik); bunlar eski puanlamayla sürer.
- **Eşik 0,7 deneyseldir**: renk, olasılığı ≥ 0,7 ve en yüksek olduğunda baskın sayılır. Küçük elle yargı örneklerinde seçildi, doğruluk oranı olarak sunulmaz.
- Filtre açıkken liste yanlış renkle **doldurulmaz**; adaylar azsa tüm katalogdaki doğrulanmış ürünlerden benzerliğe göre en çok 300 aday eklenir. Sonuç 10'dan azsa veya yoksa arayüz bunu söyler. Kürklü/deri/uzun kollu davranışı değişmedi (kontrol sorgularında ilk 10 birebir aynı).
- **Takım arkadaşı için kurulum:** `data/` git dışındadır; tablo yoksa filtre kapalı kalır ve eski davranış sürer. Oluşturmak için proje kökünde: `.venv/bin/python src/build_color_table.py` (Windows: `.venv_windows\Scripts\python src\build_color_table.py`), yaklaşık 7 saniye. Katalog değişirse yeniden üretilmelidir. Tabloda olmayan ürün filtre açıkken dışarıda kalır.
- **Ölçümler** (`eval/color_filter/RAPOR.md`; elle, tek yargıç, kör A/B, 24 sorgu: 18 renk + 6 kontrol): ilk 10'da doğru renk %33 → %77 (59/180 → 132/172, belirsizler ayrı), yanlış renk %51 → %5. "ceket + sarı" 10 → 2 sonuç (katalogda yalnız 2 doğrulanmış sarı ceket). Renk sorgularında görsel benzerlik 0,573 → 0,541, biçim 0,724 → 0,699 (yanlış renkli ama şekli yakın ürünler elendi). Arama süresi artmadı (toplam medyan 8,6 → 7,2 sn; fark çoğunlukla sistem yükü, kazanç sayılmaz).
- **Sınırlamalar:** tek yargıç ve küçük örnek; erkek örneği yalnız ilk 4.000 katalog görseli; mor ve turuncuda hata sürüyor ("ceket mor" 10'un 3'ü, "ceket turuncu" 4'ü yanlış). Katalog ürün türü etiketi hatası renk kararını az etkiliyor (yanlış türlü 47 üründe %96 aynı karar). Kazak fotoğrafında tür çıkarılmadığı için ceket/pantolon da gelebilir; FashionCLIP ile ürün türü tanıma ayrı deneydir (`eval/type_recognition/RAPOR.md`) ve 18 Aralık 2026'da hibrit aramaya entegre edildi (aşağıdaki "Otomatik ürün türü" bölümü).
- **Testler ve OMP çakışması:** `python -m unittest discover` ile tüm testler tek süreçte çalıştırılınca torch ve faiss aynı süreçte libomp çakışması yüzünden çöküyor (mevcut bilinen sınır). Bu yüzden testler dosya dosya çalıştırılır. 18 Aralık'ta bu commit öncesi çalıştırılanlar ve sonucu OK: `tests.test_color_filter` (10 test), `tests.test_color_filter_ui`, `tests.test_smart_search`, `tests.test_color_grading`. Diğer test dosyaları bu oturumda, bu commit öncesinde yeniden çalıştırılmadı; bütün testlerin geçtiği iddia edilmez.

### Tıklayarak ürün seçmede renk uyumu (18 Aralık 2026)

Seçilen ürünün kırpığı gerçek SegFormer maskesiyle kesilir (maske değişmedi). Sorun, renk ölçümünün parlaklığa dayanması, rengin düşük ağırlığı ve dar aday havuzuydu (örn. krem gömlek sorgusunda siyah/mavi/pembe gömlekler). Çözüm yalnız "Ürün türünü aramaya kat" açıkken çalışır: kırpığın FashionCLIP renk dağılımı ile katalog renk tablosunun uyumu (`src/region_color.py`), belirgin farklı renk ailesine ve türe ceza, katalog genelinden en çok 300 renk uyumlu aday, doku (0,08). Kullanıcı metinde renk yazarsa bu mod devreye girmez; düz görsel arama ve renk filtresi değişmedi. Katalog alt türü etiketi hatalıysa açıklamadaki çelişki kontrol edilir (yalnız üst giyim). Kullanıcıya renk/tür seçtirilmez.

- **Ölçüm** (`eval/region_color/RAPOR.md`; elle, tek yargıç, kör, 14 sorgu, 6 açık + 5 koyu + 3 diğer): doğru renk %48 → %56 (yalnız renk uyumu) → %73 (renk uyumu + havuz); yanlış renk %21 → %8 → %1. **Kesim uyumu elle yargıda %66 → %62 → %56'ya düştü** (otomatik siluet/doku/görsel kosinüs göstergeleri düşüşü göstermedi); bu bir takas olarak değerlendirilir. Süre değişmedi (toplam medyan 7,7 → 7,4 sn).
- **Sınırlar:** ayarlar deneyseldir ve aynı küçük sorgularda seçildi; etek kırpığı bozuktu (yalnız renk ölçüldü); tarayıcıda tıklayarak uçtan uca denenmedi. Katalogda krem/bej gömlek azdır.
- **Testler:** `tests/test_region_color.py` (15 test) ve diğer 16 test dosyası dosya dosya çalıştırıldı, geçti (`test_color_similarity.py` yalnızca çıktı yazan bir betik). Hepsini tek süreçte çalıştırmak OMP çakışması yüzünden çöker; testler dosya dosya çalıştırılır.

### Demo hazırlığı (17 Aralık 2026)

Demo bu bilgisayarda yapılacak; geliştirme `demo-hazirlik` dalındadır. Uygulama modelleri yerel önbellekten yükler ve ağ tamamen kapalıyken görsel, metin, görsel + metin aramaları ve ürün seçme çalıştı. Veri yolu artık proje klasörünün adına bağlı değildir (`GIYBUL_SHARED_ROOT` verilmezse proje kökü).

### Metnin etkisi kaydırıcısı (16 Aralık 2026)

Otomatik ürün türü (18 Aralık 2026): Kullanıcı fotoğraf yükleyip yalnızca öznitelik ("bordo", "kürklü", "çizgili") yazdığında kaynak ürünün türü FashionCLIP görsel vektörü ve ayrıntılı tür tarifleriyle (`src/type_prompts.py`) bulunur; yeni model veya embedding yoktur. Tür olasılığı ≥ 0,80 ise tür aramada korunur, altında eski komşu/CLIP mantığı geçerlidir ve tür zorlanmaz. **0,80 eşiği deneyseldir** (deney raporu 0,70–0,80 önerdi); olasılıklar çoğu zaman 1,00'a yakındır ve doğruluk oranı olarak sunulmamalıdır. Metinde açık tür yazılırsa kullanıcının isteği öncelikli. Yalnızca hibrit/tıklayarak seçme arama adımında açıktır (`smart_search.rank_query`); görsel-yalnız arama, CLIP ayarı, renk filtresi ve segmentasyon değişmedi. Kapatma: `GIYBUL_FC_KIND=0`. Ölçüm (ilk 10 sonucun doğru türde oranı, deneysel, tek etiketleyici): 30 gerçek yüklemede %83 → %99; 13 yeni örnekte (4 tişört, 4 sweatshirt, 4 hırka, test_tshirt.jpg) %51 → %58. Bilinen hatalar: bir sweatshirt görseli %92 güvenle "etek" bulundu (önce de 0/10; tam boy fotoğrafta alt giysi baskın çıkıyor); bir tişört "şort" (%64), bir hırka "ceket" (%70) çıktı, eşik altı olduğu için zorlanmadı; test_tshirt.jpg hırka (%29) çıktı, zorlanmadı. Süre: arama adımı değişmedi (medyan 1,36 → 1,34 sn); görsel kodlamaya sorgu başına ~0,3 sn eklenir. Ayrıntı: `eval/type_recognition/RAPOR.md`. Algoritma geliştirme aşaması bu noktada kapatıldı.

Tür kapısı (18 Aralık 2026): Hibrit aramada kaynak türü güvenilirse (FashionCLIP ≥ 0,80) farklı türdeki ürünler aday havuzuna girmez; tür tablosu `data/kind_table_fc.npz` (git dışı, `src/build_kind_table.py` ile üretilir) ürünün kendi görselinden çıkarılır, hatalı katalog etiketlerine tek başına güvenilmez. Belirsizse üst grup korunur, kullanıcıya tür seçtirilmez; metin kaynak türle birleştirilir. Kapatma: `GIYBUL_KIND_GATE=0`. Eşikler deneyseldir. Özellik kapısı (18 Aralık 2026): kullanıcı renk/desen/malzeme yazıp tür yazmazsa istenen özelliği sağlamayan ürün havuza girmez (`src/attributes.py`, `data/attribute_table_fc.npz`, `GIYBUL_ATTR_GATE=0` ile kapanır); uygun ürün azsa liste doldurulmaz, arayüz "yalnızca N ürün bulundu" veya "uygun ürün bulunamadı" der. Vektör aritmetiği denendi, fayda göstermediği için varsayılan kapalıdır (`GIYBUL_ATTR_ARITH=1`). Kaynak tasarımını (cinsiyet, yırtık vb.) koruma henüz yoktur. Üç tablonun üretimi README'dedir. Ayrıntı: `eval/type_recognition/RAPOR.md`.

Görsel + Metin modunda varsayılan metin ağırlığı %50’dir (17 Aralık 2026). "Metnin etkisini kendim ayarlayayım" seçeneği açık gelir; kapatılırsa ağırlıklar metne göre otomatik seçilir. Kaydırıcıdaki pay yazılan metne (%0–100), kalanı fotoğrafa verilir; bu durumda metin ve görsel benzerlik puanları aday havuzu içinde 0–1 aralığına ölçeklenip sıralanır. Kural `src/smart_search.py` içindedir. 71 kıyafet + renk sorgusunda %50, otomatik ayara göre renk uyumunu artırdı, %100 ürün türünü bozdu; FashionCLIP ile SigLIP2 arasında %50 ve altında tür/renkte anlamlı fark çıkmadı (`eval/results/text_weight/RAPOR.md`). 60 ayakkabı sorgusunda da FashionCLIP + %50 + 70 aday en dengeli sonuç verdi; 300 aday ürün türünü düşürdü. Marqo-FashionSigLIP 20.792 görsellik alt katalogda aynı ürünü bulmada FashionCLIP’ten iyi, görsel + metin renk sorgularında benzer çıktı; sonrasında tam katalog karşılaştırması yapıldı (`eval/results/marqo_full/RAPOR.md`): Marqo aynı ürünü bulmada iyi, metin ve görsel + metinde benzer, gerçek fotoğraflarda ve maliyette geride. 17 Aralık 2026’da kullanıcı ana model olarak FashionCLIP’te kesin karar verdi ve model araştırmasını kapattı; dört modelin nihai karşılaştırması `eval/results/final_comparison/RAPOR.md` dosyasındadır.

### Version8 — akıllı arama

Görsel + Metin modunda FAISS, görsel ve metin adaylarını birlikte toplar. Renk isteyen sorgularda katalog renk eşleşmesi ve gerektiğinde maskeli CIELAB paleti değerlendirilir. Kullanıcı yalnızca renk yazarsa görsel, renk ve şekil metinden daha ağır basar. Ürün türü tercihi arama puanına eklenir. Şekil hesabında düz arka plan yöntemi yetersiz kalırsa GrabCut da denenir. Metinli sorgularda Türkçe moda sözlüğü eşleşmeleri doğrudan CLIP metin girdisine aktarılır, kalan ifadeler için mevcut çeviri kullanılır. Kapsam dışı kelimeler ve güçlü CLIP kapsam denetimi uyarı üretir.

“Siyah olmayan” gibi renk olumsuzlukları katalog renk etiketleriyle, etiket yoksa baskın CIELAB renkleriyle değerlendirilir. “Desensiz” için katalog açıklamasında düz renk kanıtı, “topuksuz” için katalogda düz ayakkabı sınıfı aranır. Katalog bilgisi sınırlı olduğunda bu koşullar uygun olabilecek bazı ürünleri eleyebilir.

Görsel türü tahmini CLIP'in ayrıntılı ürün etiketlerini ve yakın katalog eşleşmelerini kullanır. 20 katalog örneğinde 14 etiket eşleşti, 5 örnekte sistem etiket vermedi ve 1 örnekte yanlış etiket verdi. Bu küçük örneklem dört ürün türünü kapsar.

10 Aralık 2026'da 22 otomatik test geçti. Beyaz elbise ve “mor” sorgusunda ilk 10 sonucun tamamı mor tonlarında katalog etiketli elbiselerdi. Bunların dokuzu tek başına Purple, Lavender veya Mauve etiketliydi. Version7'de aynı sorguda karşılaştırma için seçilen tam mor etiketlerinden üçü vardı. İlk 10 Version8 sonucu içinde en az yedisinde silüet skoru hesaplandı. “Siyah olmayan elbise”, “desensiz elbise” ve “topuksuz ayakkabı” sorguları kendi koşullarından geçen 10'ar sonuç verdi. “Oversize fitilli kazak” 10 sonuç üretti. “Araba”, “telefon” ve “kablosuz fare” reddedildi. Bu ölçümler belirli sorgulara ve katalog etiketlerine dayanır.

### Version7 — dört sinyalli görsel sıralama

Görselle Ara modunda mevcut FAISS adayları CLIP, CIELAB renk, LBP/GLCM doku ve silüet şekil skorlarıyla yeniden sıralanır. Tüm sinyaller hesaplanabildiğinde deneysel ağırlıklar CLIP yüzde 67,5, renk yüzde 22,5, doku yüzde 5 ve şekil yüzde 5'tir. Kullanılamayan doku veya şekil ağırlığı önceki CLIP/renk taban skoruna döner. Renk, doku ve şekil aynı ürün maskesini kullanır. Kartların **Benzerlik detayları** bölümü hesaplanabilen bileşenleri gösterir. Önceki iki ürün karşılaştırma formu kullanıcı isteğiyle kaldırıldı.

10 Aralık 2026 doğrulamasında 13 otomatik test geçti. Edge'de gerçek fotoğrafla 10 sonuç kartı, dört skor bileşeni ve karşılaştırma formunun kaldırıldığı doğrulandı. Version6 ve Version7 aynı CLIP vektörleriyle iki giysi ve iki ayakkabı sorgusunda 10'ar sonuç üretti. İlk 10'da 8–10 ortak ürün vardı. Katalog alt kategorisi eşleşmeleri sırayla 5→5, 6→5, 10→10 ve 10→10 oldu. İlk beşin görsel incelemesinde ayakkabı benzerliği korundu. İkinci giysi sorgusunda iki sürüm de benzer renkte şortları uzun pantolonun önünde gösterdi. FAISS ve yeniden sıralama adımı Version6'ya göre yaklaşık 0,1–0,5 saniye ek süre aldı. Bu ölçümler dört örnek sorguya aittir.

### Version6 — doku ve şekil karşılaştırması

Streamlit'teki **İki ürünü karşılaştır** bölümünde iki görselin ürün maskelerinden ayrı skorlar üretilebilir. Doku, iki ölçekte LBP ve üç uzaklıkta dört yönlü GLCM dağılım benzerliğinin ortalamasıdır. Şekil, normalize edilmiş silüet örtüşmesini en-boy oranıyla birleştirir. Aynalanmış görünüm de örtüşme hesabına katılır. Yetersiz maske veya doku alanında ilgili skor gösterilmez. Ölçü görseldeki göreli orandır. Hibrit arama sonuçlarına entegrasyon Version7 kapsamında değerlendirilir.

10 Aralık 2026'da Version5 ve Version6 için toplam 10 otomatik test geçti. Düz, çizgili, ekose, örgü ve noktalı desen simülasyonlarında her tür kendi değiştirilmiş örneğine daha yakın çıktı. Bir katalog gömleğinin parlaklığı değiştirilince doku skoru 0,989, aynı gömlek düz bir gömlekle karşılaştırılınca 0,745 oldu. Örnek bot–bot şekil skoru 0,756, bot–loafer skoru 0,574 oldu. Edge doğrulamasında aynı katalog görseli iki alana yüklendiğinde iki skor da 1,00 çıktı ve mevcut metin araması 10 kart gösterdi. Bu gözlemler kontrollü örnekleri ve sınırlı katalog çiftlerini kapsar. Belirgin perspektif farkı, düşük çözünürlük ve hatalı maske skorları etkileyebilir.

### Version5 — segmentasyon ve renk

Görsel sorgu ve mevcut FAISS adaylarının CIELAB renk paleti ürün maskesiyle hesaplanır. Düz arka plan kenar rengiyle ayrılır, diğer sahnelerde sınırlı çözünürlükte GrabCut kullanılır. Maske dış sınırındaki küçük, ten rengine benzeyen parçalar, ürün merkezi korunarak ayıklanır. Adayın merkezindeki ürün boyutu, paletin merkezden mi maskenin daha geniş alanından mı alınacağını belirler. Güvenilmez maskede önceki merkez yöntemi devreye girer. Var olan yüzde 75 CLIP ve yüzde 25 renk ağırlıkları uygulandı. Maskeler arama sırasında bellekte hesaplanır.

10 Aralık 2026 doğrulamasında beş otomatik örnek geçti. Düz ve geçişli arka plan, ten rengine yakın bej ürün, görünür ten, birden fazla giysi ve belirsiz maske durumları denendi. 36 giysi ve 36 ayakkabı katalog örneğinin her grubunda otomatik koşulları geçen 33 maske elde edildi. Bu sayı maskelerin sınırlı boyut ve merkez koşullarını karşıladığını gösterir. Örnek maskelerin görsel incelemesinde benzer renkte arka plan ve aynı karede birden çok giysi bulunan sahnelerde ayrım hataları görüldü.

Version4 ile aynı CLIP sorgu vektörleri ve indeks kullanılarak iki giysi ve iki ayakkabı sorgusu karşılaştırıldı. Her iki sürüm dört sorguda da sıralı 10 sonuç verdi. İlk 10 sonuçta 4–8 ortak ürün vardı. Bir giysi sorgusunda birebir katalog renk etiketi eşleşmesi 7'den 4'e düştü, diğerinde 3 olarak kaldı. Görsel incelemede ilk sorgu iki sürümde de koyu pantolonlar getirdi. Katalog rengi, arama sonucunun görsel uygunluğunu değerlendirmek için kullanılan göstergelerden biridir. FAISS ve renk adımı bu küçük örneklemde Version4'te yaklaşık 2,2–2,7, Version5'te 2,2–4,2 saniye sürdü.

### Version4 — tarayıcı doğrulaması

10 Aralık 2026'da yerel Edge oturumunda üç arama modu gerçek ortak katalogla çalıştırıldı. Görsel, Türkçe metin ve görsel + Türkçe metin sorgularının her biri 10 sonuç kartı gösterdi. Bozuk görselde hata mesajı çıktı ve arama düğmesi kapalı kaldı. Mod değiştirilince önceki sonuçlar temizlendi. Kapsam dışı bir sebze görseli, gerçek CLIP doğrulamasında web akışının ret koduyla durdu. Düşük benzerlik uyarısının sonuç kartını koruduğu, sonuç gösterim işlevine kontrollü veri verilerek doğrulandı. Version4 için arama davranışında kod değişikliği gerekmedi.

Yeni hedefler arasında segmentasyon, gürültüye dayanıklı renk analizi, LBP ve GLCM ile doku analizi, şekil karşılaştırması ve dört sinyalli yeniden sıralama bulunur. Uygulama kapsamı her önemli geliştirmeden önce ayrıca onaya sunulur.

### Version3 — ortak veri

GiyBul-Version3, Version2'deki Streamlit arayüzünü ve üç sorgu akışını ortak katalog ve indeksle kullanır. Uygulama ve terminal başlatma bilgileri proje kökündeki README'dedir. 10 Aralık 2026 taramasında katalogdaki 102.615 kayıttan 102.614 görsel yolu bulundu. Dosyası eksik olan bir ayakkabı kaydı katalogda korunur ve arama sonuçlarında atlanır.

10 Aralık 2026 doğrulamasında uygulamanın arama işlevi gerçek ortak katalogla dört sorguda başarılı oldu. Giyim ve ayakkabı görselleri, Türkçe metin ve görsel + Türkçe metin ayrı ayrı denendi. Her sorgu 10 mevcut görsele skora göre sıralı biçimde ulaştı. 14 Python dosyası sözdizimi kontrolünden geçti. Streamlit üzerinden tarayıcı etkileşimi bu testlerin kapsamında doğrulanmadı.

## FindSimilar geçmişi — Kasım 2026

> Bu başlıktan sonraki bölümler tarihsel kayıttır; güncel durum yukarıdaki "Mevcut durum" bölümündedir.

**26 Kasım 2026 itibarıyla CLIP + FAISS tabanlı katalog ve harici görsel araması Windows ortamında çalıştırıldı.** Web arayüzü, yalnızca metin ve görsel + metin arama modları henüz geliştirilmedi.

- **Toplam katalog:** 102.615 görsel; 52.591 giyim (`Marqo/deepfashion-inshop`) ve 50.024 geçerli ayakkabı (UT Zappos50K).
- **Görsel özellikleri:** CLIP `openai/clip-vit-base-patch32` ile 512 boyutlu, L2-normalize edilmiş vektörler. Önceden hesaplanmış özellikler `data/embeddings/full/` altında 103 parça halinde saklanıyor; yeniden çıkarılmaları gerekmiyor.
- **Arama indeksi:** `data/embeddings/full_index.faiss` dosyasında 102.615 vektör; karşılık gelen kayıtlar `data/embeddings/full_catalog.csv` dosyasında.
- **Çalışan arama akışı:** Terminalden katalog ürün numarası giriliyor veya Tkinter ile harici görsel seçiliyor; CLIP ile sorgu vektörü çıkarılıyor, FAISS ile adaylar bulunuyor ve sonuçlar görselleştiriliyor. Hibrit arama, kategori kontrolü ve düşük benzerlik uyarısı kullanıcı tarafından doğrulandı.
- **Çalışan kaynak dosyalar:** `src/run_search.py`, `src/encode_query.py`, `src/search_faiss.py`, `src/visualize_results.py`, `src/color_similarity.py`, `src/image_validator.py`.
- **Süreç ayrımı:** PyTorch/CLIP ve FAISS aynı Python sürecinde kullanıldığında karşılaşılan `segmentation fault` nedeniyle sorgu kodlama, arama ve görselleştirme `subprocess` üzerinden ayrı Python süreçlerinde yürütülüyor.
- **Çıktılar:** `data/embeddings/query_vector.npy`, `data/embeddings/search_results.json`, `data/embeddings/search_results.png`. Sonuçlarda görsel ve benzerlik skoru bulunuyor; katalogdaki kategori/metadata alanları JSON'a aktarılıyor.
- **Doğrulama:** Hem giyim hem ayakkabı sorguları başarıyla çalıştırıldı. Arama tüm katalogda yapılıyor; kategori seçimi veya kategori filtresi eklenmiyor.
- **Sıradaki geliştirmeler:** Streamlit web arayüzü, ardından metin ve görsel + metin arama modları.
- **Korunacak veriler:** Orijinal görseller, 103 özellik parçası, FAISS indeksi ve katalog dosyası silinmeyecek veya gereksiz yere yeniden oluşturulmayacak.

## 25 Kasım geliştirmeleri ve doğrulama durumu

- `src/run_search.py`: Tkinter dosya seçici, katalog/harici görsel/çıkış menüsü. Harici görsel araması başarıyla çalıştırıldı.
- `src/color_similarity.py`: OpenCV, NumPy ve Pillow ile renk analizi. V1 tüm görselde HSV histogramı, V2 merkezi ROI ve H/S histogramı, V3 merkezi ROI + CIELAB + 3 kümeli K-Means. V3, iki yönlü ağırlıklı en yakın renk mesafesini `exp(-mesafe/25)` ile skora dönüştürüyor. Fonksiyon adları eski testle uyumluluk için korunuyor.
- `tests/test_color_similarity.py`: Son aramanın JSON çıktısından bağımsız renk testi. Mavi kazak, siyah kazak, beyaz elbise, desenli gömlek ve ayakkabı ile denendi. V3 mavi kazakta beklenen 3. ve 4. adayları renk sırasının başına taşıdı; siyah kazakta beyaz aday düşük skor aldı. Desenli örnekte uygun renkli adayın ilk 10 içinde bulunmaması bir sınırlılık. Beş örnek genel doğruluk kanıtı değildir.
- `src/search_faiss.py`: Deneysel hibrit yeniden sıralama eklendi: 100 aday, %75 ham CLIP/FAISS skoru + %25 renk skoru, ilk 10 sonuç. `clip_score`, `color_score` ve nihai `score` alanları. Girinti hatası giderildi ve `py_compile` başarılı bildirildi; uçtan uca çalışma testi 26 Kasım’da kullanıcı tarafından başarılı bildirildi. FAISS metriği ve skor kalibrasyonu kontrol edilmedi.
- Sabit ROI ürün segmentasyonu değildir; arka plan, açı, ışık, desen ve ürün konumu sonuçları etkileyebilir. Doku/şekil analizi ve ayrıntılı optimizasyon ertelendi.
## 26 Kasım geliştirmeleri ve doğrulama durumu

- Hibrit aramanın çalıştığı kullanıcı tarafından doğrulandı. Araba ve lahana sorguları kontrol eklenmeden önce alakasız ayakkabılar getirdi. Hibrit ilk 10 içinde gözlenen maksimum ham skorlar sırasıyla 0.579 ve 0.705; tüm 100 adayın maksimumu ölçülmedi.
- `src/image_validator.py`: mevcut CLIP modeliyle 8 desteklenen ve 10 desteklenmeyen İngilizce açıklama üzerinden Zero-Shot sınıflandırma. `tests/test_image_validator.py` bağımsız test için eklendi.
- `src/encode_query.py`: kapsam dışı en iyi etiket ve güven >= 0.70 ise çıkış kodu 2; daha düşük güvenle kapsam dışı etiket geldiğinde kullanıcıya devam sorusu. Desteklenen en iyi etiket doğrudan kabul edilir. `src/run_search.py` çıkış kodu 2'yi yakalayıp aramayı durdurur. Lahana ve araba reddedildi, ekoseli gömlek kabul edildi (kullanıcı bildirimi).
- `src/search_faiss.py`: hibrit öncesinde adaylar arasındaki maksimum ham skor `best_clip_score`; 0.65 altında `low_similarity=True`. Sonuçlar elenmez. JSON'a iki alan eklenir. Uyarı: “Aradığınız ürüne yüksek benzerlik gösteren bir ürün bulunamadı. Kataloğumuzdaki en yakın ürünler aşağıda listelenmiştir.”
- Uyarı, geçici 0.99 eşiği ile başarıyla test edildi; 0.65'e geri alınması istendi, geri alındığı ayrıca doğrulanmadı. 0.65 ve 0.70 kalibre edilmiş eşikler değildir. FAISS metrik tipi ayrıca doğrulanmadı.
- Web arayüzü henüz geliştirilmedi; Streamlit kurulumu da doğrulanmadı. Web entegrasyonunda terminal `input()` onayı yerine arayüz onayı kullanılmalı; reddedilen sorgunun önceki JSON/PNG çıktısını göstermemesi sağlanmalı. Sabit çıktı dosyaları nedeniyle eşzamanlı sorgular ayrıca ele alınmalı.
- GitHub'da yalnız kod ve bağlam paylaşılacak; veri ve sanal ortamlar yerel kalacak. Güncel yerel kodlar ve GitHub durumu doğrudan incelenmedi; sonuçlar kullanıcı test bildirimlerine dayanır.

## Önemli konumlar

- Giyim: `data/images/`, `data/metadata.csv`, indirme kodu `src/dataset.py`
- Ayakkabı orijinal görselleri: `data/shoes/ut-zap50k-images/`
- Ayakkabı orijinal metadata: `data/shoes/ut-zap50k-data/meta-data.csv` ve `image-path.mat`
- Ayakkabı hazırlanan metadata: `data/shoes/metadata.csv`, hazırlama kodu `src/prepare_shoes.py`
- Birinci geliştirici: Python 3.11 sanal ortamı `.venv`, Apple M2 / 16 GB RAM
- İkinci geliştirici: Windows 11, Python 3.12.0, `.venv_windows`; ana `src/` klasörü. PyTorch, Transformers, FAISS-CPU, NumPy, Pillow, Matplotlib ve OpenCV kuruldu; Tkinter çalışıyor.
- Bu yollar Kasım 2026'daki FindSimilar çalışma düzenini belgeler. Güncel Windows sürümü için proje kökündeki README'ye bak.


## Mevcut aramayı çalıştırma

Web arayüzü, proje kökünde:

```bash
.venv/bin/python -m streamlit run app.py
```

Eski CLIP sistemiyle: `GIYBUL_SEARCH_MODEL=clip .venv/bin/python -m streamlit run app.py`. Terminal akışı: `python src/run_search.py`. Windows komutları kök `README.md` dosyasındadır.
