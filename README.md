# GiyBul Version8

Giyim ve ayakkabı kataloğunda görselle, Türkçe metinle veya ikisini birleştirerek arama yapar.

## Çalıştırma

Python 3.12 ile bir sanal ortam oluştur ve requirements.txt içindeki paketleri kur. Mevcut çalışan Python ortamını da kullanabilirsin. PowerShell örneği:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:GIYBUL_SHARED_ROOT = (Resolve-Path '..\FindSimilar').Path
& .\.venv\Scripts\python.exe -m streamlit run app.py
```

Ortak veri farklı bir yerdeyse GIYBUL_SHARED_ROOT değişkenine data klasörünü içeren proje kökünü ver. Katalog ve FAISS indeksi data/embeddings dizininden, katalog görselleri ortak proje köküne göre okunur. GitHub deposu kaynak kodu ve proje bağlamını içerir. Veri seti ve embedding dosyaları yerel ortak konumda tutulur. CLIP ve çeviri modellerinin yerel önbelleği yoksa ilk kullanımda model erişimi gerekir. Web aramasının geçici dosyaları sorguya özel bir dizindedir.

## Segmentasyon ve renk

Görselle aramada renk paleti, ürün maskesinin güvenilir olduğu alanlardan çıkarılır. Katalogdaki düz arka planlar kenar renklerinden ayrılır. Diğer sahnelerde GrabCut denenir. Maskenin merkezinde yeterli ürün alanı varsa renk hesabı merkeze odaklanır. Belirsiz maskelerde önceki merkez kırpımı kullanılır. Model üzerinde birden çok giysi ve düşük ürün/arka plan kontrastı maske kalitesini sınırlayabilir.

```powershell
& .\.venv\Scripts\python.exe tests/test_product_segmentation.py -v
```


## Görsel aramada benzerlik

**Görselle Ara** modunda FAISS adayları CLIP, renk, doku ve şekil skorlarıyla yeniden sıralanır. Sonuç kartındaki **Benzerlik detayları**, hesaplanabilen bileşenleri gösterir. Segmentasyon doku veya şekil için yeterli ürün alanı bulamazsa ilgili ağırlık CLIP ve renk taban skoruna döner. Büyük veri ve embedding dosyalarına ortak konumdan erişilir.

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
