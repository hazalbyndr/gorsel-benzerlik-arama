# GiyBul

Eski adı FindSimilar olan Görüntü İşleme dersi projesi. Türkçe Streamlit arayüzünden giyim ve ayakkabı kataloğunda görselle, Türkçe tarifle veya ikisini birleştirerek arama yapılır.

Türkçe tarif MarianMT ile İngilizceye çevrilir ve CLIP ile vektöre dönüştürülür. Karma sorguda %35 görsel ve %65 metin ağırlığı kullanılır. Görselle aramada renk benzerliği, görsel kapsam kontrolü ve düşük benzerlik uyarısı bulunur.

## Yerel çalıştırma

Sanal ortamı etkinleştirin ve proje kökünde çalıştırın.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

Arama için `data/embeddings/full_catalog.csv`, `data/embeddings/full_index.faiss` ve katalog yollarıyla eşleşen ürün görselleri yerelde bulunmalıdır. İlk çalıştırmada model dosyaları indirilebilir. Terminal araması `python src/run_search.py` ile başlatılır.

## GitHub main dalı

Paketin içeriğini mevcut deponun köküne, klasör yollarını koruyarak uygulayın. ZIP dosyası aktarım içindir.

| Konum | Paylaşılacak dosyalar |
|---|---|
| Kök | app.py, requirements.txt, README.md, AGENTS.md, CLAUDE.md, .gitignore |
| src/ | encode_query.py, encode_text.py, text_translator.py, search_text.py, search_hybrid.py, color_similarity.py, image_validator.py, search_faiss.py |
| context/ | README.md, hedefler.md, kararlar.md, kurallar-ve-sinirlar.md, proje-ozeti.md |
| .streamlit/ | config.toml |

Depodaki `src/run_search.py`, `src/visualize_results.py` ve varsa `context/kaynaklar/` içeriğini koruyun.

`data/` (ürün görselleri, katalog, yüklenen sorgular ve arama çıktıları), `.venv/`, `.venv_windows/`, `__pycache__/`, `*.pyc`, `*.npy`, `*.npz`, `*.faiss`, model önbellekleri, `.env` ve `.streamlit/secrets.toml` yerelde kalır.

## Durum

Ön testlerin başarılı olduğu bildirildi. Doku, şekil, desen ve segmentasyon, metin doğrulama, ayarlanabilir ağırlıklar ve kapsamlı başarı testleri ertelendi. [Proje bağlamı](context/README.md).
