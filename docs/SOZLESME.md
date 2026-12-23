# Nabız veri sözleşmesi (v1)

Üç parça birbirini beklemeden çalışsın diye arayüzler burada sabitlenir. Değişiklik gerekirse önce bu dosya, sonra kod.

## Sahiplik (hangi iş hangi dosyaya yazar)

| Parça | Yazar | Yazdığı yer | Dokunmadığı yer |
| --- | --- | --- | --- |
| Veri hattı (`pipeline/`) | toplama, temizleme, sayım | `data/daily/*.json` (ham sayımlar) | `site/` |
| Çıkarım ve puanlama (`pipeline/`) | sapma, teknoloji durumu, `data.json` üretimi | `site/public/data.json`, `data/history/` | `site/src/` |
| Site (`site/`) | arayüz | `site/src/**` | `pipeline/`, `data/` |

Site yalnız `site/public/data.json` okur. Hat siteyi hiç çağırmaz. İki taraf arasındaki tek bağ bu dosyadır.

## Ham günlük sayım: `data/daily/YYYY-MM-DD.json` (hat yazar, çıkarım okur)

```json
{
  "date": "2026-11-28",
  "collectedAt": "2026-11-28T09:00:00Z",
  "sources": [
    { "id": "rss-tr", "region": "tr", "articles": 812, "terms": { "zam": 41, "derbi": 33 }, "techTerms": { "Rust": 4 } }
  ]
}
```

- `region`: `world`, `tr` veya `us`. `terms` temizlenmiş (küçük harf, ek indirgenmiş) kelime sayımı; `techTerms` sözlük eşlemesi sonrası teknoloji adı sayımı.
- Her kaynak bir gün için tek kayıt. Aynı gün yeniden çalışırsa dosya baştan yazılır, ekleme yapılmaz.

## Site verisi: `site/public/data.json` (çıkarım yazar, site okur)

```json
{
  "schema": 1,
  "sample": true,
  "early": true,
  "updatedAt": "2026-11-28T12:00:00Z",
  "totals": { "sources": 28, "articles": 41320, "words": 2100000 },
  "regions": { "world": "Dünya", "tr": "Türkiye", "us": "ABD" },
  "gundem": { "tr": [ { "word": "zam", "x": 12.6, "series": [14 sayı] } ] },
  "ayrisma": { "tr": ["zam"], "both": ["AI"], "us": ["tariff"] },
  "radar": {
    "up":   [ { "name": "AI ajanları", "delta": "+212%", "sources": 5, "series": [30 sayı] } ],
    "flat": [],
    "down": [],
    "new":  [ { "name": "MCP", "firstSeenDays": 6, "sources": 3, "series": [30 sayı] } ]
  },
  "tarih": { "days": 90, "series": [ { "key": "ai-ajanlari", "name": "AI ajanları", "values": [90 sayı] } ] },
  "kaynaklar": [ { "name": "Haber RSS · Türkiye", "scope": "…", "cadence": "günde 4 kez" } ]
}
```

Kurallar:

- `sample: true` iken site "ÖRNEK VERİ" rozetini gösterir. Gerçek veri geldiğinde hat `false` yazar; rozet buna bağlıdır, sabit metin değildir.
- `early: true` iken site "erken veri" notunu gösterir. Hat geçmiş 90 günden azsa `true` yazar.
- `x`: kelimenin bugünkü yoğunluğunun son 30 günlük ortalamasına oranı (çarpan). Bölge başına en çok 8 kelime, `x` azalan sırada.
- `radar.*[].delta`: 90 gün önceki paya göre yüzde değişim (metin, işaretli). `new` öğesinde yerine `firstSeenDays`.
- Bir teknoloji `up` ya da `new` sayılmak için en az 3 bağımsız kaynakta görünmeli (`sources >= 3`).
- `radar` ve `tarih` serilerinin birimi 1000 yazı başına yazıdır (binde); site yüzde gösterecekse 10'a böler.
- `series` elemanları sayı, en eski solda. Eksik gün için hat önceki değeri taşır, `null` yazmaz.
- Alan eksikse site çökmez: o bölümü gizler. Bilinmeyen alanı yok sayar. `schema` artarsa site eskiyi okumaya devam eder.

## Alt konular: "ne konuşuluyor" (`data/topics/`, `data.json` içinde `konular`)

Amaç: "yapay zekâ konuşuluyor" yerine "yapay zekâda en çok ne konuşuluyor". İlk sürüm yalnız yapay zekâ, yalnız Hacker News.

Günlük ham dosya `data/topics/YYYY-MM-DD.json` (hat yazar; gün ve pencere anlamı `data/daily` ile aynı):

```json
{ "date": "2026-12-22", "collectedAt": "…Z", "source": "hn", "area": "yapay-zeka", "scanned": 1230, "total": 262,
  "unmatched": 70, "topics": { "kodlama": { "count": 41, "terms": { "claude code": 9 } } },
  "unmatchedTerms": { "kelime": 4 },
  "examples": [ { "id": "46012345", "title": "…", "points": 120, "topics": ["kodlama"] } ] }
```

Site verisi, `data.json` içinde isteğe bağlı alan:

```json
"konular": [ { "key": "yapay-zeka", "name": "Yapay zekâ", "radarNames": ["Yapay zekâ (AI)"], "source": "Hacker News",
  "days": 7, "total": 1784, "unmatchedShare": 0.31,
  "topics": [ { "key": "kodlama", "name": "Kodlama", "count": 235, "share": 0.132, "delta": "+18%",
    "words": ["claude code", "copilot"],
    "examples": [ { "title": "…", "url": "https://news.ycombinator.com/item?id=46012345", "points": 585 } ] } ] } ]
```

- `share` ve `unmatchedShare` 0-1 arası orandır (binde ya da yüzde değil). Payda `total`: alana giren başlık sayısı.
- Bir başlık birden çok konuya girebilir; payların toplamı 1 etmek zorunda değildir, site bunu söyler.
- `delta`: son 7 günün payı ile önceki 7 günün payı arasındaki değişim (metin, işaretli). İki haftanın verisi eksikse ya da sayı küçükse alan yazılmaz, site "—" gösterir.
- `topics` `count` azalan sırada. `words` en çok 5, `examples` en çok 3. Örnek yoksa boş liste.
- `examples[].url` her zaman Hacker News tartışma sayfasıdır; gönderinin dış adresi yazılmaz. `title` dış metindir: site kaçışlar, İngilizce olduğunu `lang="en"` ile işaretler.
- `radarNames`: radarda bu alana açılan teknoloji adları.

## Yayın

`main`'e her itme ve zamanlanmış çalışma sonrası Actions siteyi derler, GitHub Pages yayınlar (`.github/workflows/pages.yml`). Adres: `https://emrebhcc.github.io/nabiz/`. Site `data.json`'u göreli adresten çeker (`BASE_URL + "data.json"`).
