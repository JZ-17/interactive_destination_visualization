#!/usr/bin/env python3
"""Extract adjectives and adjective phrases from each city's Description.

Reads the refined city CSV, parses the Description column with spaCy, and adds
two columns:

    Adjectives           every adjective found, in order of appearance
    Adjective phrases    each adjective plus the word(s) it modifies
    Superlatives         superlative forms only ("largest", "most beautiful")
    Superlative phrases  each superlative plus what it modifies
    Noun modifiers       nouns used adjectivally ("luxury" in "luxury level")
    Noun modifier phrases  each one plus the noun it modifies

plus, for each tagged vocabulary category in vocab.py (rank words, authority
borrowing, defensive qualifiers), three columns giving the matched terms, how
many times they occur, and whether the category is present at all, and finally:

    High sentiment nouns   emotionally charged nouns ("gem", "paradise")
    Most common word       the most frequent content word, lemmatised
    Most common adjective  the adjective a city repeats most
    Most common sentiment noun  the charged noun a city repeats most
    Word count             alphabetic tokens in the description
    ... per 1k words       every count also given as a rate per 1,000 words, so
                           cities with long and short pages can be compared

Superlatives and noun modifiers each get their own columns, so the three kinds
never overlap and no word is counted twice.

Every occurrence is kept rather than de-duplicated, so a word used five times
appears five times and the frequency is still visible in the output.

Single city, to eyeball before running the whole file:
    python parser.py --only Bangkok

Whole file:
    python parser.py --out city_sites_adjectives.csv
"""

from __future__ import annotations

import argparse
import collections
import csv
import re
import sys

import vocab

IN_PATH = "/Users/christine/Downloads/city_sites - refined list.csv"
TEXT_COLUMN = "Description"
SEPARATOR = " | "     # descriptions contain commas and semicolons, so neither works
MAX_TRAILING = 2      # words to take after a predicative adjective

# spaCy tags these as ADJ, but they are determiners/quantifiers in practice and
# swamp the output with words nobody would call descriptive.
STOP_ADJECTIVES = {
    "other", "more", "most", "many", "much", "such", "same", "own", "certain",
    "various", "several", "few", "little", "less", "least", "next", "last",
    "first", "second", "third", "only", "due", "able", "available", "whole",
    "per", "sure", "top",
}


# Quantifier uses of "most"/"least" ("most of them are historical") are tagged
# JJS exactly like a real superlative, but they modify nothing.
QUANTIFIER_SUPERLATIVES = {"most", "least"}


def is_adjectival(token) -> bool:
    """True when a token is doing an adjective's job.

    Three shapes count, because spaCy's ADJ tag alone misses two of them:
      ADJ                      "beautiful architecture", "popular city"
      VERB/VBG with dep amod   "chilling places", "leading department stores"
      NOUN with dep compound   "luxury level"
    The noun-compound case is the noisy one -- it also catches "tourist
    attractions" and "department stores" -- so it is switchable at the CLI.
    """
    if token.pos_ == "ADJ":
        return True
    if token.pos_ in ("VERB", "AUX") and token.dep_ == "amod":
        return True
    return False


def is_noun_modifier(token) -> bool:
    """A noun modifying another noun, like "luxury" in "luxury level".

    Capitalised modifiers are skipped: those are nearly always parts of proper
    names ("Weekend Market", "Night Market"), not descriptions.
    """
    return (token.pos_ == "NOUN" and token.dep_ == "compound"
            and token.text[:1].islower()
            and token.head.pos_ in ("NOUN", "PROPN"))


def is_superlative(doc, token) -> bool:
    """True for superlative adjectives and adverbs, excluding quantifiers."""
    if token.tag_ not in ("JJS", "RBS"):
        return False
    if token.text.lower() in QUANTIFIER_SUPERLATIVES:
        # "most of them" / "least of all": a quantifier, modifying nothing.
        following = doc[token.i + 1] if token.i + 1 < len(doc) else None
        if token.tag_ == "JJS" and (following is None or following.text.lower() == "of"):
            return False
    return True


