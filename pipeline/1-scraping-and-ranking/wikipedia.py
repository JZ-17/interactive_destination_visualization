"""Wikipedia pageview lookups, a proxy for how well-known a city is, so an
obscure city can be told apart from a famous one that came up a lot.
Results are cached to disk.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# The Wikimedia APIs ask for a descriptive agent and rate-limit rapid bursts.
USER_AGENT = "hidden-gems-research/1.0 (academic project; contact via github)"
PAUSE = 0.7
CACHE_PATH = ".cache/pageviews.json"

_SSL: ssl.SSLContext | None = None


def ssl_context() -> ssl.SSLContext:
    global _SSL
    if _SSL is None:
        try:
            import certifi
            _SSL = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            _SSL = ssl.create_default_context()
    return _SSL


def _get(url: str, retries: int = 5) -> dict | None:
    for attempt in range(retries):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=30, context=ssl_context()) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            if err.code == 404:
                return None  # no such article; not an error worth retrying
            if err.code in (429, 500, 502, 503) and attempt < retries - 1:
                # Jitter stops throttled workers retrying in lockstep.
                import random
                time.sleep(PAUSE * (3 ** attempt) + random.uniform(0, 1.5))
                continue
            return None
        except (urllib.error.URLError, TimeoutError):
            if attempt < retries - 1:
                time.sleep(PAUSE * (2 ** attempt) + 1)
                continue
            return None
    return None


def resolve_titles(cities: list[str]) -> dict[str, str | None]:
    """Follow redirects to canonical article titles, 50 per request.

    Pageviews count per title, so a redirect stub (an ASCII spelling of a
    diacritic name) would make the city look obscure. Batched because a round
    trip can take ~15s.
    """
    from places import WIKI_TITLES

    resolved: dict[str, str | None] = {c: None for c in cities}
    # Names with a hand-set target (or an explicit refusal) skip the lookup.
    overridden = [c for c in cities if c in WIKI_TITLES]
    for city in overridden:
        resolved[city] = WIKI_TITLES[city]
        if WIKI_TITLES[city] is None:
            print(f"  no obscurity for {city}: name is ambiguous", file=sys.stderr)
    pending = [c for c in cities if c not in WIKI_TITLES]

    for start in range(0, len(pending), 50):
        batch = pending[start:start + 50]
        url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "query", "titles": "|".join(batch), "redirects": 1,
             # Disambiguation pages are the main source of wrong pageview
             # counts. Coordinates are no test of placehood: some real city
             # articles (Krakow) have none.
             "prop": "pageprops", "ppprop": "disambiguation", "format": "json"}
        )
        payload = _get(url)
        if not payload:
            continue
        query = payload.get("query", {})
        # Map every alias Wikipedia reports back onto the name we asked for.
        alias: dict[str, str] = {}
        for entry in query.get("normalized", []) + query.get("redirects", []):
            alias[entry["from"]] = entry["to"]

        def final(name: str) -> str:
            seen = set()
            while name in alias and name not in seen:
                seen.add(name)
                name = alias[name]
            return name

        present, ambiguous = set(), set()
        for page in query.get("pages", {}).values():
            if "missing" in page:
                continue
            title = page.get("title")
            present.add(title)
            if "disambiguation" in (page.get("pageprops") or {}):
                ambiguous.add(title)


        for city in batch:
            target = final(city)
            if target in ambiguous:
                # Refuse to guess rather than credit a stub's low traffic.
                resolved[city] = None
                print(f"  no obscurity for {city}: title is a disambiguation page",
                      file=sys.stderr)
                continue
            resolved[city] = target if target in present else None
        print(f"  resolved titles {min(start + 50, len(pending))}/{len(pending)}", file=sys.stderr)
    return resolved


def monthly_range(months: int = 12) -> tuple[str, str]:
    """The last N complete months, as pageviews API timestamps."""
    today = dt.date.today()
    end = today.replace(day=1) - dt.timedelta(days=1)  # last day of previous month
    start_month = end.replace(day=1)
    for _ in range(months - 1):
        start_month = (start_month - dt.timedelta(days=1)).replace(day=1)
    return start_month.strftime("%Y%m0100"), end.strftime("%Y%m0100")


def pageviews(title: str, start: str, end: str) -> int | None:
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"en.wikipedia/all-access/all-agents/{urllib.parse.quote(title, safe='')}"
        f"/monthly/{start}/{end}"
    )
    payload = _get(url)
    if not payload or "items" not in payload:
        return None
    return sum(item.get("views", 0) for item in payload["items"])


def load_cache(path: str | None = None) -> dict:
    """Read the cache. The path is resolved at call time, not at import time, so
    callers can redirect CACHE_PATH before calling."""
    path = path or CACHE_PATH
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_cache(cache: dict, path: str | None = None) -> None:
    path = path or CACHE_PATH
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(cache, fh, indent=2, ensure_ascii=False)


def fetch_popularity(cities: list[str], months: int = 12, workers: int = 2) -> dict[str, dict]:
    """Look up annual pageviews per city through the disk cache. Per-article
    calls cannot be batched, so they run on a small thread pool."""
    from concurrent.futures import ThreadPoolExecutor

    start, end = monthly_range(months)
    cache = load_cache()
    key_prefix = f"{start}-{end}:"
    results: dict[str, dict] = {c: cache[key_prefix + c] for c in cities if key_prefix + c in cache}
    pending = [c for c in cities if c not in results]

    if not pending:
        return results

    print(f"looking up Wikipedia pageviews for {len(pending)} cities "
          f"({start[:6]}-{end[:6]}); cached after this run", file=sys.stderr)

    titles = resolve_titles(pending)

    def one(city: str) -> tuple[str, dict]:
        title = titles.get(city)
        views = pageviews(title, start, end) if title else None
        return city, {"title": title, "views": views}

    done = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for city, record in pool.map(one, pending):
            results[city] = record
            # Cache only successes, so failures are retried on a later run.
            if record.get("views"):
                cache[key_prefix + city] = record
            done += 1
            if done % 20 == 0 or done == len(pending):
                print(f"  pageviews {done}/{len(pending)}", file=sys.stderr)
                save_cache(cache)  # checkpoint: an interrupted run resumes

    # Failures under concurrency are usually rate limiting; retry them serially.
    retry = [c for c in pending if not results[c].get("views") and titles.get(c)]
    if retry:
        print(f"  retrying {len(retry)} failed lookups serially", file=sys.stderr)
        for city in retry:
            time.sleep(PAUSE)
            views = pageviews(titles[city], start, end)
            if views:
                record = {"title": titles[city], "views": views}
                results[city] = record
                cache[key_prefix + city] = record

    save_cache(cache)
    failed = [c for c in pending if not results[c].get("views")]
    if failed:
        print(f"  {len(failed)} lookups failed (will retry on the next run): "
              f"{', '.join(failed[:8])}{'...' if len(failed) > 8 else ''}", file=sys.stderr)
    return results


# Fixed anchors in annual English Wikipedia pageviews, so a city's obscurity is
# the same in every thread and rankings can be compared.
VIEWS_FAMOUS = 10_000_000   # obscurity 0.0 at or above this
VIEWS_OBSCURE = 10_000      # obscurity 1.0 at or below this


def obscurity(results: dict[str, dict]) -> dict[str, float | None]:
    """Map each city to 0-1, where 1.0 is deeply obscure. Log-scaled because
    pageviews span orders of magnitude; a failed lookup gets None, not a guess.
    """
    hi, lo = math.log(VIEWS_FAMOUS), math.log(VIEWS_OBSCURE)
    span = hi - lo
    out: dict[str, float | None] = {}
    for city, record in results.items():
        views = record.get("views")
        if not views or views <= 0:
            out[city] = None
            continue
        value = (hi - math.log(views)) / span
        out[city] = round(min(1.0, max(0.0, value)), 4)
    return out
