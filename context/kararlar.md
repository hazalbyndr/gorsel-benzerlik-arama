# Proje Kararları

Bu dosya kesinleşmiş ve gelecekteki çalışmaları etkileyecek kararları kaydeder. Geçici fikirler veya henüz onaylanmamış seçenekler buraya yazılmaz.

| Tarih | Karar | Gerekçe | Durum | Etkilediği alanlar |
|---|---|---|---|---|
| 2026-11-21 | Arama motoru, yüklenen görsele görsel açıdan benzer ürünleri bulmaya odaklanacak. | Kullanıcının seçtiği arama davranışı. | yürürlükte | Arama mantığı, sonuç sıralaması, değerlendirme |
| 2026-11-21 | Arama sonuçlarında ürün görseli, benzerlik skoru, kategori ve (yalnızca katalogda güvenilir biçimde varsa) ürün adı gösterilecek. | Kullanıcının seçtiği sonuç ekranı kapsamı. | yürürlükte | Web arayüzü, veri seti alanları |
| 2026-11-21 | Ürün görselleri için hazır bir veri seti kullanılacak; hangi veri seti olduğu daha sonra belirlenecek. | Kullanıcının veri seti oluşturma tercihi. | değiştirildi | Veri hazırlama, ürün kataloğu |
| 2026-11-21 | Görsel ve metin ayrı ayrı veya birlikte kullanılarak arama yapılabilecek; görsel + metin sorgusu, örneğin ürün biçimini koruyup istenen renkte benzer ürünleri veri setinden arayabilecek. | Kullanıcının üç arama modunu açıkça istemesi. | yürürlükte | CLIP entegrasyonu, sorgu birleştirme, yeniden sıralama, web arayüzü |
| 2026-11-21 | Arama sonuçlarında benzerlik skoruna göre sıralanmış en benzer 10 ürün gösterilecek. | Kullanıcının sonuç sayısı tercihi. | değiştirildi | Arama mantığı, web arayüzü |

| 2026-11-21 | Kategori filtresi olmayacak; arama tüm giyim ve ayakkabı ürünleri üzerinde yapılacak. | Kullanıcının kategori filtresi istememesi. | yürürlükte | Arama mantığı, web arayüzü |

| 2026-11-21 | Projenin adı FindSimilar olacak. | Kullanıcının belirlediği proje adı. | değiştirildi (ad GiyBul oldu; 2026-12-19 kaydına bak) | Proje kimliği, dokümantasyon, arayüz |

| 2026-11-21 | Mevcut CLIP kodları korunarak adım adım geliştirilecek; değişikliklerden önce kodlar incelenecek. | Çalışan altyapıyı değerlendirmek ve gereksiz yeniden yazımı önlemek. | yürürlükte | Kod geliştirme, mimari, test |

| 2026-11-21 | Fotoğraftaki ürünü seçerek arama yalnızca opsiyonel ek özellik olarak değerlendirilecek; üç temel arama modu tamamlandıktan sonra proje gidişatına göre karar verilecek. | Temel işlevlerin tamamlanmasını ek karmaşıklıkla riske atmamak. | tamamlandı (tıklayarak ürün seçme uygulandı) | Kapsam, geliştirme öncelikleri, olası görüntü kırpma özelliği |

| 2026-11-21 | Yeni veri seti için hedef katalog büyüklüğü 10.000–30.000 ürün görseli olacak; kesin veri seti daha sonra belirlenecek. | Kullanıcının veri seti ölçeği tercihi. | değiştirildi | Veri seti seçimi, özellik çıkarma, performans |
| 2026-11-21 | Geliştirme ortamı 16 GB RAM bulunan MacBook/Mac; işlemci/GPU bilgisi henüz bilinmiyor. | Teknik planlamada kullanılacak kullanıcı donanım bilgisi. | değiştirildi | Kurulum, toplu işleme, performans |

