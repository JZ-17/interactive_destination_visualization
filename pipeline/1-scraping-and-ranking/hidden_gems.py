#!/usr/bin/env python3
"""Rank the cities a Reddit thread agrees on.

Pulls city names out of thread comments with spaCy NER and ranks them by
breadth (distinct authors), endorsement (upvotes) and obscurity (inverse
Wikipedia pageviews).

    Score(c) = 100 * ( alpha * B_hat(c) + beta * E_hat(c) + gamma * obscurity(c) )

    B(c)     = number of distinct authors whose comments mention c
    E(c)     = sum over mentioning comments of log(1 + max(score, 0))
    B_hat/E_hat = each divided by the largest value in the thread

Upvotes are log-damped because Reddit scores are heavy-tailed: otherwise one
+4000 comment would outweigh thirty people agreeing.

Usage:
    python hidden_gems.py <thread-url> [more urls...] [--alpha 0.5] [--outdir out]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field

import reddit_api
import wikipedia
from places import ALIASES, HARD_CITIES, NON_CITY

# LOC is included because spaCy puts some smaller towns there rather than GPE.
CITY_LABELS = {"GPE", "LOC"}
# spaCy often gives cities that are also English words the wrong label; accepting
# these for HARD_CITIES recovers Split, Nice and Bath.
HARD_CITY_LABELS = CITY_LABELS | {"PERSON", "ORG", "NORP", "FAC", "EVENT", "WORK_OF_ART"}

QUOTE_LINE = re.compile(r"^\s*&gt;.*$|^\s*>.*$", re.MULTILINE)
CODE_BLOCK = re.compile(r"```.*?```|`[^`]*`", re.DOTALL)
URL = re.compile(r"https?://\S+|www\.\S+")
MD_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")


# --------------------------------------------------------------------------
# Scraping
# --------------------------------------------------------------------------

@dataclass
class Comment:
    id: str
    author: str
    body: str
    score: int
    depth: int
    permalink: str
    thread: str

    @property
    def author_key(self) -> str:
        """Identity for breadth counting. Each deleted comment counts as its own
        author, since "[deleted]" is many people."""
        if self.author in ("[deleted]", "[removed]", ""):
            return f"[deleted]:{self.id}"
        return self.author.lower()


def walk(node: object, thread: str, out: list[Comment], more: list[str], depth: int = 0,
         include_post: bool = False) -> None:
    """Recursively flatten a Reddit comment listing into Comment records."""
    if isinstance(node, list):
        for item in node:
            walk(item, thread, out, more, depth, include_post)
        return
    if not isinstance(node, dict):
        return

    kind, data = node.get("kind"), node.get("data")
    if not isinstance(data, dict):
        return

    if kind == "Listing":
        walk(data.get("children", []), thread, out, more, depth, include_post)
        return

    if kind == "more":
        # "load more comments" stub: remember the ids to fetch separately.
        more.extend(data.get("children", []))
        return

    if kind == "t1":
        body = data.get("body") or ""
        if body not in ("[deleted]", "[removed]"):
            out.append(
                Comment(
                    id=data.get("id", ""),
                    author=data.get("author") or "[deleted]",
                    body=body,
                    score=int(data.get("score") or 0),
                    depth=int(data.get("depth", depth) or 0),
                    permalink="https://www.reddit.com" + (data.get("permalink") or ""),
                    thread=thread,
                )
            )
        walk(data.get("replies") or [], thread, out, more, depth + 1, include_post)
        return

    if kind == "t3":
        # The submission. Its score dwarfs comment scores and would hand the OP's
        # city a runaway endorsement, so it is off unless --include-post.
        selftext = data.get("selftext") or ""
        if include_post and selftext.strip():
            out.append(
                Comment(
                    id=data.get("id", "post"),
                    author=data.get("author") or "[deleted]",
                    body=selftext,
                    score=int(data.get("score") or 0),
                    depth=0,
                    permalink="https://www.reddit.com" + (data.get("permalink") or ""),
                    thread=thread,
                )
            )


def load_thread_file(path: str, include_post: bool = False) -> tuple[str, list[Comment]]:
    """Parse a thread's .json listing saved from a logged-in browser, for use
    without API credentials. 'Load more comments' stubs stay unexpanded."""
    with open(path, encoding="utf-8") as fh:
        payload = json.load(fh)

    title = "unknown"
    try:
        title = payload[0]["data"]["children"][0]["data"]["title"]
    except (KeyError, IndexError, TypeError):
        pass

    comments: list[Comment] = []
    stubs: list[str] = []
    walk(payload, title, comments, stubs, include_post=include_post)
    print(f"  {len(comments)} comments from {path}", file=sys.stderr)
    if stubs:
        print(f"  note: {len(stubs)} 'load more comments' stubs cannot be expanded "
              f"from a saved file", file=sys.stderr)
    return title, comments


def scrape_thread(client: reddit_api.Reddit, url: str, max_more: int = 800,
                  include_post: bool = False) -> tuple[str, list[Comment]]:
    """Fetch a thread and expand its 'load more comments' stubs."""
    submission = reddit_api.post_id(url)
    print(f"fetching thread {submission}", file=sys.stderr)
    payload = client.thread(submission)

    title = "unknown"
    try:
        title = payload[0]["data"]["children"][0]["data"]["title"]
    except (KeyError, IndexError, TypeError):
        pass

    comments: list[Comment] = []
    more_ids: list[str] = []
    walk(payload, title, comments, more_ids, include_post=include_post)
    print(f"  {len(comments)} comments loaded, {len(more_ids)} 'more' stubs", file=sys.stderr)

    # morechildren takes 100 ids per request and can itself return further stubs,
    # so loop until the queue drains or the budget runs out.
    seen = {c.id for c in comments}
    queue = [cid for cid in more_ids]
    expanded = 0
    while queue and expanded < max_more:
        batch = queue[: max_more - expanded]
        queue = queue[len(batch):]
        expanded += len(batch)
        things = client.more_children(submission, batch)
        found: list[Comment] = []
        new_stubs: list[str] = []
        walk(things, title, found, new_stubs)
        new = [c for c in found if c.id not in seen]
        seen.update(c.id for c in new)
        comments.extend(new)
        queue.extend(cid for cid in new_stubs if cid not in seen)
        print(f"  +{len(new)} comments (total {len(comments)})", file=sys.stderr)

    if queue:
        print(f"  note: {len(queue)} stubs left unexpanded (raise --max-more)", file=sys.stderr)
    return title, comments


# --------------------------------------------------------------------------
# City extraction
# --------------------------------------------------------------------------

def clean(body: str) -> str:
    """Strip the parts of a comment that are not the author's own words."""
    body = CODE_BLOCK.sub(" ", body)
    body = QUOTE_LINE.sub(" ", body)  # quoting someone else is not your mention
    body = MD_LINK.sub(r"\1", body)
    body = URL.sub(" ", body)
    return body.replace("&amp;", "&").replace("&#39;", "'")


