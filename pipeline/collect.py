"""Toplama: açık kaynaklardan son 24 saati çeker, sayar, data/daily/YYYY-MM-DD.json'u baştan yazar.

Kullanım (depo kökünden):
    py -3 -m pipeline.collect                    # bugün + eksik geçmiş günleri geri doldur (en çok 30)
    py -3 -m pipeline.collect --backfill-days 0  # yalnız bugün
    py -3 -m pipeline.collect --only hn,arxiv-cs --out-dir /tmp/daily
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .fetchers import FETCHERS
from .net import FetchError, Http
from .tech import TechMatcher
from .stack import write_stack
from .topics import write_topics
from .text import build_lemmatizer, count_terms

ROOT = Path(__file__).resolve().parent.parent
CONFIG = Path(__file__).with_name("sources.json")
DAILY = ROOT / "data" / "daily"
UTC = timezone.utc


def log(msg: str) -> None:
    print(msg, flush=True)


def load_config(path: Path = CONFIG) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def enabled_sources(cfg: dict, only: set[str] | None = None) -> list[dict]:
    out = []
    for s in cfg["sources"]:
        if only and s["id"] not in only:
            continue
        if not s.get("enabled"):
            continue
        if s["type"] not in FETCHERS:
            log(f"[atla] {s['id']}: '{s['type']}' türü için çekici yok")
            continue
        out.append(s)
    return out


def fetch_all(sources: list[dict], http: Http, start: datetime, end: datetime, day: date,
              fetchers: dict | None = None) -> tuple[dict[str, list[dict]], dict[str, str]]:
    fetchers = fetchers or FETCHERS
    got: dict[str, list[dict]] = {}
    failed: dict[str, str] = {}
    for s in sources:
        t0 = time.monotonic()
        try:
            docs = fetchers[s["type"]](s, http, start, end, day)
        except FetchError as e:
            failed[s["id"]] = e.reason
            log(f"  [HATA] {s['id']:<24} {e.reason}")
            continue
        except Exception as e:  # beklenmeyen biçim: kaynağı atla, hattı düşürme
            failed[s["id"]] = f"beklenmeyen hata: {type(e).__name__}: {str(e)[:80]}"
            log(f"  [HATA] {s['id']:<24} {failed[s['id']]}")
            continue
        if not docs:
            failed[s["id"]] = "pencerede yazı yok"
            log(f"  [boş ] {s['id']:<24} 0 yazı ({time.monotonic() - t0:.1f} sn)")
            continue
        got[s["id"]] = docs
        log(f"  [ok  ] {s['id']:<24} {len(docs):5d} yazı ({time.monotonic() - t0:.1f} sn)")
    return got, failed


def build_records(sources: list[dict], got: dict[str, list[dict]], matcher: TechMatcher) -> list[dict]:
    # Ek indirgeme sözlüğü dil başına tüm yazılardan kurulur: kaynaklar arası tutarlı kök.
    by_lang: dict[str, list[str]] = {}
    for s in sources:
        if s["id"] in got:
            by_lang.setdefault(s["lang"], []).extend(d["text"] for d in got[s["id"]])
    lems = {lang: build_lemmatizer(texts, lang) for lang, texts in by_lang.items()}
    recs = []
    for s in sources:
        docs = got.get(s["id"])
        if not docs:
            continue
        texts = [d["text"] for d in docs]
        recs.append({
            "id": s["id"],
            "region": s["region"],
            "articles": len(docs),
            "terms": count_terms(texts, s["lang"], lems[s["lang"]]),
            "techTerms": matcher.count(docs, tech_source=s.get("kind") == "tech"),
        })
    return recs


def write_day(out_dir: Path, day: date, records: list[dict], collected_at: datetime) -> Path:
    """Sözleşme: aynı gün yeniden çalışırsa dosya baştan yazılır (ekleme yok)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{day.isoformat()}.json"
    body = {"date": day.isoformat(), "collectedAt": collected_at.strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": records}
    tmp = path.with_suffix(".json.tmp")
    # Kaynak başına bir satır: git farkı okunur, dosya küçük kalır.
    lines = ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in records)
    head = json.dumps({"date": body["date"], "collectedAt": body["collectedAt"]}, ensure_ascii=False)[:-1]
    tmp.write_text(head + ',"sources":[\n' + lines + "\n]}\n", encoding="utf-8")
    os.replace(tmp, path)
    return path


