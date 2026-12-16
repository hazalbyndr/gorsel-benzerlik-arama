# GiyBul: FashionCLIP'e geçiş

Tarih: 16 Aralık 2026

## 1. Özet

- Görsel, metin ve görsel + metin aramaları artık FashionCLIP ile çalışıyor.
- Kıyafet/ayakkabı doğrulaması CLIP'te kaldı.
- Görsel aramada aynı ürünü ilk 10'da bulma 0,395'ten 0,632'ye çıktı.
- Sorgu süresi ve bellek neredeyse aynı.
- Tek bir ayarla eski sisteme dönülebiliyor; dönüşte sonuçlar birebir aynı.

## 2. Deneyler ve raporları

| Aşama | Soru | Sonuç | Rapor |
|---|---|---|---|
| 1. Alt katalog (20.679) | CLIP, SigLIP2, FashionCLIP hangisi iyi? | İkisi de CLIP'ten iyi, birbirine yakın | `../fashionclip/RAPOR.md` |
| 2. Tam katalog, görsel | Kazanç 102 bin görselde sürüyor mu? | Evet | `../fashionclip_full/RAPOR.md` |
| 3. Tam katalog, metin/hibrit | Metinde hangisi iyi? | Sistem kurallarıyla anlamlı fark yok | `../siglip2_full/RAPOR.md` |
| 4. Entegrasyon | Gerçek uygulamada ne değişti? | Bu belge | |

## 3. Nihai model seçimi: FashionCLIP

| Gerekçe | Dayanak |
|---|---|
| CLIP'ten belirgin biçimde iyi | Aşama 1-4 |
| SigLIP2'den geri kalmıyor | Sistem koşulunda metin ve hibrit farkları anlamlı değil |
| Daha ucuz | İndeks 210 / 315 MB; sorgu kodlama belleği 0,49 / 0,96 GB; vektörleme yaklaşık 3 kat hızlı |
| Kolay entegrasyon | CLIP ile aynı yapı ve 512 boyut |

SigLIP2'nin üstün olduğu yer: sıralama kuralları olmadan hibrit aramada ürün türünü koruma (0,728 / 0,603). İndeksi ve önbelleği korunuyor.

## 4. Mimari

```
Görsel sorgu ─► encode_query.py ─┬─ CLIP ─► kapsam doğrulaması + ürün türü kanıtı
                                 └─ FashionCLIP ─► arama vektörü
Metin sorgu  ─► encode_text.py  ─┬─ CLIP ─► metin kapsam denetimi
                                 └─ FashionCLIP ─► arama vektörü
Arama vektörü ─► search_faiss / search_text / search_hybrid (ayrı süreç, FAISS)
                 └─ seçilen modelin kendi indeksi + kataloğu
```

| Değişiklik | Dosya |
|---|---|
| Model ayarı: model adı, indeks, katalog, uyarı eşiği | `src/model_config.py` (yeni) |
| Arama vektörü seçilen modelden; doğrulama ve tür kanıtı CLIP'ten | `src/encode_query.py` |
| Aynı ayrım metin için; uzun metin 77 belirteçte kesilir | `src/encode_text.py` |
| İndeks, katalog ve eşik ayardan okunur | `src/search_faiss.py`, `src/search_text.py` |
| Testler (7) | `tests/test_model_config.py` |

Değişmeyenler: bölütleme (`segment_clothes.py`), renk analizi, görünüş filtresi, yeniden sıralama, `smart_search.py`, `app.py` ve arayüz.

PyTorch ve FAISS yine ayrı süreçlerde.

### Geri dönüş

```
GIYBUL_SEARCH_MODEL=clip .venv/bin/python -m streamlit run app.py
```

Kalıcı dönüş için `src/model_config.py` içinde `DEFAULT_MODEL = "clip"`. Entegrasyon öncesi kodun kopyası `before_code/` klasöründe. FashionCLIP indeksi yoksa uygulama hata verir, sessizce başka modele geçmez.

## 5. Düşük benzerlik eşiği (deneysel)

En yüksek ham benzerlik skoru, yerel görsellerde:

| Küme | Sayı | CLIP ortanca | FashionCLIP ortanca |
|---|---|---|---|
| Kapsam içi (Myntra giyim/ayakkabı, 60×80) | 300 | 0,846 | 0,743 |
| Katalog dışı (çanta, saat, gözlük, takı…) | 300 | 0,816 | 0,575 |
| Gerçek fotoğraf kırpıkları | 36 | 0,846 | 0,717 |
| Katalog görselleri (kendisi hariç) | 200 | 0,953 | 0,911 |

- **Eski 0,65 CLIP eşiği bu kümelerin hiçbirinde uyarı vermiyor.**
- FashionCLIP kapsam içini ve dışını belirgin biçimde ayırıyor.

| FashionCLIP eşiği | Katalog dışında uyarı | Kapsam içinde yanlış uyarı | Gerçek kırpıkta yanlış uyarı |
|---|---|---|---|
| 0,55 | %38 | %0,3 | %3 |
| **0,60 (seçilen)** | **%70** | **%1** | **%8** |
| 0,65 | %96 | %4 | %22 |