def canonical(text: str) -> str | None:
    """Normalise one entity string to a city label, or None if it isn't a city."""
    name = text.strip().strip(".,;:!?\"'()[]")
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"['’]s$", "", name)
    if len(name) < 3 or not any(ch.isalpha() for ch in name):
        return None

    key = name.lower()
    key = re.sub(r"^(the|a) ", "", key)
    if key in NON_CITY:
        return None
    if key in ALIASES:
        return ALIASES[key]
    # Not an alias: drop short all-caps acronyms.
    if name.isupper() and len(name) <= 4:
        return None
    return " ".join(w if w[:1].isupper() else w.capitalize() for w in name.split())


def add_entity_ruler(nlp) -> None:
    """Put an EntityRuler of known city names ahead of the NER.

    The small model misses names in short comments ("Porto. Just Porto."); the
    NER still catches cities the rules lack. HARD_CITIES match case-sensitively,
    so "a nice trip" stays prose.
    """
    if "entity_ruler" in nlp.pipe_names:
        return
    ruler = nlp.add_pipe("entity_ruler", before="ner", config={"overwrite_ents": True})
    patterns = []
    for surface in ALIASES:
        tokens = surface.split()
        if surface in HARD_CITIES:
            # Require the written capitalisation to avoid matching the common word.
            patterns.append({"label": "GPE",
                             "pattern": [{"TEXT": t.capitalize()} for t in tokens]})
        else:
            patterns.append({"label": "GPE",
                             "pattern": [{"LOWER": t} for t in tokens]})
    ruler.add_patterns(patterns)


# A city named right after these is the thing being compared against, not the
# thing being recommended: "cheaper than Lisbon", "unlike Paris", "Osaka vs Tokyo".
CONTRAST_BEFORE = {"than", "unlike", "vs", "vs.", "versus", "besides", "beats", "beat"}
# Two-token lead-ins with the same effect.
CONTRAST_PHRASES = {("instead", "of"), ("compared", "to"), ("rather", "than"),
                    ("as", "opposed"), ("nothing", "like")}
