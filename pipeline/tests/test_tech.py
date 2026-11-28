import json

from pipeline.tech import DICT_PATH, TechMatcher

M = TechMatcher()


def test_dictionary_size_and_unique():
    d = json.loads(DICT_PATH.read_text(encoding="utf-8"))["terms"]
    names = [t["name"] for t in d]
    assert 150 <= len(names) <= 300
    assert len(names) == len(set(names))


def test_go_needs_explicit_pattern():
    assert "Go" not in M.doc_techs("Let's Go ahead and ship it", tech_source=True)
    assert "Go" not in M.doc_techs("Go to the store", tech_source=False)
    assert "Go" in M.doc_techs("A tiny web server written in Go", tech_source=True)
    assert "Go" in M.doc_techs("Golang 1.24 released")


def test_single_letter_languages_only_by_tag():
    assert "C" not in M.doc_techs("Plan C is the best option", tech_source=True)
    assert "R" not in M.doc_techs("Vitamin R and the R word", tech_source=True)
    assert "C" in M.doc_techs("pointer question", ["c"], True)
    assert "R" in M.doc_techs("ggplot legend", ["r"], True)


def test_ambiguous_needs_context_outside_tech_sources():
    assert "Rust" not in M.doc_techs("Rust belt towns brace for winter", tech_source=False)
    assert "Rust" in M.doc_techs("Rust in the Linux kernel: memory safety wins", tech_source=False)
    assert "Rust" in M.doc_techs("Rewriting our backend in Rust", tech_source=True)
    assert "Swift" not in M.doc_techs("Taylor Swift announces tour", tech_source=False)


def test_strict_entries_need_context_even_in_tech():
    assert "Transformer" not in M.doc_techs("The Transformers: The Movie re-release", tech_source=True)
    assert "Transformer" in M.doc_techs("A transformer model with linear attention", tech_source=True)


def test_turkish_suffixes_and_aliases():
    t = M.doc_techs("Python'da yazılmış yapay zeka ajanları ve Kubernetes'e geçiş")
    assert {"Python", "AI ajanları", "Yapay zekâ (AI)", "Kubernetes"} <= t


def test_symbols_in_names():
    t = M.doc_techs("Porting C++ code to C# and .NET 9 on Node.js", tech_source=True)
    assert {"C++", "C#", ".NET", "Node.js"} <= t
    assert "C" not in t


def test_count_is_per_document():
    c = M.count([{"text": "Python Python Python"}, {"text": "python tips"}], tech_source=True)
    assert c["Python"] == 2
