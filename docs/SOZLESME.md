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

## Yayın

`main`'e her itme ve zamanlanmış çalışma sonrası Actions siteyi derler, GitHub Pages yayınlar (`.github/workflows/pages.yml`). Adres: `https://emrebhcc.github.io/nabiz/`. Site `data.json`'u göreli adresten çeker (`BASE_URL + "data.json"`).
