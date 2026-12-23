# Proje Özeti

Bu dosya GiyBul'un ne olduğunu, kapsamını ve **güncel** durumunu anlatır. Geçmiş sürümler, deney ayrıntıları ve eski durumlar `gelistirme-gecmisi.md` dosyasındadır. Kararların gerekçesi ve durumu `kararlar.md`, kurallar `kurallar-ve-sinirlar.md` dosyasındadır.

Son güncelleme: 23 Aralık 2026 (`giybul-final`; "Veri ve dosya durumu" bölümüne veri indirme notu eklendi). Diğer bölümler 19 Aralık 2026 (`arayuz-b`) durumunu anlatır.

## Proje

**GiyBul**, Görüntü İşleme dersi için geliştirilen, giyim ve ayakkabı görsellerinde görsel olarak benzer ürünleri bulan bir arama motorudur (ilk adı FindSimilar). Kullanıcı bir fotoğraf yükler, bir ürünü tarif eder veya ikisini birlikte kullanır. Arama, ürünün birebir aynısını doğrulamaktan çok görsel açıdan benzer ürünleri bulmaya odaklanır. Proje hem derste sunulacak hem GitHub'da paylaşılacak. **Son teslim: 22 Aralık 2026.** İki kişi geliştiriyor (Mac'te birinci geliştirici, Windows'ta Eylül); kod ortak GitHub deposundadır.

## Kapsam

- **Dahil:** giyim (`Marqo/deepfashion-inshop`, 52.591 görsel) ve ayakkabı (UT Zappos50K, 50.024 görsel); görsel, metin ve görsel + metin arama; en fazla 10 sonuç; kapsam dışı sorgu kontrolü; düşük benzerlikte uyarılı sonuç.
- **Dışında:** çanta, kategori seçme veya kategori filtresi (karar: yapılmayacak), kullanıcıya ürün türü veya renk seçtirme.
- **Katalog:** 102.615 kayıt; 3'ünün görsel dosyası yok, bu yüzden indekste **102.612** vektör vardır (`data/embeddings/fashionclip/manifest.json`: `catalog_rows` 102.615, `vectors` 102.612, `missing_positions` 49131, 54654, 91236).

## Güncel mimari

| Katman | Güncel durum | Dosyalar |
|---|---|---|
| Uygulama | Streamlit `app.py`; görsel, metin, görsel + metin ve tıklayarak ürün seçme | `app.py`, `ui/giybul.css`, `static/giybul/`, `.streamlit/config.toml` |
| Ana arama modeli | FashionCLIP `patrickjohncyh/fashion-clip` (512 boyut) | `src/model_config.py`, `src/encode_query.py`, `src/encode_text.py` |
| Vektörel arama | FAISS (kosinüs, `IndexFlatIP`); indeks ve katalog `data/embeddings/fashionclip/` | `src/search_faiss.py`, `src/search_text.py`, `src/search_hybrid.py` |
| Kapsam doğrulaması, ürün türü tahmini | CLIP `openai/clip-vit-base-patch32` (Zero-Shot) | `src/image_validator.py`, `src/type_prompts.py` |
| Ürün seçme (segmentasyon) | SegFormer `sayeed99/segformer-b3-fashion`; renk, doku ve silüet için maske (düz arka plan + GrabCut) | `src/segment_clothes.py`, `src/product_segmentation.py` |
| Renk, doku, şekil | CIELAB renk paleti, LBP/GLCM doku, silüet; yeniden sıralama | `src/color_similarity.py`, `src/image_ranking.py`, `src/product_comparison.py` |
| Türkçe sorgu | Türkçe moda sözlüğü + MarianMT `Helsinki-NLP/opus-mt-tr-en`; yazım düzeltme (modelsiz) | `src/query_intent.py`, `src/fashion_catalog.py`, `src/text_translator.py`, `src/spell_fix.py` |
| Akıllı arama ve kapılar | Özellik bazlı hibrit sorgu, tür kapısı, özellik kapısı, renk filtresi | `src/features.py`, `src/smart_search.py`, `src/kind_table.py`, `src/attributes.py`, `src/color_check.py`, `src/region_color.py` |
| Katalog tabloları | FashionCLIP embedding'lerinden üretilen tablolar (`data/*_fc.npz`) | `src/build_*_table.py` |
| Terminal akışı | Tkinter ile görsel seçimi | `src/run_search.py` |

