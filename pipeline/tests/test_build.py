"""Sentetik 40 günlük geçmişle data.json üretimi: şema, gündem sapması, radar kuralları."""
import json
import random
from datetime import date, timedelta

import pytest

from pipeline.build import Baseline, build, carry, fmt_delta, gundem_candidates, radar, slug
from pipeline.schema_check import validate

TODAY = date(2026, 11, 28)
N_DAYS = 40
CFG = {
    "groups": {"g": {"name": "Grup", "scope": "Örnek", "cadence": "her çalışmada"}},
    "sources": [
        {"id": "wiki-tr", "name": "W tr", "group": "g", "kind": "news", "region": "tr"},
        {"id": "news-tr", "name": "N tr", "group": "g", "kind": "news", "region": "tr"},
        {"id": "wiki-us", "name": "W us", "group": "g", "kind": "news", "region": "us"},
        {"id": "news-us", "name": "N us", "group": "g", "kind": "news", "region": "us"},
        {"id": "wiki-world", "name": "W w", "group": "g", "kind": "news", "region": "world"},
        {"id": "hn", "name": "HN", "group": "g", "kind": "tech", "region": "world"},
        {"id": "so", "name": "SO", "group": "g", "kind": "tech", "region": "world"},
        {"id": "bbc-tech", "name": "BBC", "group": "g", "kind": "tech", "region": "world"},
    ],
}
BASE = {"tr": ["ekonomi", "futbol", "hava", "meclis", "okul"], "us": ["economy", "football", "weather", "congress", "school"],
        "world": ["economy", "war", "climate", "election", "trade"]}


def make_day(d: date, k: int, rnd: random.Random) -> dict:
    last = k == N_DAYS - 1
    srcs = []
    for s in CFG["sources"]:
        n = 500
        terms = {}
        if s["kind"] == "news":
            for w in BASE[s["region"]]:
                terms[w] = 40 + rnd.randint(-4, 4)
            if s["region"] == "tr":
                terms["zam"] = 60 if last else 3 + rnd.randint(0, 1)
                terms["trump"] = 20 if last else 2
            if s["region"] == "us":
                terms["tariff"] = 45 if last else 3
                terms["trump"] = 25 if last else 3
        tech = {"Python": 50 + rnd.randint(-3, 3)}
        tech["Rust"] = 5 + k  # sürekli artan
        tech["jQuery"] = max(1, 40 - k)  # sürekli düşen
        if s["id"] in ("hn", "so", "bbc-tech") and k >= N_DAYS - 5:
            tech["MCP"] = 4  # son 5 günde 3 kaynakta yeni
        if s["id"] in ("hn", "so") and k >= N_DAYS // 2:
            tech["Zig"] = 2 + 2 * k  # artıyor ama yalnız 2 kaynakta: up olamaz
        if s["id"] == "hn" and k >= N_DAYS - 4:
            tech["Tekkaynak"] = 9  # tek kaynakta yeni: new olamaz
        srcs.append({"id": s["id"], "region": s["region"], "articles": n, "terms": terms, "techTerms": tech})
    return {"date": d.isoformat(), "collectedAt": f"{d.isoformat()}T09:00:00Z", "sources": srcs}


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    p = tmp_path_factory.mktemp("daily")
    rnd = random.Random(7)
    for k in range(N_DAYS):
        d = TODAY - timedelta(days=N_DAYS - 1 - k)
        if k == 25:
            continue  # bir eksik gün: seriler önceki değeri taşımalı
        (p / f"{d.isoformat()}.json").write_text(json.dumps(make_day(d, k, rnd)), encoding="utf-8")
    return build(p, CFG, TODAY)


def test_schema_valid(data):
    assert validate(data) == []
    assert data["sample"] is False and data["early"] is True
    assert "null" not in json.dumps(data)


def test_gundem_deviation_not_frequency(data):
    tr = data["gundem"]["tr"]
    assert tr[0]["word"] == "zam"  # en sık "ekonomi" değil, sapan "zam"
    assert all(i["word"] not in BASE["tr"] for i in tr)
    assert len(tr) <= 8 and all(len(i["series"]) == 14 for i in tr)
    assert tr[0]["series"][-1] == pytest.approx(tr[0]["x"], abs=0.06)
    assert [i["x"] for i in tr] == sorted((i["x"] for i in tr), reverse=True)
    assert data["gundem"]["us"][0]["word"] == "tariff"


def test_ayrisma(data):
    a = data["ayrisma"]
    assert "trump" in a["both"]
    assert "zam" in a["tr"] and "tariff" in a["us"]


