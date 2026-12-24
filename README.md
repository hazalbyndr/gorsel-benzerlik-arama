# GiyBul | Yapay Zekâ Destekli Görsel Benzerlik Arama Motoru

[![Live Demo](https://img.shields.io/badge/Live_Demo-GiyBul-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://giybul.streamlit.app/)

GiyBul, moda ürünlerinin görsel ve metinsel özelliklerine göre benzer ürünleri bulmayı sağlayan yapay zekâ destekli bir arama motorudur.

Kullanıcılar bir ürün fotoğrafı yükleyerek, aradıkları ürünü metinle tarif ederek veya görsel ve metni birlikte kullanarak 102.612 görselden oluşan katalogda arama yapabilir.

Proje, giyim ve ayakkabı kategorilerine odaklanarak kullanıcıların aradıkları ürünlere daha hızlı ve kolay ulaşmasını amaçlar.

## Projenin Amacı

Geleneksel ürün aramalarında kullanıcıların aradıkları ürünü doğru kelimelerle ifade etmeleri her zaman mümkün değildir. GiyBul, görsel ve metinsel arama yöntemlerini bir araya getirerek bu problemi çözmeyi amaçlar.

## Temel Özellikler

- **Görsel Arama:** Yüklenen fotoğrafa benzer moda ürünlerini bulur.
- **Metin Arama:** Türkçe ürün açıklamalarına göre arama yapar.
- **Hibrit Arama:** Görsel ve metni birlikte değerlendirerek kullanıcının istediği özellik değişikliklerine uygun ürünler bulur.
- **Akıllı Ürün Seçimi:** Kombin fotoğraflarındaki ürünlerin ayrı ayrı seçilerek aranmasını sağlar.
- **Özellik Bazlı Arama:** Renk, desen, ürün türü, kol uzunluğu ve desteklenen diğer ürün özelliklerini değerlendirir.
- **Benzerlik Analizi:** Arama sonuçlarının benzerlik skorlarını ve detaylarını gösterir.
- **Çevrim Dışı Çalışma:** Gerekli model ve veri dosyaları yerelde bulunduğunda internet bağlantısı olmadan çalışabilir.

## Kullanılan Teknolojiler

| Teknoloji   | Kullanım Amacı                         |
| ----------- | -------------------------------------- |
| Python      | Uygulama geliştirme                    |
| FashionCLIP | Görsel ve metinsel özellik çıkarımı    |
| CLIP        | Görsel doğrulama ve ürün türü tahmini  |
| FAISS       | Hızlı vektörel benzerlik araması       |
| SegFormer   | Görüntü segmentasyonu                  |
| PyTorch     | Yapay zekâ modellerinin çalıştırılması |
| Streamlit   | Web arayüzü                            |
| OpenCV      | Görüntü işleme ve renk analizi         |
| MarianMT    | Türkçe–İngilizce metin çevirisi        |

## Sistem Nasıl Çalışır?

1. Kullanıcı görsel, metin veya her ikisini kullanarak bir sorgu oluşturur.
2. Sorgu, yapay zekâ modeli tarafından sayısal bir vektöre dönüştürülür.
3. FAISS, katalogdaki ürün vektörleri arasından benzer ürünleri bulur.
4. Sonuçlar ürün özellikleri ve benzerlik ölçütlerine göre yeniden sıralanır.
5. En uygun ürünler kullanıcıya sunulur.

## Model Karşılaştırması

Proje geliştirilirken dört farklı yapay zekâ modeli karşılaştırılmıştır.

| Model               | Giyim Hit\@10\* | Gerçek Fotoğraf Tür Uyumu | İndeks Boyutu |
| ------------------- | --------------: | ------------------------: | ------------: |
| CLIP                |           %45,0 |                     %33,2 |        210 MB |
| FashionCLIP         |           %63,2 |                     %50,0 |        210 MB |
| SigLIP2             |           %64,3 |                     %48,5 |        315 MB |
| Marqo-FashionSigLIP |           %72,9 |                     %41,5 |        315 MB |

*Hit\@10: Doğru ürünün ilk 10 sonuç içerisinde bulunma oranı. Tablodaki değerler uygulama sıralaması kullanılan deneylere aittir.*

FashionCLIP; arama performansı, gerçek kullanıcı fotoğraflarındaki ürün türü uyumu, işlem hızı ve bellek kullanımı arasındaki dengesi nedeniyle ana arama modeli olarak seçilmiştir.

[Ayrıntılı model karşılaştırma raporu](eval/results/final_comparison/RAPOR.md)

## Veri Setleri

| Veri Seti           | Görsel Sayısı |
| ------------------- | ------------: |
| DeepFashion In-Shop |        52.591 |
| UT Zappos50K        |        50.024 |
| Toplam              |       102.615 |

Eksik üç görsel dışında toplam **102.612 görsel** indekslenerek arama kataloğuna dahil edilmiştir.

Veri setleri, model ağırlıkları ve vektör indeksleri boyut ve lisans koşulları nedeniyle GitHub deposuna dahil edilmemiştir.

## Kurulum ve Çalıştırma

Proje Python 3.11 ile geliştirilmiştir (macOS'ta doğrulandı; Windows'ta bu sürümde **denenmedi**).

```bash
git clone https://github.com/hazalbyndr/gorsel-benzerlik-arama.git
cd gorsel-benzerlik-arama
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python download_data.py
.venv/bin/streamlit run app.py
```

`download_data.py` veriyi iki kaynaktan kurar: görselleri orijinal kaynaklardan (DeepFashion In-Shop: Hugging Face `Marqo/deepfashion-inshop`; UT Zappos50K: UT Austin), FashionCLIP FAISS indeksini, kataloğu ve özellik tablolarını Google Drive'daki hazır indeks paketinden (`giybul-index.zip`). Zaten kurulu parçalar yeniden indirilmez; indirilen dosyalar SHA-256 ile doğrulanır. Yalnızca birini kurmak için `--images` veya `--index` kullanılır.

Görseller DeepFashion ve UT Zappos50K'ın kendi kullanım koşullarına tabidir (yalnızca akademik/ticari olmayan kullanım); bu depoya dahil değildir ve yeniden dağıtım izinleri doğrulanmamıştır. Veri kaynakları, lisans ayrıntıları, `download_data.py` seçenekleri, ortam değişkenleri ve Windows notları için [KURULUM.md](KURULUM.md) dosyasına bakın.
