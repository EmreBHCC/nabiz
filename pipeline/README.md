# Nabız veri hattı (`pipeline/`)

İki adım (sözleşme: `docs/SOZLESME.md`):

1. **Toplama** `python -m pipeline.collect` → `data/daily/YYYY-MM-DD.json` (kaynak başına ham sayım) ve HN için `data/topics/YYYY-MM-DD.json`.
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
- Son 30 güne kadar eksik dosyalar ve eksik kaynaklar kontrol edilir. Wikipedia, HN ve Stack Overflow
  için yalnız eksik kayıtlar eklenir. Mevcut kayıtlar ve toplama zamanı korunur. Wikipedia D günü için
  canlı koşudaki gibi D−1'i sorgular. HN ve Stack Overflow için canlı toplama zamanından önceki 24 saat,
  arşivden oluşturulan günlerde tam UTC günü kullanılır. RSS ve sık 429 dönen GDELT geçmişte sorgulanmaz.

## Yapay zekâ alt konuları (`topics.py`, `topics.json`)

- HN çekimi iki sayım için ortaktır. `topics` dizini `--out-dir` ile seçilen günlük dizinin yanındadır.
  HN başarılıysa bugünün konu dosyası yenilenir. Geçmişte aynı pencereyle yalnız eksik konu dosyaları
  tamamlanır (en çok 14 gün, `--backfill-days 0` ile kapalı). Günlük sayım zaten varsa yalnız HN çekilir.
- Sözlükte `area` doğrudan, `ambiguous` ise `context` ile birlikte alanı belirler. Her konu için
  `pattern` aranır, `exclude` eşleşirse konu elenir. Kalıplar sözcük sınırlarında, büyük/küçük harf
  ayrımı olmadan uygulanır. Bir başlık birden çok konuya sayılabilir. Genel sözcükler elendikten sonra
  tekil ve çoğul biçimler basit İngilizce son ek kurallarıyla birleştirilir. Sözcükler ve bitişik
  iki sözcüklü ifadeler başlık başına bir kez sayılır. Sürümler korunur (`gpt-6.3 astra`, `deepseek v4.1`).
- Haftalık `words` seçiminde genel terimler ve konunun `stop` listesindekiler elenir. Tek sözcükler
  en az üç başlıkta, sürümlü veya belirli isimlerle biten ifadeler en az iki, diğer ifadeler en az üç
  başlıkta geçmelidir. Konu içi sıklık, diğer konu-başlık eşleşmelerindeki sıklığın en az 1,3 katı
  olmalıdır (diğerlerindeki sayıya 1 eklenir). Tek konu varsa bu karşılaştırma atlanır.
  Sıralama başlık sayısı × log₂(1 + en fazla 12 ile sınırlanan sıklık oranı) ile yapılır.
  İfadeler 2,5, sürümlü ifadeler 3,5 katsayısı alır. Ortak sözcük içermeyen en çok beş sonuç gösterilir.
  Eski günlükler okunur, içermedikleri ifadeler geriye dönük üretilemez.
- Son yedi takvim gününde alana giren başlık yoksa `konular` yazılmaz. Payda eşleşmeyenler dahil
  tüm alan başlıklarıdır. `days` mevcut gün sayısıdır. İki hafta da tam ve her birinde konu en az
  10 kez geçmişse `delta` payın göreli değişimidir (yeni pay / eski pay − 1).