def phrase_from(doc, token) -> str:
    """The token plus what it modifies.

    Attributive modifiers ("beautiful architecture") attach to a noun that
    follows them, so the phrase runs from the token through that noun and picks
    up anything in between ("major tourist attractions"). Predicative uses
    ("Bangkok is always popular") have no such noun, so a couple of following
    words are taken instead.
    """
    head = token.head
    # "most beautiful temple": the adverb's head is the adjective, whose own
    # head is the noun. Follow the chain so the noun is included.
    if head.pos_ == "ADJ" and head.head.pos_ in ("NOUN", "PROPN") and head.head.i > token.i:
        head = head.head
    if head.pos_ in ("NOUN", "PROPN") and head.i > token.i:
        return re.sub(r"\s+", " ", doc[token.i:head.i + 1].text).strip()

    words = [token.text]
    for following in doc[token.i + 1:token.i + 1 + MAX_TRAILING + 2]:
        if following.is_punct or following.is_space:
            break
        words.append(following.text)
        if len(words) > MAX_TRAILING:
            break
    return " ".join(words)


def clean_cell(value: str) -> str:
    """Make a value safe to join with SEPARATOR.

    At least one description contains a literal "|" (a site title read as
    "Visit Rio | Convention Bureau"), which would otherwise split that row's
    columns into more fields than there are words and misalign every phrase
    after it.
    """
    return re.sub(r"\s*\|\s*", " / ", value).strip()


