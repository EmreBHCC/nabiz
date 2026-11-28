# Nabız

İnternette en çok geçen kelimelerden günlük gündem (dünya, Türkiye, ABD) ve yazılarda geçen teknolojilerin yükselen / yerleşik / düşen / yeni sıralaması.

- Tasarım: EmreOS vault, `300-Projects/Nabiz/Design.md`
- Veri sözleşmesi: [`docs/SOZLESME.md`](docs/SOZLESME.md)
- Arayüz referansı (kabul edilmiş taslak): [`docs/referans/arayuz-taslak.html`](docs/referans/arayuz-taslak.html)

Yapı: `pipeline/` (Python, veri hattı ve puanlama) → `site/public/data.json` → `site/` (Astro, statik site) → GitHub Pages.

Şu an `data.json` örnek veridir (`"sample": true`).
