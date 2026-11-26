#!/usr/bin/env python3
"""Find each city's official tourism site and scrape its homepage text.

Given a city name, this searches the web, scores the results to pick the
official destination-marketing site (visit.gent.be, not tripadvisor.com and not
the city council), fetches that homepage and extracts the readable text with
navigation, buttons and boilerplate stripped out.

Single city:
    python site_scraper.py --city Ghent

Batch, producing the CSV:
    python site_scraper.py --popular popular.txt --hidden hidden.txt \\
        --out city_sites.csv

Each input file is one city per line; "City, Country" is accepted and overrides
the built-in country mapping. Results are cached per city under .cache/sites/,
so re-runs are nearly free and an interrupted run resumes.
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import os
import re
import threading
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from countries import COUNTRY_OF, SITE_OVERRIDES, TLD_OF

# A browser User-Agent: several tourism sites and both search endpoints return
# 403 to obviously scripted agents.
USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
SEARCH_PAUSE = 2.5   # DuckDuckGo throttles fast repeat queries
FETCH_PAUSE = 0.5
CACHE_DIR = ".cache/sites"
BROWSER_DIR = ".cache/browser"
THIN_TEXT = 500      # below this many characters, flag the row for review
MIN_SCORE = 5        # below this, refuse to scrape rather than trust a blog

_SSL: ssl.SSLContext | None = None

# Sites that are never a city's own official tourism board. Aggregators, OTAs
# and content farms otherwise dominate these search results.
BLOCKED = (
    "tripadvisor", "expedia", "booking.com", "hotels.com", "agoda", "trivago",
    "kayak", "airbnb", "vrbo", "viator", "getyourguide", "klook", "civitatis",
    "wikipedia", "wikivoyage", "wikitravel", "lonelyplanet", "roughguides",
    "fodors", "frommers", "timeout", "cntraveler", "travelandleisure",
    "nomadicmatt", "earthtrekkers", "thecrazytourist", "planetware",
    "touropia", "visitacity", "tourismattractions", "tripsavvy", "nationalgeographic",
    "reddit", "youtube", "facebook", "instagram", "twitter", "x.com", "tiktok",
    "pinterest", "quora", "medium.com", "britannica", "yelp", "google.",
    "duckduckgo", "bing.com", "amazon.", "ebay.", "linkedin",
)

# Hostname fragments that signal a destination-marketing organisation.
DMO_HINTS = ("visit", "tourism", "tourist", "travel", "discover", "experience",
             "explore", "goto", "see", "welcome", "destination")


def ssl_context() -> ssl.SSLContext:
    """python.org macOS builds ship without a usable CA bundle; certifi fixes it."""
    global _SSL
    if _SSL is None:
        try:
            import certifi
            _SSL = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            _SSL = ssl.create_default_context()
    return _SSL


def fetch(url: str, retries: int = 3, timeout: int = 30) -> str | None:
    """GET a URL and return decoded text, or None if it cannot be read."""
    for attempt in range(retries):
        request = urllib.request.Request(url, headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9",
        })
        try:
            with urllib.request.urlopen(request, timeout=timeout, context=ssl_context()) as response:
                raw = response.read()
            charset = "utf-8"
            return raw.decode(charset, "ignore")
        except urllib.error.HTTPError as err:
            if err.code in (429, 500, 502, 503) and attempt < retries - 1:
                time.sleep(2 ** attempt + 2)
                continue
            return None
        except Exception:
            if attempt < retries - 1:
                time.sleep(2 ** attempt + 1)
                continue
            return None
    return None


# --------------------------------------------------------------------------
# Search
# --------------------------------------------------------------------------

def unwrap_bing(href: str) -> str:
    """Decode Bing's redirect wrapper.

    Every Bing result links through bing.com/ck/a?...&u=a1<base64url>, so the
    real destination has to be decoded or the whole result set looks like it
    points at bing.com.
    """
    match = re.search(r"[?&]u=a1([A-Za-z0-9_-]+)", href)
    if not match:
        return href
    encoded = match.group(1)
    padding = "=" * (-len(encoded) % 4)
    try:
        return base64.urlsafe_b64decode(encoded + padding).decode("utf-8", "ignore")
    except Exception:
        return href


def search(query: str) -> list[tuple[str, str]]:
    """Return (title, url) results, trying DuckDuckGo then Bing.

    Both engines throttle repeated scripted queries, so three endpoints are
    tried in turn. DuckDuckGo wraps links in a uddg= redirect and mixes in
    sponsored y.js entries; Bing base64-encodes its destinations.
    """
    from bs4 import BeautifulSoup

    results: list[tuple[str, str]] = []
    encoded = urllib.parse.urlencode({"q": query})

    for endpoint, selector in (
        (f"https://html.duckduckgo.com/html/?{encoded}", "a.result__a"),
        (f"https://lite.duckduckgo.com/lite/?{encoded}", "a.result-link"),
    ):
        html = fetch(endpoint)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        for anchor in soup.select(selector):
            href = anchor.get("href", "")
            if "y.js" in href or "ad_domain" in href:
                continue  # sponsored result
            match = re.search(r"uddg=([^&]+)", href)
            url = urllib.parse.unquote(match.group(1)) if match else href
            if url.startswith("http"):
                results.append((anchor.get_text(strip=True), url))
        if results:
            break
        time.sleep(1.5)

    if not results:  # both DuckDuckGo endpoints throttled
        time.sleep(SEARCH_PAUSE)
        html = fetch(f"https://www.bing.com/search?{encoded}")
        if html:
            soup = BeautifulSoup(html, "html.parser")
            for heading in soup.select("li.b_algo h2 a"):
                url = unwrap_bing(heading.get("href", ""))
                if url.startswith("http"):
                    results.append((heading.get_text(strip=True), url))

    # De-duplicate by URL, preserving order.
    seen, unique = set(), []
    for title, url in results:
        if url not in seen:
            seen.add(url)
            unique.append((title, url))
    return unique


def slugs(city: str) -> list[str]:
    """Ways a city's name can appear inside a hostname."""
    plain = re.sub(r"[^a-z]", "", city.lower())
    parts = [re.sub(r"[^a-z]", "", w.lower()) for w in city.split() if w]
    out = [plain] + [p for p in parts if len(p) > 3]
    # Common endonyms and short forms that appear in official domains.
    extra = {"krakow": ["krakow", "krakov"], "gdansk": ["gdansk"],
             "ghent": ["gent", "ghent"], "cologne": ["koeln", "cologne"],
             "munich": ["muenchen", "munich"], "prague": ["praha", "prague"],
             "vienna": ["wien", "vienna"], "warsaw": ["warszawa", "warsaw"],
             "lisbon": ["lisboa", "lisbon"], "naples": ["napoli", "naples"],
             "florence": ["firenze", "florence"], "milan": ["milano", "milan"],
             "copenhagen": ["copenhagen", "kobenhavn"], "the hague": ["denhaag", "hague"],
             "bruges": ["brugge", "bruges"], "seville": ["sevilla", "seville"],
             "kyiv": ["kyiv", "kiev"], "belgrade": ["beograd", "belgrade"],
             "bucharest": ["bucuresti", "bucharest"], "sao paulo": ["saopaulo"],
             "mexico city": ["mexicocity", "cdmx"], "quebec city": ["quebec"]}
    out += extra.get(city.lower(), [])
    return list(dict.fromkeys(s for s in out if s))


