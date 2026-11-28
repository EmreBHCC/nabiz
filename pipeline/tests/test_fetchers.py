import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from pipeline import fetchers
from pipeline.net import FetchError

FX = Path(__file__).with_name("fixtures")
UTC = timezone.utc
START = datetime(2026, 11, 27, 12, tzinfo=UTC)
END = datetime(2026, 11, 28, 12, tzinfo=UTC)


class Resp:
    def __init__(self, body: bytes, ctype="application/json"):
        self.content = body
        self.text = body.decode("utf-8")
        self.headers = {"content-type": ctype}
        self.status_code = 200

    def json(self):
        return json.loads(self.text)


class FakeHttp:
    def __init__(self, body: bytes, ctype="application/json"):
        self.resp = Resp(body, ctype)
        self.calls = []

    def get(self, url, params=None, check_robots=True, headers=None):
        self.calls.append((url, params))
        return self.resp

    def set_interval(self, host, s):
        pass


def test_rss_window_and_html():
    docs = fetchers.fetch_rss({"url": "x"}, FakeHttp((FX / "rss_tr.xml").read_bytes(), "application/rss+xml"),
                              START, END, date(2026, 11, 28))
    assert len(docs) == 2  # 2024 tarihli öğe pencere dışında
    assert "<b>" not in docs[0]["text"] and "İSTANBUL" in docs[0]["text"]


def test_hn_parse_skips_untitled():
    docs = fetchers.fetch_hn({}, FakeHttp((FX / "hn.json").read_bytes()), START, END, date(2026, 11, 28))
    assert len(docs) == 4


def test_stackexchange_tags_and_entities():
    docs = fetchers.fetch_stackexchange({"site": "stackoverflow"}, FakeHttp((FX / "stackexchange.json").read_bytes()),
                                        START, END, date(2026, 11, 28))
    assert docs[1]["text"] == "How to merge two DataFrames & keep index"
    assert docs[0]["tags"] == ["c", "pointers"]


def test_wiki_filters_namespaces_and_other_projects():
    h = FakeHttp((FX / "wiki_top.json").read_bytes())
    docs = fetchers.fetch_wikipedia({"country": "US", "project": "en.wikipedia"}, h, START, END, date(2026, 11, 28))
    assert [d["text"] for d in docs] == ["Joe Milton", "Thanksgiving (United States)"]
    assert h.calls[0][0].endswith("/top-per-country/US/all-access/2026/11/27")  # D-1


def test_gdelt_json_and_text_error():
    docs = fetchers.fetch_gdelt({"query": "sourcecountry:TU"}, FakeHttp((FX / "gdelt.json").read_bytes()), START, END,
                                date(2026, 11, 28))
    assert len(docs) == 2
    with pytest.raises(FetchError):
        fetchers.parse_gdelt("Please limit requests to one every 5 seconds", "text/html")