- Son haftada en az 10 puanlı HN gönderilerinden `example` kalıbına uyanlar puan sırasıyla seçilir.
  Aynı kimlik veya sözcük kümelerinde en az %65 Jaccard benzerliği tekrar sayılır. Eşleşen konular
  arasında önce en az örneği olan, eşitlikte daha az başlığı olan seçilir. Bağlantı HN tartışmasına gider.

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
bugünkü yazı sayısı × kelimenin s'deki önceki 30 günlük payı. **En az 7 günlük geçmişi olan** kaynakların
beklentileri toplanır ve toplam en az 1 alınır. Böylece terimin hiç geçmediği kaynaklar x'i düşürmez.
Poisson z = (gözlenen − beklenen) / √beklenen en az 3, gösterilen x ise 1'den büyük olmalı.
İki veya daha çok kaynakta toplam 4 yazı yeterli. Tek kaynakta ek destek için en az 5 yazı gerekir.
Durak sözcükleri içeren terimler eski günlük dosyalar okunurken de elenir. Türkçe için yaygın İngilizce
işlev sözcükleri de süzülür. Bir bigram her iki kelimenin de günlük belge sayısının en az %75'ini
açıklıyorsa kelimeler bağlanır. Zincir boyunca bağlı kelimelerden ve örtüşen adaylardan x'i en yüksek
olan kalır. Eşitlikte alfabetik sıra kullanılır. Bölge başına en çok 8 terim azalan x ile gösterilir.
`series` = son 14 günün x'i. Geçmişi olan kaynak yoksa o bölgenin gündemi **yazılmaz** (uydurma yok).

**Soğuk başlangıç.** Geri doldurma ile Wikipedia (3 bölge), HN ve Stack Overflow ilk koşuda 30 gün geçmişle
başlar; gündem bu nedenle ilk hafta yalnız Wikipedia en çok okunanlarına dayanır. RSS kaynakları 7. günden sonra
hesaba girer. GDELT geri doldurmayı destekler ama sık 429 döndüğü için güvenilmez. Geçmiş 90 günden kısa olduğu
sürece `early: true`.

**Teknoloji radarı.** Pay = teknolojiyi anan yazı / toplam yazı; hem son 7 günde hem karşılaştırma penceresinde
mevcut günlerin yarısından fazlasında görülen ortak kaynaklar üzerinden hesaplanır. Bu kümeden bir kaynak
eksikse gün pencere hesabına girmez ve iki seri de önceki değeri taşır. Karşılaştırma penceresi 90 gün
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

## Yapay zekâ ve diller

Her HN koşusunda stack.py son 24 saatin başlıklarını tarar. data/stack altında yalnız eşleşen gönderilerin kimliği, puanı ve etiketleri saklanır. Son yedi tarihin taramaları birleştirilir. Saat kaymaları yüzünden aralarda boşluklar olabilir. Aynı kimlik tekrar görülürse son kayıt geçerlidir. Bir başlık birden fazla gruba girebilir. Örneğin Claude Code hem araç hem Claude ailesi olarak görünür. AI filtresi konuların alan sözlüğüne ek olarak belirgin teknoloji adlarını da tanır.

data.json içindeki stack.days tarama sayısıdır. stack.groups altında tools, models, methods, languages ve aiLanguages için en fazla sekiz satır gelir. name etiket, count benzersiz başlık sayısı, example en yüksek puanlı örneğin HN kimliğidir. Her grafikte en uzun çubuk o listenin en yüksek değeridir. Sözlük eşleşmesi başlıklarda açıkça belirtilmeyen teknolojileri yakalayamaz.

## GitHub projeleri

GH_TOKEN ortam değişkeniyle python -m pipeline.github_sample çalışır. Pages iş akışı zamanlanmış koşularda otomatik GitHub belirtecini yalnız bu adıma verir. Her UTC gününde ilk başarılı tarama geçerli. Hata olursa önceki tarih ve sayılar korunur. data/github.json tarih ve general ile ai gruplarını içerir. Her grupta scanned taranan depo sayısı, count ortak payda, primary ana dil, languages GitHub dil ölçümünde en az yüzde beş paya sahip diller, tech ve ai ise takip edilen doğrudan paketlerdir. Her satırdaki count o adı taşıyan benzersiz depo sayısıdır. Bir depoda birden fazla dil ve paket olabilir. Örneklem için docs/KAYNAKLAR.md dosyasına bak.
