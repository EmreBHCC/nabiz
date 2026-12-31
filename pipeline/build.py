"""Çıkarım: data/daily/*.json -> site verisi (data.json, şema docs/SOZLESME.md).

Kullanım:
    py -3 -m pipeline.build --out site/public/data.json
    py -3 -m pipeline.build --out C:/tmp/data.json --date 2026-11-28

Yöntem (ayrıntısı pipeline/README.md):
- Gündem x = gözlenen / beklenen. Kaynak s için beklenen = bugünkü yazı sayısı * kelimenin s'deki son 30
  günlük payı (toplam beklenti en az 1). Yalnız en az MIN_BASE_DAYS günlük geçmişi olan kaynaklar katılır;
  böylece geçmişi olmayan yeni bir kaynak tabanı bozmaz.
- Teknoloji payı = teknolojiyi anan yazı / o günkü toplam yazı (aynı kaynak kümesi üzerinden).
  Durum: son 7 gün ile karşılaştırma penceresi (90 gün önce; geçmiş yetmezse en eski 7 gün).
  up/new için en az 3 bağımsız kaynak şartı.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

from .collect import CONFIG, DAILY, load_config
from .stopwords import for_lang
from .stack import summarize_stack
from .topics import summarize_topics

REGIONS = {"world": "Dünya", "tr": "Türkiye", "us": "ABD"}
BASE_DAYS = 30
MIN_BASE_DAYS = 7
MIN_OBS = 4
MIN_SINGLE_OBS = 5
BIGRAM_SHARE = 0.75
Z_MIN = 3.0  # Poisson z: (gözlenen - beklenen) / kök(beklenen); tek tük isim gürültüsünü eler
MIN_DAYS_SEEN = 3  # radar: pencerede en az bu kadar farklı günde anılmalı (tek günlük sıçrama değil)
GUNDEM_N = 8
SERIES_G = 14
SERIES_R = 30
TARIH_DAYS = 90
RECENT = 7
CHANGE = 0.30
MIN_SOURCES = 3
RADAR_N = 5
MINUS = "\u2212"


# --- yükleme ----------------------------------------------------------------------------------------

def load_days(daily_dir: Path, upto: date | None = None) -> dict[date, dict]:
    days = {}
    for p in sorted(Path(daily_dir).glob("????-??-??.json")):
        d = date.fromisoformat(p.stem)
        if upto and d > upto:
            continue
        days[d] = json.loads(p.read_text(encoding="utf-8"))
    return days


def index(days: dict[date, dict]) -> dict[date, dict[str, dict]]:
    return {d: {s["id"]: s for s in body.get("sources", [])} for d, body in days.items()}


def kind_of(cfg: dict) -> dict[str, str]:
    return {s["id"]: s.get("kind", "news") for s in cfg["sources"]}


# --- gündem -----------------------------------------------------------------------------------------

class Baseline:
    """Bir bölgenin haber kaynakları için gün bazında x hesaplayıcısı."""

    def __init__(self, idx: dict[date, dict[str, dict]], region: str, kinds: dict[str, str]):
        self.idx = idx
        self.region = region
        self.kinds = kinds
        self._hist: dict[tuple[str, date], tuple[int, int, dict[str, int]]] = {}

    def sources_on(self, d: date) -> list[dict]:
        return [s for s in self.idx.get(d, {}).values()
                if s.get("region") == self.region and self.kinds.get(s["id"], "news") == "news"]

    def history(self, sid: str, d: date) -> tuple[int, int, dict[str, int]]:
        """(gün sayısı, toplam yazı, terim toplamları) — d'den önceki BASE_DAYS gün."""
        key = (sid, d)
        if key not in self._hist:
            n_days = n_art = 0
            tot: dict[str, int] = defaultdict(int)
            for k in range(1, BASE_DAYS + 1):
                s = self.idx.get(d - timedelta(days=k), {}).get(sid)
                if not s:
                    continue
                n_days += 1
                n_art += s["articles"]
                for t, c in s["terms"].items():
                    tot[t] += c
            self._hist[key] = (n_days, n_art, tot)
        return self._hist[key]

    def eligible(self, d: date) -> list[dict]:
        return [s for s in self.sources_on(d) if self.history(s["id"], d)[0] >= MIN_BASE_DAYS]

    def score(self, d: date, term: str, elig: list[dict] | None = None) -> tuple[float, int, int]:
        """(x, gözlenen, terimi içeren kaynak sayısı)."""
        elig = self.eligible(d) if elig is None else elig
        obs = exp = 0.0
        nsrc = 0
        for s in elig:
            c = s["terms"].get(term, 0)
            _, n_art, tot = self.history(s["id"], d)
            if n_art <= 0:
                continue
            p_base = tot.get(term, 0) / n_art
            exp += s["articles"] * p_base
            obs += c
            nsrc += c > 0
        exp = max(1.0, exp)
        self.last_exp = exp
        return obs / exp, int(obs), nsrc


