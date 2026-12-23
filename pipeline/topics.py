"""HN başlıklarından günlük sayım ve iki ayrık haftanın karşılaştırması."""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from datetime import timedelta
from pathlib import Path

from .stopwords import for_lang

RULES = json.loads(Path(__file__).with_name("topics.json").read_text(encoding="utf-8"))
TOPICS = RULES["topics"]
STOP = for_lang("en") | set("""
ai ais genai llm llms artificial intelligence large language model models show ask
new using use used uses build built make making first open source tools tool based
powered driven like get best one way work works working run running really just
now can could would will without every via look video pdf free need want
""".split())


def pattern(value):
    return re.compile(r"(?<!\w)(?:" + value + r")(?!\w)", re.I)


AREA, AMBIGUOUS, CONTEXT = (pattern(RULES[k]) for k in ("area", "ambiguous", "context"))
MATCHERS = {
    k: (pattern(t["pattern"]), pattern(t["exclude"]) if "exclude" in t else None,
        pattern(t["example"]))
    for k, t in TOPICS.items()
}


def classify(title):
    """None alan dışında, boş liste alan içinde ama eşleşmemiş."""
    if not (AREA.search(title) or (AMBIGUOUS.search(title) and CONTEXT.search(title))):
        return None
    return [k for k, (match, exclude, _) in MATCHERS.items()
            if match.search(title) and not (exclude and exclude.search(title))]


def example_words(title):
    return sorted(set(re.findall(r"\b[a-z][a-z0-9]{2,}\b", title.lower())) - STOP)


TOKEN = re.compile(r"\b(?:[a-z][a-z0-9]*(?:-\d+)?(?:\.\d+)*|\d+(?:\.\d+)+)\b")
GENERIC = set("""
agent agentic coding code claude gpt openai anthropic chatgpt app task wrote self hosted
cyber token state company changed crisis people coded dev bringing interface attack problem
dead research human scientist review instant injection conversation benchmark training weight local
""".split()) | {"coding agent", "agentic coding", "agentic development"}
WEAK_PARTS = set("halt shut changed wrote people app men era company software".split())
# İki başlıkta kalan ifadelerde sürüm ya da belirgin bir isim tamlaması ara.
HEADS = set("""
conjecture key control engineering injection escape budget layoff export oversight ban
attack prize review center server network memory code
""".split())


