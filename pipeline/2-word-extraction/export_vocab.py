#!/usr/bin/env python3
"""Dump every word list and pattern used by the analysis to one CSV.

The lexicons decide what gets counted, so they are the part of the method most
worth auditing. This writes them out in full -- including the ~1,800
VADER-derived sentiment terms and their scores -- so any number in the output
can be traced back to the term that produced it.

    python export_vocab.py --out vocabulary.csv
"""

from __future__ import annotations

import argparse
import csv
import sys

import vocab

# Theme and cliche lexicons live with the story stage.
sys.path.insert(0, "../3-story-analysis")


def rows() -> list[dict]:
    out: list[dict] = []

    def add(category, group, term, kind, source, score="", note=""):
        out.append({"category": category, "group": group, "term": term,
                    "match type": kind, "source": source, "score": score,
                    "note": note})

    for name, patterns in vocab.ALL_CATEGORIES.items():
        for p in patterns:
            add("tagged vocabulary", name, p, "regex", "curated")

    for word in sorted(vocab.TRAVEL_SENTIMENT_NOUNS):
        add("high sentiment nouns", "travel supplement", word, "literal", "curated",
            note="added because VADER lacks it")

    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        lexicon = SentimentIntensityAnalyzer().lexicon
        for word in sorted(vocab.high_sentiment_vocabulary() - vocab.TRAVEL_SENTIMENT_NOUNS):
            add("high sentiment nouns", "VADER", word, "literal", "VADER",
                score=lexicon.get(word, ""),
                note=f"score >= {vocab.SENTIMENT_THRESHOLD}")
    except ImportError:
        pass

    # These two live in parser.py, next to the code that applies them.
    import parser as word_parser

    for word in sorted(vocab.SENTIMENT_BLOCKLIST):
        add("exclusions", "sentiment blocklist", word, "literal", "curated",
            note="scores positive in VADER but is idiom or filler here")
    for word in sorted(word_parser.STOP_ADJECTIVES):
        add("exclusions", "stop adjectives", word, "literal", "curated",
            note="tagged ADJ but describes nothing")
    for word in sorted(vocab.GENERIC_WORDS):
        add("exclusions", "generic words", word, "literal", "curated",
            note="too generic to be a city's most common word")
    for word in sorted(vocab.NAV_WORDS):
        add("exclusions", "nav words", word, "literal", "curated",
            note="website furniture that survived scraping")
    for word in sorted(word_parser.QUANTIFIER_SUPERLATIVES):
        add("exclusions", "quantifier superlatives", word, "literal", "curated",
            note="JJS but modifies nothing, as in 'most of them'")

    try:
        import story
        for theme, patterns in story.THEMES.items():
            for p in patterns:
                add("themes", theme, p, "regex", "curated",
                    note=f"archetype: {story.ARCHETYPES[theme]}")
        for label, patterns in story.CLICHES.items():
            for p in patterns:
                add("cliches", label, p, "regex", "curated")
        for country, region in sorted(story.REGION.items()):
            add("regions", region, country, "literal", "curated",
                note="used to judge whether a twin is cross-region")
    except ImportError as err:
        print(f"note: theme/cliche lexicons not exported ({err})", file=sys.stderr)

    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="vocabulary.csv")
    args = ap.parse_args()

    data = rows()
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["category", "group", "term",
                                                "match type", "source", "score", "note"])
        writer.writeheader()
        writer.writerows(data)

    counts: dict[str, int] = {}
    for r in data:
        counts[r["category"]] = counts.get(r["category"], 0) + 1
    print(f"wrote {args.out}: {len(data)} terms")
    for category, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"   {category:<24}{n:>5}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