| 2026-11-21 | Geliştirme ortamı Apple M2 işlemcili, 16 GB RAM bulunan MacBook/Mac olarak netleşti. | Kullanıcının donanım bilgisini doğrulaması. | yürürlükte | MPS desteği, kurulum, özellik çıkarma performansı |

| 2026-11-21 | FindSimilar iki kişi tarafından geliştirilecek; kod iş birliği için GitHub, ortak proje bağlamı için ChatGPT proje paylaşımı kullanılacak. | İki geliştiricinin farklı bilgisayarlardan koordineli çalışabilmesi. | yürürlükte | Sürüm kontrolü, proje paylaşımı, görev dağılımı |

| 2026-11-21 | Yeni veri seti olarak Hugging Face üzerindeki `Marqo/deepfashion-inshop` kullanılacak; kategori kapsamı ve metadata uygunluğu incelenecek. | Kullanıcının açık veri seti seçimi. | yürürlükte | Veri hazırlama, CLIP özellik çıkarma, ürün kataloğu |

| 2026-11-21 | Giyim veri seti `Marqo/deepfashion-inshop` olarak korunacak; veri setinin indirilen tüm bölümündeki ürün çeşitliliği korunacak. | Daha fazla farklı ürün arasından benzer ürün bulma olasılığını artırmak. | yürürlükte | Giyim kataloğu, veri hazırlama |
| 2026-11-21 | Ayakkabı veri seti UT Zappos50K olacak; orijinal iç içe klasörler korunacak, görsel yolları `data/shoes/metadata.csv` içinde tutulacak. | Gereksiz kopyalama ve yeniden adlandırmayı önlemek. | yürürlükte | Ayakkabı kataloğu, metadata |
| 2026-11-21 | Çanta kategorisi eklenmeyecek; giyim ve ayakkabı alt kategorileriyle devam edilecek. | Mevcut alt kategori çeşitliliği yeterli görüldü. | yürürlükte | Proje kapsamı, veri toplama |
| 2026-11-21 | 10.000–30.000 görsellik başlangıç hedefi yerine mevcut yaklaşık 100 bin görsel korunacak; küçük örneklemde doğrulamanın ardından CLIP ile aşamalı indekslenecek. | Katalog çeşitliliğini azaltmadan donanım yükünü yönetmek. | yürürlükte | CLIP, FAISS, performans |
| 2026-11-21 | Veri setlerindeki orijinal dosyalar silinmeyecek veya taşınmayacak; ortak katalogda yol temelli erişim kullanılacak. | Veri kaybını önlemek ve tekrar indirmeyi gereksiz kılmak. | yürürlükte | Veri güvenliği, dosya organizasyonu |

| 2026-11-21 | Giyim için 52.591, ayakkabı için 50.024 olmak üzere toplam 102.615 görsel kullanılacak. | Hazırlanan ve doğrulanan tam katalog üzerinden geliştirmeye devam etmek. | yürürlükte | Veri seti, arama kapsamı |
| 2026-11-21 | Önceden hesaplanan 103 CLIP özellik parçası, `full_index.faiss` ve `full_catalog.csv` korunacak; gereksiz yeniden hesaplama yapılmayacak. | Çalışan verileri korumak ve zaman kaybını önlemek. | yürürlükte | Veri güvenliği, performans |
| 2026-11-21 | CLIP sorgu kodlama, FAISS arama ve sonuç görselleştirme ayrı Python süreçlerinde çalıştırılacak. | Aynı süreçte görülen `segmentation fault` hatasını önlemek. | yürürlükte | Mimari, `src/run_search.py` |
| 2026-11-21 | Terminalde katalogdan ürün numarası seçerek arama, web arayüzüne geçilene kadar korunacak. | Başarıyla test edilen temel arama akışını bozmamak. | tamamlandı (Streamlit arayüzü geldi; terminal akışı `src/run_search.py` olarak durur) | Test, arama akışı |
| 2026-11-21 | Kategori seçimi özelliği eklenmeyecek; arama tüm katalogda yapılacak. | Kullanıcının son kararı ve gereksiz arayüz karmaşıklığını önlemek. | yürürlükte | Arama, kullanıcı deneyimi |
| 2026-11-21 | Öncelik görsel yükleme ve sonuçların gösterildiği web arayüzü; ardından metin ve görsel + metin araması olacak. | Çalışan çekirdek sistem üzerine aşamalı geliştirme yapmak. | değiştirildi | Yol haritası |
| 2026-11-22 | Son teslim tarihi 22 Aralık 2026 olacak. | Kullanıcının bildirdiği ders projesi teslim tarihi. | yürürlükte | Takvim, önceliklendirme |