def _overlaps(a: str, b: str) -> bool:
    ta, tb = a.split(), b.split()
    for x in ta:
        for y in tb:
            if x == y or (min(len(x), len(y)) >= 4 and (x.startswith(y) or y.startswith(x))):
                return True
    return False


def gundem_candidates(bl: Baseline, d: date, limit: int) -> list[tuple[str, float]]:
    elig = bl.eligible(d)
    if not elig:
        return []
    stops = for_lang("tr" if bl.region == "tr" else "en")
    counts = Counter()
    for s in elig:
        counts.update(s["terms"])
    links: dict[str, set[str]] = defaultdict(set)
    scored = []
    for t, count in counts.items():
        parts = t.split()
        if stops.intersection(parts):
            continue
        if len(parts) == 2 and count >= BIGRAM_SHARE * MIN_OBS:
            a, b = parts
            if counts[a] and counts[b] and count >= BIGRAM_SHARE * max(counts[a], counts[b]):
                links[a].add(b)
                links[b].add(a)
        if count < MIN_OBS:
            continue
        x, obs, nsrc = bl.score(d, t, elig)
        exp = bl.last_exp
        z = (obs - exp) / (exp ** 0.5) if exp > 0 else 0.0
        minimum = MIN_SINGLE_OBS if nsrc == 1 else MIN_OBS
        if obs >= minimum and round(x, 1) > 1.0 and z >= Z_MIN:
            scored.append((t, x))
    scored.sort(key=lambda kv: (-kv[1], kv[0]))
    picked: list[tuple[str, float]] = []
    covered: set[str] = set()
    for t, x in scored:
        if covered.intersection(t.split()) or any(_overlaps(t, p) for p, _ in picked):
            continue
        picked.append((t, x))
        # A B ve B C güçlü bağlarsa A seçildiğinde C de temsil edilmiş olur.
        pending = t.split()
        while pending:
            word = pending.pop()
            if word not in covered:
                covered.add(word)
                pending.extend(links[word])
        if len(picked) >= limit:
            break
    return picked


def carry(values: list[float | None]) -> list[float]:
    """Eksik gün önceki değeri taşır; baştaki eksikler 0."""
    out, last = [], 0.0
    for v in values:
        if v is not None:
            last = v
        out.append(last)
    return out


def gundem_series(bl: Baseline, d: date, term: str) -> list[float]:
    vals: list[float | None] = []
    for k in range(SERIES_G - 1, -1, -1):
        dd = d - timedelta(days=k)
        elig = bl.eligible(dd)
        vals.append(round(bl.score(dd, term, elig)[0], 2) if elig else None)
    return carry(vals)


# --- teknoloji radarı -------------------------------------------------------------------------------

def share_by_day(idx: dict[date, dict[str, dict]], dates: list[date], src_set: set[str]) -> dict[date, tuple[int, dict[str, int]]]:
    out = {}
    for d in dates:
        if not src_set.issubset(idx.get(d, {})):
            continue
        n = 0
        tech: dict[str, int] = defaultdict(int)
        for sid, s in idx.get(d, {}).items():
            if sid not in src_set:
                continue
            n += s["articles"]
            for t, c in s.get("techTerms", {}).items():
                tech[t] += c
        out[d] = (n, tech)
    return out


def _window_share(sh: dict, dates: list[date], tech: str) -> tuple[float, int, int]:
    n = sum(sh[d][0] for d in dates if d in sh)
    c = sum(sh[d][1].get(tech, 0) for d in dates if d in sh)
    days = sum(1 for d in dates if d in sh and sh[d][1].get(tech, 0) > 0)
    return (c / n if n else 0.0), c, days


def fmt_delta(p: float) -> str:
    v = round(p)
    return ("+" if v >= 0 else MINUS) + f"{abs(v)}%"


def slug(s: str) -> str:
    s = s.replace("ı", "i").replace("İ", "I")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = s.replace("+", "p").replace("#", "sharp")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "x"


