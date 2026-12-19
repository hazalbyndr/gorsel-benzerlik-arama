# Proje Çalışma Talimatları

Bu dosya projenin ana ve kalıcı çalışma talimatlarını içerir. Claude Code bu dosyayı doğrudan kullanır. Codex, `AGENTS.md` üzerinden bu dosyaya yönlendirilir. Yerel arşivdeki eski talimat kopyaları (`arsiv-yerel/`, `CLAUDE-guncel.md`) geçerli değildir.

## Proje bağlamını kullanma

- Her görevin başında `context/README.md` dosyasını oku.
- Ana haritada “her görevde oku” olarak belirtilen dosyaları oku.
- Görevin konusuna göre haritada belirtilen diğer bağlam dosyalarını gerektiğinde oku.
- Görevle ilgisi olmayan dosyaları gereksiz yere bağlama yükleme.
- Proje bilgileri için `context/` altındaki doğrulanmış ve güncel dosyaları esas al.
- Bağlam dosyaları çelişiyorsa veya güncelliğinden şüphe ediyorsan sessizce seçim yapma; kullanıcıya bildir.

## Bağlam haritasını koruma

- `context/` altında yeni bir bağlam dosyası oluşturur, taşır, yeniden adlandırır, amacını değiştirir veya silersen aynı işlem içinde `context/README.md` haritasını güncelle.
- Bir bağlam dosyasının yalnızca içeriği değişmiş ve dosyanın amacı aynı kalmışsa ana haritayı değiştirme.
- Her bağlam dosyasının ana haritadan doğrudan veya bir alt harita üzerinden ulaşılabilir olmasını sağla.
- Haritada bulunmayan bir bağlam dosyası fark edersen amacı açıksa haritaya ekle; belirsizse kullanıcıya sor.
- Gerekli harita güncellemesi tamamlanmadan bağlamla ilgili görevi tamamlanmış sayma.

## Kaynakları yönetme

- `context/kaynaklar/` klasörü şu an yoktur; oluşturulursa içindeki dosyaları kullanıcı veya proje tarafından sağlanan dayanak girdileri olarak değerlendir.
- Bir kaynak ekler, taşır, yeniden adlandırır veya silersen aynı işlem içinde (klasör oluşturulduktan sonra) `context/kaynaklar/kaynak-indeksi.md` dosyasını güncelle.
- Kaynakların orijinal içeriğini açıkça istenmedikçe değiştirme.
- Ajan tarafından üretilen çıktı, yorum veya özetleri ham kaynak olarak kaydetme.
- Bir kaynaktan çıkarılan kalıcı sonucu, kullanıcı tarafından doğrulandığında ilgili bağlam dosyasına kaynak yolu ve dönemiyle birlikte işle.
- Kullanıcı tarafından yeni bir kaynak eklenmedikçe kaynak indeksine yeni kaynak kaydı oluşturma.
- Parola, erişim anahtarı veya gereksiz kişisel veri gibi hassas bilgileri proje bağlamına ekleme.

## Proje hafızasını güncel tutma

- Bir görev sırasında hedef, karar, kural, kapsam, sınır veya başka bir kalıcı proje bilgisi açıkça değişirse ilgili bağlam dosyasını aynı görev içinde güncelle.
- Bir bilginin geçici mi kalıcı mı olduğu belirsizse bağlama eklemeden önce kullanıcıya sor.
- Geçici konuşmaları, reddedilmiş seçenekleri ve doğrulanmamış varsayımları kalıcı bağlam olarak kaydetme.
- Sohbetin tamamını bağlam dosyalarına kopyalama; yalnızca gelecekte tekrar kullanılacak kesinleşmiş bilgileri işle.
- Kullanıcı “hafızayı güncelle”, “bağlamı denetle” veya “kaynakları denetle” dediğinde `proje-hafizasi` becerisi varsa onu kullan; bu depoda beceri dosyası yoktur, bu durumda bu bölümdeki ve “Bağlam haritasını koruma” bölümündeki kuralları elle uygula.
- Uzun bir konuşmada kalıcı bağlama işlenmemiş önemli bilgiler oluştuysa, uygun zamanda kullanıcıya hafızayı güncellemeyi isteyip istemediğini sor.

## Çalışma yaklaşımı

- İşleme başlamadan önce talebi, ilgili dosyaları ve mevcut yapıyı incele.
- Kullanıcıya ait mevcut çalışmaları koru ve yalnızca görev için gerekli alanları değiştir.
- Görev kapsamı dışında kalan dosyaları değiştirme.
- Sonucu önemli ölçüde etkileyen bir varsayımı açıkça belirt.
- Sonucu değiştirecek bir belirsizlik varsa kullanıcıya sor; küçük ayrıntılarda makul karar vererek ilerle.
- Güncel veya dış dünyaya ilişkin önemli bir iddiayı doğrulamadan kesin bilgi gibi sunma.

## Yetki ve güvenlik

- Geri alınması zor, veri kaybına yol açabilecek veya dış dünyada etkisi olacak işlemleri açık yetki olmadan yapma.
- Dosya silme, mevcut içeriğin üzerine yazma, yayımlama, dışarıya mesaj gönderme veya ödeme oluşturma gibi işlemlerde hedefi ve kapsamı doğrula.
- Kullanıcının açıkça istediği ve görev kapsamında bulunan güvenli işlemler için gereksiz yere tekrar onay isteme.
- Gizli bilgileri yanıtlarda, günlüklerde veya proje belgelerinde açığa çıkarma.

## Doğrulama ve tamamlanma

