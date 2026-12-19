# Proje Kararları

Bu dosya kesinleşmiş ve gelecekteki çalışmaları etkileyecek kararları kaydeder. Geçici fikirler veya henüz onaylanmamış seçenekler buraya yazılmaz.

| Tarih | Karar | Gerekçe | Durum | Etkilediği alanlar |
|---|---|---|---|---|
| 2026-11-21 | Arama motoru, yüklenen görsele görsel açıdan benzer ürünleri bulmaya odaklanacak. | Kullanıcının seçtiği arama davranışı. | aktif | Arama mantığı, sonuç sıralaması, değerlendirme |
| 2026-11-21 | Arama sonuçlarında ürün görseli, benzerlik skoru, ürün adı ve kategori gösterilecek. | Kullanıcının seçtiği sonuç ekranı kapsamı. | aktif | Web arayüzü, veri seti alanları |
| 2026-11-21 | Ürün görselleri için hazır bir veri seti kullanılacak; hangi veri seti olduğu daha sonra belirlenecek. | Kullanıcının veri seti oluşturma tercihi. | değiştirildi | Veri hazırlama, ürün kataloğu |
| 2026-11-21 | Görsel ve metin ayrı ayrı veya birlikte kullanılarak arama yapılabilecek; görsel + metin sorgusu, örneğin ürün biçimini koruyup istenen renkte benzer ürünleri veri setinden arayabilecek. | Kullanıcının üç arama modunu açıkça istemesi. | aktif | CLIP entegrasyonu, sorgu birleştirme, yeniden sıralama, web arayüzü |
| 2026-11-21 | Arama sonuçlarında benzerlik skoruna göre sıralanmış en benzer 10 ürün gösterilecek. | Kullanıcının sonuç sayısı tercihi. | değiştirildi | Arama mantığı, web arayüzü |

| 2026-11-21 | Kategori filtresi olmayacak; arama tüm giyim ve ayakkabı ürünleri üzerinde yapılacak. | Kullanıcının kategori filtresi istememesi. | aktif | Arama mantığı, web arayüzü |

| 2026-11-21 | Projenin adı FindSimilar olacak. | Kullanıcının belirlediği proje adı. | aktif | Proje kimliği, dokümantasyon, arayüz |

| 2026-11-21 | Mevcut CLIP kodları korunarak adım adım geliştirilecek; değişikliklerden önce kodlar incelenecek. | Çalışan altyapıyı değerlendirmek ve gereksiz yeniden yazımı önlemek. | aktif | Kod geliştirme, mimari, test |

| 2026-11-21 | Fotoğraftaki ürünü seçerek arama yalnızca opsiyonel ek özellik olarak değerlendirilecek; üç temel arama modu tamamlandıktan sonra proje gidişatına göre karar verilecek. | Temel işlevlerin tamamlanmasını ek karmaşıklıkla riske atmamak. | aktif | Kapsam, geliştirme öncelikleri, olası görüntü kırpma özelliği |

| 2026-11-21 | Yeni veri seti için hedef katalog büyüklüğü 10.000–30.000 ürün görseli olacak; kesin veri seti daha sonra belirlenecek. | Kullanıcının veri seti ölçeği tercihi. | değiştirildi | Veri seti seçimi, özellik çıkarma, performans |
| 2026-11-21 | Geliştirme ortamı 16 GB RAM bulunan MacBook/Mac; işlemci/GPU bilgisi henüz bilinmiyor. | Teknik planlamada kullanılacak kullanıcı donanım bilgisi. | değiştirildi | Kurulum, toplu işleme, performans |

| 2026-11-21 | Geliştirme ortamı Apple M2 işlemcili, 16 GB RAM bulunan MacBook/Mac olarak netleşti. | Kullanıcının donanım bilgisini doğrulaması. | aktif | MPS desteği, kurulum, özellik çıkarma performansı |

