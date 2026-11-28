"""Kelime işleme: Türkçe/İngilizce küçük harf, durak sözcük, ek indirgeme, bigram.

Ek indirgeme bilinçli olarak tutucu ve derlem destekli: bir ek ancak geriye kalan kök aynı derlemde
tek başına da geçiyorsa atılır ("seçimleri" -> "seçim" yalnız "seçim" de geçiyorsa). Böylece
"altın" -> "alt" gibi yanlış birleşmeler azalır; bedeli, bazı çekimli biçimlerin ayrı kalmasıdır.
Kesme işaretinden sonrası her zaman atılır: "Erdoğan'ın", "Erdoğan'a" -> "erdoğan".
"""
from __future__ import annotations

import html
import re
import unicodedata
from collections import Counter

from .stopwords import BIGRAM_BLOCK, for_lang

APOS = "'’‘`´"
_TAG = re.compile(r"<[^>]+>")
_SEG = re.compile(r"[.!?;:,()\"“”«»\[\]{}|/\\–—…]+|\s-\s|\n")
_TOKEN = re.compile(r"[^\W\d_]+(?:[" + APOS + r"][^\W\d_]+)?", re.UNICODE)
_CIRC = str.maketrans({"â": "a", "î": "i", "û": "u", "Â": "A", "Î": "İ", "Û": "U"})


def clean_html(s: str) -> str:
    if not s:
        return ""
    s = _TAG.sub(" ", s)
    return html.unescape(s)


def lower(s: str, lang: str) -> str:
    s = unicodedata.normalize("NFC", s).translate(_CIRC)
    if lang == "tr":
        s = s.replace("I", "ı").replace("İ", "i")
    s = s.lower()
    # "İ".lower() bazı ortamlarda i + birleşik nokta üretir; temizle.
    return s.replace("i̇", "i")


def _cut_apostrophe(tok: str, lang: str) -> str | None:
    for a in APOS:
        if a in tok:
            root, _, suf = tok.partition(a)
            if lang == "en" and suf not in ("s", ""):
                return None  # don't, isn't vb. kısaltmalar
            return root
    return tok


def tokens(text: str, lang: str) -> list[list[tuple[str, bool]]]:
    """Metni bölümlere, bölümleri (küçük harf kelime, kesme_vardı) listesine ayırır. Durak sözcükler None olur."""
    stops = for_lang(lang)
    out = []
    for seg in _SEG.split(clean_html(text)):
        row = []
        for m in _TOKEN.finditer(seg):
            raw = m.group(0)
            had_apos = any(a in raw for a in APOS)
            t = _cut_apostrophe(lower(raw, lang), lang)
            if t is None or len(t) < 2 or t in stops:
                row.append(None)
                continue
            row.append((t, had_apos))
        if row:
            out.append(row)
    return out


# --- Türkçe ek indirgeme -------------------------------------------------------------------------

_TR_SUFFIXES = sorted(set("""
larının lerinin larından lerinden larında lerinde larına lerine larını lerini ların lerin
lardan lerden larda lerde lara lere ları leri larla lerle lar ler
sının sinin sunun sünün sından sinden sında sinde sına sine sını sini
nın nin nun nün ının inin unun ünün ndan nden nda nde dan den tan ten da de ta te
yla yle la le ya ye na ne nı ni nu nü yı yi yu yü sı si su sü ın in un ün
daki deki
ı i u ü a e
""".split()), key=len, reverse=True)

_BACK = set("aıou")
_FRONT = set("eiöü")
_VOWELS = _BACK | _FRONT
_SOFT = {"b": "p", "c": "ç", "d": "t", "ğ": "k", "g": "k"}
# Ek gibi biten ama kök olan sık kelimeler: dokunulmaz.
_TR_KEEP = set("""
altın kadın yakın akın halkın sanayi cumhuriyet bakan başkan meclis polis türkiye ankara istanbul izmir kara ana
para oda sıra ara yara dere kale masa bina deniz kanun ekonomi enerji eğitim spor dünya avrupa asya afrika amerika
rusya ukrayna suriye iran irak israil gazze almanya fransa yunanistan çin japonya hindistan
""".split())


def _last_vowel(s: str) -> str | None:
    for ch in reversed(s):
        if ch in _VOWELS:
            return ch
    return None


