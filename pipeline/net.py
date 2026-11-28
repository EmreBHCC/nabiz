"""Nazik HTTP katmanı: sabit User-Agent, host başına hız sınırı, robots.txt, tek yeniden deneme, devre kesici.

Kişisel bilgi gönderilmez; User-Agent yalnız proje adresini taşır.
"""
from __future__ import annotations

import time
import urllib.parse
import urllib.robotparser

import requests

USER_AGENT = "nabiz-bot/0.1 (+https://github.com/EmreBHCC/nabiz)"


class FetchError(Exception):
    """Bir kaynağın atlanmasına yol açan hata. `reason` kısa ve loglanabilir."""

    def __init__(self, reason: str, status: int | None = None):
        super().__init__(reason)
        self.reason = reason
        self.status = status


class Http:
    def __init__(self, timeout: float = 30.0, default_interval: float = 1.0, retry_wait: float = 8.0,
                 respect_robots: bool = True):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"})
        self.timeout = timeout
        self.default_interval = default_interval
        self.retry_wait = retry_wait
        self.respect_robots = respect_robots
        self.intervals: dict[str, float] = {}
        self.retry_waits: dict[str, float] = {}
        self._last: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self._throttled: dict[str, int] = {}
        self.requests_made = 0

    def set_interval(self, host: str, seconds: float) -> None:
        self.intervals[host] = max(self.intervals.get(host, 0.0), seconds)

    def _wait(self, host: str) -> None:
        gap = self.intervals.get(host, self.default_interval)
        last = self._last.get(host)
        if last is not None:
            d = time.monotonic() - last
            if d < gap:
                time.sleep(gap - d)
        self._last[host] = time.monotonic()

    def robots_allowed(self, url: str) -> bool:
        p = urllib.parse.urlparse(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                self._wait(p.netloc)
                r = self.s.get(base + "/robots.txt", timeout=self.timeout)
                self.requests_made += 1
                if r.status_code == 200:
                    rp.parse(r.text.splitlines())
                else:
                    rp.parse([])  # robots yoksa (404/403) kısıt yok sayılır
            except requests.RequestException:
                rp.parse([])
            self._robots[base] = rp
        rp = self._robots[base]
        return rp is None or rp.can_fetch(USER_AGENT, url)

    def get(self, url: str, params: dict | None = None, check_robots: bool = True,
            headers: dict | None = None) -> requests.Response:
        host = urllib.parse.urlparse(url).netloc
        if self._throttled.get(host, 0) >= 2:
            raise FetchError(f"{host} bu koşuda kısıtlı (art arda 429), atlandı", 429)
        if check_robots and self.respect_robots and not self.robots_allowed(url):
            raise FetchError("robots.txt izin vermiyor")
        last_err: FetchError | None = None
        for attempt in range(2):
            self._wait(host)
            try:
                r = self.s.get(url, params=params, timeout=self.timeout, headers=headers)
                self.requests_made += 1
            except requests.Timeout:
                last_err = FetchError("zaman aşımı")
            except requests.RequestException as e:
                last_err = FetchError(f"ağ hatası: {type(e).__name__}")
            else:
                if r.status_code == 200:
                    self._throttled[host] = 0
                    return r
                if r.status_code == 429:
                    self._throttled[host] = self._throttled.get(host, 0) + 1
                last_err = FetchError(f"HTTP {r.status_code}", r.status_code)
                if r.status_code not in (429, 500, 502, 503, 504):
                    break
            if attempt == 0:
                time.sleep(self.retry_waits.get(host, self.retry_wait))
        assert last_err is not None
        raise last_err