def score_candidate(title: str, url: str, city: str, country: str | None) -> int:
    """Heuristic score for "this is the city's official tourism homepage"."""
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower().removeprefix("www.")
    path = parsed.path.rstrip("/")
    lower_title = title.lower()

    if any(b in host for b in BLOCKED):
        return -100

    score = 0
    names = slugs(city)
    in_host = any(n in host for n in names)
    in_title = any(n in re.sub(r"[^a-z]", "", lower_title) for n in names)
    # The city has to appear somewhere. Without this, a domain that merely
    # contains "visit" wins on the DMO bonus alone -- "Bangkok" resolved to
    # ctvisit.com, Connecticut's tourism board.
    if not in_host and not in_title:
        return -50
    if in_host:
        score += 4                                   # city name in the domain
    if in_title:
        score += 2                                   # city named in the page title
    if any(h in host for h in DMO_HINTS):
        score += 3                                   # visit.../...tourism.../
    if in_host and any(h in host for h in DMO_HINTS):
        score += 2                                   # both together: visitghent.be
    tld = TLD_OF.get((country or "").lower())
    if tld and host.endswith(tld):
        score += 2                                   # national TLD matches
    if "official" in lower_title:
        score += 1
    if host.endswith((".gov", ".gov.uk", ".gouv.fr")):
        score += 1                                   # official, but usually not a DMO

    # Prefer a homepage. A short language prefix is still a homepage; anything
    # deeper is an interior page.
    depth = [p for p in path.split("/") if p]
    if not depth:
        score += 2
    elif len(depth) == 1 and re.fullmatch(r"[a-z]{2}(-[a-z]{2})?|en-us|english", depth[0]):
        score += 2
    else:
        score -= 2 * (len(depth) - 1)

    if host.count(".") >= 3:
        score -= 1                                   # deep subdomain, often a microsite
    return score