| 2026-11-25 | Windows 11 üzerinde Python 3.12.0 ve `.venv_windows` kullanılacak; ana `src/` dizini korunacak. | Diğer projeleri ve Mac ortamını etkilemeden çalışmak. | yürürlükte | Kurulum, dosya yolları |
| 2026-11-25 | Katalog seçimine ek olarak Tkinter ile harici görsel seçimi sağlandı. | Kullanıcının kendi fotoğrafıyla arama yapabilmesi. | tamamlandı | `src/run_search.py` |
| 2026-11-25 | CIELAB + K-Means renk analizi deneysel olarak kullanılacak; 100 aday üzerinde %75 CLIP ve %25 renk ile yeniden sıralama denenecek. | Renk açısından daha uygun ürünleri üst sıralara taşımak. | değiştirildi (ağırlıklar Version7'de CLIP/model 67,5 · renk 22,5 · doku 5 · şekil 5 oldu; renk sonradan filtre ve tablolarla genişledi) | `src/color_similarity.py`, `src/search_faiss.py`, testler |
| 2026-11-25 | En fazla 10 uygun sonuç gösterilecek; kapsam dışı veya yetersiz eşleşmeli sorgularda uygun mesaj verilecek. | Sistem ilgisiz ürünleri zorunlu olarak göstermemeli. | değiştirildi | Arama, doğrulama, arayüz |
| 2026-11-25 | Hibrit son testinden sonra kapsam dışı görsel ve eşleşme yok kontrolü, ardından web arayüzü, metin ve görsel + metin araması geliştirilecek. | Temel işlevlere öncelik vermek. | tamamlandı | Yol haritası |
| 2026-11-25 | Doku, şekil, desen ve segmentasyon ayrıntıları ana işlevler sonrasına; ayrıntılı kod öğrenimi sunum öncesine ertelendi. | Kullanıcının geliştirmeye öncelik verme tercihi. | tamamlandı (segmentasyon, doku ve şekil uygulandı; ayrıntılı kod öğrenimi sunum öncesine kaldı) | İş planı |
| 2026-11-25 | İkinci geliştirici bir süre projeyi bağımsız geliştirip güncel sürümü ve değişiklikleri arkadaşına sunacak. | Kullanıcının belirlediği iş düzeni. | yürürlükte | İş birliği, dokümantasyon |

| 2026-11-26 | Hibrit arama uçtan uca kullanıcı testinde çalıştı. | 100 aday, %75 CLIP ve %25 renk; ağırlıklar deneysel. | tamamlandı | Arama |
| 2026-11-26 | Zero-Shot kapsam kontrolü mevcut CLIP modeliyle yapılacak; desteklenmeyen sınıf güveni >= 0.70 ise durdur, daha düşükse kullanıcıdan devam onayı iste. | Araba ve lahana gibi sorguların ilgisiz sonuç üretmesini önlemek. | yürürlükte | `image_validator.py`, `encode_query.py`, `run_search.py` |
| 2026-11-26 | Düşük benzerlik ret nedeni olmayacak; en yüksek ham CLIP skoru 0.65 altında ise uyarı verip en yakın sonuçları göster. | Geçerli fakat nadir ürünleri gereksiz reddetmemek. | değiştirildi | `search_faiss.py`, arayüz |
| 2026-11-26 | Uyarı metni: Aradığınız ürüne yüksek benzerlik gösteren bir ürün bulunamadı. Kataloğumuzdaki en yakın ürünler aşağıda listelenmiştir. | Kullanıcı tarafından onaylandı. | yürürlükte | Terminal, web arayüzü |
| 2026-11-26 | Sıradaki geliştirme Streamlit web arayüzü; sonra metin ve karma arama. | Ana özelliklere öncelik. | tamamlandı | Yol haritası |
| 2026-11-26 | GitHub paylaşımında kaynak kodlar ve bağlam belgeleri güncellenecek, veri seti ve sanal ortamlar yerel kalacak. | Büyük dosyaları paylaşmadan iş birliği. | yürürlükte | Sürüm kontrolü |
| 2026-12-10 | GiyBul geliştirmeleri Version2 üzerinden başlar ve onaylanan önemli değişiklikler ayrı Masaüstü sürümlerinde yapılır. FindSimilar verileri yerinden okunur. | Önceki sürümleri ve ortak veriyi korumak. | değiştirildi (yerine Git dalları ve worktree düzeni, 2026-12-19 kaydına bak) | Sürümleme, veri yolları, onay düzeni |
| 2026-12-10 | Segmentasyon, renk analizi iyileştirmesi, LBP ve GLCM doku analizi, şekil analizi ve çok sinyalli hibrit sıralama yüksek öncelikle geliştirilecek. | Kullanıcı, temel arama doğrulamasının ardından bu beş özelliği istedi. | tamamlandı | Özellik çıkarma, yeniden sıralama, değerlendirme |
| 2026-12-10 | Görsel aramada renk çıkarımı için ürün maskesi kullanılır. Düz arka plan kenar renginden ayrılır, karmaşık arka planda GrabCut denenir ve belirsiz durumda önceki merkez kırpımı kullanılır. | Arka plan ve çevredeki tenin renk karşılaştırmasına etkisini azaltmak. | yürürlükte | Segmentasyon, CIELAB paleti |
| 2026-12-10 | Ürün maskesinden LBP ve GLCM doku skoru ile silüet ve oran şekil skoru çıkarılır. İki görselin skorları arayüzde gösterilir. | Sinyalleri hibrit sıralama öncesinde bağımsız karşılaştırmak. | değiştirildi | Doku, şekil, karşılaştırma arayüzü |
| 2026-12-10 | Görsel arama FAISS adaylarını CLIP, renk, doku ve şekille yeniden sıralar. İki ürünü karşılaştır bölümü kullanıcı isteğiyle kaldırıldı. | Doku ve şekil ölçümlerini normal arama akışında kullanmak. | yürürlükte | Görsel arama, sonuç kartları, arayüz |
| 2026-12-10 | Akıllı karma arama, metin doğrulama, tür tahmini, dinamik ağırlık, olumsuz ifadeler ve Türkçe moda sözlüğü Version8 içinde uygulandı. | Kullanıcı altı özelliğin aynı sürümde toplanmasını istedi. | yürürlükte | Arama, dil çözümleme, sıralama |
| 2026-12-16 | Görsel arama için aday model FashionCLIP; tam katalog için CLIP'ten ayrı indeks `data/embeddings/fashionclip/` altında oluşturuldu. Ana uygulama indeks doğrulanıp onaylanana kadar değiştirilmeyecek; CLIP ve SigLIP2 dosyaları korunacak; metin/hibrit model seçimi ayrıca değerlendirilecek. | Deneylerde CLIP'ten iyi, SigLIP2 ile benzer ve daha ucuz (`eval/results/fashionclip_full/RAPOR.md`). | tamamlandı | Model, indeks, arama |
| 2026-12-16 | Ana arama modeli FashionCLIP (görsel, metin, hibrit); kıyafet/ayakkabı doğrulaması ve tür tahmini CLIP'te kalır. Model ayarı `src/model_config.py`; `GIYBUL_SEARCH_MODEL=clip` eski sisteme döner. CLIP ve SigLIP2 indeksleri silinmez. | Kullanıcı onayı; FashionCLIP CLIP'ten iyi, sistem koşulunda SigLIP2 ile farkı anlamlı değil ve daha ucuz (`eval/results/integration/RAPOR.md`). | yürürlükte | Model, indeks, arama |
| 2026-12-16 | Düşük benzerlik ret nedeni değildir. Deneysel uyarı eşiği FashionCLIP için 0.60, CLIP ayarında 0.65. | Yerel kalibrasyonda 0.65 CLIP eşiği hiç uyarı vermedi; 0.60 katalog dışı görsellerin yaklaşık %70'inde uyarıyor, 36 gerçek kırpığın 3'ünde yanlış uyarıyor. | yürürlükte | `model_config.py`, `search_faiss.py` |
| 2026-12-17 | Ana arama modeli kesin olarak FashionCLIP; model araştırma aşaması kapatıldı. | Kullanıcı kararı. CLIP'ten belirgin iyi ve aynı maliyette; Marqo arama başarısında çoğu testte önde ama daha ağır (`eval/results/final_comparison/RAPOR.md`). | yürürlükte | Model, rapor, sunum |
| 2026-12-17 | Yakın renkler ayrı tanımlanır ve kademeli puanlanır; hibrit aramada varsayılan metin ağırlığı %50, kullanıcı değiştirebilir. | Kullanıcı onayı; ölçüm `eval/results/color_stages/RAPOR.md`. | yürürlükte | Renk, hibrit arama, arayüz |
| 2026-12-18 | Renk filtresi: FashionCLIP sıfır-atış renk tablosu (`data/color_table_fc.npz`, 15 renk, `src/color_check.py`, `src/build_color_table.py`). Sıkı filtre yalnız kırmızı, sarı, yeşil, mavi, mor, turuncu; siyah, beyaz, bej, krem, pembe, bordo sıkı filtrede değildir (eski puanlama sürer). Baskın renk eşiği 0,7 **deneyseldir** (küçük elle yargı örneklerinde seçildi). Havuz genişletme en çok 300 doğrulanmış ürün; yanlış renkle doldurma yok, 10'dan az ve 0 sonuç arayüzde açıklanır. Piksel tabanlı tablo bırakıldı (yarım dosya `data/color_table.npz` silinmedi). | Katalog renk etiketleri ürün düzeyinde (tüm varyantlar aynı etiket); yöntem karşılaştırmasında FashionCLIP kesinlik 0,86/duyarlılık 0,95, piksel 0,71/0,70, etiket 0,22/0,28. Kullanıcı onayı. Ayrıntı ve sınırlar: `eval/color_filter/RAPOR.md`. | yürürlükte | Renk, hibrit arama, arayüz |
| 2026-12-18 | Tıklayarak ürün seçme akışında (yalnız "Ürün türünü aramaya kat" açıkken): seçilen kırpığın FashionCLIP embedding'inden renk dağılımı çıkarılır, adaylarla renk tablosu üzerinden yakın renkleri kısmen sayan matrisle karşılaştırılır; belirgin farklı renk ailesine ve farklı türe ceza uygulanır; aday havuzu katalog genelinden aynı türde ve renk uyumlu ürünlerle en çok 300 aday genişletilir; doku (0,08) eklenir. Segmentasyon maskesi, mevcut renk filtresi ve normal arama değişmedi. Sayısal ayarlar (renk ağırlığı 0,15, ceza 0,12/0,15, uyum eşiği 0,25 ve 0,5, doku 0,08) **deneyseldir**. | Kullanıcı onayı. Kırpık gerçek maskeyle kesiliyordu; asıl sorun renk ölçümünün parlaklığa dayanması, rengin düşük ağırlığı ve dar havuzdu. Ölçüm (tek yargıç, 14 sorgu): doğru renk %48 → %73, yanlış %21 → %1; kesim uyumu elle yargıda %66 → %56 düştü (`eval/region_color/RAPOR.md`). | yürürlükte | Tıklayarak seçme, renk, hibrit arama |

## Ayrıntılı kayıtlar (18–19 Aralık 2026)

Bu bölümdeki kayıtların her biri `Durum:` satırıyla işaretlidir. Tablo satırlarıyla çelişirse daha yeni tarihli kayıt geçerlidir.

### 18 Aralık 2026 – Tıklayarak seçimde kesim kaybı alternatifleri
Durum: yürürlükte.
- Görsel alt sınırlı havuz (floor), dengeli yeniden sıralama (balanced), yalnız yetersizse genişletme (lazy) denendi; hiçbiri kesimi renk kaybetmeden anlamlı artırmadı. Karar: `REGION_COLOR_MODE = "full"` korunur. Ayrıntı: `eval/region_color/RAPOR.md`. Yeni 7 sorguda renk kazancı doğrulandı (yanlış renk %34 → %6, deneysel).

### 18 Aralık 2026 – Otomatik ürün türü (FashionCLIP) hibrit aramaya bağlandı
Durum: yürürlükte.
- Yalnız öznitelik yazılan hibrit aramada kaynak türü FashionCLIP + ayrıntılı tarifle (`src/type_prompts.py`) bulunur; olasılık ≥ 0,80 ise tür korunur, altında zorlanmaz; metinde açık tür varsa o öncelikli. Kapatma: `GIYBUL_FC_KIND=0`. Ölçüm ve sınırlar: `eval/type_recognition/RAPOR.md` (Entegrasyon).

### 18 Aralık 2026 – Tür kapısı ve metne tür ekleme (hibrit arama)
Durum: yürürlükte.
- Kaynak ürünün türü FashionCLIP ile ≥ 0,80 güvenle biliniyorsa tür artık puan bonusu değil kapıdır: katalog tür tablosuna (`data/kind_table_fc.npz`, mevcut embedding'lerden; `python src/build_kind_table.py`) göre farklı türdeki ürünler havuza girmez; belirsizse güvenilir üst grup (üst giyim/alt/elbise/ayakkabı) korunur; ikisi de belirsizse kapı yoktur. Kullanıcı metinde tür yazarsa uygulanmaz. Metin kaynak türle birleştirilir ("çizgili" → "çizgili kazak"). Yalnız hibrit arama; görsel/metin arama ve tıklayarak seçme değişmedi. Kapatma: `GIYBUL_KIND_GATE=0`. Eşikler (0,80; 0,25) deneyseldir. Ölçüm: `eval/type_recognition/RAPOR.md` (6 sorgu; karışık üst + çizgili: 8 ayakkabı → 0). Özellik kapısı eklendi (aşağıdaki kayıt).

### 18 Aralık 2026 – Özellik kapısı (V1) varsayılan açık; vektör aritmetiği kapalı
Durum: yürürlükte (özellik kapısı); vektör aritmetiği denendi, tercih edilmedi, kapalı.
- Hibrit aramada kullanıcı renk/desen/malzeme yazıp tür yazmadığında, istenen özelliği sağlamayan ürünler havuza girmez; uygun ürün azsa veya yoksa liste alakasız ürünle doldurulmaz ve arayüz bunu açıklar. Desen (5) ve malzeme (7) tablosu `data/attribute_table_fc.npz` (`src/build_attribute_table.py`, mevcut embedding'lerden, türe özel cümleler); renk için mevcut renk tablosu. Eşikler (desen/malzeme 0,45; renk 0,50) deneyseldir; tablo gürültülü (çizgili tablosunda kontrol edilen 12 üründe ~yarısı çizgili). Kapatma: `GIYBUL_ATTR_GATE=0`.
- Vektör aritmetiği (eski özelliği çıkar, yeniini ekle) denendi ve tercih edilmedi: kaynak benzerliğinde ve özelliğe uyumda V1'e göre fayda yok, bir sorguda yırtık kot sayısı arttı. Kod `GIYBUL_ATTR_ARITH=1` ile kapalı durur. Ayrıntı: `eval/type_recognition/RAPOR.md`.
- Bilinen sınırlar: cinsiyet ve yırtık gibi kaynak tasarım özellikleri korunmuyor; tür kapısı gevşek (uzun hırka/kadın bluzu girebilir); 7 sorgu, tek yargıç.
- Yeni bilgisayarda üç tablo README'deki komutlarla üretilir.
### 19 Aralık 2026 – Yeni arayüz ve otomatik yazım düzeltme (`arayuz-b` dalı)
Durum: yürürlükte.

- Arayüz yeniden tasarlandı (kullanıcı onaylı): siyah-beyaz, Apple minimalizmi + editoryal moda dili; Inter ve Fraunces yerel dosyalardan; üst menüde yalnızca GiyBul logosu (ana sayfaya döner); bütünleşik arama çubuğu, yöntem seçimi (Görsel / Metin / Görsel + Metin), dört sütunlu sonuç galerisi. Kısa açıklamalar ilgili kontrolün yanındaki "?" ikonlarında; ayrı açıklama sayfası yoktur. Sonuç kartlarında katalog renk adı gösterilmez (güvenilmez bulundu); yalnız "Benzerlik detayı" içinde "Katalog etiketi" olarak durur. Arama algoritmaları değişmedi. Dosyalar: `ui/giybul.css`, `static/giybul/`, `.streamlit/config.toml`. Kurulum README'dedir.
- Bilinen sınır: tıklayarak seçilen ayakkabı kırpımında "Tahmin edilen ürün türü" etiketi bir denemede "Pantolon" gösterdi (sonuçlar ayakkabıydı); tür tahmini algoritmasına bu aşamada dokunulmadı.
- Otomatik yazım düzeltme (`src/spell_fix.py`, kullanıcı onaylı; eski arayüzde böyle bir özellik yoktu, yeni eklendi): Metin ve Görsel + Metin sorgularındaki belirgin yazım hataları çeviri ve metin analizinden önce, mevcut renk/ürün türü/desen/malzeme sözcüklerine bulanık eşleştirmeyle (Damerau-Levenshtein) düzeltilir. Yüksek güven koşulu: en az 5 harf, ilk harf aynı, mesafe en çok 1 (8+ harfte 2), tek aday; doğru sözcükler, ek almış biçimler, markalar ve bilinmeyen sözcükler değişmez. Düzeltme olunca arama çubuğunun altında "… için sonuçlar gösteriliyor" bildirimi ve orijinal metinle arama bağlantısı çıkar. Model veya internet gerekmez. Arama ve sıralama kodu değişmedi. Yalnızca yazım hatalarını düzeltir; yeni sözcük anlamı çıkarmaz.
- Ana sayfa sadeleştirildi (kullanıcı onaylı): önce eklenen altı kategori fotoğrafı (kategori adına tıklayınca metin araması başlatan karolar) ve üst menüdeki "Arama Motoru" yazısı kaldırıldı; "Referans fotoğraf" düğmesi "Fotoğraf ekle" oldu; alt bilgi ekranın altına sabitlendi (içerik uzunsa içeriğin sonunda). Başlık, logo, arama modları ve siyah-beyaz tasarım korundu. Kullanılmayan karo görselleri yerelde durur (silinmedi); lisansı doğrulanmadığı için yayımlanan depoda yoktur.

### 19 Aralık 2026 – Özellik bazlı hibrit sorgu (`arayuz-b` dalı)
Durum: yürürlükte; yerel `arayuz-b` dalında commit edildi, GitHub'a gönderilmesi ayrı onaya bağlıdır.
- Hibrit arama artık kaynak ürünün güvenilir özelliklerini (tür, renk, desen, malzeme, kol, yaka, boy, paça, konç) çıkarır; kullanıcının yalnız açıkça yazdığı özellikleri değiştirir; nihai sorguyla metin embedding'i üretir, görsel embedding'i korur (`src/features.py`, `encode_text.py`, `smart_search.py`). Kullanıcı isteği: kullanıcının yazdığı > kaynaktan güvenilir tespit > görsel benzerlik. Önceki çalışma sürümünün yerel yedeği alındı (yol depoda tutulmaz).
- Yeni katalog tablosu `data/feature_table_fc.npz` (`src/build_feature_table.py`, mevcut embedding'lerden; yeni embedding/model yok). Çatışma: yeni değer ödül, eski değer ceza; siluet puanı kapanır; zorunlu filtre yalnız kullanıcının yazdığı güvenilir kol/yaka/boy/paça/konç isteklerinde.
- Güvenilir ölçülemeyen özellikler uydurulmaz: kalıp, topuk yüksekliği, V yaka, boğazlı, midi, düz paça, düz/puantiyeli desen, kot/dantel/saten/kürk/dokuma malzeme (ayrıntı README'de). Özellikle "düz" deseni ve kalıbı kaynaktan okumak mevcut modelle güvenilir değil.
- Kapatma: `GIYBUL_FEATURE_QUERY=0`. Geliştirme logunda kaynak özellikler ve nihai sorgu yazılır.

### 19 Aralık 2026 – Çalışma düzeni, adlandırma ve belge yapısı
Durum: yürürlükte (kullanıcı onaylı).

- Proje adı **GiyBul**; FindSimilar önceki addır.
- Çalışma düzeni Git dalları ve worktree'dir; eski Masaüstü sürüm klasörü düzeni (Version2–Version8) bırakıldı. Gerekçe: tek depoda izlenebilir geçmiş, Eylül ile ortak GitHub çalışması.
- `main` dalına izinsiz merge, force push ve veri yükleme yasaktır; lisansı doğrulanmamış görseller ve kişisel fotoğraflar public depoya gönderilmez (`kurallar-ve-sinirlar.md`). Gerekçe: depo herkese açık; DeepFashion ve UT Zappos50K yeniden dağıtım izni doğrulanmadı.
- Belgeler yeniden düzenlendi: Version3–Version8 ve önceki geçmiş `gelistirme-gecmisi.md` dosyasına taşındı; `proje-ozeti.md` yalnızca güncel durumu anlatır; `AGENTS-guncel.md` `AGENTS.md` ile birleştirildi; eski `CLAUDE-guncel.md` ve `ILK-PROMPT-guncel.txt` yerelde arşivlendi ve depoya girmeyecek şekilde `.gitignore`'a eklendi.
- GitHub'a gönderilecek sürüm ayrı, temiz bir dalda (`giybul-final`, `main` tabanlı) hazırlandı: uygulama kodu, arayüz, testler, belgeler, yazı tipleri ve lisansları, deney betikleri, raporlar ve özet sonuçlar dahil; DeepFashion/UT Zappos50K/Pexels görselleri, deney ve örnek görselleri, eski kod kopyaları, büyük ham çıktılar ve yerel yollar dışarıda. `arayuz-b` dalı ve deney geçmişi yerelde olduğu gibi korunur.

## Kullanım kuralları

- Yeni kararları tarih ve kısa gerekçeyle ekleyin.
- Bir karar değiştiğinde eski kaydı sessizce silmeyin; durumunu değiştirin ve yeni kararı ayrı kayıt olarak ekleyin.
- `Durum` alanında `yürürlükte`, `tamamlandı`, `değiştirildi` veya `iptal edildi` ifadelerinden birini kullanın; eski bir kararı aktif gibi bırakmayın.
- Yalnızca gelecekte tekrar bilinmesi gereken kararları kaydedin.
