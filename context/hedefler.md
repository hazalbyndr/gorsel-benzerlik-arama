# Hedefler

Bu dosya GiyBul'un aktif hedeflerini, önceliklerini ve başarı ölçütlerini içerir. Güncel durum `proje-ozeti.md`, kurallar `kurallar-ve-sinirlar.md`, geçmiş `gelistirme-gecmisi.md` dosyasındadır.

**Son teslim tarihi: 22 Aralık 2026.** Algoritma geliştirme aşaması kapatıldı; kalan işler teslim hazırlığıdır.

## Aktif hedefler (teslime kadar)

1. Çalışan görsel, metin ve görsel + metin aramasını bozmadan korumak; eski CLIP sistemine dönüş ayarını (`GIYBUL_SEARCH_MODEL=clip`) çalışır tutmak.
2. Güncel arayüzü (`arayuz-b`) ortak depoya güvenli biçimde göndermek: lisansı doğrulanmamış görseller, veri ve kişisel fotoğraf olmadan, `main` dalına izinsiz merge etmeden (bkz. `kurallar-ve-sinirlar.md`).
3. Belgeleri (README ve `context/`) güncel kodla tutarlı tutmak.
4. Eylül'ün Windows ortamında güncel sürümün kurulup çalıştırılmasını sağlamak ve sonucu doğrulanmış olarak belgelemek (şu an doğrulanmadı).
5. Genel testleri, raporu ve sunumu hazırlamak; ayrıntılı kod anlatımını sunum öncesine bırakmak.
6. Kapsam dahilindeki sorgularda en yakın en fazla 10 sonucu ürün görseli, kategori ve benzerlik skoruyla göstermek; ürün adını yalnızca katalogda güvenilir biçimde varsa sunmak.
7. Kapsam dışı görselleri ve düşük benzerlikli geçerli sorguları ayrı ele almak; düşük benzerlikte sonuçları uyarıyla göstermeyi korumak.

## Yapılmayacaklar

- Kategori seçimi veya kategori filtresi eklemek; çanta kategorisi (bkz. `kararlar.md`).
- Yeni model, embedding veya deney başlatmak.

## Bilinen açık konular (çözülmedi)

- Yan dönük telefon fotoğrafları: yüklenen sorgu görselinde EXIF yönü uygulanmıyor. 17 Aralık 2026'da kullanıcı kararıyla demo sonrasına bırakıldı.
- Renk, hibrit arama, ürün türü tahmini ve tıklayarak seçmedeki sınırlar `proje-ozeti.md` "Bilinen sınırlar" bölümündedir.
- Aynı ürünün farklı açılarının sonuçlarda tekrarlanması (ürün bazlı tekrar kontrolü yok).
- Veri dağıtımı: görseller orijinal kaynaklardan (`--images`), indeks paketi `giybul-index.zip` Drive'dan (`--index`; paket henüz Drive'a yüklenmedi, betikte kimlik boş, `--from-zip` ile yerel ZIP kurulur). Arşivin herkese açık barındırılacağı yer belirsiz; Drive kimliği yalnızca indeks paketi için yazılacak; izin doğrulaması açık iş:  DeepFashion/UT Zappos50K yeniden dağıtım izni doğrulanmalı (bkz. `kararlar.md`, 23 Aralık 2026). `download_data.py` Windows'ta doğrulanmadı.
- Görsel lisansları: DeepFashion/UT Zappos50K yeniden dağıtım izni doğrulanmadı; Pexels görsellerinin fotoğrafçı bilgisi sayfadan doğrulanmadı.

## Başarı ölçütleri

- Giyim ve ayakkabı görsellerinde çalışan mevcut aramanın bozulmaması.
- Kullanıcının yüklediği görselle tüm katalogda arama yapabilmesi.
- Kapsam dışı görselde uyarı; düşük benzerlikte uyarıyla en yakın sonuçları göstermek; en fazla 10 ürünü sıralamak.
- Metin ve birleşik sorguların aynı katalogda sonuç üretebilmesi.
- Mevcut indeksin ve önceden çıkarılmış özelliklerin gereksiz yere yeniden oluşturulmaması.
- Deneysel skorların doğruluk oranı olarak sunulmaması.

## Geliştirme ortamı

- Mac: Apple M2, 16 GB RAM, Python 3.11 ve `.venv`.
- Windows: Windows 11, Python 3.12.0, `.venv_windows` (FashionCLIP'li güncel sürüm doğrulanmadı).

## Tamamlanan veya geçerliliğini yitiren hedefler

- 2026-11-21: Başlangıçtaki 10.000–30.000 görsel hedefi genişletildi; toplam 102.615 kayıt kataloglandı ve indekslendi. Çanta kategorisi ve kategori seçimi hedefleri iptal edildi.
- 2026-11-21: Veri seti doğrulama, CLIP özellik çıkarma, FAISS indeksleme ve terminal tabanlı görsel arama tamamlandı.
- 2026-11-25/26: Windows kurulumu, harici görsel seçimi, renk analizi prototipi; hibrit arama, kapsam dışı kontrol ve düşük benzerlik uyarısı kullanıcı testinde doğrulandı.
- 2026-12-10: Segmentasyon, renk, doku, şekil, dört sinyalli sıralama ve akıllı karma arama (Version5–Version8) uygulandı (bkz. `gelistirme-gecmisi.md`).
- 2026-12-16/17: FashionCLIP ana model oldu; dört modelin karşılaştırması tamamlandı ve model araştırması kapatıldı.
- 2026-12-17/18: Renk puanlaması, renk filtresi, tıklayarak seçmede renk uyumu, otomatik ürün türü, tür kapısı ve özellik kapısı (sınırlarıyla) tamamlandı; ayakkabı renk etiketi ve hibrit renk uyumu sorunları kısmen giderildi, tam çözülmedi.
- 2026-12-19: Yeni arayüz, yazım düzeltme ve özellik bazlı hibrit sorgu tamamlandı (`arayuz-b`).
- Streamlit web arayüzü ve metin / görsel + metin modları tamamlandı.

## İki kişilik geliştirme düzeni

- Kod GitHub üzerinden paylaşılır; çalışma düzeni `kurallar-ve-sinirlar.md` dosyasındadır.
- Bağlam ve kararlar depodaki `context/` belgelerinde tutulur.
- Ayrıntılı kod öğrenimi sunum öncesine ertelendi.
