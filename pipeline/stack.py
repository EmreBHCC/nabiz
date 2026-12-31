"""HN başlıklarında adı geçen teknolojiler. Aynı gönderiyi kimliğiyle tekilleştir."""
import json
import re
from collections import defaultdict
from datetime import timedelta

from .topics import classify

GROUPS = {
    "models": {
        "Claude": r"claude(?:[- ](?:code|opus|sonnet|haiku))?",
        "GPT": r"(?:chat)?gpt(?:[- ]?\d\w*)?", "Gemini": "gemini",
        "DeepSeek": r"deepseek\w*", "Qwen": r"qwen\w*", "Llama": r"llama\d*",
        "Mistral": "mistral", "Grok": "grok", "Gemma": r"gemma\d*",
        "Stable Diffusion": "stable diffusion", "Midjourney": "midjourney",
    },
    "tools": {
        "Claude Code": "claude code", "Codex": "codex", "GitHub Copilot": "github copilot",
        "Cursor": "cursor", "MCP": "mcp|model context protocol", "OpenCode": "opencode",
        "LangChain": "langchain", "LangGraph": "langgraph", "Hugging Face": "hugging ?face",
        "PyTorch": "pytorch", "TensorFlow": "tensorflow", "Ollama": "ollama",
        "llama.cpp": r"llama\.cpp", "vLLM": "vllm", "MLX": "mlx",
    },
    "methods": {
        "RAG": "rag|retrieval[- ]augmented generation", "İnce ayar": r"fine[- ]?tun(?:e[ds]?|ing)|qlora|lora",
        "Vektör gösterimleri": "embeddings?", "Niceleme": r"quanti[sz](?:ation|ed|ing)",
        "Pekiştirmeli öğrenme": "reinforcement learning|rlhf|grpo",
        "Damıtma": "distillation|distilled", "Araç çağırma": "(?:tool|function)[- ]calling",
        "Çıkarım": "inference", "Dikkat mekanizması": "self[- ]attention|flash[- ]?attention",
        "Yerel modeller": r"local (?:ai|llms?|models?|inference)|on[- ]device (?:ai|llms?)",
    },
    "languages": {
        **{x: x for x in "Python JavaScript TypeScript Rust Java Kotlin Swift Ruby PHP Scala Elixir Haskell Zig Lua Perl Dart Julia Clojure SQL Fortran OCaml Erlang COBOL".split()},
        "C++": r"c\+\+\d*", "C#": r"c#\d*", "F#": "f#",
        "C": r"(?-i:C)(?![+#:-])(?= (?:language|code|compiler|programming|library|programs?)\b)|(?:written in|using|in|from|to) (?-i:C)(?![+#:-])",
        "Go": r"golang|(?-i:Go) (?:programming|language|runtime|compiler|modules?|libraries|package|code)|(?:written in|built in|using|in|from|to) (?-i:Go)(?! (?:to|with|back|home|out|on|for|beyond|through))",
    },
}
MATCH = {g: {name: re.compile(r"(?<!\w)(?:" + pat + r")(?!\w)", re.I)
             for name, pat in rules.items()} for g, rules in GROUPS.items()}
SIGNAL = re.compile(r"\b(?:pytorch|tensorflow|vllm|langchain|langgraph|opencode|model context protocol|rlhf|hugging ?face|embeddings?|fine[- ]?tuning|retrieval[- ]augmented generation|reinforcement learning|gemma\d*)\b", re.I)


def extract(title):
    ai = classify(title) is not None or bool(SIGNAL.search(title))
    result = {}
    for group, rules in MATCH.items():
        if not ai and group != "languages":
            continue
        names = [name for name, regex in rules.items() if regex.search(title)]
        if names:
            result[group] = names
            if group == "languages" and ai:
                result["aiLanguages"] = names
    return result


def write_stack(directory, day, docs):
    hits = {}
    for doc in docs:
        sid = str(doc.get("id", ""))
        if re.fullmatch("[0-9]+", sid) and (groups := extract(doc["text"])):
            hits[sid] = [doc.get("points") or 0, groups]
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{day}.json").write_text(json.dumps(hits, ensure_ascii=False) + "\n", encoding="utf8")


def summarize_stack(directory, today):
    days, hits = 0, {}
    for i in range(7):
        path = directory / f"{today - timedelta(days=i)}.json"
        if path.exists():
            days += 1
            hits = {**json.loads(path.read_text(encoding="utf8")), **hits}
    counts = defaultdict(lambda: defaultdict(list))
    for sid, (score, groups) in hits.items():
        for group, names in groups.items():
            for name in names:
                counts[group][name].append((score, sid))
    if not counts:
        return None
    return dict(days=days, groups={
        group: [dict(name=name, count=len(posts), example=max(posts)[1])
                for name, posts in sorted(rows.items(), key=lambda x: (-len(x[1]), x[0]))[:8]]
        for group, rows in counts.items()
    })
