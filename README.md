# GiyBul Version8

Giyim ve ayakkabı kataloğunda görselle, Türkçe metinle veya ikisini birleştirerek arama yapar.

## Modeller

| Görev | Model |
|---|---|
| Arama (görsel, metin, görsel + metin) | FashionCLIP `patrickjohncyh/fashion-clip` |
| Kıyafet/ayakkabı doğrulaması ve ürün türü tahmini | CLIP `openai/clip-vit-base-patch32` |
| Tıklayarak ürün seçme | SegFormer `sayeed99/segformer-b3-fashion` |

Arama indeksi `data/embeddings/fashionclip/` (index.faiss + catalog.csv) dosyalarındadır ve GitHub'da yoktur. Bu klasörü ortak veriyle birlikte kopyala ya da oluştur:

```bash
python eval/embed_full_fashionclip.py
python eval/build_fashionclip_index.py
```

### Eski CLIP sistemine dönüş

`GIYBUL_SEARCH_MODEL=clip` ortam değişkeniyle başlat (PowerShell: `$env:GIYBUL_SEARCH_MODEL = "clip"`). Kalıcı yapmak için `src/model_config.py` içindeki `DEFAULT_MODEL` değerini değiştir. FashionCLIP indeksi yoksa uygulama hata mesajında bunu belirtir; sessizce başka modele geçmez.

## Çalıştırma

