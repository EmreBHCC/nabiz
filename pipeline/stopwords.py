"""Durak sözcükler ve haber kalıpları. Küçük harf, Türkçe kurallarıyla (ı/i) yazılmıştır."""

TR = set("""
a acaba ama ancak artık aslında az bana bazen bazı bazıları belki ben beni benim beri beş bile bin bir biraz birçok
biri birkaç birşey biz bize bizi bizim böyle böylece bu buna bunda bundan bunlar bunları bunların bunu bunun burada
bütün çok çünkü da daha dahi dair de defa değil diğer diye dolayı dolayısıyla dört edecek eden ederek edilen edildi
edilecek ediyor eğer elli en etmesi etti ettiği ettiğini fakat gibi göre halen hangi hatta hem henüz hep hepsi her
herhangi herkes hiç hiçbir için iki ile ilgili ise işte itibaren kadar karşın kendi kendine kendini ki kim kimse
mı mi mu mü nasıl ne neden nedenle nerde nerede nereye niye niçin o olan olarak oldu olduğu olduğunu olduklarını
olmadı olmadığı olmak olması olmayan olmaz olsa olsun olup olur olursa oluyor on ona ondan onlar onlara onları
onların onu onun otuz öyle pek rağmen sadece sanki şey siz sizi sizin son şu şuna şunda şundan şunu tarafından
trilyon tüm üç üzere var vardı ve veya ya yani yapacak yapılan yapılması yapıyor yaptı yaptığı yaptığını yedi yerine
yetmiş yine yirmi yoksa yüz zaten milyar milyon sonra önce yeni ilk büyük şöyle açıkladı açıklama dedi dediği belirtti
ifade etti oldu olacak oluştu geldi geçen bugün dün yarın şimdi yıl yılı yılında gün günü saat ay ayı hafta haftası
haber haberi haberleri haberler son dakika canlı izle video foto galeri fotoğraf fotoğrafları özel güncel yorum
ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık pazartesi salı çarşamba perşembe cuma
cumartesi pazar ise iken ilgisi bulunan bulundu yer yeri aldı alan alınan verdi veren göster gösterdi nedir neler
ne zaman kaç tl lira dolar euro yüzde
başka diğerleri arasında arasındaki arasından öncesi öncesinde sonrası sonrasında ardından boyunca
yapan yaparak yapmak yapılmış yapılacak yapıldı yaptığına söyleyen söyledi söylediği söylüyor
bildirdi bildiren aktardı belirten kaydetti ekledi getirdi edildiği gerçekleşti geçenlerde
film filmi filmleri dizi dizisi liste listesi sezon sezonu bölüm bölümleri filmografi diskografi vikipedi madde
""".split())

EN = set("""
a about above after again against all also am an and any are aren as at be because been before being below between
both but by can cannot could did do does doing don down during each few for from further had has have having he her
here hers herself him himself his how i if in into is it its itself just let me more most my myself no nor not now of
off on once only or other ought our ours ourselves out over own same she should so some such than that the their
theirs them themselves then there these they this those through to too under until up very was we were what when
where which while who whom why will with would you your yours yourself yourselves s t ll ve re d m
says said say new news live latest update updates breaking video videos watch photo photos gallery opinion analysis
report reports today yesterday tomorrow week weeks year years day days time first last one two three four five six
seven eight nine ten hundred thousand million billion percent per via get gets got make makes made take takes
even well become becomes became becoming still already yet however although though since while without
being done doing getting making took taken taking give gives gave given giving go goes went gone going
come comes came coming tell tells told saying seem seems seemed keep keeps kept
january february march april may june july august september october november december monday tuesday wednesday
thursday friday saturday sunday mr mrs ms dr us uk vs how what why who show ask hn pdf youtube wikipedia
film films series season episode episodes list lists filmography discography tv
""".split())

# Türkçe başlıklardaki İngilizce kalıplar. "can", "at", "on" gibi Türkçede
# bağımsız anlam taşıyan sözcükleri korumak için tüm EN listesini kullanma.
TR.update("""
the and of in ın into from with for to by an or that this these those which who what how when where
are was were been being have has had will would could should does did not as but also than about
after before between through without even well become becomes became becoming make makes made making
""".split())

# Haber/başlık kalıpları: bigram olarak sayılmaz.
BIGRAM_BLOCK = {
    "son dakika", "canlı yayın", "canlı izle", "breaking news", "live updates", "what we", "how to",
    "show hn", "ask hn", "tell hn", "in pictures",
}


def for_lang(lang: str) -> set[str]:
    return TR if lang == "tr" else EN
