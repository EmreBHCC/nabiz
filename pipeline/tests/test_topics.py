import json
from datetime import date, datetime, timedelta, timezone

from pipeline import collect
from pipeline.build import build
from pipeline.fetchers import parse_hn
from pipeline.schema_check import validate
from pipeline.topics import classify, summarize_topics, words, write_topics

DAY = date(2026, 11, 28)
STAMP = datetime(2026, 11, 28, 9, tzinfo=timezone.utc)


def story(title, sid="123", points=10):
    return parse_hn({"hits": [{"title": title, "objectID": sid, "points": points}]})[0]


def test_context_and_traps():
    for title in ["An SSH agent", "Gemini protocol", "Claude Monet", "Mistral winds", "A model train"]:
        assert classify(title) is None
    for title in ["AI research", "AI SSH agent with policy and law", "Former employees of OpenAI"]:
        assert classify(title) == []
    assert set(classify("Claude Code for coding agents")) == {"kodlama", "ajanlar"}
    assert "guvenlik" in classify("LLM prompt injection")
    assert "toplum" not in classify("AI attacks [video]")


def test_context_for_ambiguous_topic_terms():
    for title, key in [
        ("Service taken offline after AI attacks", "yerel"),
        ("AI agent for hardware engineering and CAD", "yerel"),
        ("AI workstation with KV Physics", "bilim"),
        ("GPT-6.3 can guess your phone password from a video", "toplum"),
        ("An AI forecast (Video-Essay)", "toplum"),
        ("Turning Art into Science with AI coding", "toplum"),
        ("Can we slow down AI dev?", "kodlama"),
    ]:
        labels = classify(title)
        assert labels is not None and key not in labels
    assert "yerel" in classify("Running AI offline")
    assert "bilim" in classify("AI for theoretical physics")
    assert "toplum" in classify("AI video generation")
    assert "hukuk" in classify("TRACE Act would require AI model platforms to collect IDs")
    assert "hukuk" in classify("New FAIR Act would regulate AI")
    assert "modeller" in classify("DeepSeek-v4.1-Flash")


def test_terms_keep_boundaries_and_versions():
    terms = words("Claude Code, GPT-6.3 Astra and DeepSeek-v4.1 for agents and agent")
    assert {"claude code", "gpt-6.3 astra", "deepseek v4.1", "agent"} <= set(terms)
    assert not {"agents", "code gpt-6.3", "astra deepseek", "v4.1"} & set(terms)
    assert words("sandbox sandboxes") == ["sandbox"]


def test_distinctive_weekly_words(tmp_path):
    docs = [story("AI security, sandbox: Rust " + suffix) for suffix in ("delta", "beta")]
    docs += [story("AI security, sandboxes: Rust gamma")]
    docs += [story("Claude Code: Rust debugging")] * 3
    docs += [story("GPT-6.3 Astra: Rust")] * 3
    docs += [story("DeepSeek v4.1: Rust")] * 2
    write_topics(tmp_path, DAY, STAMP, docs)
    result = summarize_topics(tmp_path, DAY)[0]
    labels = {row["key"]: row["words"] for row in result["topics"]}
    assert labels["guvenlik"] == ["sandbox"]
    assert "claude code" in labels["kodlama"]
    assert "claude code" not in labels["ajanlar"]
    assert set(labels["modeller"]) == {"gpt-6.3 astra", "deepseek v4.1"}
    for terms in labels.values():
        assert not set(terms) & {"agent", "coding", "code", "security", "rust", "delta"}
        parts = " ".join(terms).split()
        assert len(parts) == len(set(parts))


def test_legacy_terms_and_week_boundary(tmp_path):
    for i in range(8):
        day = DAY - timedelta(days=i)
        terms = {"agents": 4, "plugins" if i % 2 else "plugin": 1}
        if i == 7:
            terms["archive"] = 4
        body = {"total": 8, "unmatched": 0, "examples": [], "topics": {
            "ajanlar": {"count": 4, "terms": terms},
            "kodlama": {"count": 4, "terms": {"coding": 4}},
        }}
        (tmp_path / f"{day}.json").write_text(json.dumps(body), encoding="utf-8")
    rows = summarize_topics(tmp_path, DAY)[0]["topics"]
    assert {r["key"]: r["words"] for r in rows} == {"ajanlar": ["plugin"], "kodlama": []}