def _harmony_ok(root: str, suffix: str) -> bool:
    lv = _last_vowel(root)
    sv = next((ch for ch in suffix if ch in _VOWELS), None)
    if lv is None or sv is None:
        return True
    if (lv in _BACK) != (sv in _BACK):
        return False
    if sv in "ıiuü":  # dörtlü uyum
        want = {"a": "ı", "ı": "ı", "o": "u", "u": "u", "e": "i", "i": "i", "ö": "ü", "ü": "ü"}[lv]
        return sv == want
    return True


class Lemmatizer:
    """Derlem destekli tutucu indirgeme. `vocab`: o koşuda görülen kelime sayıları."""

    def __init__(self, vocab: Counter, lang: str, roots: set[str] | None = None):
        self.vocab = vocab
        self.lang = lang
        self.roots = roots or set()  # kesmeden önceki kısımlar: kesin kök
        self._cache: dict[str, str] = {}

    def _known(self, w: str) -> bool:
        return w in self.roots or self.vocab.get(w, 0) > 0

    def lemma(self, w: str) -> str:
        if w in self._cache:
            return self._cache[w]
        r = self._tr(w) if self.lang == "tr" else self._en(w)
        self._cache[w] = r
        return r

    def _tr(self, w: str) -> str:
        if w in _TR_KEEP or w in self.roots:
            return w
        for suf in _TR_SUFFIXES:
            if not w.endswith(suf) or len(w) - len(suf) < 3:
                continue
            root = w[: -len(suf)]
            if len(suf) == 1 and len(root) < 4 and self.vocab.get(root, 0) < 2 * self.vocab.get(w, 0):
                continue
            if not _harmony_ok(root, suf):
                continue
            cands = [root]
            if root[-1] in _SOFT:
                cands.append(root[:-1] + _SOFT[root[-1]])  # kitabı -> kitap
            if len(root) >= 3 and root[-1] == root[-2] and root[-1] not in _VOWELS:
                cands.append(root[:-1])  # zammı -> zam, hakkı -> hak
            for c in cands:
                if c != w and self._known(c):
                    return c
        return w

    def _en(self, w: str) -> str:
        if len(w) > 4 and w.endswith("ies") and self._known(w[:-3] + "y"):
            return w[:-3] + "y"
        if len(w) > 4 and w.endswith("es") and w[:-2].endswith(("s", "x", "z", "ch", "sh")) and self._known(w[:-2]):
            return w[:-2]
        if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")) and self._known(w[:-1]):
            return w[:-1]
        return w


def build_lemmatizer(texts: list[str], lang: str) -> Lemmatizer:
    vocab: Counter = Counter()
    roots: set[str] = set()
    for t in texts:
        for seg in tokens(t, lang):
            for item in seg:
                if item is None:
                    continue
                w, had_apos = item
                vocab[w] += 1
                if had_apos and lang == "tr":
                    roots.add(w)
    return Lemmatizer(vocab, lang, roots)


def doc_terms(text: str, lang: str, lem: Lemmatizer) -> set[str]:
    """Bir yazının terim kümesi: indirgenmiş unigramlar + bitişik bigramlar (durak sözcük bölmez)."""
    terms: set[str] = set()
    for seg in tokens(text, lang):
        prev = None
        for item in seg:
            if item is None:
                prev = None
                continue
            w = item[0]
            lw = lem.lemma(w)
            terms.add(lw)
            if prev is not None:
                bg = prev + " " + w  # bigram: yalnız küçük harf + kesme kesimi, okunur kalsın
                if bg not in BIGRAM_BLOCK:
                    terms.add(bg)
            prev = w
    return terms


def count_terms(texts: list[str], lang: str, lem: Lemmatizer | None = None, min_df: int = 2,
                max_uni: int = 1500, max_bi: int = 300) -> dict[str, int]:
    """Belge frekansı (kaç yazıda geçtiği). Küçük kuyruk kırpılır; sıralı sözlük döner."""
    lem = lem or build_lemmatizer(texts, lang)
    df: Counter = Counter()
    for t in texts:
        df.update(doc_terms(t, lang, lem))
    uni = [(k, v) for k, v in df.items() if " " not in k and v >= min_df]
    bi = [(k, v) for k, v in df.items() if " " in k and v >= min_df]
    uni.sort(key=lambda kv: (-kv[1], kv[0]))
    bi.sort(key=lambda kv: (-kv[1], kv[0]))
    return dict(uni[:max_uni] + bi[:max_bi])