| 2026-11-21 | FindSimilar iki kişi tarafından geliştirilecek; kod iş birliği için GitHub, ortak proje bağlamı için ChatGPT proje paylaşımı kullanılacak. | İki geliştiricinin farklı bilgisayarlardan koordineli çalışabilmesi. | aktif | Sürüm kontrolü, proje paylaşımı, görev dağılımı |

| 2026-11-21 | Yeni veri seti olarak Hugging Face üzerindeki `Marqo/deepfashion-inshop` kullanılacak; kategori kapsamı ve metadata uygunluğu incelenecek. | Kullanıcının açık veri seti seçimi. | aktif | Veri hazırlama, CLIP özellik çıkarma, ürün kataloğu |

| 2026-11-21 | Giyim veri seti `Marqo/deepfashion-inshop` olarak korunacak; veri setinin indirilen tüm bölümündeki ürün çeşitliliği korunacak. | Daha fazla farklı ürün arasından benzer ürün bulma olasılığını artırmak. | aktif | Giyim kataloğu, veri hazırlama |
| 2026-11-21 | Ayakkabı veri seti UT Zappos50K olacak; orijinal iç içe klasörler korunacak, görsel yolları `data/shoes/metadata.csv` içinde tutulacak. | Gereksiz kopyalama ve yeniden adlandırmayı önlemek. | aktif | Ayakkabı kataloğu, metadata |
| 2026-11-21 | Çanta kategorisi eklenmeyecek; giyim ve ayakkabı alt kategorileriyle devam edilecek. | Mevcut alt kategori çeşitliliği yeterli görüldü. | aktif | Proje kapsamı, veri toplama |
| 2026-11-21 | 10.000–30.000 görsellik başlangıç hedefi yerine mevcut yaklaşık 100 bin görsel korunacak; küçük örneklemde doğrulamanın ardından CLIP ile aşamalı indekslenecek. | Katalog çeşitliliğini azaltmadan donanım yükünü yönetmek. | aktif | CLIP, FAISS, performans |
| 2026-11-21 | Veri setlerindeki orijinal dosyalar silinmeyecek veya taşınmayacak; ortak katalogda yol temelli erişim kullanılacak. | Veri kaybını önlemek ve tekrar indirmeyi gereksiz kılmak. | aktif | Veri güvenliği, dosya organizasyonu |

| 2026-11-21 | Giyim için 52.591, ayakkabı için 50.024 olmak üzere toplam 102.615 görsel kullanılacak. | Hazırlanan ve doğrulanan tam katalog üzerinden geliştirmeye devam etmek. | aktif | Veri seti, arama kapsamı |
| 2026-11-21 | Önceden hesaplanan 103 CLIP özellik parçası, `full_index.faiss` ve `full_catalog.csv` korunacak; gereksiz yeniden hesaplama yapılmayacak. | Çalışan verileri korumak ve zaman kaybını önlemek. | aktif | Veri güvenliği, performans |
| 2026-11-21 | CLIP sorgu kodlama, FAISS arama ve sonuç görselleştirme ayrı Python süreçlerinde çalıştırılacak. | Aynı süreçte görülen `segmentation fault` hatasını önlemek. | aktif | Mimari, `src/run_search.py` |
| 2026-11-21 | Terminalde katalogdan ürün numarası seçerek arama, web arayüzüne geçilene kadar korunacak. | Başarıyla test edilen temel arama akışını bozmamak. | aktif | Test, arama akışı |
| 2026-11-21 | Kategori seçimi özelliği eklenmeyecek; arama tüm katalogda yapılacak. | Kullanıcının son kararı ve gereksiz arayüz karmaşıklığını önlemek. | aktif | Arama, kullanıcı deneyimi |
| 2026-11-21 | Öncelik görsel yükleme ve sonuçların gösterildiği web arayüzü; ardından metin ve görsel + metin araması olacak. | Çalışan çekirdek sistem üzerine aşamalı geliştirme yapmak. | değiştirildi | Yol haritası |
| 2026-11-22 | Son teslim tarihi 22 Aralık 2026 olacak. | Kullanıcının bildirdiği ders projesi teslim tarihi. | aktif | Takvim, önceliklendirme |

