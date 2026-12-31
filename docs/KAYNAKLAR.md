# Nabız kaynakları ve kullanım koşulları

Bizim kullanımımız (her kaynak buna göre değerlendirildi): **herkese açık, ücretsiz, reklamsız, ticari olmayan
kişisel proje sitesi** (`https://emrebhcc.github.io/nabiz/`). Yalnız **sayım ve kelime istatistiği** yayınlanır
(kelime/teknoloji adı, kaç yazıda geçtiği, oranlar). **Metin, başlık, özet, bağlantı yayınlanmaz, arşivlenmez**;
ham sayımlar `data/daily/` altında yalnız sayı olarak tutulur.

Kural: izin açıkça doğrulanamayan, koşulu yasaklayan ya da `robots.txt`'i engelleyen kaynak **kapalıdır**
(`pipeline/sources.json` içinde `enabled: false`). Koşullar 2026-11-28'de okundu; kaynak bağlantısı her satırda.
"Yorum" diye işaretli kısımlar hukuki görüş değil, bizim okumamızdır.

İstek nezaketi (hepsi için): User-Agent `nabiz-bot/0.1 (+https://github.com/EmreBHCC/nabiz)` (kişisel bilgi yok),
host başına en az 1 sn ara (kaynağın istediği daha uzunsa o), 30 sn zaman aşımı, 429/5xx'te tek yeniden deneme,
aynı koşuda ikinci 429'da o host bırakılır. RSS ve web adresleri için `robots.txt` denetlenir; API uçları
(Wikimedia, Algolia, Stack Exchange, GDELT) kendi API koşullarıyla programatik erişim için sunulduğundan
robots yerine API koşuluna uyulur.

## Açık kaynaklar

