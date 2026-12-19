# FashionCLIP ve Marqo-FashionSigLIP: tam katalog karşılaştırması

> **Yayım notu:** Bu raporda anılan örnek ve deney görselleri (veri seti ürün fotoğraflarından ve gerçek fotoğraflardan türedikleri için) lisans ve gizlilik nedeniyle bu depoda yayımlanmamıştır; görsellere yapılan bağlantılar kaldırıldı. Raporun sayıları ve açıklamaları değişmemiştir.

Ölçüm tarihi: 16–17 Aralık 2026 · GiyBul · Apple M2 MacBook

## Özet

- **Aynı ürünü bulmada Marqo daha iyi.** Uygulamanın sıralamasıyla giyimde ilk 10'da bulma 0,613'ten 0,707'ye, ayakkabıda aynı modeli bulma 0,443'ten 0,520'ye çıktı.
- **Metin ve görsel + metin aramalarında uygulama sıralamasıyla anlamlı bir üstünlük yok.**
- **DeepFashion dışı 36 gerçek fotoğraf parçasında Marqo daha iyi çıkmadı;** ürün türü uyumunda geride (0,431 / 0,519).
- **Marqo daha pahalı:** sorgu kodlama süreci yaklaşık 3 kat bellek ve 2 kat süre istiyor, indeks 1,5 kat büyük.

## Koşullar

- Katalog: iki modelde de aynı 102.612 görsel, aynı satır sırası, ayrı `IndexFlatIP` indeksleri (FashionCLIP 512, Marqo 768 boyut).
- Aynı sorgular ve aynı sıralama kodu. Marqo'ya, FashionCLIP'e giden İngilizce metnin aynısı verildi.
- **Ham:** modelin vektör sıralaması. **Uygulama:** mevcut algoritma (görsel: ilk 100 aday + renk, şekil, doku sıralaması + arka/yan görünüm filtresi; metin ve görsel + metin: `rank_query`, 70 renk adayı).
- **Benzerlik:** sorgu ile sonuç arasındaki CLIP kosinüsü.
- `*`: iki model arasındaki farkın %95 eşleştirilmiş bootstrap aralığı sıfırı içermiyor. Değerler 0–1 arası oranlardır, genel doğruluk oranı değildir.

## 1. Görselden arama

### Giyim: aynı ürünün başka fotoğrafı (300 sorgu)

| Ölçüt | Ham FC | Ham Marqo | Uygulama FC | Uygulama Marqo |
|---|---|---|---|---|
| İlk sonuç doğru | 0,507 | 0,637* | 0,370 | 0,423* |
| İlk 10'da doğru | 0,823 | 0,907* | 0,613 | 0,707* |
| MRR (doğru sonucun sırası) | 0,605 | 0,735* | 0,447 | 0,515* |
| İlk 10'da doğru, yalnız ön görünüm | 0,570 | 0,663* | 0,613 | 0,707* |
| Ürün türü | 0,714 | 0,781* | 0,634 | 0,693* |
| Renk (katalog etiketi) | 0,556 | 0,627* | 0,467 | 0,507* |
| Renk (piksel paleti) | 0,628 | 0,635* | 0,727 | 0,726 |
| Benzerlik | 0,900 | 0,892* | 0,891 | 0,884* |

### Ayakkabı: aynı modelin başka rengi (300 sorgu)

Ürün eşleşmesi dosya adındaki ürün numarasından alındı (`<ürün>.<renk>.jpg`). Doğru sonuç bilerek **başka renktedir**.

| Ölçüt | Ham FC | Ham Marqo | Uygulama FC | Uygulama Marqo |
|---|---|---|---|---|
| İlk sonuç doğru | 0,353 | 0,420* | 0,193 | 0,203 |
| İlk 10'da doğru | 0,703 | 0,820* | 0,443 | 0,520* |
| MRR | 0,458 | 0,557* | 0,257 | 0,294* |
| Ürün türü | 0,897 | 0,910* | 0,877 | 0,887* |
| Renk (piksel paleti) | 0,639 | 0,620* | 0,752 | 0,742* |
| Benzerlik | 0,941 | 0,936* | 0,940 | 0,937* |

Uygulama sıralaması bu testte iki modelde de başarıyı düşürüyor. Bu beklenen bir sonuçtur: sıralama benzer rengi öne alır, test ise başka renkteki eşi arar.

## 2. Yalnız metin (96 sorgu)