| 2026-11-25 | Windows 11 üzerinde Python 3.12.0 ve `.venv_windows` kullanılacak; ana `src/` dizini korunacak. | Diğer projeleri ve Mac ortamını etkilemeden çalışmak. | aktif | Kurulum, dosya yolları |
| 2026-11-25 | Katalog seçimine ek olarak Tkinter ile harici görsel seçimi sağlandı. | Kullanıcının kendi fotoğrafıyla arama yapabilmesi. | tamamlandı | `src/run_search.py` |
| 2026-11-25 | CIELAB + K-Means renk analizi deneysel olarak kullanılacak; 100 aday üzerinde %75 CLIP ve %25 renk ile yeniden sıralama denenecek. | Renk açısından daha uygun ürünleri üst sıralara taşımak. | aktif | `src/color_similarity.py`, `src/search_faiss.py`, testler |
| 2026-11-25 | En fazla 10 uygun sonuç gösterilecek; kapsam dışı veya yetersiz eşleşmeli sorgularda uygun mesaj verilecek. | Sistem ilgisiz ürünleri zorunlu olarak göstermemeli. | değiştirildi | Arama, doğrulama, arayüz |
| 2026-11-25 | Hibrit son testinden sonra kapsam dışı görsel ve eşleşme yok kontrolü, ardından web arayüzü, metin ve görsel + metin araması geliştirilecek. | Temel işlevlere öncelik vermek. | tamamlandı | Yol haritası |
| 2026-11-25 | Doku, şekil, desen ve segmentasyon ayrıntıları ana işlevler sonrasına; ayrıntılı kod öğrenimi sunum öncesine ertelendi. | Kullanıcının geliştirmeye öncelik verme tercihi. | aktif | İş planı |
| 2026-11-25 | İkinci geliştirici bir süre projeyi bağımsız geliştirip güncel sürümü ve değişiklikleri arkadaşına sunacak. | Kullanıcının belirlediği iş düzeni. | aktif | İş birliği, dokümantasyon |