# A dismissal anywhere near the mention: "I wouldn't say Salzburg is underrated".
DISMISSAL = {"overrated", "overhyped", "touristy", "disappointing", "disappointed"}


def is_contrastive(doc, ent) -> bool:
    """True when a mention is a foil or a dismissal rather than a recommendation.
    A surface-form heuristic, not parsing."""
    start, end = ent.start, ent.end
    if start > 0 and doc[start - 1].lower_ in CONTRAST_BEFORE:
        return True
    if start > 1 and (doc[start - 2].lower_, doc[start - 1].lower_) in CONTRAST_PHRASES:
        return True
    # Negated copula just before: "is not Prague", "isn't Vienna".
    window_before = [t.lower_ for t in doc[max(0, start - 3):start]]
    if {"not", "n't", "never"} & set(window_before):
        return True
    window_after = [t.lower_ for t in doc[end:min(len(doc), end + 5)]]
    if DISMISSAL & set(window_after):
        return True
    return False


def extract(comments: list[Comment], nlp, drop_contrastive: bool = True) -> dict[str, list[Comment]]:
    """Map canonical city name -> the comments that mention it."""
    mentions: dict[str, list[Comment]] = defaultdict(list)
    texts = [clean(c.body) for c in comments]
    for comment, doc in zip(comments, nlp.pipe(texts, batch_size=64)):
        hits: set[str] = set()
        for ent in doc.ents:
            lowered = ent.text.strip().lower()
            if lowered in HARD_CITIES:
                allowed = ent.label_ in HARD_CITY_LABELS
            else:
                allowed = ent.label_ in CITY_LABELS
            if not allowed:
                continue
            if drop_contrastive and is_contrastive(doc, ent):
                continue
            city = canonical(ent.text)
            if city:
                hits.add(city)
        for city in hits:  # one comment counts once per city, not per repetition
            mentions[city].append(comment)
    return mentions


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------

@dataclass
class Ranked:
    city: str
    breadth: int
    endorsement: float
    mentions: int
    total_score: int
    top_score: int
    top_permalink: str
    consensus: float = 0.0
    base: float = 0.0          # consensus only, 0-1, before obscurity
    wiki_title: str | None = None
    pageviews: int | None = None
    obscurity: float | None = None
    breadth_norm: float = 0.0
    endorsement_norm: float = 0.0
    comments: list[Comment] = field(default_factory=list)


def score(mentions: dict[str, list[Comment]], alpha: float, beta: float) -> list[Ranked]:
    """Breadth and endorsement only. finalize() adds obscurity once the
    candidate cities are known and their pageviews fetched."""
    rows: list[Ranked] = []
    for city, cs in mentions.items():
        best = max(cs, key=lambda c: c.score)
        rows.append(
            Ranked(
                city=city,
                breadth=len({c.author_key for c in cs}),
                endorsement=sum(math.log1p(max(c.score, 0)) for c in cs),
                mentions=len(cs),
                total_score=sum(c.score for c in cs),
                top_score=best.score,
                top_permalink=best.permalink,
                comments=cs,
            )
        )

    max_b = max((r.breadth for r in rows), default=1) or 1
    max_e = max((r.endorsement for r in rows), default=1.0) or 1.0
    # Breadth and endorsement are normalised within the thread: upvote counts
    # are not comparable between threads, so neither is their raw sum.
    weight = alpha + beta
    for r in rows:
        r.breadth_norm = r.breadth / max_b
        r.endorsement_norm = r.endorsement / max_e
        r.base = (alpha * r.breadth_norm + beta * r.endorsement_norm) / weight
        r.consensus = 100 * r.base

    rows.sort(key=lambda r: (-r.consensus, -r.breadth, r.city))
    return rows


