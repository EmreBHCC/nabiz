"""Kaynak türü başına çekiciler. Her biri [start, end) UTC penceresindeki yazıları döner:
[{"text": "...", "tags": [...]}]. Hata durumunda FetchError atar; çağıran kaynağı atlar.
"""
from __future__ import annotations

import calendar
import html
import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import unquote

import feedparser

from .net import FetchError, Http
from .text import clean_html

UTC = timezone.utc


def _ts(dt: datetime) -> int:
    return int(dt.timestamp())


# --- RSS -----------------------------------------------------------------------------------------

def parse_feed(content: bytes, start: datetime, end: datetime) -> list[dict]:
    f = feedparser.parse(content)
    if f.bozo and not f.entries:
        raise FetchError(f"akış çözülemedi: {type(f.bozo_exception).__name__}")
    docs = []
    for e in f.entries:
        tm = e.get("published_parsed") or e.get("updated_parsed")
        if tm is not None:
            dt = datetime.fromtimestamp(calendar.timegm(tm), UTC)
            if not (start <= dt < end):
                continue
        # tarihsiz öğe: akış anlık olduğundan pencereye alınır
        title = clean_html(e.get("title", ""))
        summary = clean_html(e.get("summary", ""))
        tags = [t.get("term", "") for t in e.get("tags", []) if t.get("term")]
        docs.append({"text": (title + ". " + summary).strip(), "tags": tags})
    return docs


def fetch_rss(src: dict, http: Http, start: datetime, end: datetime, day: date) -> list[dict]:
    r = http.get(src["url"])
    return parse_feed(r.content, start, end)


# --- GDELT DOC 2.0 -------------------------------------------------------------------------------

def parse_gdelt(r_text: str, content_type: str | None) -> list[dict]:
    if "json" not in (content_type or "") and not r_text.lstrip().startswith("{"):
        raise FetchError("GDELT JSON yerine metin döndü: " + r_text.strip()[:80])
    import json
    try:
        j = json.loads(r_text)
    except ValueError:
        raise FetchError("GDELT JSON çözülemedi")
    return [{"text": a.get("title", ""), "tags": []} for a in j.get("articles", []) if a.get("title")]


def fetch_gdelt(src: dict, http: Http, start: datetime, end: datetime, day: date) -> list[dict]:
    http.set_interval("api.gdeltproject.org", 10.0)  # GDELT: "one request every 5 seconds"; pay bırak
    if hasattr(http, "retry_waits"):
        http.retry_waits["api.gdeltproject.org"] = 30.0  # 429 sonrası uzun bekle, ikinci 429'da koşu boyu bırak
    params = {
        "query": src["query"], "mode": "ArtList", "format": "json", "maxrecords": 250, "sort": "DateDesc",
        "startdatetime": start.strftime("%Y%m%d%H%M%S"), "enddatetime": (end - timedelta(seconds=1)).strftime("%Y%m%d%H%M%S"),
    }
    r = http.get("https://api.gdeltproject.org/api/v2/doc/doc", params=params, check_robots=False)
    return parse_gdelt(r.text, r.headers.get("content-type"))


# --- Wikipedia (Wikimedia Analytics API) -----------------------------------------------------------

_NS = re.compile(r"^(?:Special|Özel|Wikipedia|Vikipedi|File|Dosya|Portal|Help|Yardım|Category|Kategori|Template|Şablon|"
                 r"User|Kullanıcı|Talk|Tartışma|Main_Page|Anasayfa|Ana_Sayfa|MediaWiki|Module|Modül)(?::|$)", re.I)


def wiki_day(day: date) -> date:
    """Günlük dosya D için Wikipedia'nın tamamlanmış son günü (D-1) kullanılır; veri ~1 gün gecikmeli yüklenir."""
    return day - timedelta(days=1)


def parse_wiki(j: dict, project: str | None) -> list[dict]:
    items = j.get("items") or []
    if not items:
        return []
    docs = []
    for a in items[0].get("articles", []):
        if project and a.get("project") and a["project"] != project:
            continue
        t = unquote(a.get("article", ""))
        if not t or t == "-" or _NS.match(t):
            continue
        docs.append({"text": t.replace("_", " "), "tags": []})
    return docs