def analyse(text: str, nlp, noun_modifiers: bool = True,
            sentiment_words: set[str] | None = None,
            skip_words: set[str] | None = None) -> dict:
    """Return adjectives, superlatives, noun modifiers, sentiment nouns, counts."""
    sentiment_words = sentiment_words or set()
    skip_words = skip_words or set()
    out = {"adjectives": [], "adjective_phrases": [],
           "superlatives": [], "superlative_phrases": [],
           "noun_modifiers": [], "noun_modifier_phrases": [],
           "sentiment_nouns": [], "word_counts": collections.Counter(),
           "total_words": 0}
    if not text.strip():
        return out

    doc = nlp(text)
    # An RBS adverb and the adjective it modifies ("most beautiful") are one
    # superlative, so the adjective is skipped when its adverb already covered it.
    covered: set[int] = set()

    for token in doc:
        if token.is_alpha:
            out["total_words"] += 1   # denominator for the per-1k-word rates

        word = token.text.strip()
        if not word or len(word) < 3 or not any(ch.isalpha() for ch in word):
            continue

        lemma = (token.lemma_ or word).lower()

        # Emotionally charged nouns: "a hidden gem", "a food paradise".
        # NOUN only, never PROPN: "Champs" (Champs-Elysees), "United" (United
        # States) and "Grand" (Grand Palais) are parts of names, not sentiment.
        if token.pos_ == "NOUN" and (
                word.lower() in sentiment_words or lemma in sentiment_words):
            out["sentiment_nouns"].append(word)

        # Content words for the most-common-word column. spaCy's stop list
        # removes the function words; GENERIC_WORDS removes content words like
        # "city" and "visitor" that would otherwise win in almost every row.
        if (token.pos_ in ("NOUN", "PROPN", "VERB", "ADJ")
                and not token.is_stop and token.is_alpha and len(lemma) > 2
                and lemma not in vocab.GENERIC_WORDS
                and lemma not in skip_words):
            out["word_counts"][lemma] += 1

        if is_superlative(doc, token):
            if token.i in covered:
                continue
            if token.tag_ == "RBS" and token.head.pos_ == "ADJ":
                covered.add(token.head.i)
                out["superlatives"].append(clean_cell(f"{word} {token.head.text}"))
            else:
                out["superlatives"].append(clean_cell(word))
            out["superlative_phrases"].append(clean_cell(phrase_from(doc, token)))
            continue

        if token.i in covered:
            continue
        if word.lower() in STOP_ADJECTIVES:
            continue
        if is_adjectival(token):
            out["adjectives"].append(clean_cell(word))
            out["adjective_phrases"].append(clean_cell(phrase_from(doc, token)))
        elif noun_modifiers and is_noun_modifier(token):
            # Kept apart from real adjectives: this class catches "luxury level"
            # but also "bus station" and "parking information".
            out["noun_modifiers"].append(clean_cell(word))
            out["noun_modifier_phrases"].append(clean_cell(phrase_from(doc, token)))

    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--csv", default=IN_PATH, help="input CSV path")
    parser.add_argument("--out", default="city_sites_adjectives.csv", help="output CSV path")
    parser.add_argument("--only", help="process a single city and print the result")
    parser.add_argument("--column", default=TEXT_COLUMN, help="column to read text from")
    parser.add_argument("--no-noun-modifiers", action="store_true",
                        help="exclude nouns used as adjectives (\"luxury level\"); they are "
                             "the noisiest class, also catching \"tourist attractions\"")
    args = parser.parse_args()

    try:
        import spacy
    except ImportError:
        print("spaCy is not installed. Run: pip install -r requirements.txt", file=sys.stderr)
        return 1
    try:
        # The lemmatiser stays enabled: "museums" and "museum" must count as one
        # word for the most-common-word column.
        nlp = spacy.load("en_core_web_sm", exclude=["ner"])
    except OSError:
        print("Missing model. Run: python -m spacy download en_core_web_sm", file=sys.stderr)
        return 1
    # Long descriptions are well under spaCy's default limit, but be explicit.
    nlp.max_length = 2_000_000

    with open(args.csv, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        print(f"no rows in {args.csv}", file=sys.stderr)
        return 1
    if args.column not in rows[0]:
        print(f"no column {args.column!r}; found: {list(rows[0])}", file=sys.stderr)
        return 1

    if args.only:
        wanted = [r for r in rows if r["City"].strip().lower() == args.only.strip().lower()]
        if not wanted:
            print(f"no row for city {args.only!r}", file=sys.stderr)
            return 1
        rows = wanted

    compiled = vocab.compile_categories()

    fieldnames = list(rows[0].keys())
    sentiment_words = vocab.high_sentiment_vocabulary()

    columns = ["Adjectives", "Adjective phrases", "Superlatives",
               "Superlative phrases", "Noun modifiers", "Noun modifier phrases",
               "High sentiment nouns", "High sentiment noun count",
               "Most common word", "Most common word count",
               "Most common adjective", "Most common adjective count",
               "Most common sentiment noun", "Most common sentiment noun count",
               "Most common superlative", "Most common superlative count",
               "Most common noun modifier", "Most common noun modifier count",
               "Word count", "Adjective count", "Superlative count",
               "Noun modifier count"]
    # Every count also gets a per-1,000-word rate. Character-based rates already
    # exist for some measures; word-based ones are steadier when pages differ in
    # how much markup and punctuation survived scraping.
    rate_columns = ["Adjectives", "Superlatives", "Noun modifiers",
                    "High sentiment noun"] + list(compiled)
    columns += [f"{c} per 1k words" for c in rate_columns]
    for category in compiled:
        columns += [category, f"{category} count"]
    for column in columns:
        if column not in fieldnames:
            fieldnames.append(column)

    for row in rows:
        # The city's own name and country would win "most common word" in
        # nearly every row, which says nothing, so they are excluded.
        skip = {w.lower() for field in ("City", "Country")
                for w in re.split(r"[\s,]+", row.get(field, "")) if len(w) > 2}
        found = analyse(row.get(args.column, ""), nlp,
                        noun_modifiers=not args.no_noun_modifiers,
                        sentiment_words=sentiment_words, skip_words=skip)
        row["Adjectives"] = SEPARATOR.join(found["adjectives"])
        row["Adjective phrases"] = SEPARATOR.join(found["adjective_phrases"])
        row["Superlatives"] = SEPARATOR.join(found["superlatives"])
        row["Superlative phrases"] = SEPARATOR.join(found["superlative_phrases"])
        row["Noun modifiers"] = SEPARATOR.join(found["noun_modifiers"])
        row["Noun modifier phrases"] = SEPARATOR.join(found["noun_modifier_phrases"])
        row["High sentiment nouns"] = SEPARATOR.join(
            clean_cell(w) for w in found["sentiment_nouns"])
        row["High sentiment noun count"] = len(found["sentiment_nouns"])
        top = found["word_counts"].most_common(1)
        row["Most common word"] = top[0][0] if top else ""
        row["Most common word count"] = top[0][1] if top else 0
        # Counted case-insensitively over occurrences, so "Beautiful" and
        # "beautiful" are the same adjective.
        adj_counts = collections.Counter(a.lower() for a in found["adjectives"])
        top_adj = adj_counts.most_common(1)
        row["Most common adjective"] = top_adj[0][0] if top_adj else ""
        row["Most common adjective count"] = top_adj[0][1] if top_adj else 0
        for label, key in (("superlative", "superlatives"),
                           ("noun modifier", "noun_modifiers")):
            counts_ = collections.Counter(w.lower() for w in found[key]).most_common(1)
            row[f"Most common {label}"] = counts_[0][0] if counts_ else ""
            row[f"Most common {label} count"] = counts_[0][1] if counts_ else 0
        sent_counts = collections.Counter(w.lower() for w in found["sentiment_nouns"])
        top_sent = sent_counts.most_common(1)
        row["Most common sentiment noun"] = top_sent[0][0] if top_sent else ""
        row["Most common sentiment noun count"] = top_sent[0][1] if top_sent else 0


        # Tagged vocabulary: presence and frequency per rhetorical category.
        for category, hits in vocab.tag(row.get(args.column, ""), compiled).items():
            row[category] = SEPARATOR.join(clean_cell(h) for h in hits)
            row[f"{category} count"] = len(hits)

        words = found["total_words"]
        row["Word count"] = words
        row["Adjective count"] = len(found["adjectives"])
        row["Superlative count"] = len(found["superlatives"])
        row["Noun modifier count"] = len(found["noun_modifiers"])
        raw = {"Adjectives": len(found["adjectives"]),
               "Superlatives": len(found["superlatives"]),
               "Noun modifiers": len(found["noun_modifiers"]),
               "High sentiment noun": len(found["sentiment_nouns"])}
        raw.update({c: int(row[f"{c} count"]) for c in compiled})
        for name, value in raw.items():
            row[f"{name} per 1k words"] = round(1000 * value / words, 2) if words else 0

    if args.only:
        row = rows[0]
        print(f"{row['City']}, {row['Country']} ({row['Category']})")
        print(f"description: {len(row.get(args.column, ''))} chars\n")
        for label, phrase_col in (("Adjectives", "Adjective phrases"),
                                  ("Superlatives", "Superlative phrases"),
                                  ("Noun modifiers", "Noun modifier phrases")):
            words = [w for w in row[label].split(SEPARATOR) if w]
            phrases = [p for p in row[phrase_col].split(SEPARATOR) if p]
            distinct = len({w.lower() for w in words})
            print(f"{label} ({len(words)} occurrences, {distinct} distinct):")
            print("  " + (SEPARATOR.join(words) or "(none)") + "\n")
            print(f"{phrase_col} ({len(phrases)}):")
            for phrase in phrases:
                print(f"  {phrase}")
            print()

        sentiment = [w for w in row["High sentiment nouns"].split(SEPARATOR) if w]
        print(f"High sentiment nouns ({row['High sentiment noun count']}):")
        print("  " + (", ".join(f"{w} x{n}" if n > 1 else w for w, n in
                                collections.Counter(w.lower() for w in sentiment).most_common())
                      or "(none)"))
        print(f"\nMost common word: {row['Most common word'] or '(none)'} "
              f"({row['Most common word count']} uses)")
        print(f"Most common adjective: {row['Most common adjective'] or '(none)'} "
              f"({row['Most common adjective count']} uses)")
        print(f"Most common sentiment noun: {row['Most common sentiment noun'] or '(none)'} "
              f"({row['Most common sentiment noun count']} uses)")
        print(f"Word count: {row['Word count']} | adjectives per 1k words: "
              f"{row['Adjectives per 1k words']}\n")

        for category in vocab.ALL_CATEGORIES:
            hits = [h for h in row[category].split(SEPARATOR) if h]
            counts = collections.Counter(h.lower() for h in hits)
            print(f"{category}: {row[f'{category} count']}")
            print("  " + (", ".join(f"{w} x{n}" if n > 1 else w
                                    for w, n in counts.most_common()) or "(none)"))
        return 0

    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    counts = [len([a for a in r["Adjectives"].split(SEPARATOR) if a]) for r in rows]
    supers = [len([a for a in r["Superlatives"].split(SEPARATOR) if a]) for r in rows]
    empty = sum(1 for c in counts if c == 0)
    mods = [len([a for a in r["Noun modifiers"].split(SEPARATOR) if a]) for r in rows]
    tagged = {c: sum(int(r[f"{c} count"]) for r in rows) for c in vocab.ALL_CATEGORIES}
    sent = sum(int(r["High sentiment noun count"]) for r in rows)
    print(f"wrote {args.out}: {len(rows)} rows, {sum(counts):,} adjectives "
          f"(median {sorted(counts)[len(counts)//2]}/row), {sum(supers):,} superlatives, "
          f"{sum(mods):,} noun modifiers, {empty} rows with no adjectives", file=sys.stderr)
    print("  tagged vocabulary: " + ", ".join(f"{c.lower()} {n:,}" for c, n in tagged.items())
          + f", high-sentiment nouns {sent:,}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