def test_radar_states_and_source_rule(data):
    r = data["radar"]
    names = {k: [i["name"] for i in v] for k, v in r.items()}
    assert "Rust" in names["up"]
    assert "jQuery" in names["down"]
    assert "Python" in names["flat"]
    assert "MCP" in names["new"]
    assert "Zig" not in names["up"]  # 2 kaynak: kural dışı
    assert "Tekkaynak" not in names["new"]
    for k in ("up", "new"):
        assert all(i["sources"] >= 3 for i in r[k])
    assert all(len(i["series"]) == 30 for v in r.values() for i in v)
    mcp = next(i for i in r["new"] if i["name"] == "MCP")
    assert mcp["firstSeenDays"] == 4 and "delta" not in mcp
    down = next(i for i in r["down"] if i["name"] == "jQuery")
    assert down["delta"].startswith("−")


def test_tarih_and_totals(data):
    t = data["tarih"]
    assert t["days"] == 90 and 1 <= len(t["series"]) <= 4
    assert all(len(s["values"]) == 90 for s in t["series"])
    assert t["series"][0]["values"][0] == 0  # geçmiş öncesi 0
    assert data["totals"]["sources"] == 8 and data["totals"]["articles"] == 4000
    assert data["kaynaklar"][0]["name"] == "Grup"


def test_no_gundem_without_history(tmp_path):
    d = make_day(TODAY, N_DAYS - 1, random.Random(1))
    (tmp_path / f"{TODAY.isoformat()}.json").write_text(json.dumps(d), encoding="utf-8")
    out = build(tmp_path, CFG, TODAY)
    assert "gundem" not in out and "radar" not in out  # uydurma yok: alan atlanır
    assert validate(out) == []


def test_helpers():
    assert carry([None, 1.0, None, 2.0]) == [0.0, 1.0, 1.0, 2.0]
    assert fmt_delta(212.4) == "+212%" and fmt_delta(-31) == "−31%"
    assert slug("AI ajanları") == "ai-ajanlari" and slug("C++") == "cpp"


def test_single_source_and_shared_floor():
    idx = {TODAY - timedelta(days=k): {
        sid: {"id": sid, "region": "tr", "articles": 100, "terms": {}}
        for sid in ("a", "b", "c")
    } for k in range(8)}
    bl = Baseline(idx, "tr", {})
    assert gundem_candidates(bl, TODAY, 8) == []
    idx[TODAY]["a"]["terms"] = {"ada": 9, "ada yolu": 8, "zayıf": 4, "ortak": 3}
    idx[TODAY]["b"]["terms"] = {"ortak": 1}
    assert gundem_candidates(bl, TODAY, 8) == [("ada", 9), ("ortak", 4)]


def _single_source_candidates(region, terms):
    idx = {TODAY - timedelta(days=k): {
        "s": {"id": "s", "region": region, "articles": 100, "terms": {} if k else terms}
    } for k in range(8)}
    return gundem_candidates(Baseline(idx, region, {}), TODAY, 30)


def test_stopwords_in_archived_counts():
    english = "in made even become well".split()
    turkish = "söyledi başka arasında sonrası yapan".split()
    for region, words, topic in [("tr", turkish + english, "seçim"), ("us", english, "summit")]:
        terms = dict.fromkeys(words + [topic + " made"], 20)
        terms[topic] = 8
        assert _single_source_candidates(region, terms) == [(topic, 8)]


def test_bigram_chain_requires_high_coverage_on_both_sides():
    terms = {"alpha": 20, "beta": 18, "gamma": 17, "alpha beta": 16, "beta gamma": 15,
             "delta": 10, "gamma delta": 9}
    # Son çift delta'nın %90'ını, gamma'nın yalnız %53'ünü açıklıyor.
    assert _single_source_candidates("us", terms) == [("alpha", 20), ("delta", 10)]


def test_partial_day_does_not_inflate_radar():
    idx = {TODAY - timedelta(days=k): {
        "large": {"articles": 900, "techTerms": {}},
        "small": {"articles": 100, "techTerms": {"Test": 20}},
    } for k in range(20)}
    del idx[TODAY - timedelta(days=1)]["large"]
    out, history, _ = radar(idx, TODAY)
    assert out["flat"][0]["delta"] == "+0%"
    assert out["flat"][0]["series"][-3:] == [20, 20, 20]
    assert history["series"][0]["values"][-3:] == [20, 20, 20]


def test_schema_check_catches_errors():
    bad = {"schema": 1, "sample": True, "early": True, "updatedAt": "x",
           "gundem": {"tr": [{"word": "a", "x": None, "series": [1] * 13}] * 9},
           "radar": {"up": [{"name": "X", "delta": "+1%", "sources": 2, "series": [1] * 30}]}}
    errs = " | ".join(validate(bad))
    for frag in ("null", "sample", "updatedAt", "en çok 8", "14 elemanlı", "en az 3"):
        assert frag in errs