Python 3.12 ile bir sanal ortam oluştur ve requirements.txt içindeki paketleri kur. Mevcut çalışan Python ortamını da kullanabilirsin. PowerShell örneği:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m streamlit run app.py
```

Veri varsayılan olarak proje klasöründeki `data/` altından okunur; klasörün adı önemli değildir. Veri başka bir kopyadaysa (örneğin ayrı bir sürüm klasöründen çalışırken) GIYBUL_SHARED_ROOT değişkenine data klasörünü içeren proje kökünü ver. Katalog ve FAISS indeksi data/embeddings dizininden, katalog görselleri ortak proje köküne göre okunur. GitHub deposu kaynak kodu ve proje bağlamını içerir. Veri seti ve embedding dosyaları yerel ortak konumda tutulur. Web aramasının geçici dosyaları sorguya özel bir dizindedir.

### İnternetsiz çalışma

Uygulama ve `src/run_search.py` modelleri yalnız yerel önbellekten yükler (`HF_HUB_OFFLINE=1`). Yeni bir bilgisayarda modeller henüz inmemişse ilk çalıştırmayı internet açıkken `HF_HUB_OFFLINE=0` ile yap (PowerShell: `$env:HF_HUB_OFFLINE = "0"`) ve görsel, metin (çeviri gerektiren bir sorgu) ile ürün seçmeyi birer kez dene. Dört model gerekir: FashionCLIP, CLIP, `Helsinki-NLP/opus-mt-tr-en` ve SegFormer.

## Yeni arayüz (siyah-beyaz, editoryal)

Arayüz yalnızca görünümü değiştirir; arama kodu aynıdır. Dosyalar git deposundadır, ek paket gerekmez (Streamlit 1.68 ile denendi):

- `ui/giybul.css`: tüm görünüm kuralları.
- `static/giybul/`: yazı tipleri (Inter ve Fraunces, açık lisanslı) ve ana sayfa fotoğrafları. Hepsi yerelden sunulur, internet gerekmez.
- `.streamlit/config.toml`: yerel dosya sunumunu (`enableStaticServing`) ve siyah-beyaz temayı açar. **Bu dosya olmadan yazı tipleri ve fotoğraflar yüklenmez.** Uygulamayı proje kökünden başlat; başka klasörden başlatırsan `.streamlit` klasörü bulunmaz.

Yeni bilgisayarda sıra: sanal ortamı kur, `requirements.txt` paketlerini yükle, katalog tablolarını üret (aşağıda), uygulamayı başlat:

```bash
.venv/bin/python -m streamlit run app.py --server.port 8505
```

Aynı veriyi kullanan ikinci bir proje kopyasından çalıştırırken `GIYBUL_SHARED_ROOT` değişkenine verinin bulunduğu proje kökünü ver; yüklenen görseller her kopyanın kendi `data/queries` klasörüne yazılır, böylece iki uygulama çakışmaz. Eski arayüze dönmek için `demo-hazirlik` dalını kullan.

### Otomatik yazım düzeltme

Metin ve Görsel + Metin aramalarında `src/spell_fix.py` belirgin yazım hatalarını (örn. "siyha kazak" → "siyah kazak") çeviriden önce düzeltir ve arama çubuğunun altında bildirir; kullanıcı tek tıkla orijinal metinle arayabilir. Ek kurulum, model veya internet gerekmez.

### Özellik bazlı hibrit sorgu (kol, yaka, boy, renk, desen...)

Hibrit aramada (fotoğraf + metin) sorgu, kaynak ürünün özelliklerinden kurulur (`src/features.py`):

1. **Kaynak özellikleri çıkarılır** (`encode_text.py`, mevcut FashionCLIP vektörü; yeni model yok): ürün türü, renk, desen, malzeme, kol, yaka, boy, kalıp, paça, topuk, konç. Her grup için olasılık hesaplanır; yalnız güvenilir olanlar "tespit edilmiş" sayılır.
2. **Kullanıcının metni** analiz edilir; açıkça yazdığı özellikler (örn. "uzun kollu", "çizgili", "kırmızı", "geniş paça", "diz boyu") değişiklik olarak ayrılır.
3. **Yalnız yazılan özellikler güncellenir**, kaynağın diğer güvenilir özellikleri korunur. Mavi, kısa kollu, bisiklet yaka tişört + "uzun kollu" → "mavi uzun kollu bisiklet yaka tişört"; + "kırmızı" → yalnız renk değişir. Türe uymayan özellik düşer (tişört + "topuklu" ya da pantolon + kol boyu). "topuksuz" + topuklu ayakkabı → düz ayakkabı.
4. **Metin embedding'i bu nihai sorguyla** üretilir (aday bulma buna dayanır); görsel embedding kaynak benzerliği için kullanılmaya devam eder.
5. **Çatışma yönetimi:** kullanıcının değiştirdiği özellikte yeni değer ödüllendirilir, kaynağın eski değeri cezalandırılır (`feature_table_fc.npz`); biçimi etkileyen bir özellik (kol, boy, paça...) değiştiyse kaynağın siluet puanı devre dışı kalır. Korunan özellikler yumuşak puanla desteklenir, zorunlu filtre değildir.
6. **Zorunlu filtre yalnız kullanıcının açıkça yazdığı** ve güvenilir tablosu olan kol/yaka/boy/paça/konç isteklerinde uygulanır; katalogda yeterli ürün yoksa liste kısa kalır ve arayüz bunu söyler. Güvenilir olmayan özellikler uydurulmaz, filtreye dönüştürülmez.

Geliştirme logunda (Streamlit terminali veya `encode_text.py` çıktısı) "--- Ozellik bazli sorgu ---" başlığı altında kaynak özellikleri (olasılıkla), kullanıcının değiştirdikleri, üzerine yazılanlar ve nihai sorgu (TR/EN) görünür; aynı bilgi arama klasöründe `feature_query.json` olarak da yazılır. Kapatmak için `GIYBUL_FEATURE_QUERY=0` (eski sorgu kurma).

**Güvenilirlik ölçümü** (katalog açıklamaları ve alt kategorileri referans alındı; yaklaşık, gürültülü):

| Özellik | Sonuç |
|---|---|
| Kol (kısa/uzun/kolsuz) | doğruluk %96-98 → kullanılıyor |
| Yaka | bisiklet yaka %88, gömlek yakası %85, kapüşon %87 kesinlik → kullanılıyor; **V yaka (%42) ve boğazlı (%23) güvenilmez** |
| Boy | mini %88, maxi ve crop %100 → kullanılıyor (pantolonda uygulanmaz: kırpılmış ürün görseli yanlış "crop" çıkıyor); **midi güvenilmez (%56)** |
| Paça | dar, geniş, ispanyol %76-94 → kullanılıyor; **düz paça güvenilmez** (bulma %8) |
| Konç (ayakkabı) | ≥0,8 olasılıkta %89 → kullanılıyor |
| Renk | mevcut tablo/eşik (0,70, ~%91 kesinlik) |
| Desen | çizgili %98, ekose %88-90, çiçekli %83-85 → ≥0,90 olasılıkta kullanılıyor; **düz (%15) ve puantiyeli (%25) güvenilmez** |
| Malzeme | yalnız deri ve triko kullanılıyor; **kot, dantel, saten, kürk, dokuma güvenilmez** (benekli mavi tişört "kot" çıktı) |
| Kalıp (dar/normal/bol) | doğruluk %41 (rastgeleden kötü) → **kaynaktan hiç alınmıyor** |
| Topuk yüksekliği | topuklu tahmini %49 kesinlik → **görselden alınmıyor**; topuk bilgisi tür ve katalog alt kategorisinden gelir |

Bu özellikler kaynakta tespit edilmez; kullanıcı yazarsa yine nihai sorguya girer ama katalogda filtre veya puan olarak kullanılmaz (düz ve puantiyeli desen için mevcut desen kapısı geçerlidir).

## Katalog tabloları (yeni bilgisayarda bir kez)

`data/` git dışındadır. Hibrit aramadaki renk, ürün türü ve desen/malzeme kapıları mevcut FashionCLIP embedding'lerinden üretilen üç tabloya bakar; yeni embedding üretilmez. Tablo yoksa ilgili kapı kapalı kalır, arama eski davranışla çalışır. Proje kökünde sırayla çalıştır (her biri birkaç saniye; katalog değişirse yeniden üret):

```bash
.venv/bin/python src/build_color_table.py       # data/color_table_fc.npz
.venv/bin/python src/build_kind_table.py        # data/kind_table_fc.npz
.venv/bin/python src/build_attribute_table.py   # data/attribute_table_fc.npz (kind_table'dan sonra)
.venv/bin/python src/build_feature_table.py     # data/feature_table_fc.npz: kol, yaka, boy, paça, konç (kind_table'dan sonra)
```

Windows: `.venv_windows\Scripts\python src\build_color_table.py` (diğerleri aynı biçimde). Kapatma anahtarları: `GIYBUL_KIND_GATE=0` (tür kapısı), `GIYBUL_ATTR_GATE=0` (özellik kapısı). Deneysel vektör aritmetiği varsayılan kapalıdır (`GIYBUL_ATTR_ARITH=1`).

## Segmentasyon ve renk

Görselle aramada renk paleti, ürün maskesinin güvenilir olduğu alanlardan çıkarılır. Katalogdaki düz arka planlar kenar renklerinden ayrılır. Diğer sahnelerde GrabCut denenir. Maskenin merkezinde yeterli ürün alanı varsa renk hesabı merkeze odaklanır. Belirsiz maskelerde önceki merkez kırpımı kullanılır. Model üzerinde birden çok giysi ve düşük ürün/arka plan kontrastı maske kalitesini sınırlayabilir.

```powershell
& .\.venv\Scripts\python.exe tests/test_product_segmentation.py -v
```


## Görsel aramada benzerlik

**Görselle Ara** modunda FAISS adayları model benzerliği (kartta "FashionCLIP" etiketiyle), renk, doku ve şekil skorlarıyla yeniden sıralanır. Sonuç kartındaki **Benzerlik detayları**, hesaplanabilen bileşenleri gösterir. Segmentasyon doku veya şekil için yeterli ürün alanı bulamazsa ilgili ağırlık model benzerliği ve renk taban skoruna döner. Büyük veri ve embedding dosyalarına ortak konumdan erişilir.

```powershell
& .\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_product*.py' -v
& .\.venv\Scripts\python.exe tests/test_image_ranking.py -v
```

## Akıllı arama

- **Görsel + Metin** modunda beyaz bir elbise yükleyip “mor” yazabilirsin. İstenen renk, görsel benzerlik ve ürünün şekli ayrı değerlendirilir. Ürün türü yeterli kanıt varsa görüntüden tahmin edilir.
- **Metinle Ara** ve **Görsel + Metin** modları “siyah olmayan elbise”, “desensiz elbise”, “topuksuz ayakkabı” ve “oversize fitilli kazak” gibi ifadeleri destekler. Desen ve topuk koşullarında katalogdaki doğrulanabilir bilgiler kullanılır.
- Kapsam dışı olduğu belirlenen metinlerde arama yerine uyarı gösterilir.

```powershell
& .\.venv\Scripts\python.exe tests/test_smart_search.py -v
```