def singular(word):
    if word == "mathematics":
        return "math"
    if word.endswith("ies") and len(word) > 4 and word != "series":
        return word[:-3] + "y"
    if word.endswith(("ches", "shes", "xes", "sses")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is", "ics")):
        return word[:-1]
    return word


def words(title):
    terms = set()
    previous, end = "", 0
    for match in TOKEN.finditer(title.lower()):
        word = match.group()
        if word in STOP or len(word) < 3:
            previous = ""
            continue
        word = singular(word)
        if not re.match(r"v?\d", word):
            terms.add(word)
        if previous and previous != word and re.fullmatch("[ -]+", title[end:match.start()]):
            terms.add(previous + " " + word)
        previous, end = word, match.end()
    return sorted(terms)


def highlights(rows, counts):
    # Karşılaştırma birimi konu-başlık eşleşmesi. Çok etiketli bir başlık
    # diğer konuların paydasında da aynı kuralla yer alır.
    total = sum(row["count"] for row in rows)
    overall = Counter()
    for counter in counts.values():
        overall.update(counter)
    for row in rows:
        key, size = row["key"], row["count"]
        ranked = []
        for term, hits in counts[key].items():
            if hits < 2 or term in GENERIC or term in TOPICS[key]["stop"]:
                continue
            parts = term.split()
            phrase = len(parts) > 1
            version = bool(re.search(r"\d", term))
            if phrase and WEAK_PARTS.intersection(parts):
                continue
            if hits == 2 and not (phrase and (version or parts[-1] in HEADS)):
                continue
            # Diğer konulara bir sanal gözlem ekle, nadir ifadelerin etkisini sınırla.
            lift = hits * (total - size) / (size * (overall[term] - hits + 1))
            if total == size:
                lift = 1.3
            if lift < 1.3:
                continue
            boost = (3.5 if version else 2.5) if phrase else 1
            score = hits * math.log2(1 + min(lift, 12)) * boost
            ranked.append((-score, term))
        used = set()
        for _, term in sorted(ranked):
            if used.isdisjoint(term.split()):
                row["words"].append(term)
                used.update(term.split())
                if len(row["words"]) == 5:
                    break


def write_topics(directory, day, stamp, docs):
    topics = {k: {"count": 0, "terms": Counter()} for k in TOPICS}
    body = {"date": day.isoformat(), "collectedAt": stamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "hn", "area": "yapay-zeka", "scanned": len(docs), "total": 0,
            "unmatched": 0, "topics": topics, "unmatchedTerms": Counter(), "examples": []}
    for doc in docs:
        title = doc["text"]
        keys = classify(title)
        if keys is None:
            continue
        body["total"] += 1
        terms = words(title)
        if not keys:
            body["unmatched"] += 1
            body["unmatchedTerms"].update(terms)
        for key in keys:
            topics[key]["count"] += 1
            topics[key]["terms"].update(terms)
        sid, points = str(doc.get("id", "")), doc.get("points")
        if keys and re.fullmatch("[0-9]+", sid) and type(points) is int and points >= 10:
            body["examples"].append(dict(id=sid, title=title, points=points, topics=keys))
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{day}.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(body, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    tmp.replace(path)


def add_examples(rows, days):
    candidates = [e for d in days for e in d["examples"] if e["points"] >= 10]
    seen, titles = set(), []
    for e in sorted(candidates, key=lambda e: -e["points"]):
        title, sid = e["title"], e["id"]
        terms = set(example_words(title)) or {title.casefold()}
        if sid in seen or not re.fullmatch("[0-9]+", sid):
            continue
        if any(len(terms & other) >= 0.65 * len(terms | other) for other in titles):
            continue
        eligible = [r for r in rows if r["key"] in e["topics"] and len(r["examples"]) < 3
                    and MATCHERS[r["key"]][2].search(title)]
        if eligible:
            row = min(eligible, key=lambda r: (len(r["examples"]), r["count"]))
            row["examples"].append({"title": title, "points": e["points"],
                                    "url": f"https://news.ycombinator.com/item?id={sid}"})
            seen.add(sid)
            titles.append(terms)


def summarize_topics(directory, today):
    recent, prior = [], []
    for offset in range(14):
        path = directory / f"{today - timedelta(days=offset)}.json"
        if path.exists():
            (recent if offset < 7 else prior).append(json.loads(path.read_text(encoding="utf-8")))
    total = sum(d["total"] for d in recent)
    if not total:
        return []
    previous = sum(d["total"] for d in prior)
    rows = []
    by_topic = {}
    for key, rule in TOPICS.items():
        counts = Counter()
        n = 0
        for day in recent:
            topic = day["topics"].get(key)
            if topic:
                n += topic["count"]
                for term, hits in topic["terms"].items():
                    # Eski günlükler çoğul biçimleri ayrı saklıyordu.
                    normalized = " ".join(singular(w) for w in term.split())
                    counts[normalized] += hits
        if not n:
            continue
        by_topic[key] = counts
        row = dict(key=key, name=rule["name"], count=n, share=n / total, words=[], examples=[])
        old = sum(d["topics"].get(key, {}).get("count", 0) for d in prior)
        if len(recent) == len(prior) == 7 and min(old, n) >= 10 and previous:
            row["delta"] = f"{round(100 * (n / total / (old / previous) - 1)):+d}%"
        rows.append(row)
    rows.sort(key=lambda r: -r["count"])
    highlights(rows, by_topic)
    add_examples(rows, recent)
    return [dict(key="yapay-zeka", name="Yapay zekâ", radarNames=["Yapay zekâ (AI)"],
                 source="Hacker News", days=len(recent), total=total, topics=rows,
                 unmatchedShare=sum(d["unmatched"] for d in recent) / total)]
