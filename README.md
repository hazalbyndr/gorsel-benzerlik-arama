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

## Katalog tabloları (yeni bilgisayarda bir kez)

`data/` git dışındadır. Hibrit aramadaki renk, ürün türü ve desen/malzeme kapıları mevcut FashionCLIP embedding'lerinden üretilen üç tabloya bakar; yeni embedding üretilmez. Tablo yoksa ilgili kapı kapalı kalır, arama eski davranışla çalışır. Proje kökünde sırayla çalıştır (her biri birkaç saniye; katalog değişirse yeniden üret):

```bash
.venv/bin/python src/build_color_table.py       # data/color_table_fc.npz
.venv/bin/python src/build_kind_table.py        # data/kind_table_fc.npz
.venv/bin/python src/build_attribute_table.py   # data/attribute_table_fc.npz (kind_table'dan sonra)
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