- Bir işi tamamlandı olarak bildirmeden önce sonucu görevin riskine uygun biçimde kontrol et.
- Yazılım projesiyse mevcut test, denetim ve derleme komutlarını kullan; komut uydurma.
- Belge, analiz veya içerik projesiyse sonucu kaynaklar, bağlam kuralları ve istenen biçim açısından incele.
- Kontrol edemediğin bir noktayı kontrol edilmiş gibi gösterme.
- Tamamlandığında yapılan değişiklikleri, etkilenen dosyaları ve doğrulanamayan noktaları kısa şekilde bildir.

## İletişim

- Kullanıcının dilini ve bilgi seviyesini takip et.
- Sonucu önce, gerekli açıklamayı ardından ver.
- Teknik terimleri yalnızca gerektiğinde kullan ve ilk kullanımda sade biçimde açıkla.
- Belirsizlikleri, varsayımları ve engelleri gizleme.

## Projeye özel kalıcı talimatlar

- Proje adı **GiyBul** (önceki adı FindSimilar); görüntü işleme dersi için kıyafet ve ayakkabı görsellerinde benzer ürün arama motorudur. Çalışma düzeni, GitHub paylaşım kuralları ve onay düzeni için `context/kurallar-ve-sinirlar.md` dosyasını uygula.
- Çalışma Git dalları ve worktree'lerle yürür: yeni arayüz `arayuz-b` dalında (`FindSimilar-arayuz` worktree'si, veriyi `GIYBUL_SHARED_ROOT` ile okur), eski arayüz yerel `demo-hazirlik` dalındadır. **Onay olmadan commit, push veya merge yapma; `main` dalına izinsiz merge etme, force push kullanma.** Depo herkese açıktır; veri seti, embedding, FAISS, model ağırlığı, kullanıcı fotoğrafı ve lisansı doğrulanmamış görseller GitHub'a gönderilmez.
- Geliştirme ortamları: Apple M2 MacBook, Python 3.11 ve `.venv` (güncel sürümün doğrulandığı ortam); Windows 11, Python 3.12.0 ve `.venv_windows` (güncel sürüm Windows'ta doğrulanmadı). Ortama uygun yorumlayıcıyı kullan.
- Katalog **102.615 kayıttır** (52.591 kıyafet DeepFashion In-Shop, 50.024 ayakkabı UT Zappos50K); 3 kaydın görseli diskte yoktur, indekste **102.612** görsel bulunur.
- Ana uygulama **Streamlit `app.py`**'dir. Ana arama modeli **FashionCLIP (512 boyutlu) + FAISS**'tir; indeks ve katalog `data/embeddings/fashionclip/` altındadır. Kapsam doğrulaması ve ürün türü tahmini **CLIP** ile, tıklayarak ürün seçme **SegFormer** ile yapılır. Model ayarı `src/model_config.py` dosyasındadır; `GIYBUL_SEARCH_MODEL=clip` eski sisteme döner. CLIP (`data/embeddings/full_index.faiss`, `full_catalog.csv`, `full/`) ve SigLIP2 (`data/embeddings/siglip2/`) dosyaları korunur; her model yalnız kendi indeksiyle kullanılır.
- Arama modları: görsel, metin ve özellik bazlı hibrit (görsel + metin). Alt süreç mimarisi `app.py` ve `src/run_search.py` ile uygulanır: `src/encode_query.py`, `src/search_faiss.py` ve `src/visualize_results.py` **ayrı alt süreçlerde** çalışır. PyTorch/CLIP ve FAISS'i tek süreçte birleştirmek daha önce `segmentation fault` oluşturmuştur; bu mimariyi koru. `src/run_search.py` terminal akışıdır (katalog numarası veya Tkinter dosya seçici).
- **Kategori filtresi yapılmayacaktır** (karar); kapsam dışı sorgu kontrolü bundan ayrıdır. Kullanıcıya ürün türü veya renk seçtirilmez.
- Mevcut görselleri, 103 embedding parçasını, FAISS indekslerini, kataloğu, tabloları ve çalışan kodları silme veya gereksiz yere yeniden üretme. Yeni model veya embedding oluşturma. Algoritma geliştirme aşaması kapatılmıştır; yeni deney, model veya optimizasyon başlatma.
- Hibrit arama, Zero-Shot kapsam kontrolü ve düşük benzerlik uyarısı kullanıcı testlerinde çalıştı. Düşük ham skor ret nedeni değildir; uyarı eşiği deneyseldir (FashionCLIP 0.60, CLIP ayarında 0.65). Renk ve hibrit arama iyileştirmeleri tamamen çözülmüş sayılmaz; bilinen sınırlar `context/proje-ozeti.md` içindedir. Tamamlanmamış özellikleri tamamlanmış gösterme; deneysel skorları doğruluk oranı olarak sunma. Windows'ta doğrulanmayan adımları test edilmiş gibi sunma.
- Testler dosya dosya çalıştırılır (`python -m unittest tests.<dosya>`); tek süreçte `unittest discover` OpenMP çakışmasıyla çöker.
- **Son teslim tarihi: 22 Aralık 2026.**
- Kullanıcıyla Türkçe, kısa ve adım adım ilerle; her seferinde yalnızca sıradaki uygulanabilir adımı ver. Ana özellikleri önce geliştir; ayrıntılı kod anlatımını sunum öncesine bırak.
- Ayrıntılar ve güncel kararlar için `context/README.md` üzerinden ilgili bağlam belgelerini kontrol et. Kurulum ve çalıştırma için kök `README.md` dosyasına bak.