| 2026-11-26 | Hibrit arama uçtan uca kullanıcı testinde çalıştı. | 100 aday, %75 CLIP ve %25 renk; ağırlıklar deneysel. | tamamlandı | Arama |
| 2026-11-26 | Zero-Shot kapsam kontrolü mevcut CLIP modeliyle yapılacak; desteklenmeyen sınıf güveni >= 0.70 ise durdur, daha düşükse kullanıcıdan devam onayı iste. | Araba ve lahana gibi sorguların ilgisiz sonuç üretmesini önlemek. | aktif | `image_validator.py`, `encode_query.py`, `run_search.py` |
| 2026-11-26 | Düşük benzerlik ret nedeni olmayacak; en yüksek ham CLIP skoru 0.65 altında ise uyarı verip en yakın sonuçları göster. | Geçerli fakat nadir ürünleri gereksiz reddetmemek. | değiştirildi | `search_faiss.py`, arayüz |
| 2026-11-26 | Uyarı metni: Aradığınız ürüne yüksek benzerlik gösteren bir ürün bulunamadı. Kataloğumuzdaki en yakın ürünler aşağıda listelenmiştir. | Kullanıcı tarafından onaylandı. | aktif | Terminal, web arayüzü |
| 2026-11-26 | Sıradaki geliştirme Streamlit web arayüzü; sonra metin ve karma arama. | Ana özelliklere öncelik. | aktif | Yol haritası |
| 2026-11-26 | GitHub paylaşımında kaynak kodlar ve bağlam belgeleri güncellenecek, veri seti ve sanal ortamlar yerel kalacak. | Büyük dosyaları paylaşmadan iş birliği. | aktif | Sürüm kontrolü |
| 2026-12-10 | GiyBul geliştirmeleri Version2 üzerinden başlar ve onaylanan önemli değişiklikler ayrı Masaüstü sürümlerinde yapılır. FindSimilar verileri yerinden okunur. | Önceki sürümleri ve ortak veriyi korumak. | aktif | Sürümleme, veri yolları, onay düzeni |
| 2026-12-10 | Segmentasyon, renk analizi iyileştirmesi, LBP ve GLCM doku analizi, şekil analizi ve çok sinyalli hibrit sıralama yüksek öncelikle geliştirilecek. | Kullanıcı, temel arama doğrulamasının ardından bu beş özelliği istedi. | aktif | Özellik çıkarma, yeniden sıralama, değerlendirme |
| 2026-12-10 | Görsel aramada renk çıkarımı için ürün maskesi kullanılır. Düz arka plan kenar renginden ayrılır, karmaşık arka planda GrabCut denenir ve belirsiz durumda önceki merkez kırpımı kullanılır. | Arka plan ve çevredeki tenin renk karşılaştırmasına etkisini azaltmak. | aktif | Segmentasyon, CIELAB paleti |
| 2026-12-10 | Ürün maskesinden LBP ve GLCM doku skoru ile silüet ve oran şekil skoru çıkarılır. İki görselin skorları arayüzde gösterilir. | Sinyalleri hibrit sıralama öncesinde bağımsız karşılaştırmak. | değiştirildi | Doku, şekil, karşılaştırma arayüzü |
| 2026-12-10 | Görsel arama FAISS adaylarını CLIP, renk, doku ve şekille yeniden sıralar. İki ürünü karşılaştır bölümü kullanıcı isteğiyle kaldırıldı. | Doku ve şekil ölçümlerini normal arama akışında kullanmak. | aktif | Görsel arama, sonuç kartları, arayüz |
| 2026-12-10 | Akıllı karma arama, metin doğrulama, tür tahmini, dinamik ağırlık, olumsuz ifadeler ve Türkçe moda sözlüğü Version8 içinde uygulandı. | Kullanıcı altı özelliğin aynı sürümde toplanmasını istedi. | aktif | Arama, dil çözümleme, sıralama |
| 2026-12-16 | Görsel arama için aday model FashionCLIP; tam katalog için CLIP'ten ayrı indeks `data/embeddings/fashionclip/` altında oluşturuldu. Ana uygulama indeks doğrulanıp onaylanana kadar değiştirilmeyecek; CLIP ve SigLIP2 dosyaları korunacak; metin/hibrit model seçimi ayrıca değerlendirilecek. | Deneylerde CLIP'ten iyi, SigLIP2 ile benzer ve daha ucuz (`eval/results/fashionclip_full/RAPOR.md`). | tamamlandı | Model, indeks, arama |
| 2026-12-16 | Ana arama modeli FashionCLIP (görsel, metin, hibrit); kıyafet/ayakkabı doğrulaması ve tür tahmini CLIP'te kalır. Model ayarı `src/model_config.py`; `GIYBUL_SEARCH_MODEL=clip` eski sisteme döner. CLIP ve SigLIP2 indeksleri silinmez. | Kullanıcı onayı; FashionCLIP CLIP'ten iyi, sistem koşulunda SigLIP2 ile farkı anlamlı değil ve daha ucuz (`eval/results/integration/RAPOR.md`). | aktif | Model, indeks, arama |
| 2026-12-16 | Düşük benzerlik ret nedeni değildir. Deneysel uyarı eşiği FashionCLIP için 0.60, CLIP ayarında 0.65. | Yerel kalibrasyonda 0.65 CLIP eşiği hiç uyarı vermedi; 0.60 katalog dışı görsellerin yaklaşık %70'inde uyarıyor, 36 gerçek kırpığın 3'ünde yanlış uyarıyor. | aktif | `model_config.py`, `search_faiss.py` |
| 2026-12-17 | Ana arama modeli kesin olarak FashionCLIP; model araştırma aşaması kapatıldı. | Kullanıcı kararı. CLIP'ten belirgin iyi ve aynı maliyette; Marqo arama başarısında çoğu testte önde ama daha ağır (`eval/results/final_comparison/RAPOR.md`). | aktif | Model, rapor, sunum |
| 2026-12-17 | Yakın renkler ayrı tanımlanır ve kademeli puanlanır; hibrit aramada varsayılan metin ağırlığı %50, kullanıcı değiştirebilir. | Kullanıcı onayı; ölçüm `eval/results/color_stages/RAPOR.md`. | aktif | Renk, hibrit arama, arayüz |
| 2026-12-18 | Renk filtresi: FashionCLIP sıfır-atış renk tablosu (`data/color_table_fc.npz`, 15 renk, `src/color_check.py`, `src/build_color_table.py`). Sıkı filtre yalnız kırmızı, sarı, yeşil, mavi, mor, turuncu; siyah, beyaz, bej, krem, pembe, bordo sıkı filtrede değildir (eski puanlama sürer). Baskın renk eşiği 0,7 **deneyseldir** (küçük elle yargı örneklerinde seçildi). Havuz genişletme en çok 300 doğrulanmış ürün; yanlış renkle doldurma yok, 10'dan az ve 0 sonuç arayüzde açıklanır. Piksel tabanlı tablo bırakıldı (yarım dosya `data/color_table.npz` silinmedi). | Katalog renk etiketleri ürün düzeyinde (tüm varyantlar aynı etiket); yöntem karşılaştırmasında FashionCLIP kesinlik 0,86/duyarlılık 0,95, piksel 0,71/0,70, etiket 0,22/0,28. Kullanıcı onayı. Ayrıntı ve sınırlar: `eval/color_filter/RAPOR.md`. | aktif | Renk, hibrit arama, arayüz |
| 2026-12-18 | Tıklayarak ürün seçme akışında (yalnız "Ürün türünü aramaya kat" açıkken): seçilen kırpığın FashionCLIP embedding'inden renk dağılımı çıkarılır, adaylarla renk tablosu üzerinden yakın renkleri kısmen sayan matrisle karşılaştırılır; belirgin farklı renk ailesine ve farklı türe ceza uygulanır; aday havuzu katalog genelinden aynı türde ve renk uyumlu ürünlerle en çok 300 aday genişletilir; doku (0,08) eklenir. Segmentasyon maskesi, mevcut renk filtresi ve normal arama değişmedi. Sayısal ayarlar (renk ağırlığı 0,15, ceza 0,12/0,15, uyum eşiği 0,25 ve 0,5, doku 0,08) **deneyseldir**. | Kullanıcı onayı. Kırpık gerçek maskeyle kesiliyordu; asıl sorun renk ölçümünün parlaklığa dayanması, rengin düşük ağırlığı ve dar havuzdu. Ölçüm (tek yargıç, 14 sorgu): doğru renk %48 → %73, yanlış %21 → %1; kesim uyumu elle yargıda %66 → %56 düştü (`eval/region_color/RAPOR.md`). | aktif | Tıklayarak seçme, renk, hibrit arama |

