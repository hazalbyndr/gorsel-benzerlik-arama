# GiyBul – ayrıntılı kurulum ve çalıştırma

Bu dosya ana `README.md`'deki kısa kurulumun ayrıntılarıdır (veri kaynakları, lisans koşulları, `download_data.py` seçenekleri, ortam değişkenleri, Windows notları).

Gereksinimler `requirements.txt` içindedir (sürümler sabitlenmemiştir). Güncel sürümün doğrulandığı yerel ortam: Python 3.11.18, Streamlit 1.68.0, torch 2.15.0, transformers 5.24.0, faiss-cpu 1.16.0.

Kurulum üç adımdır: **(1)** Python ortamı, **(2)** veri dosyaları (GitHub'da yok), **(3)** uygulamayı çalıştırma. Komutların hepsini **proje kökünden** çalıştır.

### 1. Projeyi klonlama ve Python ortamını kurma

```bash
git clone https://github.com/hazalbyndr/gorsel-benzerlik-arama.git
cd gorsel-benzerlik-arama
```

#### macOS (çalıştırma doğrulandı: Apple M2, Python 3.11)

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

#### Windows (bu sürümde doğrulanmadı)

Aşağıdaki komutlar Kasım–Aralık 2026'daki önceki Windows kurulumuna dayanır; FashionCLIP'li güncel sürüm Windows'ta **denenmedi**. Python 3.12.0 ile `.venv_windows` kullanılmıştı.

```powershell
python -m venv .venv_windows
& .\.venv_windows\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Veri dosyalarını kurma (GitHub'da yok)

Bu depo veri içermez. Veri **iki ayrı kaynaktan** gelir ve `download_data.py` ikisini de kurar:

| Parça | Kaynak | Boyut | İçerik |
|---|---|---|---|
| **Görseller** | Orijinal kaynaklar (aşağıda) | ~520 MB indirme | `data/images/` (52.590 giyim), `data/shoes/images/` (50.023 ayakkabı), `data/metadata.csv` |
| **İndeks paketi** `giybul-index.zip` | Google Drive (betikte yerleşik bağlantı) | ~193 MB | `data/embeddings/fashionclip/{index.faiss, catalog.csv, manifest.json}` ve `color_/kind_/attribute_/feature_table_fc.npz` |

Görseller indeks paketinde **yoktur**; indeks paketi görsel içermez. Hazır paket indeksin (102.612 vektör) ve katalogun yeniden üretilmesini gerektirmez.

macOS:

```bash
.venv/bin/python download_data.py            # görseller + indeks paketi
.venv/bin/python download_data.py --images   # yalnızca görseller
.venv/bin/python download_data.py --index    # yalnızca indeks paketi
```

Windows (PowerShell): aynı komutlar, `& .\.venv_windows\Scripts\python.exe download_data.py [--images | --index]`.

Zaten kurulu olan parça yeniden indirilmez; var olan dosyaların üzerine yazılmaz. Hata olursa mevcut dosyalar korunur. İndirilen her dosya SHA-256 ile, ZIP ayrıca CRC ve güvensiz yol denetimiyle doğrulanır; her şey önce geçici klasörde hazırlanır. Betik macOS'ta denendi; **Windows'ta doğrulanmadı**.

**İndeks paketinin Drive kimliği** betikte yerleşiktir (`DEFAULT_INDEX_DRIVE_ID`); kullanıcı yalnızca `python download_data.py` çalıştırır. Başka bir paket için `GIYBUL_INDEX_DRIVE_ID` ortam değişkenini ya da `--index-id` seçeneğini kullan (SHA-256 farklıysa `--sha256`/`--skip-sha256` gerekir). Paket ZIP olarak elindeyse `--index --from-zip YOL/giybul-index.zip` yeterlidir (indirme yapılmaz). Drive indirmesi `gdown` ile yapılır; paylaşım "bağlantıya sahip herkes" olmalıdır, değilse indirme hata verir.

#### Görsellerin kaynakları ve lisans koşulları

| Veri seti | Kaynak | Boyut | Koşul |
|---|---|---|---|
| DeepFashion In-Shop | Hugging Face [`Marqo/deepfashion-inshop`](https://huggingface.co/datasets/Marqo/deepfashion-inshop) (kapısız; veri kartında lisans yok). Asıl sahibi: [DeepFashion (MMLAB, CUHK)](https://mmlab.ie.cuhk.edu.hk/projects/DeepFashion.html) | 216 MB | Ticari olmayan araştırma; [sözleşme](https://mmlab.ie.cuhk.edu.hk/projects/DeepFashion/DeepFashionAgreement.pdf) kopyalama ve dağıtımı yasaklar |
| UT Zappos50K | [UT Austin proje sayfası](https://vision.cs.utexas.edu/projects/finegrained/utzap50k/) → `ut-zap50k-images.zip` | 291 MB | Yalnızca akademik, ticari olmayan kullanım |

Betik her iki dosyayı indirir (geçici ~1 GB disk), SHA-256 değerlerini betikteki değerlerle karşılaştırır (kaynak değişmişse durur) ve görselleri proje klasör yapısına yerleştirir. Hugging Face'teki WebP görseller JPEG (kalite 90) olarak kaydedilir; bu, geliştiricinin yerel dosyalarıyla **bayt bayt aynı** çıktı verdi (Pillow 13.0.0; farklı bir Pillow/libjpeg sürümünde baytlar küçük farklarla çıkabilir ve skorlar çok az oynayabilir). Kataloğa girmeyen 3 görsel bilerek kurulmaz. **Çalıştırarak bu veri setlerinin kullanım koşullarını kabul etmiş olursun.** Görseller GitHub'a yüklenmez; bu depodaki kod ve belgeler görsellerin lisansını devretmez. İndeks paketi bu görsellerden türetilmiş embedding ve katalog bilgisi içerir; yeniden dağıtım izinleri **doğrulanmamıştır**, bu yüzden paketi yalnızca ders/araştırma amacıyla kullan.

Paket yalnızca uygulamanın çalışma sırasında okuduğu dosyaları içerir. 103 embedding parçası, `metadata.csv` (görseller kurulurken üretilir), eski CLIP sistemi (`full_index.faiss`, `full_catalog.csv`, `full/`), `siglip2/` ve `marqo_fashionsiglip/` pakette yoktur. Hugging Face modelleri (FashionCLIP, CLIP, SegFormer `sayeed99/segformer-b3-fashion`, `Helsinki-NLP/opus-mt-tr-en`) ilk çalıştırmada internetle iner ("İnternetsiz çalışma" bölümüne bak). `data/queries/` yüklenen sorgu fotoğraflarının yazıldığı yerel klasördür ve GitHub'a gönderilmez.

#### `download_data.py` seçenekleri

| Seçenek | Anlamı |
|---|---|
| `--images` / `--index` | Yalnızca görselleri / yalnızca indeks paketini kur (ikisi de verilmezse ikisi de kurulur). |
| `--index-id KİMLİK` | İndeks paketinin Drive dosya kimliği ya da paylaşım bağlantısı (varsayılan: `GIYBUL_INDEX_DRIVE_ID`, o da yoksa betikteki değer). |
| `--from-zip YOL` | İndeks paketini var olan ZIP'ten kur; verdiğin ZIP hiçbir zaman silinmez. |
| `--keep-zip` | İndirilen ZIP'i silme. |
| `--root KLASÖR` | `data/` klasörünün kurulacağı kök (varsayılan: `GIYBUL_SHARED_ROOT` ya da proje kökü). |
| `--force` | Veri tam olsa da çalış ve var olan dosyaların üzerine yaz. |
| `--sha256 DEĞER`, `--skip-sha256` | Paket için beklenen SHA-256'yı değiştir ya da denetimi atla (paket bilerek yeniden üretildiyse). |

### 3. Uygulamayı çalıştırma

Uygulamayı **proje kökünden** başlat; `.streamlit/config.toml` bulunmazsa yazı tipleri ve görseller yüklenmez.

#### macOS

```bash
.venv/bin/python -m streamlit run app.py            # varsayılan port 8501
.venv/bin/python -m streamlit run app.py --server.port 8505   # farklı port
```

#### Windows (PowerShell)

```powershell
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
2. "Kurulum ve çalıştırma" bölümünün 2. adımındaki veri arşivinin (görseller, indeks, katalog ve tablolar) yerelde kurulu olması.

17 Aralık 2026'da ağ tamamen kapalıyken görsel, metin, görsel + metin aramaları ve ürün seçme çalıştı (Mac). Arayüzün yazı tipleri ve görselleri yerelden sunulur.
