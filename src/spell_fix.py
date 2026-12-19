"""Sorgudaki belirgin yazım hatalarını mevcut sözlüklerle düzeltir (torch/faiss içermez, internet ve model gerektirmez).

Sözlük: `query_intent` içindeki renk, ürün türü ve desen/malzeme sözcükleri. Eşleştirme sınırlı bulanık eşleştirmedir
(Damerau-Levenshtein). Yalnız yüksek güvenli hatalar düzeltilir:
- sözcük en az 5 harfli, ilk harf aynı, mesafe 5-7 harfte en çok 1, 8+ harfte en çok 2;
- en iyi aday tek olmalı (eşit uzaklıkta iki sözcük varsa dokunulmaz);
- sözlükte olan, sözlük sözcüğüne ek almış (pantolonu, kazaklar), marka ve bilinmeyen sözcükler değişmez.
Düzeltme çeviri ve metin analizinden önce yapılır; arama ve sıralama kodu değişmez.
"""
import re
from dataclasses import dataclass

from query_intent import COLOR_TERMS, KIND_TERMS, MODIFIER_TERMS, fold

# parse_query'nin ayrıca tanıdığı sözcükler (attributes.REMAINDER_VALUES)
EXTRA_TERMS = ("kurklu", "tuylu", "dantel")
# Düzeltmede gösterilecek Türkçe yazım (aksansız anahtar -> doğru yazım)
DISPLAY = {
    "tisort": "tişört", "gomlek": "gömlek", "kirmizi": "kırmızı", "yesil": "yeşil", "sari": "sarı", "fume": "füme",
    "cizme": "çizme", "sort": "şort", "hirka": "hırka", "ayakkabi": "ayakkabı", "cicekli": "çiçekli",
    "cizgili": "çizgili", "orgu": "örgü", "orme": "örme", "bogazli": "boğazlı", "kapusonlu": "kapüşonlu",
    "kurklu": "kürklü", "tuylu": "tüylü", "kahverengi": "kahverengi", "kisa": "kısa", "yuksek": "yüksek",
    "mokasen": "mokasen", "puantiyeli": "puantiyeli", "fusya": "fuşya", "kadife": "kadife", "suni": "suni",
    "sarap": "şarap", "ekose": "ekose", "kareli": "kareli", "baskisiz": "baskısız", "desensiz": "desensiz",
    "ispanyol": "ispanyol", "balikci": "balıkçı", "ondan": "önden", "dugmeli": "düğmeli", "kase": "kaşe",
    "kumas": "kumaş", "anvelop": "zarf", "suet": "süet", "korduroy": "kordüroy", "gok": "gök",
}
# Marka ve yaygın özel adlar: hiçbir koşulda düzeltilmez
PROTECTED = {
    "nike", "adidas", "puma", "zara", "mango", "koton", "defacto", "levis", "wrangler", "gucci", "prada", "armani",
    "bershka", "skechers", "converse", "vans", "reebok", "lacoste", "tommy", "calvin", "northface", "columbia",
    "boyner", "trendyol", "pierre", "cardin", "mavi", "lcwaikiki", "stradivarius", "massimo", "dutti", "hummel",
    "vakko", "network", "ipekyol", "twist", "fila", "kappa", "diesel", "guess", "boyfriend", "skinny", "vintage",
}
MIN_LENGTH = 5
WORD = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşü]+")


@dataclass(frozen=True)
class SpellResult:
    text: str
    original: str
    changes: tuple = ()  # (yanlış, doğru) çiftleri

    @property
    def changed(self):
        return bool(self.changes)


def _vocabulary():
    words = {w for table in (COLOR_TERMS, KIND_TERMS, MODIFIER_TERMS) for w in table if " " not in w and "-" not in w}
    words |= set(EXTRA_TERMS)
    return sorted(w for w in words if len(w) >= 4 and w.isalpha() and w.isascii())


VOCABULARY = _vocabulary()


def distance(a, b):
    """Damerau-Levenshtein (komşu harf yer değiştirme bir işlemdir)."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = a[i - 1] != b[j - 1]
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


def _best_match(token):
    """Yüksek güvenle tek bir sözlük sözcüğüne yakınsa onu (aksansız) döndürür; değilse None."""
    if len(token) < MIN_LENGTH or token in PROTECTED:
        return None
    if token in VOCABULARY:
        return None
    # Sözlük sözcüğüne ek almış biçimler (pantolonu, kazaklar) doğru sayılır.
    if any(token.startswith(w) and len(token) - len(w) <= 4 for w in VOCABULARY if len(w) >= 4):
        return None
    limit = 1 if len(token) < 8 else 2
    scored = sorted((distance(token, w), w) for w in VOCABULARY if w[0] == token[0] and abs(len(w) - len(token)) <= limit)
    if not scored or scored[0][0] > limit:
        return None
    best = scored[0][0]
    candidates = {w for dist, w in scored if dist == best}
    return next(iter(candidates)) if len(candidates) == 1 else None


def correct_text(text):
    """Metindeki yüksek güvenli yazım hatalarını düzeltir; değişiklik yoksa metni olduğu gibi döndürür."""
    changes = []

    def replace(match):
        word = match.group()
        found = _best_match(fold(word))
        if not found:
            return word
        fixed = DISPLAY.get(found, found)
        if word[0].isupper():
            fixed = fixed[0].upper() + fixed[1:]
        changes.append((word, fixed))
        return fixed

    fixed_text = WORD.sub(replace, text)
    return SpellResult(fixed_text if changes else text, text, tuple(changes))
