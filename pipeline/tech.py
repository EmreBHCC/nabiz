"""Teknoloji sözlüğü eşlemesi. Sayım = teknolojiyi anan yazı sayısı (yazı başına en çok 1)."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

DICT_PATH = Path(__file__).with_name("tech_dictionary.json")
_L = r"(?<![\w])"
_R = r"(?![\w+#])"


class Entry:
    def __init__(self, d: dict):
        self.name: str = d["name"]
        self.tags = {t.lower() for t in d.get("tags", [])}
        self.ambiguous = bool(d.get("ambiguous"))
        self.strict = bool(d.get("strict"))
        rx = []
        if d.get("aliases"):
            rx.append(re.compile(_L + "(?:" + "|".join(re.escape(a) for a in d["aliases"]) + ")" + _R, re.I))
        if d.get("aliases_cs"):
            rx.append(re.compile(_L + "(?:" + "|".join(re.escape(a) for a in d["aliases_cs"]) + ")" + _R))
        for p in d.get("patterns", []):
            rx.append(re.compile(p))
        self.rx = rx
        ctx = d.get("context", [])
        self.ctx = re.compile(_L + "(?:" + "|".join(re.escape(c) for c in ctx) + ")" + _R, re.I) if ctx else None

    def match(self, text: str, tags: set[str], tech_source: bool) -> bool:
        if self.tags and tags and self.tags & tags:
            return True
        if not any(r.search(text) for r in self.rx):
            return False
        if self.ambiguous and (self.strict or not tech_source):
            return bool(self.ctx and self.ctx.search(text))
        return True


class TechMatcher:
    def __init__(self, path: Path = DICT_PATH):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.entries = [Entry(d) for d in data["terms"]]

    def doc_techs(self, text: str, tags: list[str] | None = None, tech_source: bool = False) -> set[str]:
        tg = {t.lower() for t in (tags or [])}
        return {e.name for e in self.entries if e.match(text, tg, tech_source)}

    def count(self, docs: list[dict], tech_source: bool = False) -> dict[str, int]:
        c: Counter = Counter()
        for d in docs:
            c.update(self.doc_techs(d["text"], d.get("tags"), tech_source))
        return dict(sorted(c.items(), key=lambda kv: (-kv[1], kv[0])))