def homepage_of(url: str) -> str:
    """Reduce a result URL to its homepage, keeping a language prefix if present."""
    parsed = urllib.parse.urlparse(url)
    depth = [p for p in parsed.path.split("/") if p]
    if depth and re.fullmatch(r"[a-z]{2}(-[a-z]{2})?|en-us|english", depth[0]):
        return f"{parsed.scheme}://{parsed.netloc}/{depth[0]}"
    return f"{parsed.scheme}://{parsed.netloc}/"


def find_site(city: str, country: str | None) -> dict:
    """Search for and choose the city's official tourism site."""
    pinned = SITE_OVERRIDES.get(city.lower())
    if pinned:
        return {"url": pinned, "confidence": "pinned", "score": 99,
                "candidates": [f"{pinned} (pinned)"]}
    queries = [f"{city} official tourism website",
               f"visit {city} official tourist board"]
    scored: dict[str, tuple[int, str]] = {}
    for i, query in enumerate(queries):
        if i:
            time.sleep(SEARCH_PAUSE)
        for title, url in search(query)[:10]:
            value = score_candidate(title, url, city, country)
            if value <= 0:
                continue
            page = homepage_of(url)
            # Keep the best score seen for each candidate homepage.
            if page not in scored or value > scored[page][0]:
                scored[page] = (value, title)
        if scored and max(v for v, _ in scored.values()) >= 8:
            break  # confident already; skip the second query

    if not scored:
        return {"url": "", "confidence": "none", "score": 0, "candidates": []}

    ranked = sorted(scored.items(), key=lambda kv: -kv[1][0])
    best_url, (best_score, _) = ranked[0]
    if best_score < MIN_SCORE:
        # Nothing convincing. Scraping the best of a bad set puts a travel
        # blog's text in the row, which is worse than an empty cell.
        return {"url": "", "confidence": "low", "score": best_score,
                "candidates": [f"{u} ({s})" for u, (s, _) in ranked[:4]]}
    confidence = "high" if best_score >= 8 else "medium"
    return {
        "url": best_url,
        "confidence": confidence,
        "score": best_score,
        "candidates": [f"{u} ({s})" for u, (s, _) in ranked[:4]],
    }


# --------------------------------------------------------------------------
# Text extraction
# --------------------------------------------------------------------------