Seçim kuralı: gerçek kırpıklarda yanlış uyarı %10'u geçmesin. Bu kural sonuçlar görüldükten sonra belirlendi; gerçek fotoğraf kümesi küçük. Eşik bir kalibrasyon sonucudur, garanti değildir. Uyarı sonuçları gizlemez.

## 6. Entegrasyon öncesi ve sonrası

Uygulamanın kendi `execute_search` fonksiyonuyla 123 sorgu (`eval/e2e_app.py`). `*` = %95 bootstrap aralığı sıfırı içermiyor.

| Sorgu kümesi | n | Ölçüt | Önce (CLIP) | Sonra (FashionCLIP) |
|---|---|---|---|---|
| Görsel, katalog | 38 | Aynı ürün ilk 10'da | 0,395 | 0,632 * |
| Görsel, katalog | 38 | MRR | 0,264 | 0,458 * |
| Görsel, gerçek fotoğraf | 36 | Tür uyumu | 0,342 | 0,519 * |
| Metin | 24 | Doğru tür | 0,875 | 0,967 |
| Metin | 24 | Tür + katalog renk etiketi | 0,792 | 0,792 |
| Metin | 24 | Tür + görseldeki renk | 0,617 | 0,729 * |
| Görsel + metin | 23 | Doğru tür | 0,665 | 0,678 |
| Görsel + metin | 23 | Tür + katalog renk etiketi | 0,539 | 0,548 |
| Görsel + metin | 23 | Tür + görseldeki renk | 0,187 | 0,213 |

**Görsel + metin aramasında anlamlı bir iyileşme yok.** Renk uyumu zayıflığı model değişikliğiyle çözülmedi.

### Süre ve bellek

| Akış | Süre, önce | Süre, sonra | Tepe bellek, önce | Tepe bellek, sonra |
|---|---|---|---|---|
| Görsel | 4,9 sn | 4,9 sn | 0,43 GB | 0,45 GB |
| Metin | 3,7 sn | 3,6 sn | 0,38 GB | 0,38 GB |
| Görsel + metin | 7,1 sn | 7,0 sn | 0,38 GB | 0,41 GB |

Süreler ortancadır ve modeller yerel önbellekten yüklenmiştir. Bellek süreç başına tepe değerdir. Ölçüm sırasında bilgisayar pildeydi ve bir kez uyku moduna geçti; ortanca değerler bundan pratikte etkilenmez.

### Davranış

| | Önce | Sonra |
|---|---|---|
| Hata / boş sonuç | 0 / 0 | 0 / 0 |
| "Devam edilsin mi" sorusu (76 görsel) | 2 | 2 |
| Düşük benzerlik uyarısı (76 görsel) | 0 | 3 |

### Geri dönüş testi

Entegrasyondan sonra `GIYBUL_SEARCH_MODEL=clip` ile 123 sorgunun 123'ünde sonuç listesi, doğrulama durumu ve uyarı, entegrasyon öncesiyle birebir aynı.

## 7. Gerçek arayüz testi

`eval/ui_test.py`: uygulama başsız tarayıcıda açıldı.

| Akış | Girdi | Sonuç |
|---|---|---|
| Görselle ara | `test_tshirt.jpg` | 10 kart, hata yok |
| Metinle ara | "kırmızı kazak" | 10 kart, hata yok |
| Görsel + metin | aynı görsel + "siyah" | 10 kart, hata yok |

Ekran görüntüleri: `ui/`.

## 8. Test edilmeyenler

- Tıklayarak ürün seçme tarayıcıda denenmedi (kodu değişmedi; kırpık aramaları ölçüldü).
- Terminal akışı (`run_search.py`) çalıştırılmadı.
- Windows ortamında denenmedi.
- Araba, yiyecek gibi kapsam dışı görseller yeniden denenmedi (doğrulama kodu ve modeli değişmedi).

## 9. Açık konular (sonraki aşama)

1. Ayakkabılarda renk etiketi yok; "beyaz spor ayakkabı" gibi sorgular giyim getirebiliyor.
2. Görsel + metin aramasında renk uyumu zayıf.
3. Kartların ayrıntısındaki "CLIP" etiketi ve alt bilgideki "CLIP" yazısı artık FashionCLIP skorunu anlatıyor; arayüz bu aşamada değiştirilmedi.
4. Sıralama ağırlıkları CLIP'e göre seçilmişti; FashionCLIP için ayrıca ayarlanmadı.

## 10. Sunum için dikkat

Buradaki skorlar karşılaştırma ölçümleridir, sistemin doğruluk oranı değildir.

## 11. Tekrar çalıştırma

```
.venv/bin/python tests/test_model_config.py
.venv/bin/python eval/calibrate_threshold.py embed
.venv/bin/python eval/calibrate_threshold.py report
.venv/bin/python eval/e2e_app.py . eval/results/integration/after_fashionclip.json
.venv/bin/python eval/compare_e2e.py
```

Not: 16 Aralık öncesi deney betikleri CLIP'i "mevcut sistem" kabul eder; yeniden çalıştırırken `GIYBUL_SEARCH_MODEL=clip` verin.