def test_backfill_and_build(tmp_path, monkeypatch):
    daily, topics = tmp_path / "daily", tmp_path / "topics"
    calls = []

    def fetch(src, http, start, end, day):
        calls.append((day, start, end))
        return [story("AI coding agents for Rust"), story("OpenAI research"),
                story("Model railways"), story("AI coding agents for Rust!", "124", 9)]

    monkeypatch.setitem(collect.FETCHERS, "hn", fetch)
    args = ["--only", "hn", "--date", str(DAY), "--out-dir", str(daily), "--backfill-days"]
    assert collect.main(args + ["0"]) == 0
    assert len(calls) == 1
    path = topics / f"{DAY}.json"
    body = json.loads(path.read_text(encoding="utf-8"))
    assert (body["scanned"], body["total"], body["unmatched"]) == (4, 3, 1)
    assert body["topics"]["kodlama"]["count"] == 2
    assert body["unmatchedTerms"]["research"] == 1
    assert len(body["examples"]) == 1
    data = build(daily, today=DAY)
    assert not validate(data)
    area = data["konular"][0]
    assert area["unmatchedShare"] == 1 / 3
    assert area["topics"][0]["share"] == 2 / 3
    examples = [e for r in area["topics"] for e in r["examples"]]
    assert [e["url"] for e in examples] == ["https://news.ycombinator.com/item?id=123"]
    examples[0]["url"] = "https://example.org"
    assert any("url" in e for e in validate(data))
    area["topics"][0]["share"] = 2
    assert any("share" in e for e in validate(data))
    path.unlink()
    assert "konular" not in build(daily, today=DAY)

    yesterday = DAY - timedelta(days=1)
    stop = STAMP - timedelta(days=1)
    records = json.loads((daily / f"{DAY}.json").read_text(encoding="utf-8"))["sources"]
    old = collect.write_day(daily, yesterday, records, stop)
    original = old.read_bytes()
    calls.clear()
    collect.main(args + ["15"])
    assert len(calls) == 16
    assert calls[-1] == (yesterday, stop - timedelta(days=1), stop)
    assert calls[1][2].date() == DAY - timedelta(days=14)
    assert old.read_bytes() == original
    assert len(list(topics.glob("*.json"))) == 15
    saved = topics / old.name
    saved.write_text("{}", encoding="utf-8")
    path.write_text("{}", encoding="utf-8")
    calls.clear()
    collect.main(args + ["15"])
    assert len(calls) == 1
    assert saved.read_text(encoding="utf-8") == "{}"
    assert json.loads(path.read_text(encoding="utf-8"))["total"] == 3


def test_weeks_and_duplicates(tmp_path):
    for offset in range(14):
        docs = [story("AI security attacks", str(offset), 99 if offset >= 7 else 11),
                story("AI security attacks!", "999", 10)]
        docs += [story("AI news")] * (2 if offset >= 7 else 0)
        write_topics(tmp_path, DAY - timedelta(days=offset), STAMP, docs)
        row = summarize_topics(tmp_path, DAY)[0]["topics"][0]
        if offset < 13:
            assert "delta" not in row
    assert row["delta"] == "+100%"
    assert len(row["examples"]) == 1
    assert row["examples"][0]["points"] == 11
    assert "ai" not in row["words"]
    write_topics(tmp_path, DAY, STAMP, [story("Weather")])
    assert not summarize_topics(tmp_path, DAY + timedelta(days=6))


def test_hn_failure(tmp_path, monkeypatch):
    def broken(*args):
        raise ValueError("bad response")

    monkeypatch.setitem(collect.FETCHERS, "hn", broken)
    assert collect.main(["--only", "hn", "--out-dir", str(tmp_path / "daily"),
                         "--backfill-days", "1"]) == 2
    assert not (tmp_path / "topics").exists()