def fetch_wikipedia(src: dict, http: Http, start: datetime, end: datetime, day: date) -> list[dict]:
    d = wiki_day(day)
    ymd = f"{d.year}/{d.month:02d}/{d.day:02d}"
    base = "https://wikimedia.org/api/rest_v1/metrics/pageviews"
    if src.get("country"):
        url = f"{base}/top-per-country/{src['country']}/all-access/{ymd}"
    else:
        url = f"{base}/top/{src['project']}/all-access/{ymd}"
    r = http.get(url, check_robots=False)
    return parse_wiki(r.json(), src.get("project"))


# --- Hacker News (Algolia) -----------------------------------------------------------------------

def parse_hn(j: dict) -> list[dict]:
    return [{"text": h["title"], "tags": [], "id": h.get("objectID"), "points": h.get("points")}
            for h in j.get("hits", []) if h.get("title")]


def fetch_hn(src: dict, http: Http, start: datetime, end: datetime, day: date) -> list[dict]:
    docs: list[dict] = []
    lo, hi = _ts(start), _ts(end)
    # Algolia sayfalamayı 1000 sonuçla sınırlar; pencereyi zaman dilimlerine bölerek gez.
    while lo < hi:
        params = {"tags": "story", "numericFilters": f"created_at_i>={lo},created_at_i<{hi}", "hitsPerPage": 1000}
        r = http.get("https://hn.algolia.com/api/v1/search_by_date", params=params, check_robots=False)
        j = r.json()
        hits = j.get("hits", [])
        docs.extend(parse_hn(j))
        if len(hits) < 1000:
            break
        hi = min(h["created_at_i"] for h in hits)  # en eski görülenin altına in
    return docs


# --- arXiv ---------------------------------------------------------------------------------------

def parse_arxiv(content: bytes) -> tuple[list[dict], int]:
    f = feedparser.parse(content)
    total = int(f.feed.get("opensearch_totalresults", 0) or 0)
    docs = []
    for e in f.entries:
        tags = [t.get("term", "") for t in e.get("tags", [])]
        docs.append({"text": (e.get("title", "") + ". " + e.get("summary", "")).replace("\n", " "), "tags": tags})
    return docs, total


def fetch_arxiv(src: dict, http: Http, start: datetime, end: datetime, day: date) -> list[dict]:
    http.set_interval("export.arxiv.org", 3.1)  # arXiv ToU: en çok 3 saniyede bir istek
    cats = " OR ".join(f"cat:{c}" for c in src["categories"])
    rng = f"[{start.strftime('%Y%m%d%H%M')} TO {(end - timedelta(minutes=1)).strftime('%Y%m%d%H%M')}]"
    q = f"({cats}) AND submittedDate:{rng}"
    docs: list[dict] = []
    page, cap = 1000, 4000
    for off in range(0, cap, page):
        r = http.get("https://export.arxiv.org/api/query", params={"search_query": q, "start": off, "max_results": page})
        got, total = parse_arxiv(r.content)
        docs.extend(got)
        if not got or off + page >= total:
            break
    return docs


# --- Stack Exchange ------------------------------------------------------------------------------

def parse_se(j: dict) -> list[dict]:
    return [{"text": html.unescape(q.get("title", "")), "tags": q.get("tags", [])} for q in j.get("items", [])]


def fetch_stackexchange(src: dict, http: Http, start: datetime, end: datetime, day: date) -> list[dict]:
    docs: list[dict] = []
    for page in range(1, 6):  # anahtarsız kota günde 300 istek; koşu başına en çok 5
        params = {"site": src["site"], "fromdate": _ts(start), "todate": _ts(end) - 1, "pagesize": 100, "page": page,
                  "order": "desc", "sort": "creation"}
        r = http.get("https://api.stackexchange.com/2.3/questions", params=params, check_robots=False)
        j = r.json()
        docs.extend(parse_se(j))
        if j.get("backoff"):
            http.set_interval("api.stackexchange.com", float(j["backoff"]) + 1)
        if not j.get("has_more"):
            break
    return docs


FETCHERS = {
    "rss": fetch_rss,
    "gdelt": fetch_gdelt,
    "wikipedia": fetch_wikipedia,
    "hn": fetch_hn,
    "arxiv": fetch_arxiv,
    "stackexchange": fetch_stackexchange,
}