**Alt süreç mimarisi korunur:** Sorgu kodlama (PyTorch), FAISS araması ve görselleştirme **ayrı Python süreçlerinde** çalışır; PyTorch ve FAISS'i tek süreçte birleştirmek daha önce `segmentation fault` oluşturmuştur. Tür ve özellik tabloları ile kapı modülleri torch/faiss içermez.

**Model seçimi:** FashionCLIP. CLIP, FashionCLIP, SigLIP2 ve Marqo-FashionSigLIP 17 Aralık 2026'da aynı koşullarda karşılaştırıldı. FashionCLIP her ölçümde en iyi değildir; seçim doğruluk, hız, bellek ve gerçek fotoğraflardaki başarı dengesine dayanır. Özet `README.md`, tam rapor `eval/results/final_comparison/RAPOR.md` dosyasındadır. Eski CLIP sistemine dönüş: `GIYBUL_SEARCH_MODEL=clip`.

## Arama davranışı (özet)

- **Görsel:** FAISS adayları model benzerliği, renk, doku ve şekil skorlarıyla yeniden sıralanır (deneysel ağırlıklar; doğruluk oranı değildir).
- **Metin:** Türkçe sorgu sözlükle ve çeviriyle FashionCLIP'e verilir; "siyah olmayan", "desensiz", "topuksuz" gibi ifadeler desteklenir. Belirgin yazım hataları aramadan önce düzeltilir ve kullanıcıya bildirilir.
- **Görsel + metin (özellik bazlı hibrit):** Kaynak ürünün güvenilir özellikleri (tür, renk, desen, malzeme, kol, yaka, boy, paça, konç) çıkarılır; kullanıcının yalnız açıkça yazdığı özellikler değişir, nihai sorgu bu özelliklerden kurulur. Varsayılan metin ağırlığı %50, kaydırıcıyla ayarlanır. Ürün türü kapısı ve özellik kapısı uygunsuz ürünleri havuza almaz; uygun ürün azsa liste kısa kalır ve arayüz bunu söyler.
- **Tıklayarak ürün seçme:** Fotoğraftaki bir ürün SegFormer maskesiyle seçilir; "Ürün türünü aramaya kat" açıkken renk uyumu ve ürün türü cezası uygulanır.
- **Kapsam dışı:** Zero-Shot kapsam kontrolü uyarı verir; düşük ham skor ret nedeni değildir, deneysel uyarı eşiği vardır (FashionCLIP 0,60, CLIP ayarında 0,65).
- Kapatma anahtarları ve ortam değişkenleri: `README.md`.

## Arayüz (19 Aralık 2026, `arayuz-b`)

Siyah-beyaz, minimal, editoryal tasarım. Ana sayfada üstte yalnızca GiyBul logosu, "Gördüğünü bul." başlığı, arama yöntemi seçimi (Görsel / Metin / Görsel + Metin), bütünleşik arama çubuğu ("Fotoğraf ekle", "Keşfet"), "Bu yöntem nasıl çalışır?" açıklaması ve ekranın altına sabitlenen alt bilgi (içerik uzunsa içeriğin sonunda) bulunur. Önce denenen ana sayfa kategori fotoğrafları ve "Arama Motoru" menü yazısı kaldırıldı. Arama sonrası solda referans görsel ve kontroller, sağda dört sütunlu sonuçlar gösterilir. Yazı tipleri (Inter, Fraunces) yerelden sunulur, internet gerekmez. Eski arayüz yalnızca yerel `demo-hazirlik` dalındadır; GitHub'da yoktur.

## Bilinen sınırlar ve başarısız durumlar

Aşağıdakiler çözülmüş sayılmaz; ayrıntı ve ölçümler `gelistirme-gecmisi.md` ve ilgili `eval/**/RAPOR.md` dosyalarındadır. Bütün sayılar küçük, elle yargılanmış veya otomatik test kümelerindedir; genel doğruluk oranı değildir.

