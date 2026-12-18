"""Test sorgulari: (ad, kirpik klasoru_bolge, uygulamadaki tur kelimesi, beklenen urun turleri)."""
SORGULAR = [
    ("gomlek_krem",   "f0a2c5_1",  "gömlek",    {"shirt", "blouse"}),
    ("gomlek_siyah",  "fd2164_1",  "gömlek",    {"shirt", "blouse"}),
    ("gomlek_yesil",  "0e087f_1",  "gömlek",    {"shirt", "blouse"}),
    ("kazak_yesil",   "cf4c89_3",  "kazak",     {"sweater"}),
    ("kazak_pembe",   "868914_3",  "kazak",     {"sweater"}),
    ("kazak_beyaz",   "83ca90_3",  "kazak",     {"sweater"}),
    ("ceket_gribej",  "3af1bb_5",  "ceket",     {"jacket"}),
    ("ceket_siyah",   "26191d_5",  "ceket",     {"jacket"}),
    ("pantolon_bej",  "2c9655_8",  "pantolon",  {"trousers"}),
    ("pantolon_lacivert", "1164de_8", "pantolon", {"trousers"}),
    ("etek_kirmizi",  "621e5c_10", "etek",      {"skirt"}),
    ("ayakkabi_lacivert", "36a626_13", "ayakkabı", {"shoes"}),
    ("ayakkabi_siyah", "5f497e_13", "ayakkabı", {"shoes"}),
    ("ayakkabi_beyaz", "2d812f_13", "ayakkabı", {"shoes"}),
]

# Dogrulama: agirlik ayarinda KULLANILMAMIS yeni kirpiklar (baska kombin fotograflari / baska urunler).
YENI = [
    ("kazak_mor",      "00fd68_3",  "kazak",    {"sweater"}),
    ("kazak_kirmizi",  "3dad6e_3",  "kazak",    {"sweater"}),
    ("kazak_mavi",     "e9cfd1_3",  "kazak",    {"sweater"}),
    ("gomlek_cizgili", "beb817_1",  "gömlek",   {"shirt", "blouse"}),
    ("pantolon_gri",   "0e087f_8",  "pantolon", {"trousers"}),
    ("ceket_deri",     "385c29_5",  "ceket",    {"jacket"}),
    ("ayakkabi_suet",  "d0f08d_13", "ayakkabı", {"shoes"}),
]