# Elements that are chrome, not content.
STRIP_TAGS = ("script", "style", "noscript", "svg", "iframe", "nav", "header",
              "footer", "button", "form", "aside", "select", "option", "label",
              "input", "textarea", "video", "audio", "picture", "figure")
# Class/id tokens that mark chrome on a typical tourism site. Matched as whole
# tokens after splitting on "-" and "_", so "no-sidebar" does not match "sidebar"
# by accident -- an earlier substring version deleted entire page bodies.
STRIP_HINTS = frozenset({
    "nav", "navbar", "navigation", "menu", "submenu", "cookie", "cookies",
    "consent", "gdpr", "breadcrumb", "breadcrumbs", "footer", "social",
    "share", "sharing", "newsletter", "subscribe", "skip", "modal", "popup",
    "overlay", "toolbar", "topbar", "sidebar", "offcanvas", "hamburger",
    "langswitch", "languageswitcher", "backtotop", "pagination", "pager",
})
# Structural elements are never chrome, whatever their class says.
KEEP_TAGS = frozenset({"html", "body", "main", "article", "section"})


def extract_text(html: str) -> str:
    """Pull the readable prose out of a page, dropping navigation and buttons."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(list(STRIP_TAGS)):
        tag.decompose()
    # Anything explicitly marked as navigation for assistive tech.
    for tag in soup.find_all(attrs={"role": ["navigation", "banner", "search",
                                             "contentinfo", "menu", "menubar",
                                             "dialog", "alertdialog"]}):
        tag.decompose()
    for tag in soup.find_all(attrs={"aria-hidden": "true"}):
        tag.decompose()
    # Class and id heuristics. Collect first, then remove: decomposing a tag
    # while iterating detaches its descendants, and touching one afterwards
    # raises because its attrs are gone.
    # Total text before the class heuristics, used as a safety check below.
    total = len(soup.get_text(" ", strip=True))

    doomed = []
    for tag in soup.find_all(True):
        if tag.attrs is None or tag.name in KEEP_TAGS:
            continue
        # Match whole class/id tokens, not substrings: a body class of
        # "no-sidebar" must not match the hint "sidebar".
        tokens = set()
        for value in (tag.get("class") or []) + [str(tag.get("id") or "")]:
            tokens.update(re.split(r"[-_\s]+", value.lower()))
        if not tokens & STRIP_HINTS:
            continue
        # Never delete a container holding most of the page: chrome is small,
        # and a wrapper matching by accident would take the content with it.
        if total and len(tag.get_text(" ", strip=True)) > 0.25 * total:
            continue
        doomed.append(tag)
    for tag in doomed:
        if tag.attrs is not None:
            tag.decompose()

    # Prefer the main content region when the page marks one.
    root = soup.find("main") or soup.find(attrs={"role": "main"}) or soup.body or soup

    lines: list[str] = []
    for block in root.find_all(["h1", "h2", "h3", "h4", "p", "li", "blockquote",
                                "dd", "dt", "td", "span", "div"]):
        # Only take a block's own text, so nested elements are not repeated.
        text = " ".join(block.find_all(string=True, recursive=False))
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) < 3:
            continue
        # A fragment with no spaces and no sentence punctuation is almost always
        # a label or a button, not prose.
        if " " not in text and not text.endswith((".", "!", "?")):
            continue
        lines.append(text)

    # Drop consecutive duplicates (repeated card titles, etc.) while keeping order.
    deduped: list[str] = []
    seen: set[str] = set()
    for line in lines:
        key = line.lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(line)

    return "\n".join(deduped).strip()


def scrape_city(city: str, country: str | None = None, refresh: bool = False) -> dict:
    """Find the official site for one city and scrape its homepage text.

    A per-city alarm caps the work. urllib's socket timeout does not cover
    every way a connection can stall, and without this cap a single
    unresponsive site halts the whole run.
    """
    country = country or COUNTRY_OF.get(city.lower(), "")
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_path = os.path.join(CACHE_DIR, re.sub(r"[^a-z0-9]+", "_", city.lower()) + ".json")

    if not refresh and os.path.exists(cache_path):
        try:
            with open(cache_path, encoding="utf-8") as fh:
                cached = json.load(fh)
            if cached.get("text"):
                print(f"  {city}: cached", file=sys.stderr)
                return cached
        except (json.JSONDecodeError, OSError):
            pass

    # The batch loop runs each city on a worker thread with a join timeout,
    # which is what actually bounds the work: signal.alarm cannot be armed off
    # the main thread, and a socket timeout does not cover a DNS stall.
    return _scrape_city(city, country, cache_path)


def _scrape_city(city: str, country: str, cache_path: str) -> dict:
    found = find_site(city, country)
    record = {
        "city": city,
        "country": country,
        "url": found["url"],
        "confidence": found["confidence"],
        "score": found["score"],
        "candidates": found["candidates"],
        "text": "",
        "chars": 0,
        "note": "",
    }

    if not found["url"]:
        record["note"] = ("no confident official site; needs a manual pick"
                          if found["candidates"] else "no results from search")
        print(f"  {city}: NO SITE FOUND", file=sys.stderr)
        return record

    # Browser-captured text exists only for sites that already refused a
    # scripted fetch, so when it is present, skip straight to it rather than
    # burning a full retry cycle re-confirming the block.
    browser_path = os.path.join(BROWSER_DIR,
                                re.sub(r"[^a-z0-9]+", "_", city.lower()) + ".txt")
    if os.path.exists(browser_path):
        with open(browser_path, encoding="utf-8") as fh:
            captured = fh.read().strip()
        if captured:
            record["text"] = captured
            record["chars"] = len(captured)
            record["note"] = "text captured via browser (site blocks scripts or renders via JS)"
            with open(cache_path, "w", encoding="utf-8") as fh:
                json.dump(record, fh, indent=2, ensure_ascii=False)
            print(f"  {city}: browser text ({len(captured):,} chars)", file=sys.stderr)
            return record

    time.sleep(FETCH_PAUSE)
    html = fetch(found["url"])
    if not html:
        browser_path = os.path.join(BROWSER_DIR,
                                    re.sub(r"[^a-z0-9]+", "_", city.lower()) + ".txt")
        if os.path.exists(browser_path):
            with open(browser_path, encoding="utf-8") as fh:
                captured = fh.read().strip()
            record["text"] = captured
            record["chars"] = len(captured)
            record["note"] = "text captured via browser (site blocks scripted requests)"
            with open(cache_path, "w", encoding="utf-8") as fh:
                json.dump(record, fh, indent=2, ensure_ascii=False)
            print(f"  {city}: browser text ({len(captured):,} chars)", file=sys.stderr)
            return record
        record["note"] = "homepage could not be fetched"
        print(f"  {city}: fetch failed for {found['url']}", file=sys.stderr)
        return record

    text = extract_text(html)

    # Some official sites block scripted requests outright or render their text
    # with JavaScript. Those pages were captured through a real browser and
    # saved under .cache/browser/; prefer that text when the static fetch came
    # back thin.
    browser_path = os.path.join(BROWSER_DIR,
                                re.sub(r"[^a-z0-9]+", "_", city.lower()) + ".txt")
    if len(text) < THIN_TEXT and os.path.exists(browser_path):
        with open(browser_path, encoding="utf-8") as fh:
            captured = fh.read().strip()
        if len(captured) > len(text):
            text = captured
            record["note"] = "text captured via browser (site blocks scripts or renders via JS)"

    record["text"] = text
    record["chars"] = len(text)
    if len(text) < THIN_TEXT:
        # Usually a JavaScript-rendered homepage: the HTML carries almost no prose.
        record["note"] = "thin text, likely JS-rendered"
    elif found["confidence"] == "low":
        record["note"] = "low confidence in site match"

    with open(cache_path, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=2, ensure_ascii=False)

    print(f"  {city}: {found['url']} ({found['confidence']}, {len(text):,} chars)",
          file=sys.stderr)
    return record


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def read_city_file(path: str) -> list[tuple[str, str]]:
    """Read one city per line; "City, Country" overrides the built-in mapping."""
    out: list[tuple[str, str]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "," in line:
                city, _, country = line.partition(",")
                out.append((city.strip(), country.strip()))
            else:
                out.append((line, ""))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--city", help="scrape a single city and print the result")
    parser.add_argument("--popular", help="file of popular cities, one per line")
    parser.add_argument("--hidden", help="file of underrated cities, one per line")
    parser.add_argument("--out", default="city_sites.csv", help="output CSV path")
    parser.add_argument("--refresh", action="store_true", help="ignore the cache")
    parser.add_argument("--country", default="", help="country for --city")
    args = parser.parse_args()

    if not args.city and not (args.popular or args.hidden):
        parser.error("give --city, or --popular/--hidden with city list files")

    if args.city:
        record = scrape_city(args.city, args.country or None, refresh=args.refresh)
        print(f"\ncity       : {record['city']}")
        print(f"country    : {record['country']}")
        print(f"site       : {record['url']}  [{record['confidence']}, score {record['score']}]")
        print(f"candidates : {', '.join(record['candidates']) or '-'}")
        print(f"chars      : {record['chars']:,}   {record['note']}")
        print(f"\n--- text (first 600 chars) ---\n{record['text'][:600]}")
        return 0

    jobs: list[tuple[str, str, str]] = []
    for path, category in ((args.popular, "popular"), (args.hidden, "hidden")):
        if path:
            jobs += [(city, country, category) for city, country in read_city_file(path)]

    print(f"scraping {len(jobs)} cities", file=sys.stderr)
    rows = []
    for i, (city, country, category) in enumerate(jobs, 1):
        print(f"[{i}/{len(jobs)}]", end=" ", file=sys.stderr)
        # Run each city on a daemon thread with a hard join timeout. A DNS or
        # socket stall cannot be interrupted by signal.alarm or a socket
        # timeout, and one unresponsive host would otherwise halt the run;
        # abandoning the thread lets the batch continue.
        box: dict = {}

        # box is bound as a default argument along with the city: it is
        # reassigned every iteration, and a closure reference would let an
        # abandoned thread write its result into a later city's box, producing
        # a duplicate row for itself and dropping that city entirely.
        def work(city=city, country=country, box=box):
            try:
                box["record"] = scrape_city(city, country or None, refresh=args.refresh)
            except Exception as err:
                box["error"] = str(err)

        worker = threading.Thread(target=work, daemon=True)
        worker.start()
        worker.join(timeout=100)
        record = box.get("record")
        if record is None:
            reason = box.get("error") or "stalled past 100s"
            print(f"  {city}: SKIPPED ({reason})", file=sys.stderr)
            record = {"city": city, "country": country or COUNTRY_OF.get(city.lower(), ""),
                      "url": "", "confidence": "none", "score": 0, "candidates": [],
                      "text": "", "chars": 0, "note": f"skipped: {reason}"}
        record["category"] = category
        rows.append(record)

    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["City", "Country", "Category", "Site link", "Site text",
                         "confidence", "chars", "note"])
        for r in rows:
            writer.writerow([r["city"], r["country"], r["category"], r["url"],
                             r["text"], r["confidence"], r["chars"], r["note"]])

    ok = sum(1 for r in rows if r["chars"] >= THIN_TEXT)
    review = [r["city"] for r in rows if r["note"]]
    print(f"\nwrote {args.out}: {len(rows)} rows, {ok} with full text", file=sys.stderr)
    if review:
        print(f"needs review ({len(review)}): {', '.join(review)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