- **Renk:** Katalog renk etiketleri ürün düzeyindedir ve güvenilmezdir. Sıkı renk filtresi yalnız kırmızı, sarı, yeşil, mavi, mor, turuncu için vardır (eşik 0,7 deneysel); siyah, beyaz, bej, krem, pembe, bordo filtrede değildir. Mor ve turuncuda hata sürer; ayakkabıda sarı için kesinlik %38 ölçüldü. Küçük örnekte filtre yanlış rengi %51 → %5 düşürdü, ama görsel benzerlik de düştü (0,573 → 0,541; tek yargıç, 24 sorgu).
- **Hibrit arama:** Güvenilir olmayan özellikler kaynaktan okunmaz veya filtreye dönüştürülmez: kalıp (doğruluk %41), topuk yüksekliği, V yaka (%42), boğazlı (%23), midi (%56), düz paça, düz ve puantiyeli desen, kot/dantel/saten/kürk/dokuma malzeme. Cinsiyet ve yırtık gibi kaynak tasarım özellikleri korunmaz; tür kapısı gevşektir (uzun hırka veya bluz girebilir). Özellik tablosu gürültülüdür (çizgili tablosunda kontrol edilen 12 üründe yaklaşık yarısı çizgili). Katalogda yeterli ürün yoksa liste kısa kalır.
- **Ürün türü tahmini:** Eşik 0,80 deneyseldir; bir sweatshirt %92 güvenle "etek", bir tişört "şort", bir hırka "ceket" bulundu. Tam boy fotoğrafta alt giysi baskın çıkabilir. Tıklayarak seçilen ayakkabı kırpığında bir denemede "Pantolon" etiketi çıktı.
- **Tıklayarak ürün seçme:** Renk uyumu arttı (doğru renk %48 → %73) ama kesim uyumu elle yargıda %66 → %56 düştü (takas). Tarayıcıda uçtan uca sınırlı denendi; etek kırpığı bozuktu.
- **EXIF yönü:** Yüklenen sorgu görseli `app.py` içinde `Image.open(...).convert("RGB")` ile açılır; `exif_transpose` uygulanmaz. Yan dönük telefon fotoğrafı yan işlenebilir (17 Aralık 2026'da kullanıcı kararıyla demo sonrasına bırakıldı). `exif_transpose` yalnızca katalog kartı hazırlama, renk analizi ve segmentasyon koduna uygulanır.
- **Gerçek kullanıcı fotoğrafları:** Dört modelde de katalog görsellerinden belirgin biçimde zayıf; tür uyumu ham modelde 0,41–0,54.
- **Katalog:** Aynı ürünün farklı açıları sonuçları doldurabilir (ürün bazlı tekrar kontrolü yok); arka/yan görünüm filtresi DeepFashion `item_ID` alanına dayanır.
- **Doğrulama:** Test kümelerimiz küçüktür, çoğunda tek yargıç vardır ve çoklu karşılaştırma düzeltmesi yoktur.
- **Platform:** Uygulama Apple M2 / Python 3.11 üzerinde çalışır halde doğrulandı. Windows'ta FashionCLIP'li güncel sürüm **doğrulanmadı**; Windows doğrulaması yalnızca Kasım 2026'daki CLIP + FAISS terminal akışı içindir.
- **Testler:** Testler dosya dosya çalıştırılır; hepsi tek süreçte (`unittest discover`) torch ve FAISS'in OpenMP (libomp) çakışması yüzünden çöker. Son çalıştırma sonucu `README.md` "Testler" bölümündedir.

## Veri ve dosya durumu

GitHub'da yalnız kod, testler, belgeler, arayüz dosyaları ve deney raporları bulunur. Veri seti, indeksler, tablolar ve model ağırlıkları yerel kalır; tam liste ve kurulum `README.md` "Kurulum ve çalıştırma" bölümünün 2. adımındadır. Veri GitHub'a yüklenmez (VisualMatch yaklaşımı): tek kurulum yöntemi geliştiricinin tam arşivi `giybul-data.zip`'tir (Google Drive'da yedekli; görseller, FashionCLIP indeksi, katalog, tablolar) ve `download_data.py` ile kurulur. İsteğe bağlı olarak görseller orijinal kaynaklardan (Hugging Face `Marqo/deepfashion-inshop`, UT Austin Zappos50K) `download_data.py --images` ile kurulabilir; bu seçenek indeks ve tabloları kurmaz. Betik macOS'ta denendi, Windows'ta doğrulanmadı. Yeniden dağıtım izni doğrulanmadığı için Drive bağlantısı yayımlanmaz (bkz. `kararlar.md`, 23 Aralık 2026). Görsel lisansları ve yayımlama kuralları `kurallar-ve-sinirlar.md` içindedir.

## İş birliği

İki geliştirici GitHub üzerinden çalışır. Dal kuralları ve onay gerektiren işlemler `kurallar-ve-sinirlar.md` dosyasındadır. Proje bağlamı depodaki `context/` belgeleriyle paylaşılır.
