# Kurallar ve Sınırlar

Bu dosya GiyBul projesinde her zaman dikkate alınması gereken kalıcı kuralları, sınırları ve yasakları içerir. Kuralların hangi tarihte ve neden değiştiği `kararlar.md` dosyasındadır.

## Çalışma düzeni: Git dalları ve worktree

- Çalışma **Git dalları ve worktree'lerle** yürütülür. Eski "her önemli geliştirme için yeni Masaüstü sürüm klasörü" düzeni (GiyBul-Version2 … Version8) bırakıldı; eski sürümler `gelistirme-gecmisi.md` içinde tarihsel kayıttır.
- Ana çalışma klasörü `FindSimilar` deposudur; ortak veri (`data/`) bu klasörde durur. Yeni arayüz `arayuz-b` dalında, ayrı worktree'de (`FindSimilar-arayuz`) geliştirilir ve veriyi `GIYBUL_SHARED_ROOT` ile ana klasörden okur. Eski arayüz yerel `demo-hazirlik` dalındadır.
- Önemli bir geliştirmeden önce kapsamı kullanıcıya bildir ve onay al. Her değişikliği küçük ve doğrulanabilir adımlarla yap; mevcut kıyafet ve ayakkabı sorgularının çalıştığını kontrol et.
- Kod değişikliklerini, testleri, hata düzeltmelerini ve bağlam güncellemelerini ajan yürütür. Kullanıcıdan manuel kod değişikliği isteme.
- Windows geliştirmesinde `.venv_windows` yorumlayıcısı, Mac'te `.venv` (Python 3.11) kullanılır. Tüm görseller tek seferde RAM'e yüklenmemelidir.

## GitHub ve paylaşım kuralları

- Ortak depo herkese açık (public) olduğu için **GitHub'a yüklenen her dosya yayımlanmış sayılır.**
- **Kullanıcı onayı olmadan** commit, push, merge, dal silme veya depo ayarı değişikliği yapma.
- **`main` dalına** izinsiz merge etme; **force push** kullanma. Push öncesinde uzak dalın durumunu kontrol et; çakışma varsa kullanıcıya bildir.
- Eylül ile ortak çalışılan `main` dalındaki geçmiş korunur; onun commit'lerini silme veya yeniden yazma.
- **Depoya gönderilmez:** `data/`, veri setleri ve görselleri (DeepFashion, UT Zappos50K dahil), embedding ve FAISS dosyaları (`*.faiss`, `*.npy`, `*.npz`), model ağırlıkları ve önbellekleri, sanal ortamlar, kullanıcı yüklemeleri ve kişisel fotoğraflar, geçici dosyalar, yerel arşiv (`arsiv-yerel/`).
- **Lisansı doğrulanmamış görseller ve kişisel fotoğraflar public depoya gönderilmez.** UT Zappos50K akademik, ticari olmayan kullanım koşuluna, DeepFashion/Marqo veri seti kendi koşullarına tabidir; yeniden dağıtım izni **henüz doğrulanmamıştır**. Bu veri setlerinden türetilen görseller (ürün kartı örnekleri, ana sayfa karoları, `eval/` altındaki sonuç görselleri dahil) izin doğrulanmadan yayımlanmaz.
- **Veri indirme bağlantısı yayımlanmaz.** `giybul-data.zip` için Google Drive bağlantısı veya dosya kimliği depoya, README'ye ve `context/` dosyalarına yazılmaz; `download_data.py` kimliği `GIYBUL_DRIVE_FILE_ID` ortam değişkeninden ya da `--file-id` seçeneğinden alır. Yeniden dağıtım izni doğrulanana kadar ZIP herkese açık paylaşılmaz. Veri GitHub'a yüklenmez: tek kurulum yöntemi `giybul-data.zip` tam arşividir (görseller, indeks, katalog, tablolar); orijinal kaynaklardan görsel kurulumu (`download_data.py --images`) isteğe bağlıdır. Ayrı bir indeks paketi kullanılmaz.
- Üçüncü taraf görseller (ör. Pexels) için kaynak ve lisans, görselin yanındaki kaynak dosyasında kayıtlı olmalıdır; doğrulanamayan lisans "doğrulandı" diye yazılmaz.
- Dışarıya açılan geçici paylaşım bağlantıları (ör. tünel) yalnızca kullanıcının isteğiyle açılır ve kapatılır; bağlantıyı bilen herkes uygulamayı kullanabilir, yüklenen fotoğraflar yerel `data/queries/` altına yazılır.

## Veri ve model koruması

