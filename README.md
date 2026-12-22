# GiyBul

GiyBul, giyim ve ayakkabı kataloğunda **görselle, Türkçe metinle veya ikisini birleştirerek** benzer ürün arayan bir görsel benzerlik arama motorudur (Görüntü İşleme dersi projesi). Arayüz Streamlit ile yazıldı (`app.py`). Ana model **FashionCLIP** + **FAISS**'tir; kapsam doğrulaması ve ürün türü tahmini **CLIP**, tıklayarak ürün seçme **SegFormer** ile yapılır.

- **Arama modları:** görsel, metin ve özellik bazlı hibrit (görsel + metin; renk, desen, malzeme, kol, yaka, boy, paça, konç gibi özelliklerle).
- **Katalog:** 102.615 kayıt (52.591 giyim [DeepFashion In-Shop] + 50.024 ayakkabı [UT Zappos50K]); 3 kaydın görseli diskte yok, indekste **102.612** görsel var.
- **Güncel arayüz:** siyah-beyaz, minimal; ana sayfada başlık, arama yöntemi seçimi, arama çubuğu ve ekranın altında sabit alt bilgi.
- **Durum:** Apple M2 / Python 3.11'de çalışır halde doğrulandı. **Windows'ta güncel sürüm doğrulanmadı.** Ayrıntı ve bilinen sınırlar: `context/proje-ozeti.md`.

> **Önemli:** Bu depo yalnızca kaynak kodu, testler, belgeler, arayüz dosyaları ve deney raporlarını içerir. Veri seti, görseller, indeksler, özellik tabloları ve model ağırlıkları **GitHub'da yoktur**; aşağıdaki "Gerekli dosyalar" bölümüne bak. Skorlar ve eşikler deneyseldir, doğruluk oranı değildir.

## Canlı Demo

