from pipeline.text import build_lemmatizer, count_terms, doc_terms, lower, tokens


def test_turkish_lower_dotted_dotless():
    assert lower("İSTANBUL", "tr") == "istanbul"
    assert lower("IŞIK", "tr") == "ışık"
    assert lower("Iğdır", "tr") == "ığdır"
    assert lower("ILLINOIS", "en") == "illinois"
    assert lower("Yapay Zekâ", "tr") == "yapay zeka"


def test_apostrophe_suffix_same_word():
    texts = ["Erdoğan'ın açıklaması", "Erdoğan'a soru", "Erdoğan’dan yanıt"]
    lem = build_lemmatizer(texts, "tr")
    for t in texts:
        assert "erdoğan" in doc_terms(t, "tr", lem)


def test_english_possessive_and_contraction():
    toks = [w for seg in tokens("Trump's plan isn't new", "en") for w in seg if w]
    assert ("trump", True) in toks
    assert all(w[0] != "isn" for w in toks)


def test_corpus_backed_suffix_stripping():
    texts = ["Seçim takvimi açıklandı", "Seçimleri kim kazanacak", "Yerel seçimlerde son durum"]
    lem = build_lemmatizer(texts, "tr")
    assert lem.lemma("seçimleri") == "seçim"
    assert lem.lemma("seçimlerde") == "seçim"


def test_no_strip_without_root_and_keep_list():
    lem = build_lemmatizer(["Altın fiyatları", "alt sınır", "zammı belli oldu"], "tr")
    assert lem.lemma("altın") == "altın"  # 'alt' geçse de birleşmez
    assert lem.lemma("zammı") == "zammı"  # 'zam' derlemde yok: dokunma


def test_consonant_doubling_and_softening():
    lem = build_lemmatizer(["zam geldi", "zammı belli", "kitap fuarı", "kitabı okudu"], "tr")
    assert lem.lemma("zammı") == "zam"
    assert lem.lemma("kitabı") == "kitap"


def test_bigrams_and_stopwords():
    texts = ["Asgari ücret ve kar yağışı", "Asgari ücret için toplantı"]
    c = count_terms(texts, "tr")
    assert c["asgari ücret"] == 2
    assert "kar yağışı" in c
    assert "ve" not in c and "için" not in c
    # durak sözcük bigramı böler: "ücret ve kar" -> "ücret kar" oluşmaz
    assert "ücret kar" not in c


def test_document_frequency_not_raw_count():
    c = count_terms(["zam zam zam", "zam"], "tr")
    assert c["zam"] == 2


def test_general_verbs_and_mixed_language_headlines():
    assert count_terms(["Seçim sonrası başka in made söyledi kupa"], "tr") == {"seçim": 1, "kupa": 1}
    assert count_terms(["Even made summit become well"], "en") == {"summit": 1}


def test_html_and_numbers_removed():
    c = count_terms(["<p>Deprem <b>2026</b> yılında 5,4 büyüklüğünde</p>"], "tr")
    assert "deprem" in c
    assert not any(ch.isdigit() for k in c for ch in k)
    assert "p" not in c and "b" not in c