| Kaynak | Adres | Kullanım koşulu (kaynak) | Limit | Bizim kullanım izinli mi |
| --- | --- | --- | --- | --- |
| BBC News (World, US & Canada, Technology, BBC Türkçe) | `feeds.bbci.co.uk/news/world/rss.xml`, `.../news/world/us_and_canada/rss.xml`, `.../news/technology/rss.xml`, `feeds.bbci.co.uk/turkce/rss.xml` | "We encourage the use of BBC News feeds as part of a website, however, we do require that the proper format and attribution is used when BBC News content appears. The attribution text should read 'BBC News'... You may not use any BBC logo." [bbc.co.uk/news/10628494](https://www.bbc.co.uk/news/10628494) | belirtilmemiş; host başına 1 sn | **Evet.** Web sitesinde kullanım teşvik ediliyor; biz içerik bile göstermiyoruz. Kaynak listesinde "BBC News" adı geçer, logo yok. BBC Türkçe aynı BBC akış politikası altında (ayrı Türkçe koşul sayfası bulunamadı). robots.txt izinli. |
| NPR News, NPR Technology | `feeds.npr.org/1001/rss.xml`, `feeds.npr.org/1019/rss.xml` | "You may display, excerpt from, and link to the Content Feeds on your personal site or application..." ; koşul: "personal noncommercial use", atıf "NPR", içerik değiştirilmez/satılmaz. [npr.org terms of use](https://www.npr.org/about-npr/179876898/terms-of-use) | belirtilmemiş | **Evet (yorum).** Kişisel, ticari olmayan site; akış içeriği gösterilmiyor, yalnız sayım. "derivative work" yasağı metin türevleri içindir; sayım istatistiği metin üretmez. Atıf: kaynak listesinde "NPR". robots.txt yok (404). |
| ProPublica | `propublica.org/feeds/propublica/main` | "you can republish our articles for free under a Creative Commons license" (CC BY-NC-ND) [propublica.org/steal-our-stories](https://www.propublica.org/steal-our-stories) | belirtilmemiş | **Evet.** Ticari olmayan yeniden yayın bile serbest; biz yalnız sayıyoruz. Hacim düşük (haftada birkaç yazı). |
| The Conversation (US, Global) | `theconversation.com/us/articles.atom`, `theconversation.com/global/articles.atom` | "We... publish all our work under a Creative Commons — Attribution/No Derivatives license" [theconversation.com/us/republishing-guidelines](https://theconversation.com/us/republishing-guidelines) | belirtilmemiş | **Evet.** Hacim düşük. |
| Global Voices | `globalvoices.org/feed/` | "all content created by Global Voices is published under a Creative Commons Attribution-Only license" [globalvoices.org attribution policy](https://globalvoices.org/about/global-voices-attribution-policy/) | belirtilmemiş | **Evet.** |
| Wikipedia en çok okunanlar (Wikimedia Analytics API) | `wikimedia.org/api/rest_v1/metrics/pageviews/top/{tr,en}.wikipedia/...`, `.../top-per-country/US/...` | "Data provided by the API is available under the CC0 1.0 license"; User-Agent zorunlu, iletişim bilgisi URL olabilir; "wait for each request to finish before sending another". [Access policy](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html) | sıralı istek; host başına 1 sn | **Evet.** CC0. Not: `top-per-country/TR` 404 döner (Türkiye ülke verisi API'de yüklü değil, mahremiyet listesi; [country data](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/concepts/country-data.html)); Türkiye için **Türkçe Vikipedi** (`tr.wikipedia`) en çok okunanlar kullanılır, okurların ülkesi doğrulanmadı. Veri ~1 gün gecikmeli: D günü dosyası D-1 sayfa görüntülemesini taşır. Geçmiş: 2015'ten beri, geri doldurma destekli. |
| GDELT DOC 2.0 API | `api.gdeltproject.org/api/v2/doc/doc` | "all datasets released by the GDELT Project are available for unlimited and unrestricted use for any academic, commercial, or governmental use of any kind without fee... any use or redistribution of the data must include a citation to the GDELT Project and a link" [gdeltproject.org/about.html](https://www.gdeltproject.org/about.html) | "Please limit requests to one every 5 seconds" (429 gövdesi); bizde 10 sn | **Evet.** Atıf: kaynak listesinde "GDELT" (site bağlantıyı göstermeli: arayüz ajanına not). **Pratikte sık 429**: 2026-11-28 yerel denemelerde istekler çoğunlukla 429 aldı, bir kez `gdelt-tr` başarılı oldu. Hat atlar, çökmez. Son 3 ay geri doldurma destekli (429 izin verirse). `-sourcecountry:US` sorgu sözdizimi doğrulanmadı. |
| Hacker News Search (Algolia) | `hn.algolia.com/api/v1/search_by_date` | Herkese açık, anahtarsız API; tek koşul hız sınırı: "We are limiting the number of API requests from a single IP to 10,000 per hour." [hn.algolia.com/api](https://hn.algolia.com/api) | 10.000/saat/IP; günde ~2-40 istek atıyoruz | **Evet (yorum).** API programatik kullanım için sunulmuş, kısıt yalnız hız; ayrı veri lisansı yazmıyor (doğrulanmadı). Başlıkları sayıyor, örnek başlıkları gösteriyor ve HN tartışma sayfalarına bağlantı veriyoruz. Tarih aralığıyla geri doldurma destekli. |
| Stack Overflow (Stack Exchange API) | `api.stackexchange.com/2.3/questions` | "All Applications must ensure they visually indicate that the Stack Exchange Network is the source of the content provided through the API Services." [API Terms of Use](https://stackoverflow.com/legal/api-terms-of-use); anahtarsız IP kotası, `backoff` alanına uyulmalı, aynı isteği dakikada birden sık atmamak [throttle](https://api.stackexchange.com/docs/throttle) | anahtarsız ~300 istek/gün/IP; koşu başına ≤5 | **Evet.** Atıf: kaynak listesinde "Stack Overflow (Stack Exchange API)". Soru başlığı + etiket sayılır; etiketler teknoloji eşlemesinin en temiz sinyali (C, R gibi tek harfliler yalnız buradan). Not: 2026'da günde yalnız ~25-40 yeni soru dönüyor (hacim düşük). |

## Kapalı kaynaklar

| Kaynak | Adres | Neden kapalı (kaynak) |
| --- | --- | --- |
| arXiv API | `export.arxiv.org/api/query` | API koşulları metadata için CC0 ve izinli ([arXiv API ToU](https://info.arxiv.org/help/api/tou.html), 3 sn'de 1 istek), **ama** `export.arxiv.org/robots.txt` = `User-agent: * / Disallow: /`. Kuralımız robots engelini aşmamak; çelişki çözülene kadar kapalı. **Karar Emre'de**: arXiv'e e-posta ile sormak ya da OAI-PMH/toplu veri yolunu (S3 bulk) incelemek. |
| Anadolu Ajansı | `aa.com.tr/tr/rss/...` | "Anadolu Ajansının yayımladığı haber... abone olmayanlar tarafından hiçbir şekilde kullanılamaz" [AA Yasal Uyarı](https://www.aa.com.tr/tr/ayrimcilikhatti/p/yasal-uyari) |
| TRT Haber | `trthaber.com/manset_articles.rss` | "materyal ve verilerin bireysel amaçlar dışında kullanamayacağını... stok, arşiv yapılarak kullandırılmayacağını" (md. 5.2) [Kullanım Şartları](https://www.trthaber.com/kullanim-sartlari.html) |
| Hürriyet | `hurriyet.com.tr/rss/anasayfa` | "haber içerikleri izin alınmadan, kaynak gösterilerek dahi iktibas edilemez" (site altbilgisi, [hurriyet.com.tr/rss](https://www.hurriyet.com.tr/rss)); veri/istatistik kullanımı için izin yok |
| Sözcü | `sozcu.com.tr/feeds-rss-category-sozcu` | "İzin alınmadan, kaynak gösterilerek dahi iktibas edilemez." (altbilgi, [sozcu.com.tr](https://www.sozcu.com.tr/)) |
| NTV | `ntv.com.tr/gundem.rss` | RSS sayfası yalnız okuma için ("NTV RSS'lerine üye olarak... haberlere ulaşabilirsiniz", [ntv.com.tr/rss](https://www.ntv.com.tr/rss)); otomatik/istatistik kullanım izni bulunamadı: **doğrulanmadı** |
| Cumhuriyet | `cumhuriyet.com.tr/rss/son_dakika.xml` | Akış koşulu bulunamadı: **doğrulanmadı** |
| Bloomberg HT | `bloomberght.com/rss` | Kullanım koşulunda türev eser/ürün geliştirme yasağı (altbilgi metni, [bloomberght.com](https://www.bloomberght.com/)); RSS izni bulunamadı |
| DW Türkçe, DW English | `rss.dw.com/rdf/rss-tur-all`, `rss.dw.com/rdf/rss-en-all` | Web sitesinde kullanım e-postayla başvuru ve sözleşme ister; "Our terms allow you to use the content on your page but not to archive it" [DW RSS](https://learngerman.dw.com/en/everything-on-rss/a-2925619), [DW GTC](https://www.dw.com/en/general-terms-and-conditions-german-news-service/a-18507160) |
| Euronews Türkçe | `tr.euronews.com/rss` | "personal, non-commercial home use only... the use of any such material on any other website... is prohibited" [Euronews T&C](https://www.euronews.com/terms-and-conditions) |
| The New York Times | `rss.nytimes.com/...` | RSS yalnız "personal use in a news reader or as part of a non-commercial blog"; koşullarda "You may not use, license, publish, aggregate, archive..." [nytimes.com/rss](https://www.nytimes.com/rss), [RSS T&C](https://archive.nytimes.com/www.nytimes.com/services/xml/rss/termsconditions.html) |
| Fox News | `moxie.foxnews.com/...` | "you may not and shall not copy, data mine, scrape..." [foxnews.com/terms-of-use](https://www.foxnews.com/terms-of-use) |
| ABC News | `abcnews.go.com/abcnews/topstories` | Disney koşulları: robot/script ile "data mining or web scraping or otherwise compiling... any collection of data" yasak [disneytermsofuse.com](https://disneytermsofuse.com/english/) |
| CBS News | `cbsnews.com/latest/rss/main` | Koşul sayfasına erişilemedi (Paramount koşul adresi 404): **doğrulanmadı** |
| PBS NewsHour | `pbs.org/newshour/feeds/rss/headlines` | Koşul sayfası bot'a 403: **doğrulanmadı** |
| Al Jazeera English | `aljazeera.com/xml/rss/all.xml` | "any automated technology... to analyse any portion of the Service... for the purpose of identifying trends, correlations or patterns" yasak [Al Jazeera T&C](https://www.aljazeera.com/terms-and-conditions) |
| The Guardian | `theguardian.com/world/rss` | "You can use our RSS feeds for personal, non-commercial purposes using a third-party content aggregator" [Guardian Help](https://help.theguardian.com/article/how-do-i-use-the-guardian-s-rss-feeds); herkese açık site kişisel okuma değil. (Guardian Open Platform anahtar ister: kural dışı.) |
| France 24 | `france24.com/en/rss` | RSS sayfası yalnız okuyucuya abone olmayı anlatıyor ([france24.com/en/rss-feeds](https://www.france24.com/en/rss-feeds)); izin bulunamadı: **doğrulanmadı** |
| UN News | `news.un.org/feed/...` | `robots.txt` akış yolunu engelliyor (2026-11-28 denetimi) |
| TechCrunch, The Verge | `techcrunch.com/feed/`, `theverge.com/rss/index.xml` | Akış/istatistik izni bulunamadı (Yahoo / Vox Media genel koşulları): **doğrulanmadı** |
| Ars Technica | `feeds.arstechnica.com/...` | Condé Nast: "copy, harvest, crawl, index, scrape, spider, mine... any Content" yasak [condenast.com/user-agreement](https://www.condenast.com/user-agreement) |
| Webrazzi | `webrazzi.com/feed/` | `robots.txt` akış yolunu engelliyor (2026-11-28 denetimi) |
| ShiftDelete.Net | `shiftdelete.net/feed` | Akış/istatistik izni bulunamadı: **doğrulanmadı** |
| dev.to (Forem API) | `dev.to/api/articles` | API anahtarsız açık, ama site koşulu: "non-commercial transitory viewing only... you may not: use the materials... for any public display" [dev.to/terms](https://dev.to/terms); istatistiğe izin açık değil: **doğrulanmadı** |
| OSS Insight | `api.ossinsight.io/v1/trends/repos` | Hizmet **2026-12-04'te kapanıyor**, API `410 Gone` dönecek [duyuru](https://ossinsight.io/blog/ossinsight-is-shutting-down) |
| Reddit, X, ücretli/anahtarlı haber API'leri (NewsAPI, GNews, Guardian Open Platform) | | Görev kuralı gereği eklenmedi. |

## Yeni kaynak eklerken

1. Koşulu oku (RSS sayfası, kullanım şartı, API koşulu), `robots.txt`'i denetle.
2. Bu dosyaya satır ekle: adres, koşuldan alıntı + bağlantı, limit, bizim kullanımın izinli olup olmadığı.
3. `pipeline/sources.json`'a ekle; izin doğrulanmadıysa `enabled: false`.

## GitHub proje örneklemi (31 Aralık 2026)

[GitHub GraphQL API](https://docs.github.com/en/graphql) üzerinden açık depoların dil ölçümleri ve bağımlılık bildirimleri incelenir. [API koşulları](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#h-api-terms) ve [bilgi kullanımı](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies#7-information-usage-restrictions) kapsamındaki bu açık istatistikte ham dosya, kullanıcı bilgisi ve depo kimliği kaydedilmez. Ardışık sorgular arasında en az bir saniye var.

Genel arama ve topic:ai aramasında son 30 takvim günü içinde push yapılmış, en az 100 yıldızlı, çatallanmış veya arşivlenmiş olmayan açık depoların yıldız sırasına göre ilk 200 sonucu incelenir. İki grup örtüşebilir. Desteklenen kök paket dosyalarından bağımlılık okunabilen ve dil bilgisi olan depolar paydadır. GitHub genelini temsil etmez.