[GiyBul – Uygulamayı Deneyin](https://inner-trigger-replacing-rap.trycloudflare.com)

Herhangi bir kurulum yapmadan görsel, metin ve hibrit arama özelliklerini deneyebilirsiniz.

**Not:** Demo geçici olarak yerel sunucu üzerinden yayınlanmaktadır. Sunucu aktif olduğu sürece erişilebilir. Bağlantı geçici bir tünele aittir; sunucu kapandığında veya yeniden başlatıldığında çalışmaz ya da adresi değişir. Demoya yüklenen fotoğraflar sunucuda saklanır; kişisel fotoğraf yüklemeyin.

## Modeller

| Görev | Model |
|---|---|
| Arama (görsel, metin, görsel + metin) | FashionCLIP `patrickjohncyh/fashion-clip` (512 boyut) |
| Kıyafet/ayakkabı doğrulaması ve ürün türü tahmini | CLIP `openai/clip-vit-base-patch32` |
| Tıklayarak ürün seçme | SegFormer `sayeed99/segformer-b3-fashion` |
| Türkçe → İngilizce çeviri | MarianMT `Helsinki-NLP/opus-mt-tr-en` |

Uygulama bu dört modeli kullanır. Vektörel arama FAISS ile yapılır (kosinüs benzerliği, `IndexFlatIP`).

### Model karşılaştırması: neden FashionCLIP?

17 Aralık 2026'da CLIP, FashionCLIP, SigLIP2 ve Marqo-FashionSigLIP aynı katalogda (102.612 görsel), aynı sorgularla ve aynı sıralama koduyla karşılaştırıldı (Apple M2, 16 GB). Tam rapor ve istatistikler: `eval/results/final_comparison/RAPOR.md`, `ISTATISTIK.md`. Aşağıdaki sayılar test kümelerindeki oranlardır; **genel doğruluk oranı değildir**. Doğrular katalog bilgisinden otomatik belirlendi; testler küçüktür ve uygulamanın ağırlıkları SigLIP2 ile Marqo için ayarlanmadı.

| Ölçüm (uygulama akışı) | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| Aynı ürünü bulma, giyim, Hit@10 (291 sorgu) | 0,450 | 0,632 | 0,643 | **0,729** |
| Aynı modeli bulma, ayakkabı, Hit@10 (300 sorgu) | 0,193 | 0,443 | 0,500 | **0,520** |
| Açıklamadan ürün bulma, ham, Hit@10 (200 sorgu) | 0,130 | 0,350 | 0,260 | **0,465** |
| Gerçek fotoğraf, ürün türü uyumu (34 kesim) | 0,332 | **0,500** | 0,485 | 0,415 |
| Sorgu süreci / en yüksek bellek | 3,04 sn / 0,48 GB | 3,04 sn / 0,48 GB | 3,86 sn / 1,05 GB | 5,31 sn / 1,31 GB |
| FAISS indeksi / katalog vektörleme (tahmin) | 210 MB / ≈ 9 dk | 210 MB / ≈ 9 dk | 315 MB / ≈ 30 dk | 315 MB / ≈ 30 dk |

**FashionCLIP en başarılı model değildir.** Aynı ürün ve açıklama aramasında Marqo-FashionSigLIP çoğu testte önde; ayakkabıda ham modelde SigLIP2 öndedir. FashionCLIP şu dengeye göre seçildi:

1. CLIP'e göre aynı ürünü bulmada ve açıklama aramasında anlamlı biçimde daha başarılı (örn. giyim Hit@10: 0,450 → 0,632; ayakkabı: 0,193 → 0,443) ve aynı hız, bellek ve indeks boyutunda.
2. SigLIP2 ve Marqo'dan belirgin biçimde hafif (FashionCLIP / Marqo: sorgu belleği 0,48 / 1,31 GB, indeks 210 / 315 MB, katalog vektörleme ≈ 9 / ≈ 30 dk) ve ek kütüphane gerektirmiyor (`transformers`).
3. Renk + tür metni ve %50 metin ağırlıklı görsel + metin aramasında SigLIP2 ve Marqo ile anlamlı fark yok.
4. Gerçek fotoğraflarda uygulama akışında tür uyumu en yüksek (Marqo'ya göre +0,085, anlamlı); ancak bu test küçüktür (21 fotoğraftan 34 kesim) ve dört modelde de gerçek fotoğraf sonuçları katalog görsellerinden belirgin biçimde zayıftır.

Kabul edilen bedel: Marqo seçilseydi aynı ürünü bulmada ve açıklama aramasında daha yüksek sonuç alınacaktı. SigLIP2 ve Marqo indeksleri yalnızca deneyler içindir; uygulama kullanmaz.

### Eski CLIP sistemine dönüş

`GIYBUL_SEARCH_MODEL=clip` ortam değişkeniyle başlat (bash: `GIYBUL_SEARCH_MODEL=clip .venv/bin/python -m streamlit run app.py`; PowerShell: `$env:GIYBUL_SEARCH_MODEL = "clip"`). Bu ayar `data/embeddings/full_index.faiss` ve `full_catalog.csv` dosyalarını gerektirir. FashionCLIP indeksi yoksa uygulama hata mesajında bunu belirtir; sessizce başka modele geçmez. Kalıcı yapmak için `src/model_config.py` içindeki `DEFAULT_MODEL` değerini değiştir.

## Gerekli dosyalar (GitHub'da yok)

Uygulamanın çalışması için aşağıdakiler proje kökünde (veya `GIYBUL_SHARED_ROOT` ile gösterilen kökte) bulunmalıdır. Hiçbiri bu depoda değildir; veri ve tablolar mevcut geliştiriciden alınır veya aşağıdaki betiklerle üretilir.

| Dosya / klasör | İçerik | Nereden gelir |
|---|---|---|
| `data/images/` | Giyim görselleri (52.591) | `Marqo/deepfashion-inshop` (Hugging Face) |
| `data/shoes/images/` | Ayakkabı görselleri (50.024 kayıt; bir kısmının dosyası eksik) | UT Zappos50K |
| `data/metadata.csv` | Giyim metadata'sı (ürün görünümü / `item_ID` için) | Giyim veri seti hazırlığı |
| `data/embeddings/fashionclip/index.faiss`, `catalog.csv` | Ana arama indeksi (102.612 vektör) ve katalog | `python eval/embed_full_fashionclip.py` ve `python eval/build_fashionclip_index.py` (uzun sürer, görsellere ve internete/önbelleğe ihtiyaç duyar) |
| `data/embeddings/fashionclip/manifest.json`, `parts/` | İndeks üretim kaydı ve parçalar (çalışma sırasında okunmaz) | Aynı betikler |
| `data/color_table_fc.npz`, `kind_table_fc.npz`, `attribute_table_fc.npz`, `feature_table_fc.npz` | Renk, tür, desen/malzeme, özellik tabloları | "Katalog tabloları" bölümündeki komutlar (yeni embedding gerekmez) |
| Hugging Face model önbelleği | FashionCLIP, CLIP, SegFormer `sayeed99/segformer-b3-fashion`, `Helsinki-NLP/opus-mt-tr-en` | İlk çalıştırmada internetle iner (aşağıya bak) |
| `data/embeddings/full_index.faiss`, `full_catalog.csv`, `full/` | Eski CLIP sistemi (yalnız `GIYBUL_SEARCH_MODEL=clip` için) | Mevcut geliştiriciden |
| `data/embeddings/siglip2/`, `marqo_fashionsiglip/` | Model karşılaştırma deneyleri (uygulama kullanmaz) | Mevcut geliştiriciden |

`data/queries/` yüklenen sorgu fotoğraflarının yazıldığı yerel klasördür ve **GitHub'a gönderilmez**. Bir tablo yoksa ilgili kapı kapalı kalır ve arama eski davranışla çalışır; `data/color_table.npz` (yarım kalan piksel tablosu) uygulama tarafından kullanılmaz. Bu dosyaları üretmek için görsellerin ve (indeks için) model önbelleğinin bulunması gerekir.

## Kurulum ve çalıştırma

Gereksinimler `requirements.txt` içindedir (sürümler sabitlenmemiştir). Güncel sürümün doğrulandığı yerel ortam: Python 3.11.18, Streamlit 1.68.0, torch 2.15.0, transformers 5.24.0, faiss-cpu 1.16.0.

### macOS (çalıştırma doğrulandı: Apple M2, Python 3.11)

Uygulama bu ortamda çalıştırılıp denendi; sıfırdan `pip install -r requirements.txt` bu belge güncellenirken yeniden denenmedi.

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py            # varsayılan port 8501
.venv/bin/python -m streamlit run app.py --server.port 8505   # farklı port
```

Uygulamayı **proje kökünden** başlat; `.streamlit/config.toml` bulunmazsa yazı tipleri ve görseller yüklenmez.

### Windows (bu sürümde doğrulanmadı)

Aşağıdaki komutlar Kasım–Aralık 2026'daki önceki Windows kurulumuna dayanır; FashionCLIP'li güncel sürüm Windows'ta **denenmedi**. Python 3.12.0 ile `.venv_windows` kullanılmıştı.

```powershell
python -m venv .venv_windows
& .\.venv_windows\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv_windows\Scripts\python.exe -m streamlit run app.py
```

### İkinci bir proje kopyasından çalıştırma (`GIYBUL_SHARED_ROOT`)

Aynı veriyi kullanan ikinci bir kopyadan (örneğin `arayuz-b` worktree'sinden) çalıştırırken `GIYBUL_SHARED_ROOT` değişkenine **`data/` klasörünü içeren proje kökünü** ver. Katalog, indeks, tablolar ve katalog görselleri oradan okunur; yüklenen sorgu görselleri her kopyanın kendi `data/queries/` klasörüne yazılır.

```bash
GIYBUL_SHARED_ROOT=/yol/FindSimilar /yol/FindSimilar/.venv/bin/python -m streamlit run app.py --server.port 8505
```

(PowerShell: `$env:GIYBUL_SHARED_ROOT = "C:\yol\FindSimilar"`.) Verilmezse proje kökü kullanılır; klasörün adı önemli değildir. Terminal akışı: `python src/run_search.py` (katalog numarası veya Tkinter dosya seçici).

### Ortam değişkenleri

| Değişken | Etki |
|---|---|
| `GIYBUL_SHARED_ROOT` | Verinin (`data/`) bulunduğu proje kökü (yukarıya bak). |
| `GIYBUL_SEARCH_MODEL` | `clip` eski CLIP sistemine döner (varsayılan `fashionclip`). |
| `HF_HUB_OFFLINE` | Uygulama ve alt süreçler varsayılan `1` (yalnız yerel önbellek) kullanır; ilk indirme için `0` ver. |
| `GIYBUL_QUERY_OUTPUT_DIR` | Sorgu çıktı klasörü; uygulama her arama için kendisi ayarlar. |
| `GIYBUL_FEATURE_QUERY=0` | Özellik bazlı hibrit sorguyu kapatır (eski sorgu kurma). |
| `GIYBUL_KIND_GATE=0` | Ürün türü kapısını kapatır. |
| `GIYBUL_ATTR_GATE=0` | Renk/desen/malzeme özellik kapısını kapatır. |
| `GIYBUL_FC_KIND=0` | FashionCLIP ile otomatik ürün türü tanımayı kapatır. |
| `GIYBUL_ATTR_ARITH=1` | Deneysel vektör aritmetiğini açar (varsayılan kapalı; fayda göstermedi). |

Deneysel ayar anahtarları da vardır (`GIYBUL_PIXEL_COLOR`, `GIYBUL_ATTR_ALPHA`, `GIYBUL_FEATURE_UNRELIABLE`, `GIYBUL_REGION_*`); bunlar yalnızca deney içindir, kaynak kodda açıklanmıştır ve normal kullanımda değiştirilmez.

### İnternetsiz çalışma

Uygulama ve `src/run_search.py` modelleri yalnız yerel Hugging Face önbelleğinden yükler (`HF_HUB_OFFLINE=1`). Ön koşullar:

1. Dört modelin (FashionCLIP, CLIP, SegFormer, `opus-mt-tr-en`) önbellekte bulunması. Yeni bir bilgisayarda ilk çalıştırmayı internet açıkken `HF_HUB_OFFLINE=0` ile yap ve görsel, metin (çeviri gerektiren bir sorgu) ve ürün seçmeyi birer kez dene.
2. "Gerekli dosyalar" bölümündeki veri, indeks ve tabloların yerelde bulunması.

17 Aralık 2026'da ağ tamamen kapalıyken görsel, metin, görsel + metin aramaları ve ürün seçme çalıştı (Mac). Arayüzün yazı tipleri ve görselleri yerelden sunulur.

## Katalog tabloları (yeni bilgisayarda bir kez)

`data/` git dışındadır. Hibrit aramadaki renk, ürün türü, desen/malzeme ve özellik kapıları mevcut FashionCLIP embedding'lerinden üretilen **dört** tabloya bakar; yeni embedding üretilmez. Tablo yoksa ilgili kapı kapalı kalır, arama eski davranışla çalışır. Proje kökünde sırayla çalıştır (her biri birkaç saniye; katalog değişirse yeniden üret):

```bash
.venv/bin/python src/build_color_table.py       # data/color_table_fc.npz
.venv/bin/python src/build_kind_table.py        # data/kind_table_fc.npz
.venv/bin/python src/build_attribute_table.py   # data/attribute_table_fc.npz (kind_table'dan sonra)
.venv/bin/python src/build_feature_table.py     # data/feature_table_fc.npz: kol, yaka, boy, paça, konç (kind_table'dan sonra)
```

Windows (doğrulanmadı): `.venv_windows\Scripts\python src\build_color_table.py` (diğerleri aynı biçimde).

## Arayüz

Arayüz yalnızca görünümü değiştirir; arama kodu aynıdır. Dosyalar depodadır, ek paket gerekmez:

- `ui/giybul.css`: tüm görünüm kuralları (siyah-beyaz, editoryal; alt bilgi içerik kısaysa ekranın altında, uzunsa içeriğin sonundadır).
- `static/giybul/`: yazı tipleri (Inter ve Fraunces, SIL OFL; lisans metinleri `static/giybul/fonts/` içinde) ve favicon; yerelden sunulur, internet gerekmez. Eski ana sayfa görselleri (katalog türevi ve Pexels fotoğrafları) lisansı doğrulanmadığı için bu depoda **yoktur**; güncel arayüz görsel dosyası gerektirmez.
- `.streamlit/config.toml`: yerel dosya sunumunu (`enableStaticServing`) ve siyah-beyaz temayı açar. **Bu dosya olmadan yazı tipleri yüklenmez.**

Eski arayüz yalnızca yerel `demo-hazirlik` dalındadır; **GitHub'da yoktur.**

## Özellik bazlı hibrit sorgu (kol, yaka, boy, renk, desen...)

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

## Otomatik yazım düzeltme ve Türkçe sorgu

Metin ve Görsel + Metin aramalarında `src/spell_fix.py` belirgin yazım hatalarını (örn. "siyha kazak" → "siyah kazak") çeviriden önce düzeltir ve arama çubuğunun altında bildirir; kullanıcı tek tıkla orijinal metinle arayabilir. Ek kurulum, model veya internet gerekmez. Türkçe sorgu sözlükle ve MarianMT `Helsinki-NLP/opus-mt-tr-en` çevirisiyle FashionCLIP'e verilir (çeviri modeli yerel önbellekte olmalıdır).

## Segmentasyon ve renk

Görselle aramada renk paleti, ürün maskesinin güvenilir olduğu alanlardan çıkarılır. Katalogdaki düz arka planlar kenar renklerinden ayrılır. Diğer sahnelerde GrabCut denenir. Maskenin merkezinde yeterli ürün alanı varsa renk hesabı merkeze odaklanır. Belirsiz maskelerde önceki merkez kırpımı kullanılır. Model üzerinde birden çok giysi ve düşük ürün/arka plan kontrastı maske kalitesini sınırlayabilir.

```bash
python -m unittest tests.test_product_segmentation -v
```


## Görsel aramada benzerlik

**Görselle Ara** modunda FAISS adayları model benzerliği (kartta "FashionCLIP" etiketiyle), renk, doku ve şekil skorlarıyla yeniden sıralanır. Sonuç kartındaki **Benzerlik detayları**, hesaplanabilen bileşenleri gösterir. Segmentasyon doku veya şekil için yeterli ürün alanı bulamazsa ilgili ağırlık model benzerliği ve renk taban skoruna döner. Büyük veri ve embedding dosyalarına ortak konumdan erişilir.

```bash
python -m unittest tests.test_image_ranking -v
```

## Akıllı arama

- **Görsel + Metin** modunda beyaz bir elbise yükleyip “mor” yazabilirsin. İstenen renk, görsel benzerlik ve ürünün şekli ayrı değerlendirilir. Ürün türü yeterli kanıt varsa görüntüden tahmin edilir.
- **Metinle Ara** ve **Görsel + Metin** modları “siyah olmayan elbise”, “desensiz elbise”, “topuksuz ayakkabı” ve “oversize fitilli kazak” gibi ifadeleri destekler. Desen ve topuk koşullarında katalogdaki doğrulanabilir bilgiler kullanılır.
- Kapsam dışı olduğu belirlenen metinlerde arama yerine uyarı gösterilir.

```bash
python -m unittest tests.test_smart_search -v
```

## Testler

Testler `tests/` altındadır ve **dosya dosya** çalıştırılır; hepsi tek süreçte (`python -m unittest discover`) torch ve FAISS'in OpenMP (libomp) çakışması yüzünden çöker. `tests/test_color_similarity.py` yalnızca çıktı yazdıran bir betiktir, test değildir.

```bash
GIYBUL_SHARED_ROOT=/yol/FindSimilar .venv/bin/python -m unittest tests.test_features
```

**Son çalıştırma (19 Aralık 2026, Mac, Python 3.11, `arayuz-b`):** 22 test dosyasının tamamı geçti, toplam 126 test (hata yok). Bu sonuç Windows için geçerli değildir.

## GitHub ve iş birliği

- Depo herkese açıktır; iki geliştirici GitHub üzerinden çalışır. Kurallar (onaysız merge/push yok, `main`'e izinsiz merge yok, force push yok, veri ve lisansı doğrulanmamış görsel yükleme yok): `context/kurallar-ve-sinirlar.md`.
- Depoda şunlar vardır: kaynak kod (`app.py`, `src/`), testler, belgeler (`context/`, `CLAUDE.md`, `AGENTS.md`), arayüz dosyaları (`ui/`, `static/`, `.streamlit/`) ve `eval/` altındaki deney betikleri ile raporlar.
- `eval/` altında deney görselleri yoktur (bkz. `eval/README.md`); yalnızca betikler, raporlar, özet sonuçlar ve performans grafikleri vardır.
- Bu depodan erişilemeyenler: veri seti ve görseller, indeksler, tablolar, model ağırlıkları, `data/queries/`, yerel arşiv (`arsiv-yerel/`) ve eski arayüzün bulunduğu `demo-hazirlik` dalı (yalnızca yerel).
- Proje bağlamı ve kararlar `context/README.md` haritasından okunur; deney raporları `eval/**/RAPOR.md` dosyalarındadır.
