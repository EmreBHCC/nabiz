from datetime import date, timedelta

from pipeline.stack import extract, summarize_stack, write_stack


def test_languages():
    assert extract("Written in Go, Python and C++") == {"languages": ["Python", "C++", "Go"]}
    assert extract("JavaScript and C#") == {"languages": ["JavaScript", "C#"]}
    assert not extract("Where do we go from here? USB-C")
    assert extract("Python with PyTorch and Python")["aiLanguages"] == ["Python"]


def test_ai():
    assert extract("Claude Code and MCP in Rust")["tools"] == ["Claude Code", "MCP"]
    assert extract("Local LLMs with RAG")["methods"] == ["RAG", "Yerel modeller"]
    assert not extract("A mouse cursor in Gemini constellation")


def test_window(tmp_path):
    day = date(2026, 12, 31)
    assert summarize_stack(tmp_path, day) is None
    for age, sid in [(0, "10"), (1, "10"), (2, "20"), (7, "30")]:
        write_stack(tmp_path, day - timedelta(days=age),
                    [{"id": sid, "text": "AI with Rust", "points": int(sid)}])
    result = summarize_stack(tmp_path, day)
    assert result["days"] == 3
    assert result["groups"]["aiLanguages"] == [{"name": "Rust", "count": 2, "example": "20"}]
