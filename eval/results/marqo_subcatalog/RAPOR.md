# Marqo-FashionSigLIP alt katalog denemesi (16 Aralık 2026)

**Koşul:** 20.792 görsellik alt katalog (üç modelde aynı). Betikler: `eval/embed_marqo_subcatalog.py`, `eval/evaluate_marqo_subcatalog.py`; sayılar: `summary.json`. Model `open_clip` ile yalnız ağırlık dosyalarından yüklendi; ek kütüphaneler `eval/cache/marqo_deps` içinde, `.venv` değişmedi. Vektörleme 360 sn (yaklaşık 58 görsel/sn, Apple M2).

## Aynı ürünün başka fotoğrafını bulma (200 giyim sorgusu, ham model sırası)

| Model | İlk sonuç doğru | İlk 10'da doğru | MRR | Arka/yan gizli: ilk sonuç | Arka/yan gizli: ilk 10 |
|---|---|---|---|---|---|
| FashionCLIP | 0,650 | 0,910 | 0,742 | 0,464 | 0,781 |
| SigLIP2 | 0,660 | 0,915 | 0,755 | 0,439 | 0,765 |
| Marqo-FashionSigLIP | 0,785* | 0,960* | 0,853* | 0,582* | 0,842* |

## Görsel + metin (renk), uygulama kuralları, 70 aday, %50

| Model | Kıyafet tür | Kıyafet piksel rengi | Ayakkabı tür | Ayakkabı ana renk |
|---|---|---|---|---|
| FashionCLIP | 0,572 | 0,313 | 0,677 | 0,755 |
| SigLIP2 | 0,576 | 0,290* | 0,662 | 0,675* |
| Marqo-FashionSigLIP | 0,580 | 0,344* | 0,668 | 0,745 |

\* FashionCLIP'ten farkın %95 bootstrap aralığı sıfırı içermiyor.

**Sınırlar**
- Alt katalog tam katalogdan küçük; mutlak değerler şişiktir. Önceki raporlardaki sayılarla karşılaştırılmaz.
- Aynı ürün testi yalnız giyimde ve ham vektör sırasıyla yapıldı; uygulamanın renk/şekil yeniden sıralamasıyla fark değişebilir.
- DeepFashion In-Shop, Marqo'nun kendi değerlendirme kümelerindendir; eğitim verisiyle örtüşme olup olmadığı doğrulanmadı.
- Tam katalog indeksi ve uygulama entegrasyonu yapılmadı.