def finalize(rows: list[Ranked], alpha: float, beta: float, gamma: float) -> list[Ranked]:
    """Fold obscurity into the score and re-sort. A city whose pageview lookup
    failed keeps its consensus-only score rather than being penalised."""
    consensus_weight = alpha + beta
    for r in rows:
        if r.obscurity is None:
            r.consensus = 100 * r.base
        else:
            r.consensus = 100 * (consensus_weight * r.base + gamma * r.obscurity)
    rows.sort(key=lambda r: (-r.consensus, -r.breadth, r.city))
    return rows


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def write_csv(path: str, rows: list[Ranked], min_authors: int) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "rank", "city", "consensus_score", "distinct_authors", "endorsement",
            "breadth_norm", "endorsement_norm", "mentions", "total_upvotes",
            "top_comment_upvotes", "single_source",
            "wikipedia_title", "annual_pageviews", "obscurity",
            "top_comment_url",
        ])
        rank = 0
        for r in rows:
            single = r.breadth < min_authors
            if not single:
                rank += 1
            writer.writerow([
                "" if single else rank, r.city, f"{r.consensus:.2f}", r.breadth,
                f"{r.endorsement:.3f}", f"{r.breadth_norm:.4f}", f"{r.endorsement_norm:.4f}",
                r.mentions, r.total_score, r.top_score, single,
                r.wiki_title or "", "" if r.pageviews is None else r.pageviews,
                "" if r.obscurity is None else r.obscurity,
                r.top_permalink,
            ])


