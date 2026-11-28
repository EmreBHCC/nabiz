# Nabız veri hattı (`pipeline/`)

İki adım, iki çıktı (sözleşme: `docs/SOZLESME.md`):

1. **Toplama** `python -m pipeline.collect` → `data/daily/YYYY-MM-DD.json` (kaynak başına ham sayım).
2. **Çıkarım** `python -m pipeline.build --out <yol>` → site verisi (`site/public/data.json` şeması).

Kaynaklar ve kullanım koşulları: `docs/KAYNAKLAR.md`. Yapılandırma: `pipeline/sources.json`.

## Kurulum

```
py -3 -m pip install -r requirements.txt      # requests, feedparser, pytest (sürümler sabit)
```

Windows konsolunda Türkçe çıktı için `PYTHONIOENCODING=utf-8`. Komutlar depo kökünden çalışır.

## Çalıştırma

```
py -3 -m pipeline.collect                        # bugün (son 24 saat) + eksik geçmiş günler (en çok 30)
py -3 -m pipeline.collect --backfill-days 0      # yalnız bugün
py -3 -m pipeline.collect --only hn,wiki-tr --out-dir C:/tmp/daily
py -3 -m pipeline.build --out site/public/data.json
py -3 -m pipeline.schema_check site/public/data.json
py -3 -m pytest pipeline                         # ağsız testler (pipeline/tests/fixtures)
```

- Her koşu bugünün dosyasını **baştan yazar** (ekleme yok). Gün = UTC tarihi, pencere = koşudan önceki 24 saat;
  günün son koşusu o günü temsil eder.
- Çalışmayan kaynak (HTTP hatası, 429, robots engeli, boş pencere) loglanır ve atlanır; hat çökmez.
  Hiçbir kaynak veri vermezse dosya yazılmaz ve çıkış kodu 2 olur.
- Geri doldurma yalnız tarih aralığıyla sorgulanabilen kaynaklarla (`backfill: true`: Wikipedia, HN, Stack
  Overflow, GDELT) ve yalnız dosyası olmayan geçmiş günler için yapılır. Bu günlerde RSS kaynakları yoktur.

## Kelime işleme (`text.py`)

- Türkçe küçük harf: `I→ı`, `İ→i`; `â/î/û` sadeleşir (zekâ→zeka).
- Kesme işaretinden sonrası atılır: `Erdoğan'ın`, `Erdoğan'a` → `erdoğan`.
- Ek indirgeme **derlem destekli ve tutucu**: ek (`-ler/-lar`, hâl ekleri, iyelik, `-daki`) yalnız geriye kalan kök
  aynı koşunun yazılarında tek başına da geçiyorsa atılır (`seçimleri→seçim`, `kitabı→kitap`, `zammı→zam`).
  `altın`, `kadın` gibi kök kelimeler korunur. İngilizcede yalnız çoğul (`tariffs→tariff`).
  Hazır Snowball Türkçe kökleyici denendi ve bırakıldı: `türkiye→türki`, `dolar→do`, `seçim→seç` üretiyor.
- Bigram: aynı cümle parçasında yan yana iki anlamlı kelime (`asgari ücret`, `kar yağışı`); durak sözcük böler.
  Bigram okunur kalsın diye yalnız küçük harf + kesme kesimi uygulanır, ek indirgenmez.
- Sayım belge frekansıdır (kaç yazıda geçti). Kaynak başına en sık 1500 unigram + 300 bigram saklanır.

## Teknoloji eşlemesi (`tech.py`, `tech_dictionary.json`)

~250 terim; tohum Stack Overflow Developer Survey kategorileri ve GitHub konuları. Alanlar:
`aliases` (harf duyarsız), `aliases_cs` (duyarlı), `patterns` (regex), `tags` (Stack Overflow etiketi),
`ambiguous` + `context` (teknoloji dışı kaynakta aynı yazıda bağlam kelimesi şart; `strict` ise her yerde şart).
`C` ve `R` yalnız Stack Overflow etiketiyle sayılır; `Go` yalnız açık kalıplarla (`Golang`, `written in Go`,
`Go 1.x`). Sayım: teknolojiyi anan yazı sayısı. LLM yok.

## Puanlama (`build.py`)

**Gündem (x).** Bölgenin haber kaynakları (`kind: news`) için: x = gözlenen / beklenen. Kaynak s'de beklenen =
bugünkü yazı sayısı × kelimenin s'deki son 30 günlük payı; pay en az "günde 1 yazı" tabanına çekilir (hiç
görülmemiş kelimede x ≈ bugün geçtiği yazı sayısı). Yalnız **en az 7 günlük geçmişi olan** kaynaklar katılır,
böylece yeni eklenen kaynak tabanı bozmaz. Aday şartı: en az 5 yazı, (varsa) en az 2 kaynak, Poisson z ≥ 3.
Örtüşen adaylardan (aynı kelimeyi paylaşan) yüksek x'li olan kalır; bölge başına en çok 8, x azalan.
`series` = son 14 günün x'i. Geçmişi olan kaynak yoksa o bölgenin gündemi **yazılmaz** (uydurma yok).

**Soğuk başlangıç.** Geri doldurma ile Wikipedia (3 bölge), HN ve Stack Overflow ilk koşuda 30 gün geçmişle
başlar; gündem bu nedenle ilk hafta yalnız Wikipedia en çok okunanlarına dayanır. RSS kaynakları 7. günden sonra
hesaba girer. GDELT geri doldurmayı destekler ama sık 429 döndüğü için güvenilmez. Geçmiş 90 günden kısa olduğu
sürece `early: true`.

**Teknoloji radarı.** Pay = teknolojiyi anan yazı / toplam yazı; hem son 7 günde hem karşılaştırma penceresinde
verisi olan kaynak kümesi üzerinden (kaynak karışımı değişince oran kaymasın). Karşılaştırma penceresi 90 gün
önceki 7 gün; geçmiş yetmezse **en eski 7 gün** (şimdilik böyle, `delta` buna göre). Durumlar:
- `up`: pay ≥ %30 arttı, son 7 günde ≥ 5 yazı, ≥ 3 farklı gün, **≥ 3 bağımsız kaynak**.
- `down`: pay ≥ %30 düştü, karşılaştırma penceresinde ≥ 10 yazı ve ≥ 3 gün.
- `flat`: |değişim| < %30 ve son 7 günde ≥ 10 yazı (hacme göre ilk 5).
- `new`: karşılaştırma penceresinde hiç yok, ilk görülme ondan sonra, ≥ 3 yazı, **≥ 3 bağımsız kaynak**.
`series` = son 30 günün 1000 yazı başına payı. `tarih` = 90 gün, yükselen/yerleşik/düşenden temsilciler.
Eksik gün önceki değeri taşır; ilk veriden önceki günler 0 (geçmiş yok anlamında).

## Yeni kaynak ekleme

1. Kullanım koşulunu ve `robots.txt`'i oku, `docs/KAYNAKLAR.md`'ye yaz. İzin doğrulanmadıysa `enabled: false`.
2. `pipeline/sources.json`'a ekle: `id`, `name`, `group`, `type`, `kind` (`news`/`tech`), `region`
   (`world`/`tr`/`us`), `lang` (`tr`/`en`), türün alanları (`url`, `query`, `project`...), `backfill`.
3. RSS ise kod gerekmez. Yeni tür için `fetchers.py`'ye `fetch_<tür>(src, http, start, end, day)` yaz (yazı
   listesi `[{"text", "tags"}]` döner, hata için `FetchError`), `FETCHERS`'a kaydet, `tests/fixtures/`'a küçük
   örnek yanıt ve teste ekle.