## Kullanım kuralları

- Yeni kararları tarih ve kısa gerekçeyle ekleyin.
- Bir karar değiştiğinde eski kaydı sessizce silmeyin; durumunu değiştirin ve yeni kararı ayrı kayıt olarak ekleyin.
- `Durum` alanında `aktif`, `değiştirildi`, `iptal edildi` veya `tamamlandı` gibi açık ifadeler kullanın.
- Yalnızca gelecekte tekrar bilinmesi gereken kararları kaydedin.


## 18 Aralık 2026 – Tıklayarak seçimde kesim kaybı alternatifleri
- Görsel alt sınırlı havuz (floor), dengeli yeniden sıralama (balanced), yalnız yetersizse genişletme (lazy) denendi; hiçbiri kesimi renk kaybetmeden anlamlı artırmadı. Karar: `REGION_COLOR_MODE = "full"` korunur. Ayrıntı: `eval/region_color/RAPOR.md`. Yeni 7 sorguda renk kazancı doğrulandı (yanlış renk %34 → %6, deneysel).

## 18 Aralık 2026 – Otomatik ürün türü (FashionCLIP) hibrit aramaya bağlandı
- Yalnız öznitelik yazılan hibrit aramada kaynak türü FashionCLIP + ayrıntılı tarifle (`src/type_prompts.py`) bulunur; olasılık ≥ 0,80 ise tür korunur, altında zorlanmaz; metinde açık tür varsa o öncelikli. Kapatma: `GIYBUL_FC_KIND=0`. Ölçüm ve sınırlar: `eval/type_recognition/RAPOR.md` (Entegrasyon).

