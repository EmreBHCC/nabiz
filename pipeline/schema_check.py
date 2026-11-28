"""data.json için küçük şema denetimi (docs/SOZLESME.md). Hata listesi döner; boş liste = geçerli.

Kullanım: py -3 -m pipeline.schema_check site/public/data.json
"""
from __future__ import annotations

import json
import sys
from numbers import Real

REGIONS = {"world", "tr", "us"}


def _num(v) -> bool:
    return isinstance(v, Real) and not isinstance(v, bool)


def _nulls(o, path="$"):
    if o is None:
        yield path
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _nulls(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _nulls(v, f"{path}[{i}]")


def _series(errs, path, s, n):
    if not isinstance(s, list) or len(s) != n:
        errs.append(f"{path}: {n} elemanlı liste olmalı (bulunan {len(s) if isinstance(s, list) else type(s).__name__})")
    elif not all(_num(x) for x in s):
        errs.append(f"{path}: yalnız sayı içermeli")


def validate(d: dict, real: bool = True) -> list[str]:
    errs: list[str] = []
    errs += [f"{p}: null yazılmaz" for p in _nulls(d)]
    if d.get("schema") != 1:
        errs.append("schema: 1 olmalı")
    for k in ("sample", "early"):
        if not isinstance(d.get(k), bool):
            errs.append(f"{k}: bool olmalı")
    if real and d.get("sample") is not False:
        errs.append("sample: gerçek veride false olmalı")
    if not isinstance(d.get("updatedAt"), str) or not d["updatedAt"].endswith("Z"):
        errs.append("updatedAt: ISO UTC metin olmalı")
    t = d.get("totals")
    if t is not None:
        for k in ("sources", "articles", "words"):
            if k in t and not (isinstance(t[k], int) and t[k] >= 0):
                errs.append(f"totals.{k}: negatif olmayan tam sayı olmalı")
    if "regions" in d and not (isinstance(d["regions"], dict) and all(isinstance(v, str) for v in d["regions"].values())):
        errs.append("regions: metin sözlüğü olmalı")
    g = d.get("gundem")
    if g is not None:
        if not isinstance(g, dict):
            errs.append("gundem: sözlük olmalı")
        else:
            for r, lst in g.items():
                if r not in REGIONS:
                    errs.append(f"gundem.{r}: bilinmeyen bölge")
                if not isinstance(lst, list):
                    errs.append(f"gundem.{r}: liste olmalı")
                    continue
                if len(lst) > 8:
                    errs.append(f"gundem.{r}: en çok 8 elemanlı liste olmalı")
                xs = []
                for i, it in enumerate(lst):
                    p = f"gundem.{r}[{i}]"
                    if not isinstance(it.get("word"), str) or not it["word"]:
                        errs.append(f"{p}.word: metin olmalı")
                    if not _num(it.get("x")):
                        errs.append(f"{p}.x: sayı olmalı")
                    else:
                        xs.append(it["x"])
                    _series(errs, f"{p}.series", it.get("series"), 14)
                if xs != sorted(xs, reverse=True):
                    errs.append(f"gundem.{r}: x azalan sırada olmalı")
    a = d.get("ayrisma")
    if a is not None:
        for k in ("tr", "both", "us"):
            if k in a and not (isinstance(a[k], list) and all(isinstance(x, str) for x in a[k])):
                errs.append(f"ayrisma.{k}: metin listesi olmalı")
    rd = d.get("radar")
    if rd is not None:
        for k, lst in rd.items():
            if k not in ("up", "flat", "down", "new"):
                errs.append(f"radar.{k}: bilinmeyen grup")
                continue
            for i, it in enumerate(lst):
                p = f"radar.{k}[{i}]"
                if not isinstance(it.get("name"), str):
                    errs.append(f"{p}.name: metin olmalı")
                if not isinstance(it.get("sources"), int):
                    errs.append(f"{p}.sources: tam sayı olmalı")
                elif k in ("up", "new") and it["sources"] < 3:
                    errs.append(f"{p}.sources: up/new için en az 3")
                if k == "new":
                    if not isinstance(it.get("firstSeenDays"), int):
                        errs.append(f"{p}.firstSeenDays: tam sayı olmalı")
                else:
                    dl = it.get("delta")
                    if not (isinstance(dl, str) and dl[:1] in ("+", "−", "-") and dl.endswith("%")):
                        errs.append(f"{p}.delta: işaretli yüzde metni olmalı")
                _series(errs, f"{p}.series", it.get("series"), 30)
    th = d.get("tarih")
    if th is not None:
        if th.get("days") != 90:
            errs.append("tarih.days: 90 olmalı")
        for i, s in enumerate(th.get("series", [])):
            if not isinstance(s.get("key"), str) or not isinstance(s.get("name"), str):
                errs.append(f"tarih.series[{i}]: key/name metin olmalı")
            _series(errs, f"tarih.series[{i}].values", s.get("values"), 90)
    kk = d.get("kaynaklar")
    if kk is not None:
        for i, k in enumerate(kk):
            for f in ("name", "scope", "cadence"):
                if not isinstance(k.get(f), str):
                    errs.append(f"kaynaklar[{i}].{f}: metin olmalı")
    return errs


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    d = json.loads(open(argv[0], encoding="utf-8").read())
    errs = validate(d, real="--sample-ok" not in argv)
    for e in errs:
        print("HATA:", e)
    print("geçerli" if not errs else f"{len(errs)} hata")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
