import json
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

from pipeline.collect import enabled_sources, run_day
from pipeline.net import FetchError, Http
from pipeline.tech import TechMatcher

UTC = timezone.utc
DAY = date(2026, 11, 28)
S0 = datetime(2026, 11, 28, tzinfo=UTC)

SOURCES = [
    {"id": "a", "type": "fake", "kind": "news", "region": "tr", "lang": "tr", "enabled": True},
    {"id": "b", "type": "fake", "kind": "tech", "region": "world", "lang": "en", "enabled": True},
    {"id": "c", "type": "boom", "kind": "news", "region": "us", "lang": "en", "enabled": True},
]


def make_fetchers(texts_a):
    def fake(src, http, start, end, day):
        if src["id"] == "a":
            return [{"text": t} for t in texts_a]
        return [{"text": "Rewriting the parser in Rust"}, {"text": "Python tips"}]

    def boom(src, http, start, end, day):
        raise FetchError("HTTP 503", 503)

    return {"fake": fake, "boom": boom}


def test_failed_source_skipped_not_fatal(tmp_path):
    path, failed, recs = run_day(DAY, S0, S0 + timedelta(days=1), SOURCES, Http(), TechMatcher(), tmp_path,
                                 make_fetchers(["Asgari ücret açıklandı", "Asgari ücret zammı"]))
    assert failed == {"c": "HTTP 503"}
    assert [r["id"] for r in recs] == ["a", "b"]
    body = json.loads(path.read_text(encoding="utf-8"))
    assert body["date"] == "2026-11-28" and body["collectedAt"].endswith("Z")
    a = body["sources"][0]
    assert set(a) == {"id", "region", "articles", "terms", "techTerms"}
    assert a["articles"] == 2 and a["terms"]["asgari ücret"] == 2
    assert body["sources"][1]["techTerms"]["Rust"] == 1


def test_same_day_rewrites_not_appends(tmp_path):
    f1 = make_fetchers(["Asgari ücret açıklandı"] * 3)
    f2 = make_fetchers(["Kar yağışı başladı"])
    run_day(DAY, S0, S0 + timedelta(days=1), SOURCES, Http(), TechMatcher(), tmp_path, f1)
    p, _, _ = run_day(DAY, S0, S0 + timedelta(days=1), SOURCES, Http(), TechMatcher(), tmp_path, f2)
    body = json.loads(p.read_text(encoding="utf-8"))
    ids = [s["id"] for s in body["sources"]]
    assert ids == ["a", "b"]  # her kaynak tek kayıt
    a = body["sources"][0]
    assert a["articles"] == 1 and "asgari" not in a["terms"] and "kar yağışı" in a["terms"]
    assert len(list(tmp_path.glob("*.json"))) == 1


def test_nothing_written_when_all_fail(tmp_path):
    p, failed, recs = run_day(DAY, S0, S0 + timedelta(days=1), [SOURCES[2]], Http(), TechMatcher(), tmp_path,
                              make_fetchers([]))
    assert p is None and not list(tmp_path.iterdir())


def test_enabled_sources_filters_disabled_and_unknown_types():
    cfg = {"sources": [dict(SOURCES[0], type="rss"), dict(SOURCES[1], type="rss", enabled=False),
                       dict(SOURCES[2], type="nope")]}
    assert [s["id"] for s in enabled_sources(cfg)] == ["a"]


def test_backfill_partial_day_once(tmp_path, monkeypatch):
    from pipeline import collect

    old = {"id": "a", "articles": 15, "terms": {"eski": 7}, "techTerms": {}, "region": "tr"}
    path = collect.write_day(tmp_path, DAY, [old], S0)
    sources = [dict(s, type=t, backfill=True)
               for s, t in zip(SOURCES, ("fake", "wikipedia", "gdelt"))]
    wiki = next(s for s in collect.load_config()["sources"] if s["id"] == "wiki-world")
    sources[1] = dict(wiki, id="b")
    monkeypatch.setattr(collect, "load_config", lambda _: {"sources": sources})
    calls = []

    def fetch(src, http, start, end, day):
        calls.append((src["id"], day))
        return [{"text": "example", "tags": []}]

    def get(http, url, **kwargs):
        calls.append(url.rsplit("/", 3)[1:])
        payload = {"items": [{"articles": [{"article": "Example"}]}]}
        return SimpleNamespace(json=lambda: payload)

    monkeypatch.setitem(collect.FETCHERS, "fake", fetch)
    monkeypatch.setitem(collect.FETCHERS, "gdelt", fetch)
    monkeypatch.setattr(Http, "get", get)
    for _ in range(2):
        assert collect.main(["--date", "2026-11-29", "--backfill-days", "1",
                             "--out-dir", str(tmp_path)]) == 0
    live = [("a", date(2026, 11, 29)), ["2026", "11", "28"], ("c", date(2026, 11, 29))]
    assert calls == live + [["2026", "11", "27"]] + live
    a, b = json.loads(path.read_text(encoding="utf-8"))["sources"]
    assert a == old and b["id"] == "b" and b["articles"] == 1