def radar(idx: dict[date, dict[str, dict]], today: date) -> tuple[dict, dict, bool]:
    dates = sorted(d for d in idx if d <= today)
    if not dates:
        return {}, {}, False
    first = dates[0]
    span = (today - first).days + 1
    recent = [today - timedelta(days=k) for k in range(RECENT)]
    ref_end = today - timedelta(days=90)
    if ref_end >= first:
        ref = [ref_end - timedelta(days=k) for k in range(RECENT)]
        ref_is_90 = True
    else:
        ref = [first + timedelta(days=k) for k in range(RECENT)]
        ref_is_90 = False
    ref = [d for d in ref if d in idx]
    recent_present = [d for d in recent if d in idx]
    if span < 2 * RECENT or not ref or not recent_present or set(ref) & set(recent):
        return {}, {}, ref_is_90  # karşılaştırılacak ayrık pencere yok

    def regular(ds):
        ids = set().union(*(idx[d] for d in ds))
        return {sid for sid in ids if sum(sid in idx[d] for d in ds) > len(ds) / 2}

    src_set = regular(ref) & regular(recent_present)
    if not src_set:
        return {}, {}, ref_is_90
    all_days = [today - timedelta(days=k) for k in range(TARIH_DAYS - 1, -1, -1)]
    sh = share_by_day(idx, sorted(set(all_days) | set(ref)), src_set)
    recent_present = [d for d in recent_present if d in sh]
    ref = [d for d in ref if d in sh]
    if not recent_present or not ref:
        return {}, {}, ref_is_90

    techs: set[str] = set()
    for d in recent_present + ref:
        for sid in src_set:
            s = idx[d][sid]
            techs.update(s.get("techTerms", {}).keys())

    def series(tech: str, n: int) -> list[float]:
        vals = []
        for d in all_days:
            if d in sh and sh[d][0] > 0:
                vals.append(round(1000 * sh[d][1].get(tech, 0) / sh[d][0], 3))  # 1000 yazı başına
            else:
                vals.append(None)
        return carry(vals)[-n:]

    def n_sources(tech: str) -> int:
        ids = set()
        for d in recent_present:
            for sid in src_set:
                s = idx[d][sid]
                if s.get("techTerms", {}).get(tech, 0) > 0:
                    ids.add(sid)
        return len(ids)

    def first_seen(tech: str) -> date | None:
        for d in dates:
            if any(s.get("techTerms", {}).get(tech, 0) > 0 for s in idx[d].values()):
                return d
        return None

    rows = []
    for t in techs:
        r_share, r_c, r_days = _window_share(sh, recent_present, t)
        f_share, f_c, f_days = _window_share(sh, ref, t)
        rows.append((t, r_share, r_c, f_share, f_c, n_sources(t), r_days, f_days))

    up, flat, down, new = [], [], [], []
    for t, r_share, r_c, f_share, f_c, ns, r_days, f_days in rows:
        if f_c == 0:
            fs = first_seen(t)
            if fs and fs > max(ref) and r_c >= 3 and ns >= MIN_SOURCES:
                new.append((r_c, {"name": t, "firstSeenDays": (today - fs).days, "sources": ns, "series": series(t, SERIES_R)}))
            continue
        delta = (r_share - f_share) / f_share
        item = {"name": t, "delta": fmt_delta(100 * delta), "sources": ns, "series": series(t, SERIES_R)}
        if delta >= CHANGE and r_c >= 5 and r_days >= MIN_DAYS_SEEN and ns >= MIN_SOURCES:
            up.append((delta, item))
        elif delta <= -CHANGE and f_c >= 10 and f_days >= MIN_DAYS_SEEN:
            down.append((delta, item))
        elif abs(delta) < CHANGE and r_c >= 10:
            flat.append((r_c, item))
    up.sort(key=lambda kv: -kv[0])
    down.sort(key=lambda kv: kv[0])
    flat.sort(key=lambda kv: -kv[0])
    new.sort(key=lambda kv: -kv[0])
    out = {}
    for key, lst in (("up", up), ("flat", flat), ("down", down), ("new", new)):
        out[key] = [it for _, it in lst[:RADAR_N]]

    # tarih: yükselen, yerleşik ve düşenden temsilciler; eksikse hacme göre doldur
    chosen: list[str] = []
    for key in ("up", "up", "flat", "down"):
        for it in out.get(key, []):
            if it["name"] not in chosen:
                chosen.append(it["name"])
                break
    by_vol = sorted(rows, key=lambda r: -r[2])
    for r in by_vol:
        if len(chosen) >= 4:
            break
        if r[0] not in chosen and r[2] > 0:
            chosen.append(r[0])
    tarih = {"days": TARIH_DAYS, "series": [{"key": slug(t), "name": t, "values": series(t, TARIH_DAYS)} for t in chosen[:4]]}
    return out, tarih, ref_is_90