- Doğrulanmış katalog: 52.591 giyim + 50.024 ayakkabı = **102.615 kayıt**; bunların 3'ünün dosyası yoktur, indekste **102.612** görsel vardır. Görsel yolları, katalog satırları ve FAISS indeks sırası tutarlı tutulmalıdır.
- Veri setlerini, embedding dosyalarını, FAISS indekslerini, kataloğu ve model ağırlıklarını **kullanıcı onayı olmadan silme, taşıma, yeniden adlandırma veya üzerine yazma.** Gereksiz yere yeniden üretme. Ortak veriyi salt okunur kullan.
- Korunacak dosyalar: `data/images/`, `data/shoes/`, `data/embeddings/fashionclip/` (ana indeks), `data/embeddings/full/` (103 CLIP parçası), `full_index.faiss`, `full_catalog.csv`, `data/embeddings/siglip2/`, `data/embeddings/marqo_fashionsiglip/` ve `data/*_fc.npz` tabloları. Her model yalnız kendi indeksi ve kataloğuyla kullanılır.
- `giybul-data.zip` (yerel kopya ve Drive yedeği) ile eski `giybul-index.zip` (`Projeler/dagitim-zip/`; artık kullanılmaz ama silinmez) ve orijinal yerel veri kullanıcı onayı olmadan silinmez, değiştirilmez, yeniden üretilmez veya yeniden yüklenmez. `download_data.py` var olan dosyaların üzerine yazmaz (`--force` hariç).
- Katalog tabloları yeniden üretilebilir (yeni embedding gerekmez) ama gereksiz yere yeniden üretilmez.
- Yeni model veya embedding oluşturma: kullanıcı isteği ve onayı olmadan yapılmaz. Algoritma geliştirme aşaması kapatılmıştır; yeni deney, model veya optimizasyon başlatılmaz.

## Arama ve mimari kuralları

- Kapsam giyim ve ayakkabıdır. Çanta kategorisi eklenmez; **kategori seçme/filtresi geliştirilmez**. Kapsam dışı sorgu doğrulaması kategori filtresi değildir. Kullanıcıya ürün türü veya renk seçtirilmez.
- Sorgu kodlama (PyTorch), FAISS araması ve görselleştirme **ayrı Python süreçlerinde** çalışır (`app.py` ve `src/run_search.py`); PyTorch/CLIP ve FAISS'i tek süreçte birleştirip `segmentation fault` hatasını yeniden tetikleme. torch içermeyen modüllere (`src/kind_table.py`, `src/attributes.py`, `src/features.py`, `src/spell_fix.py`) torch import etme.
- Ana arama modeli FashionCLIP'tir (`src/model_config.py`); kapsam doğrulaması ve ürün türü tahmini CLIP'te kalır. `GIYBUL_SEARCH_MODEL=clip` eski sisteme döner.
- Çalışan arama kodlarını gerekçesiz baştan yazma; değişiklik öncesi mevcut kodu incele.
- Benzerlik skorunu, deneysel ağırlıkları ve eşikleri doğruluk oranı olarak sunma. Geçerli görseli düşük ham model, renk veya hibrit skoru nedeniyle reddetme; ham skor uyarı eşiği deneyseldir (FashionCLIP 0,60, CLIP ayarında 0,65). Zero-Shot kapsam güveni 0,70 deneysel değerdir.
- Kullanıcı arayüzü isteklerinde arama algoritmalarına, segmentasyona ve sonuç mantığına dokunma; tıklayarak ürün seçme mekanizmasına yeni değişiklik yapma.
- Aynı ürünün farklı açılarının sonuçları doldurmasını önleyen ürün bazlı tekrar kontrolü ileride değerlendirilebilir (yapılmadı).

## Teknik dürüstlük

- Tamamlanmamış veya doğrulanmamış özellikleri tamamlanmış gösterme. Renk ve hibrit arama iyileştirmelerini tamamen çözülmüş problem gibi anlatma; bilinen sınırlar `proje-ozeti.md` içindedir.
- Test durumunu yalnızca gerçekten çalıştırılan testlere dayanarak bildir. Windows'ta doğrulanmayan adımları test edilmiş gibi sunma.
- Model karşılaştırmalarında FashionCLIP'i her ölçümde en iyi modelmiş gibi gösterme.
- Deney sonuçlarını değiştirme, yeni ölçüm uydurma; yalnız mevcut raporlardaki sayıları ve koşulları kullan.

## Süre ve ortam

- **Son teslim: 22 Aralık 2026.**
- Geliştirme ortamları: Apple M2, 16 GB RAM, Python 3.11 `.venv`; Windows 11, Python 3.12.0 `.venv_windows`.
- Testler dosya dosya çalıştırılır (bkz. `README.md`); tek süreçte `unittest discover` OpenMP çakışması yüzünden çöker.

## Kullanıcı onayı gerektiren işlemler

- Orijinal verileri veya hazırlanmış indeks/embedding dosyalarını silmek, yeniden üretmek, yayımlamak ya da büyük çaplı yeniden düzenlemek.
- Commit, push, merge, dal oluşturma/silme, dışarıya paylaşım (tünel, bağlantı) açma veya kapatma.
- Proje kapsamını veya çalışan arama mimarisini kökten değiştirmek.
- Bağlam dosyalarının amacını değiştirmek, silmek veya yeniden adlandırmak (harita güncellemesiyle birlikte).