def summarize(records: list[dict]) -> None:
    for r in records:
        top = ", ".join(f"{k}:{v}" for k, v in list(r["terms"].items())[:6])
        tech = ", ".join(f"{k}:{v}" for k, v in list(r["techTerms"].items())[:4])
        log(f"    {r['id']:<24} {r['region']:<5} yazı={r['articles']:<5} terim={len(r['terms']):<5} | {top} | tech: {tech}")


def run_day(day: date, start: datetime, end: datetime, sources: list[dict], http: Http, matcher: TechMatcher,
            out_dir: Path, fetchers: dict | None = None) -> tuple[Path | None, dict[str, str], list[dict]]:
    got, failed = fetch_all(sources, http, start, end, day, fetchers)
    recs = build_records(sources, got, matcher)
    if not recs:
        log(f"  {day}: hiçbir kaynak veri vermedi, dosya yazılmadı")
        return None, failed, recs
    stamp = datetime.now(UTC)
    path = write_day(out_dir, day, recs, stamp)
    if "hn" in got:
        write_stack(out_dir.parent / "stack", day, got["hn"])
        write_topics(out_dir.parent / "topics", day, stamp, got["hn"])
    return path, failed, recs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Nabız toplama hattı")
    ap.add_argument("--date", help="YYYY-MM-DD (varsayılan: bugün, UTC)")
    ap.add_argument("--backfill-days", type=int, default=30, help="eksik geçmiş gün sayısı üst sınırı (0: kapalı, en çok 30)")
    ap.add_argument("--only", help="virgüllü kaynak kimlikleri")
    ap.add_argument("--out-dir", default=str(DAILY))
    ap.add_argument("--config", default=str(CONFIG))
    a = ap.parse_args(argv)

    cfg = load_config(Path(a.config))
    only = set(a.only.split(",")) if a.only else None
    sources = enabled_sources(cfg, only)
    out_dir = Path(a.out_dir)
    http = Http()
    matcher = TechMatcher()
    now = datetime.now(UTC)
    today = date.fromisoformat(a.date) if a.date else now.date()
    if a.date and today != now.date():
        end = datetime(today.year, today.month, today.day, tzinfo=UTC) + timedelta(days=1)
    else:
        end = now
    start = end - timedelta(hours=24)

    log(f"== {today} (pencere {start:%Y-%m-%d %H:%M} → {end:%Y-%m-%d %H:%M} UTC), {len(sources)} açık kaynak")
    path, failed, recs = run_day(today, start, end, sources, http, matcher, out_dir)
    summarize(recs)
    if path:
        log(f"  yazıldı: {path}")

    n = max(0, min(a.backfill_days, 30))
    bsrc = [s for s in sources if s.get("backfill") and s["type"] != "gdelt"]
    filled = 0
    if n and bsrc:
        for k in range(n, 0, -1):
            d = today - timedelta(days=k)
            target = out_dir / f"{d.isoformat()}.json"
            body = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
            existing = body.get("sources", [])
            present = {r["id"] for r in existing}
            missing = [s for s in bsrc if s["id"] not in present]
            topics_dir = out_dir.parent / "topics"
            need_topics = k <= 14 and not (topics_dir / target.name).exists()
            extra = [s for s in bsrc if need_topics and s["id"] == "hn" and "hn" in present]
            if not missing and not extra:
                continue
            stamp = datetime.fromisoformat(body["collectedAt"].replace("Z", "+00:00")) if body else now
            # Canlı koşunun penceresini koru. Arşivden üretilen günler tam UTC günüdür.
            stop = stamp if stamp.date() == d else datetime(d.year, d.month, d.day, tzinfo=UTC) + timedelta(days=1)
            log(f"== geri doldurma {d}")
            got, _ = fetch_all(missing + extra, http, stop - timedelta(days=1), stop, d)
            if need_topics and "hn" in got:
                write_topics(topics_dir, d, stamp, got["hn"])
            added = build_records(missing, got, matcher)
            if added:
                write_day(out_dir, d, existing + added, stamp)
                filled += 1
    log(f"== bitti: {http.requests_made} istek, geri doldurulan gün {filled}, hata {len(failed)}")
    for sid, why in failed.items():
        log(f"   çalışmayan: {sid}: {why}")
    return 0 if path else 2


if __name__ == "__main__":
    sys.exit(main())