# --- birleştirme ------------------------------------------------------------------------------------

def kaynaklar(cfg: dict, today_ids: set[str]) -> list[dict]:
    groups = cfg.get("groups", {})
    seen: dict[str, list[str]] = {}
    for s in cfg["sources"]:
        if s["id"] in today_ids:
            seen.setdefault(s.get("group", s["id"]), []).append(s["name"])
    out = []
    for g, names in seen.items():
        meta = groups.get(g, {"name": g, "cadence": "her çalışmada"})
        out.append({"name": meta["name"], "scope": meta.get("scope", "") + ": " + ", ".join(names) if meta.get("scope") else ", ".join(names),
                    "cadence": meta.get("cadence", "her çalışmada")})
    return out


def build(daily_dir: Path = DAILY, cfg: dict | None = None, today: date | None = None) -> dict:
    cfg = cfg or load_config(CONFIG)
    days = load_days(daily_dir, today)
    if not days:
        raise SystemExit("data/daily boş: önce pipeline.collect")
    today = today or max(days)
    if today not in days:
        raise SystemExit(f"{today} için günlük dosya yok")
    idx = index(days)
    kinds = kind_of(cfg)
    first = min(days)
    span = (today - first).days + 1
    tday = idx[today]

    data: dict = {
        "schema": 1,
        "sample": False,
        "early": span < 90,
        "updatedAt": days[today]["collectedAt"],
        "totals": {
            "sources": len(tday),
            "articles": sum(s["articles"] for s in tday.values()),
            "words": sum(c for s in tday.values() for t, c in s["terms"].items() if " " not in t),
        },
        "regions": dict(REGIONS),
    }

    gundem: dict[str, list] = {}
    wide: dict[str, list[tuple[str, float]]] = {}
    for r in REGIONS:
        bl = Baseline(idx, r, kinds)
        cands = gundem_candidates(bl, today, 30)
        wide[r] = cands
        if cands:
            gundem[r] = [{"word": t, "x": round(x, 1), "series": gundem_series(bl, today, t)} for t, x in cands[:GUNDEM_N]]
    if gundem:
        data["gundem"] = gundem

    if "tr" in wide and "us" in wide and wide["tr"] and wide["us"]:
        tr_w = [t for t, _ in wide["tr"]]
        us_w = [t for t, _ in wide["us"]]
        both = [t for t in tr_w if t in us_w][:3]
        data["ayrisma"] = {
            "tr": [t for t in tr_w if t not in us_w][:4],
            "both": both,
            "us": [t for t in us_w if t not in tr_w][:4],
        }

    rad, tarih, _ = radar(idx, today)
    if rad and any(rad.values()):
        data["radar"] = rad
    if tarih and tarih.get("series"):
        data["tarih"] = tarih
    kk = kaynaklar(cfg, set(tday))
    if kk:
        data["kaynaklar"] = kk
    snapshot = Path(daily_dir).parent / "github.json"
    if snapshot.exists():
        github = json.loads(snapshot.read_text(encoding="utf8"))
        if github["date"] <= today.isoformat():
            data["github"] = github
    stack = summarize_stack(Path(daily_dir).parent / "stack", today)
    if stack:
        data["stack"] = stack
    areas = summarize_topics(Path(daily_dir).parent / "topics", today)
    if areas:
        data["konular"] = areas
    return data


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Nabız data.json üretici")
    ap.add_argument("--out", required=True, help="çıktı yolu (ör. site/public/data.json)")
    ap.add_argument("--daily-dir", default=str(DAILY))
    ap.add_argument("--date", help="YYYY-MM-DD (varsayılan: en yeni günlük dosya)")
    ap.add_argument("--config", default=str(CONFIG))
    a = ap.parse_args(argv)
    from .schema_check import validate
    data = build(Path(a.daily_dir), load_config(Path(a.config)), date.fromisoformat(a.date) if a.date else None)
    errs = validate(data)
    if errs:
        for e in errs:
            print("ŞEMA:", e, file=sys.stderr)
        return 1
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"yazıldı: {out} (bölümler: {', '.join(k for k in ('gundem', 'ayrisma', 'radar', 'tarih', 'kaynaklar') if k in data)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
