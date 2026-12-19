# Proje Bağlamı Haritası

Bu dosya `context/` klasörünün ana haritasıdır. Proje bağlamını tek başına tekrar etmez; hangi bilginin nerede olduğunu ve ne zaman okunacağını gösterir.

## Okuma düzeni

### Her görevde oku

- `proje-ozeti.md`: Projenin ne olduğunu, kapsamını, güncel mimarisini ve bilinen sınırlarını anlamak için.
- `kurallar-ve-sinirlar.md`: Çalışma düzenini (Git dalları), GitHub paylaşım kurallarını, veri koruma kurallarını ve onay gerektiren işlemleri uygulamak için.

### Göreve göre oku

- `hedefler.md`: Önceliklendirme, planlama veya teslim hazırlığı yapılırken.
- `kararlar.md`: Yeni karar alınırken, önceki bir karar sorgulanırken veya çelişki ihtimali varsa.
- `gelistirme-gecmisi.md`: Eski bir sürümün (Version3–Version8), Kasım 2026 çalışmasının veya bir deneyin ayrıntısı gerekirse. Tarihsel kayıttır; güncel durum için `proje-ozeti.md`'ye bak.

## Mevcut bağlam haritası

| Konum | İçeriği | Ne zaman okunmalı? |
|---|---|---|
| `proje-ozeti.md` | Projenin tanımı, kapsamı, güncel mimarisi, arayüzü ve bilinen sınırları | Her görevde |
| `kurallar-ve-sinirlar.md` | Kalıcı kurallar, Git/GitHub düzeni, veri ve lisans sınırları, yetki gerektiren alanlar | Her görevde |
| `hedefler.md` | Aktif hedefler, açık konular, başarı ölçütleri ve tamamlanan hedefler | Planlama ve önceliklendirmede |
| `kararlar.md` | Kesinleşmiş kararlar, gerekçeleri ve durumları (`yürürlükte`, `tamamlandı`, `değiştirildi`) | Karar veya değişiklik öncesinde |
| `gelistirme-gecmisi.md` | Version3–Version8, Kasım 2026 ve Aralık 2026 deneylerinin özgün kayıtları | Tarihsel ayrıntı gerektiğinde |

Depo kökündeki ilgili dosyalar: `README.md` (kurulum, çalıştırma, gerekli dosyalar, model karşılaştırma özeti), `CLAUDE.md` (Claude Code talimatları), `AGENTS.md` (Codex uyumluluk katmanı). Deney raporları `eval/**/RAPOR.md` dosyalarındadır.

## Kaynaklar

`context/kaynaklar/` klasörü şu an **yoktur**; ham kaynak (PDF, tablo, bağlantı vb.) eklendiğinde `kaynaklar/README.md` ve `kaynaklar/kaynak-indeksi.md` oluşturulur ve bu haritaya eklenir.

## Yeni bağlam dosyası ekleme

Yeni bir bağlam dosyası yalnızca mevcut dosyalardan hiçbirinin amacına uymuyorsa oluşturulur. Eklendiğinde:

1. Dosyaya açık bir ad ver ve başında amacını yaz.
2. Dosyayı bu haritaya ekle; ne içerdiğini ve ne zaman okunacağını yaz.
3. Dosya taşınır, yeniden adlandırılır, amacı değişir veya silinirse haritayı aynı işlemde güncelle.

Yalnızca içeriği güncellenen ve amacı değişmeyen dosyalar için haritayı değiştirmek gerekmez.

## Haritalama ve güncelleme ilkesi

- `context/` içindeki her anlamlı bağlam dosyası bu haritadan ulaşılabilir olmalıdır. Haritada bulunmayan dosyalar incelenmeden güvenilir sayılmaz.
- Kesinleşen kalıcı bilgiler ilgili mevcut dosyaya işlenir; geçici fikirler, reddedilmiş seçenekler ve doğrulanmamış varsayımlar kalıcı bağlama eklenmez.
- Eski bir bilgi değiştiğinde sessizce silinmez: karar kaydında durumu değiştirilir, ayrıntı `gelistirme-gecmisi.md`'de kalır.
- Çelişkili veya eski bilgi fark edilirse kullanıcıya bildirilir.
- Bağlamın tamamı her görevde denetlenmez; kullanıcı "bağlamı denetle" dediğinde kapsamlı denetim yapılır.