## 18 Aralık 2026 – Tür kapısı ve metne tür ekleme (hibrit arama)
- Kaynak ürünün türü FashionCLIP ile ≥ 0,80 güvenle biliniyorsa tür artık puan bonusu değil kapıdır: katalog tür tablosuna (`data/kind_table_fc.npz`, mevcut embedding'lerden; `python src/build_kind_table.py`) göre farklı türdeki ürünler havuza girmez; belirsizse güvenilir üst grup (üst giyim/alt/elbise/ayakkabı) korunur; ikisi de belirsizse kapı yoktur. Kullanıcı metinde tür yazarsa uygulanmaz. Metin kaynak türle birleştirilir ("çizgili" → "çizgili kazak"). Yalnız hibrit arama; görsel/metin arama ve tıklayarak seçme değişmedi. Kapatma: `GIYBUL_KIND_GATE=0`. Eşikler (0,80; 0,25) deneyseldir. Ölçüm: `eval/type_recognition/RAPOR.md` (6 sorgu; karışık üst + çizgili: 8 ayakkabı → 0). Özellik kapısı eklendi (aşağıdaki kayıt).

## 18 Aralık 2026 – Özellik kapısı (V1) varsayılan açık; vektör aritmetiği kapalı
- Hibrit aramada kullanıcı renk/desen/malzeme yazıp tür yazmadığında, istenen özelliği sağlamayan ürünler havuza girmez; uygun ürün azsa veya yoksa liste alakasız ürünle doldurulmaz ve arayüz bunu açıklar. Desen (5) ve malzeme (7) tablosu `data/attribute_table_fc.npz` (`src/build_attribute_table.py`, mevcut embedding'lerden, türe özel cümleler); renk için mevcut renk tablosu. Eşikler (desen/malzeme 0,45; renk 0,50) deneyseldir; tablo gürültülü (çizgili tablosunda kontrol edilen 12 üründe ~yarısı çizgili). Kapatma: `GIYBUL_ATTR_GATE=0`.
- Vektör aritmetiği (eski özelliği çıkar, yeniini ekle) denendi ve tercih edilmedi: kaynak benzerliğinde ve özelliğe uyumda V1'e göre fayda yok, bir sorguda yırtık kot sayısı arttı. Kod `GIYBUL_ATTR_ARITH=1` ile kapalı durur. Ayrıntı: `eval/type_recognition/RAPOR.md`.
- Bilinen sınırlar: cinsiyet ve yırtık gibi kaynak tasarım özellikleri korunmuyor; tür kapısı gevşek (uzun hırka/kadın bluzu girebilir); 7 sorgu, tek yargıç.
- Yeni bilgisayarda üç tablo README'deki komutlarla üretilir.
- Arayüz yeniden tasarlandı (19 Aralık 2026, `arayuz-b` dalı, kullanıcı onaylı ve tamamlanmış sayıldı): siyah-beyaz, Apple minimalizmi + editoryal moda dili; Inter ve Fraunces yerel dosyalardan; üst menüde yalnızca GiyBul logosu (ana sayfaya döner) ve "Arama Motoru"; bütünleşik arama çubuğu, yöntem seçimi (Görsel / Metin / Görsel + Metin), dört sütunlu sonuç galerisi. Kısa açıklamalar ilgili kontrolün yanındaki "?" ikonlarında; ayrı açıklama sayfası yoktur. Sonuç kartlarında katalog renk adı gösterilmez (güvenilmez bulundu); yalnız "Benzerlik detayı" içinde "Katalog etiketi" olarak durur. Arama algoritmaları değişmedi. Dosyalar: `ui/giybul.css`, `static/giybul/`, `.streamlit/config.toml`. Kurulum README'dedir.
- Bilinen sınır: tıklayarak seçilen ayakkabı kırpımında "Tahmin edilen ürün türü" etiketi bir denemede "Pantolon" gösterdi (sonuçlar ayakkabıydı); tür tahmini algoritmasına bu aşamada dokunulmadı.
- Otomatik yazım düzeltme (19 Aralık 2026, `src/spell_fix.py`, kullanıcı onaylı; eski arayüzde böyle bir özellik yoktu, yeni eklendi): Metin ve Görsel + Metin sorgularındaki belirgin yazım hataları çeviri ve metin analizinden önce, mevcut renk/ürün türü/desen/malzeme sözcüklerine bulanık eşleştirmeyle (Damerau-Levenshtein) düzeltilir. Yüksek güven koşulu: en az 5 harf, ilk harf aynı, mesafe en çok 1 (8+ harfte 2), tek aday; doğru sözcükler, ek almış biçimler, markalar ve bilinmeyen sözcükler değişmez. Düzeltme olunca arama çubuğunun altında "… için sonuçlar gösteriliyor" bildirimi ve orijinal metinle arama bağlantısı çıkar. Model veya internet gerekmez. Arama ve sıralama kodu değişmedi. Yalnızca yazım hatalarını düzeltir; yeni sözcük anlamı çıkarmaz.

## 19 Aralık 2026 – Özellik bazlı hibrit sorgu (`arayuz-b` dalı; commit/merge onayı bekliyor)
- Hibrit arama artık kaynak ürünün güvenilir özelliklerini (tür, renk, desen, malzeme, kol, yaka, boy, paça, konç) çıkarır; kullanıcının yalnız açıkça yazdığı özellikleri değiştirir; nihai sorguyla metin embedding'i üretir, görsel embedding'i korur (`src/features.py`, `encode_text.py`, `smart_search.py`). Kullanıcı isteği: kullanıcının yazdığı > kaynaktan güvenilir tespit > görsel benzerlik. Önceki çalışma sürümünün yedeği: `/Users/hazal/Projeler/FindSimilar-yedek-20261219/`.
- Yeni katalog tablosu `data/feature_table_fc.npz` (`src/build_feature_table.py`, mevcut embedding'lerden; yeni embedding/model yok). Çatışma: yeni değer ödül, eski değer ceza; siluet puanı kapanır; zorunlu filtre yalnız kullanıcının yazdığı güvenilir kol/yaka/boy/paça/konç isteklerinde.
- Güvenilir ölçülemeyen özellikler uydurulmaz: kalıp, topuk yüksekliği, V yaka, boğazlı, midi, düz paça, düz/puantiyeli desen, kot/dantel/saten/kürk/dokuma malzeme (ayrıntı README'de). Özellikle "düz" deseni ve kalıbı kaynaktan okumak mevcut modelle güvenilir değil.
- Kapatma: `GIYBUL_FEATURE_QUERY=0`. Geliştirme logunda kaynak özellikler ve nihai sorgu yazılır.