| Ölçüt | Ham FC | Ham Marqo | Uygulama FC | Uygulama Marqo |
|---|---|---|---|---|
| Ürün türü | 0,810 | 0,819 | 0,969 | 0,969 |
| Renk (katalog etiketi) | 0,179 | 0,177 | 0,676 | 0,676 |
| Renk (piksel) | 0,611 | 0,626 | 0,695 | 0,686 |

## 3. Görsel + metin (renk değiştirme)

"Ham" burada görsel ve metin vektörlerinin eşit ağırlıkla karıştırılmasıdır. Sıra: FashionCLIP / Marqo.

| Küme | Ölçüt | Ham | Uygulama, otomatik | Uygulama, %50 |
|---|---|---|---|---|
| Kıyafet (71) | Ürün türü | 0,677 / 0,777* | 0,621 / 0,625 | 0,623 / 0,631 |
| Kıyafet | Renk (etiket) | 0,103 / 0,086 | 0,407 / 0,418 | 0,407 / 0,415 |
| Kıyafet | Benzerlik | 0,885 / 0,888 | 0,872 / 0,868* | 0,856 / 0,855 |
| Ayakkabı (60) | Ürün türü | 0,825 / 0,855 | 0,748 / 0,745 | 0,720 / 0,720 |
| Ayakkabı | Ana renk | 0,363 / 0,265* | 0,410 / 0,423 | 0,780 / 0,743 |
| Ayakkabı | Benzerlik | 0,925 / 0,928* | 0,925 / 0,918* | 0,898 / 0,896 |

## 4. DeepFashion dışı gerçek fotoğraflar

21 kaynak fotoğraftan kesilmiş 36 ürün parçası (34'ü birbirinden farklı). Doğru ürün bilinmediği için yalnız tür, renk ve benzerlik ölçüldü.

| Ölçüt | Ham FC | Ham Marqo | Uygulama FC | Uygulama Marqo |
|---|---|---|---|---|
| Ürün türü | 0,558 | 0,497 | 0,519 | 0,431* |
| Renk (piksel paleti) | 0,569 | 0,562 | 0,698 | 0,707 |
| Benzerlik | 0,774 | 0,756* | 0,761 | 0,745* |

Görsel inceleme (`real_sheet.png`, her üç parçadan biri): çoğu örnekte iki model yakın. Marqo bir gömleğe kazak ve tişört getirdi; ince, uzun bir çizme parçasında ise FashionCLIP'ten açıkça iyiydi. Bazı kesimler bozuk olduğu için bu küme küçük bir doğrulamadır.

## 5. Maliyet

Beş tekrarın ortancası, her ölçüm ayrı süreçte, CPU üzerinde. İki seçenekte de aynı olan CLIP kapsam doğrulaması dahil değildir.

| Ölçüt | FashionCLIP | Marqo |
|---|---|---|
| İndeks dosyası | 210 MB | 315 MB |
| Sorgu kodlama süreci (model yükleme dahil) | 2,8 sn | 5,8 sn |
| Sorgu kodlama tepe belleği | 0,38 GB | 1,21 GB |
| Arama süreci tepe belleği | 0,34 GB | 0,44 GB |
| Tek FAISS araması | 4,4 ms | 6,5 ms |

Kalan 81.820 görselin Marqo ile vektörlenmesi 23 dakika sürdü (MPS; 20.792 vektör alt katalogdan yeniden kullanıldı).

## Sınırlar

- DeepFashion In-Shop, Marqo'nun kendi değerlendirme kümelerindendir. Eğitimde görülüp görülmediği doğrulanmadı.
- "Benzerlik" hakemi CLIP, FashionCLIP ile aynı model ailesindendir; bu ölçüt FashionCLIP'i kayırabilir.
- Renk (piksel) ölçütleri uygulamanın kullandığı renk yöntemine dayanır.
- Sıralama ağırlıkları FashionCLIP ve CLIP puan aralıklarıyla geliştirildi; Marqo için ayrıca ayarlanmadı.
- Metin ve görsel + metin sorguları az sayıda ve yalnız renk/tür odaklıdır.

## Tekrar çalıştırma

`eval/embed_full_marqo.py` → `eval/build_marqo_index.py` → `eval/prepare_marqo_compare.py` → `eval/compare_fc_marqo.py` → `eval/bench_marqo.py`. Sayılar: `summary.json`, `bench.json`. İndeks: `data/embeddings/marqo_fashionsiglip/`. Ek kütüphaneler: `eval/cache/marqo_deps` (`.venv` değiştirilmedi).
