# Nabız sitesi (Astro, statik)

Görünüm kaynağı: `docs/referans/arayuz-taslak.html` (kabul edilmiş taslak). Veri: yalnız `public/data.json` (şema `docs/SOZLESME.md`).

```sh
npm ci
npm run dev       # http://localhost:4321/nabiz/
npm run build     # dist/
npm run preview
```

## Yapı

- `src/styles/tokens.css` renk, yazı tipi, ölçü jetonları (açık + koyu tema). `base.css` sahne düzeni, animasyon, ortak sınıflar.
- `src/components/scenes/*.astro` her sahnenin işaretlemesi ve kendi stili.
- `src/scripts/scenes/*.js` her sahnenin çizicisi: `render(data)` false dönerse ya da hata atarsa sahne gizlenir.
- `src/scripts/app.js` `data.json`'u `BASE_URL + "data.json"` adresinden çeker, sahneleri çizer, 5 dakikada bir yeniler, sahne takibini yürütür.

## Yeni sahne eklemek

1. `src/components/scenes/Yeni.astro`: `<section class="scene" id="s6" data-idx="6" data-title="…">`, stil `<style is:global>` içinde, yalnız jeton renkleri.
2. `src/scripts/scenes/yeni.js`: `export function render(d) { … }`; alan eksikse `false` döndür.
3. `src/pages/index.astro` ve `app.js` içindeki `SCENES` listesine ekle; ışık konumu için `base.css`'e `body[data-scene="6"]` satırı.
