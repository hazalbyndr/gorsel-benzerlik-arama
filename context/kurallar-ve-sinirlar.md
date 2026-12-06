# Kurallar ve Sınırlar

Bu dosya GiyBul projesinde her zaman dikkate alınması gereken kalıcı kuralları, sınırları ve yasakları içerir.

## Zorunlu kurallar

- Projenin kapsamı giyim ve ayakkabı görselleridir. Çanta kategorisi eklenmeyecek; kategori seçme/filtresi özelliği geliştirilmemelidir. Kapsam dışı sorgu doğrulaması kategori filtresi değildir.
- Doğrulanmış katalog: 52.591 giyim + 50.024 ayakkabı = **102.615 görsel**. Görsel yolları ile katalog satırları ve FAISS indeks sırası tutarlı tutulmalıdır.
- Çalışan CLIP + FAISS görsel arama akışı korunmalıdır: `src/run_search.py` sırasıyla `src/encode_query.py`, `src/search_faiss.py`, `src/visualize_results.py` dosyalarını **ayrı Python süreçlerinde** çalıştırır. PyTorch/CLIP ve FAISS'i tek süreçte birleştirip daha önce yaşanan `segmentation fault` hatasını yeniden tetiklemeyin.
- Mevcut 103 CLIP embedding parçasını, `data/embeddings/full_index.faiss` ve `data/embeddings/full_catalog.csv` dosyalarını koruyun; gereksiz özellik çıkarma veya indeks oluşturma işlemi yapmayın.
- Her değişikliği küçük ve doğrulanabilir adımlarla yapın; mevcut kıyafet ve ayakkabı sorgularının çalıştığını kontrol edin.
- Benzerlik skorunu tek başına doğruluk oranı olarak sunmayın; arama kalitesini örnek sorgularla değerlendirin.
- Aynı ürünün farklı açılarının sonuçları doldurmasını önlemek için ürün bazlı tekrar kontrolü ileride değerlendirilebilir.

- Benzerlik eşiğini örnek testlerle belirleyin; deneysel hibrit ağırlıkları ve skorları doğruluk yüzdesi olarak sunmayın. Kapsam dışı görsel ve düşük benzerlik durumlarını ayrı ele alın. Geçerli görseli düşük ham CLIP, renk veya hibrit skor nedeniyle reddetmeyin; 0.65 deneysel ham CLIP uyarı eşiğidir. Zero-Shot güveni 0.70 deneysel değeridir; desteklenmeyen sınıf bu değerin altında kalırsa terminalde kullanıcı onayı istenir.
- Windows geliştirmesinde `.venv_windows` Python yorumlayıcısını kullanın; Mac ortamını ve veri dosyalarını koruyun.

- Görsel, metin ve karma arama akışlarını koruyun. Karma sorguda sabit %35 görsel ve %65 metin ağırlığı kullanılır.
- Sade GiyBul üst bölümünü koruyun. Sorgu görselleri, arama çıktıları, model ve Python önbellekleri ile gizli ayarlar yerelde kalır.

## Yapılmaması gerekenler

- Kullanıcı onayı olmadan orijinal veri setlerini, embedding dosyalarını, FAISS indeksini veya kataloğu silmeyin, taşımayın, yeniden adlandırmayın ya da üzerine yazmayın.
- Çalışan dört Python dosyasını gerekçesiz baştan yazmayın; değişiklik öncesi mevcut kodu inceleyin.
- Ön testleri kapsamlı başarı ölçümü olarak sunmayın. Kullanıcı yönlendirmeden yeni geliştirme aşamasına geçmeyin.
- Kategori seçimi/filtresi veya çanta kategorisini yeni bir kullanıcı kararı olmadan kapsama eklemeyin.

## Bütçe, süre ve kaynak sınırları

- **Son teslim: 22 Aralık 2026.** Türkçe Streamlit arayüzünde üç temel arama modu mevcut. Ayrıntılı doku, şekil ve segmentasyon çalışmaları ana modlardan sonraya bırakılır.
- Geliştirme ortamları: Apple M2, 16 GB RAM, Python 3.11 `.venv`; Windows 11, Python 3.12.0 `.venv_windows`. Tüm görseller tek seferde RAM'e yüklenmemelidir.
- Proje iki kişi tarafından geliştirilecek; kod iş birliği GitHub üzerinden yürütülecektir.
- `data/`, `.venv/`, `.venv_windows/`, embedding dosyaları ve indeksler GitHub'a yüklenmemeli; kurulum/veri hazırlama yönergeleri belgelenmelidir.

## Hukuki, güvenlik ve gizlilik sınırları

- UT Zappos50K veri setinin akademik/ticari olmayan kullanım koşullarına uyulmalı; görseller GitHub'da yeniden yayımlanmadan önce izinler doğrulanmalıdır.
- DeepFashion/Marqo veri setinin kullanım ve yeniden dağıtım koşulları ayrıca doğrulanmalıdır.

## Kullanıcı onayı gerektiren işlemler

- Orijinal verileri veya hazırlanmış indeks/embedding dosyalarını silmek, yeniden üretmek, yayımlamak ya da büyük çaplı yeniden düzenlemek.
- Proje kapsamını veya çalışan arama mimarisini kökten değiştirmek.
