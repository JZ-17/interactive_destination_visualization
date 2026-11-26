"""Wikipedia pageview lookups, used as a proxy for how well-known a city is.

This does not affect the consensus ranking. It adds an independent popularity
signal to the output so a genuinely obscure city can be told apart from a famous
one that merely came up a lot in conversation.

Results are cached to disk, so only the first run pays the API cost.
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
                # Jittered exponential backoff: without the jitter, concurrent
                # workers that get throttled together retry in lockstep and
                # trip the limit again.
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
    """Follow redirects to canonical article titles, up to 50 titles per request.

    Necessary because pageviews are counted per title: "Gdansk" is a redirect
    stub with a few thousand views while "Gdansk" with its proper diacritics has
    the real traffic. Skipping this makes every city with a non-ASCII name look
    far more obscure than it is.

    Batched because each round trip to Wikipedia costs ~15s from some networks;
    one call per city turns a 2-minute job into an hour.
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
             # pageprops lets us spot disambiguation pages, which are the main
             # source of wrong pageview counts: a bare "Columbus" or "Portland"
             # resolves to a disambiguation stub with a few thousand views, and
             # the city then looks far more obscure than it is.
             # Only the disambiguation flag is reliable here. Requiring
             # coordinates as proof of placehood was tried and rejected: some
             # real city articles (Krakow among them) return none, so it
             # stripped obscurity from legitimate cities.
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
                # Ambiguous: refuse to guess. The city keeps its consensus-only
                # score rather than being credited with a stub's low traffic.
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
    """Look up annual pageviews per city, using and updating the disk cache.

    Title resolution is batched; the per-article pageview calls cannot be, so
    they run on a small thread pool. Six concurrent requests is negligible load
    for Wikimedia and turns a ~30 minute wait into a few minutes.
    """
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
            # Only cache successes. Caching a failed lookup makes it permanent:
            # the city would never be retried on a later run.
            if record.get("views"):
                cache[key_prefix + city] = record
            done += 1
            if done % 20 == 0 or done == len(pending):
                print(f"  pageviews {done}/{len(pending)}", file=sys.stderr)
                save_cache(cache)  # checkpoint: an interrupted run resumes

    # Anything that failed under concurrency gets one serial retry: the common
    # cause is rate limiting, and these same titles succeed when asked one at a
    # time. Cheap, because by this point the list is short.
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


# Fixed anchors, in annual English Wikipedia pageviews. Using the thread's own
# min and max instead would make obscurity relative to whatever cities happened
# to come up, so the same city would score differently in different threads and
# two rankings could not be compared.
VIEWS_FAMOUS = 10_000_000   # obscurity 0.0 at or above this
VIEWS_OBSCURE = 10_000      # obscurity 1.0 at or below this


def obscurity(results: dict[str, dict]) -> dict[str, float | None]:
    """Map each city to 0-1 on an absolute scale, where 1.0 is deeply obscure.

    Log-scaled because pageviews span orders of magnitude. Cities whose lookup
    failed get None rather than a guessed value, so a failed request never
    masquerades as obscurity.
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
