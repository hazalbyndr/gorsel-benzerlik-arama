| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| Parametre (milyon) | 151.3 | 151.3 | 375.2 | 203.2 |
| İndeks dosyası (MB) | 210 | 210 | 315 | 315 |
| Sorgu kodlama süreci, soğuk (model yükleme dahil, sn) | 3.11 | 2.96 | 3.71 | 5.11 |
| … model yükleme (sn) | 2.56 | 2.49 | 3.17 | 4.64 |
| … yüklendikten sonra 1 görsel + 1 metin kodlama (sn) | 0.067 | 0.065 | 0.123 | 0.087 |
| Kodlama tepe belleği (GB) | 0.48 | 0.48 | 1.05 | 1.31 |
| FAISS arama, yüklü indeks (ms / sorgu, 100 komşu) | 4.39 | 4.30 | 6.35 | 6.34 |
| İndeks + katalog yükleme (sn) | 0.37 | 0.36 | 0.38 | 0.38 |
| Arama süreci tepe belleği (GB) | 0.33 | 0.34 | 0.45 | 0.45 |
| Toplu görsel vektörleme hızı (görsel/sn, MPS, 3 tekrar ortancası) | 192 | 204 | 60 | 61 |
