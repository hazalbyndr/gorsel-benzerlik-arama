# GiyBul – Streamlit Community Cloud

Bu dosya GiyBul'un Streamlit Community Cloud'da (`app.py`, dal `main`) çalıştırılması için yapılan uyarlamaları ve sınırlarını anlatır.

## Yapılan uyarlamalar

| Konu | Çözüm |
|---|---|
| `import cv2` → `ImportError` (libGL yok) | `requirements.txt` artık `opencv-python-headless` kullanır (grafik arayüz kütüphanesi gerektirmez). Sürüm yerel geliştirmedekiyle aynıdır (5.1.0.95); API aynıdır. Tam `opencv-python` başka bir paketin bağımlılığı olarak da çekilmez (Linux çözümlemesinde kontrol edildi). |
| PyTorch'un CUDA paketlerini indirmesi (~2 GB+) | `requirements.txt` başında `--extra-index-url https://download.pytorch.org/whl/cpu`: Linux'ta `torch`/`torchvision` CPU sürümü (`+cpu`) kurulur. FAISS için `faiss-cpu` zaten CPU'dur. |
| Sistem paketleri | `packages.txt` gerekmez (headless OpenCV, FAISS ve PyTorch tekerlekleri kendi kütüphanelerini taşır). |
| Veri yok (disk boş ve geçici) | `src/bootstrap.py`: `app.py` ilk satırlarında `ensure_data()` çağırır. **Otomatik kurulum varsayılan olarak KAPALIDIR**; yalnızca `GIYBUL_AUTO_SETUP=1` ile açılır. Kapalıyken veri eksikse yalnızca açıklayıcı bir hata gösterilir, hiçbir şey indirilmez. Açıkken eksik varsa `download_data.py` alt süreç olarak çalışır (görseller orijinal kaynaklardan, indeks paketi Drive'dan); ilerleme sayfada gösterilir. Veri tamsa yalnızca dosya varlığı denetlenir. Birden çok oturum açılsa bile kurulum bir kez çalışır (süreç içi kilit + `.giybul-setup.lock`, 1 saatten eskiyse bayat sayılır). Başarısızlıkta hata ve son çıktı gösterilir; sayfa yenilenince yalnızca eksik parçalar indirilir. |
| Modeller önbellekte yok | Otomatik kurulum açıkken `HF_HUB_OFFLINE=0` verilir; FashionCLIP, CLIP, SegFormer ve çeviri modeli ilk aramada Hugging Face'ten iner. Kapalıyken ve yerelde varsayılan (çevrimdışı önbellek) değişmez. |

PyTorch/FAISS/FashionCLIP aynı süreçte birleştirilmez: arama, mevcut mimarideki gibi ayrı alt süreçlerde çalışır (bkz. `CLAUDE.md`).

## Dağıtım ayarları (Streamlit Cloud → Advanced settings)

- **Otomatik veri kurulumu (yalnızca izinli/özel test uygulamasında):** *Settings → Secrets* bölümüne `GIYBUL_AUTO_SETUP = "1"` yaz. Genel (herkese açık) uygulamada bu değeri **verme**: veri setlerinin yeniden dağıtım izni doğrulanmamıştır ve uygulama veri indirip görsel gösterir.
- Python sürümü: **3.11** veya **3.12** (yerelde 3.11 doğrulandı).
- Branch `main`, entry point `app.py`. Gizli anahtar gerekmez.
- Kod değişince uygulamayı **Reboot** et; bağımlılık değişikliği için gerekirse "Clear cache" ile yeniden kurdur.

## Bilinen sınırlar (doğrulanmadı)

- Community Cloud'un bellek ve disk sınırları kesin değildir ve bu dosyanın yazıldığı sırada bulutta **denenmedi**. İlk açılışta yaklaşık 700 MB veri ve yaklaşık 2,6 GB model indirilir; uygulama uyku modundan çıkınca ya da yeniden dağıtımda disk sıfırlanır ve kurulum yinelenir (indirme süresi: onlarca dakika olabilir).
- Aramada FashionCLIP, CLIP ve SegFormer ayrı alt süreçlerde sırayla yüklenir; bellek sınırı aşılırsa uygulama yeniden başlatılabilir. Böyle olursa `GIYBUL_SEARCH_MODEL` ya da model sayısı gibi küçültme seçenekleri değerlendirilmelidir.
- Veri setlerinin yeniden dağıtım izinleri doğrulanmamıştır; herkese açık bir uygulamada DeepFashion/UT Zappos50K görsellerini göstermek bu koşullara tabidir (bkz. `KURULUM.md`).
- Windows ve bulut ortamı doğrudan test edilmedi; yerel simülasyon (`GIYBUL_AUTO_SETUP=1`, boş klasörden başlangıç) sonuçları `context/kararlar.md` içindedir.