def write_json(path: str, rows: list[Ranked], meta: dict) -> None:
    payload = {
        "meta": meta,
        "cities": [
            {
                "city": r.city,
                "consensus_score": round(r.consensus, 2),
                "distinct_authors": r.breadth,
                "endorsement": round(r.endorsement, 3),
                "mentions": r.mentions,
                "total_upvotes": r.total_score,
                "wikipedia_title": r.wiki_title,
                "annual_pageviews": r.pageviews,
                "obscurity": r.obscurity,
                "comments": [
                    {
                        "author": c.author,
                        "score": c.score,
                        "permalink": c.permalink,
                        "excerpt": re.sub(r"\s+", " ", c.body)[:300],
                    }
                    for c in sorted(r.comments, key=lambda c: -c.score)
                ],
            }
            for r in rows
        ],
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("urls", nargs="*", help="Reddit thread URL(s)")
    parser.add_argument("--from-file", nargs="+", metavar="PATH", default=[],
                        help="score saved thread .json file(s) instead of calling the API")
    parser.add_argument("--alpha", type=float, default=0.4,
                        help="weight on breadth (distinct authors)")
    parser.add_argument("--beta", type=float, default=0.3,
                        help="weight on endorsement (log-damped upvotes)")
    parser.add_argument("--gamma", type=float, default=0.3,
                        help="weight on obscurity (inverse Wikipedia popularity); 0 ranks on consensus alone")
    parser.add_argument("--min-authors", type=int, default=2,
                        help="cities below this many distinct authors are flagged single-source and left unranked")
    parser.add_argument("--max-more", type=int, default=800, help="max 'load more comments' stubs to expand per thread")
    parser.add_argument("--outdir", default="out", help="directory for ranked_cities.csv and raw_mentions.json")
    parser.add_argument("--no-pageviews", action="store_true",
                        help="skip the Wikipedia popularity lookup (it is cached after the first run)")
    parser.add_argument("--include-post", action="store_true",
                        help="also score the submission's own text (its score is not comparable to comment scores)")
    parser.add_argument("--keep-comparisons", action="store_true",
                        help="keep mentions where the city is a comparison or a dismissal rather than a recommendation")
    parser.add_argument("--top", type=int, default=25, help="how many rows to print to the terminal")
    args = parser.parse_args()

    for name in ("alpha", "beta", "gamma"):
        if getattr(args, name) < 0:
            parser.error(f"--{name} must not be negative")
    total = args.alpha + args.beta + args.gamma
    if total <= 0:
        parser.error("at least one of --alpha/--beta/--gamma must be positive")
    # Accept any positive triple and normalise, so "--alpha 2 --beta 1 --gamma 1"
    # means the same as "--alpha 0.5 --beta 0.25 --gamma 0.25".
    args.alpha, args.beta, args.gamma = (args.alpha / total, args.beta / total,
                                         args.gamma / total)
    if args.no_pageviews and args.gamma:
        print("note: --no-pageviews given, so obscurity is unavailable; "
              "ranking on consensus alone", file=sys.stderr)
        args.alpha, args.beta = (args.alpha / (args.alpha + args.beta),
                                 args.beta / (args.alpha + args.beta))
        args.gamma = 0.0
    if not args.urls and not args.from_file:
        parser.error("give a thread URL, or --from-file with a saved .json listing")

    try:
        import spacy
    except ImportError:
        print("spaCy is not installed. Run: pip install -r requirements.txt", file=sys.stderr)
        return 1
    try:
        nlp = spacy.load("en_core_web_sm", exclude=["lemmatizer"])
        add_entity_ruler(nlp)
    except OSError:
        print("Missing model. Run: python -m spacy download en_core_web_sm", file=sys.stderr)
        return 1

    import os
    os.makedirs(args.outdir, exist_ok=True)

    # Upvotes are not comparable across threads, so each is scored on its own and
    # the normalised scores averaged.
    per_thread: list[tuple[str, list[Ranked]]] = []
    all_comments = 0

    sources: list[tuple[str, str]] = [("file", p) for p in args.from_file]
    sources += [("url", u) for u in args.urls]
    client = reddit_api.connect() if args.urls else None

    for kind, source in sources:
        if kind == "file":
            title, comments = load_thread_file(source, include_post=args.include_post)
        else:
            title, comments = scrape_thread(client, source, max_more=args.max_more,
                                            include_post=args.include_post)
        all_comments += len(comments)
        mentions = extract(comments, nlp, drop_contrastive=not args.keep_comparisons)
        per_thread.append((title, score(mentions, args.alpha, args.beta)))
        print(f"  {len(mentions)} distinct cities found in {title!r}", file=sys.stderr)

    if len(per_thread) == 1:
        rows = per_thread[0][1]
    else:
        merged: dict[str, Ranked] = {}
        counts: dict[str, int] = defaultdict(int)
        for _, thread_rows in per_thread:
            for r in thread_rows:
                counts[r.city] += 1
                if r.city in merged:
                    m = merged[r.city]
                    m.base += r.base
                    m.breadth += r.breadth
                    m.endorsement += r.endorsement
                    m.mentions += r.mentions
                    m.total_score += r.total_score
                    m.comments.extend(r.comments)
                    if r.top_score > m.top_score:
                        m.top_score, m.top_permalink = r.top_score, r.top_permalink
                else:
                    merged[r.city] = r
        for city, r in merged.items():
            r.base /= counts[city]  # mean of per-thread normalised consensus
        rows = sorted(merged.values(), key=lambda r: (-r.base, -r.breadth, r.city))

    if not args.no_pageviews:
        ranked_names = [r.city for r in rows if r.breadth >= args.min_authors]
        popularity = wikipedia.fetch_popularity(ranked_names)
        obscurity = wikipedia.obscurity(popularity)
        for r in rows:
            record = popularity.get(r.city)
            if record:
                r.wiki_title = record.get("title")
                r.pageviews = record.get("views")
                r.obscurity = obscurity.get(r.city)

    finalize(rows, args.alpha, args.beta, args.gamma)

    csv_path = f"{args.outdir}/ranked_cities.csv"
    json_path = f"{args.outdir}/raw_mentions.json"
    write_csv(csv_path, rows, args.min_authors)
    write_json(json_path, rows, {
        "threads": [t for t, _ in per_thread],
        "urls": args.urls + args.from_file,
        "alpha": args.alpha, "beta": args.beta, "gamma": args.gamma,
        "comments_analyzed": all_comments,
        "formula": "100 * (alpha*breadth/max_breadth + beta*endorsement/max_endorsement "
                   "+ gamma*obscurity); breadth = distinct authors, endorsement = "
                   "sum log1p(max(score,0)), obscurity = log-scaled inverse Wikipedia "
                   "pageviews on fixed 10k-10M anchors",
    })

    ranked = [r for r in rows if r.breadth >= args.min_authors]
    print(f"\nTop hidden gems (alpha={args.alpha:.2f} breadth, beta={args.beta:.2f} upvotes, "
          f"gamma={args.gamma:.2f} obscurity; {all_comments} comments)\n")
    print(f"{'#':>3}  {'city':<22}{'score':>7}{'people':>8}{'endorse':>9}{'obsc':>7}{'views':>11}")
    for i, r in enumerate(ranked[: args.top], 1):
        obsc = "-" if r.obscurity is None else f"{r.obscurity:.2f}"
        views = "-" if r.pageviews is None else f"{r.pageviews:,}"
        print(f"{i:>3}  {r.city:<22}{r.consensus:>7.1f}{r.breadth:>8}"
              f"{r.endorsement:>9.2f}{obsc:>7}{views:>11}")
    singles = len(rows) - len(ranked)
    print(f"\n{len(ranked)} ranked, {singles} single-source (unranked)")
    print(f"wrote {csv_path} and {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
