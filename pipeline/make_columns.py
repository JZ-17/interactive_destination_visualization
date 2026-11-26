#!/usr/bin/env python3
"""Regenerate COLUMNS.md from the live master CSV header.

The column set has changed often enough that a hand-written reference goes stale
immediately. This reads the actual header, so the document cannot drift from the
data: run it after any change to the pipeline.

    python make_columns.py
"""

from __future__ import annotations

import csv
import re
import sys

MASTER = "3-story-analysis/city_master.csv"
OUT = "COLUMNS.md"

CATS = ["Rank words", "Numeric scale", "Authority borrowing", "UNESCO", "Urgency",
        "Imperatives", "Second person", "Sensory", "Defensive qualifiers", "Surprise",
        "Price and value", "Sustainability", "Inclusivity"]
CATDESC = {
    "Rank words": "Claims of position in an ordering",
    "Numeric scale": 'Quantified boasting ("over 300 museums")',
    "Authority borrowing": "Outside institutions vouching for the city",
    "UNESCO": "World Heritage and related designations",
    "Urgency": "Scarcity and deadline pressure",
    "Imperatives": "Sentence-initial commands",
    "Second person": "Direct address to the reader",
    "Sensory": "Appeals to taste, smell, sound, touch, sight",
    "Defensive qualifiers": "Language pre-empting a low opinion",
    "Surprise": "Conceding the reader expected less",
    "Price and value": "Cost framing",
    "Sustainability": "Green credentials",
    "Inclusivity": "Who the city says it is for",
}
THEMES = ["Food", "History", "Art & Culture", "Nature", "Beach & Water", "Nightlife",
          "Shopping", "Architecture", "Modern & Business", "Family"]

EXACT = {
 "City": ("City name", "From the input CSV, unmodified."),
 "Country": ("Country", "From the input CSV, unmodified."),
 "Category": ("popular or hidden", "Hand-assigned in the input. ~20% disagrees with Annual pageviews — prefer Obscurity for claims you intend to defend."),
 "Annual pageviews": ("English Wikipedia views, last 12 complete months", "Wikimedia pageviews API, all-access, all-agents, summed over 12 months."),
 "Wikipedia title": ("Article the views came from", "MediaWiki query with redirects=1; disambiguation pages refused; ambiguous names pinned in places.py."),
 "Obscurity": ("0 = famous, 1 = obscure", "clamp01((log 10^7 − log views) / (log 10^7 − log 10^4)). Fixed anchors, so values compare across corpora."),
 "Site link": ("Official tourism site scraped", "From the input CSV."),
 "Annual tourists": ("Visitor count", "From the input CSV (currently empty)."),
 "Annual international tourists": ("International visitor count", "From the input CSV (currently empty)."),
 "Specific attractions?": ("Input annotation", "From the input CSV, passed through untouched."),
 "Word count": ("Alphabetic tokens in Description", "spaCy tokens where is_alpha is true. Denominator for every \"per 1k words\" column."),
 "Description": ("Scraped homepage text", "Source column for everything else."),
 "Adjectives": ("Every adjective, in order", "Tokens tagged ADJ, plus VERB/AUX with dep amod (\"chilling places\"). ~25 quantifiers excluded. Duplicates kept."),
 "Adjective phrases": ("Each adjective plus what it modifies", "Attributive: span from adjective through its head noun. Predicative: adjective plus up to 2 following tokens."),
 "Adjective count": ("Number of adjectives", "Length of the Adjectives list."),
 "Superlatives": ("Superlative forms only", "Tokens tagged JJS or RBS. \"most beautiful\" merges to one entry. \"most of them\" excluded as a quantifier."),
 "Superlative phrases": ("Each superlative plus what it modifies", "As adjective phrases, but follows adverb→adjective→noun chains."),
 "Superlative count": ("Number of superlatives", "Length of the Superlatives list."),
 "Noun modifiers": ("Nouns used adjectivally (\"luxury level\")", "NOUN with dep compound, lowercase, noun head. Separate column because the class also catches \"bus station\"."),
 "Noun modifier phrases": ("Each modifier plus its noun", "As adjective phrases."),
 "Noun modifier count": ("Number of noun modifiers", "Length of the Noun modifiers list."),
 "High sentiment nouns": ("Emotionally charged nouns", "NOUN tokens (never PROPN) in VADER ≥1.5 plus a curated travel list, minus an idiom blocklist."),
 "High sentiment noun count": ("Number of them", "Length of that list."),
 "Most common word": ("Most repeated content word", "Lemma counts over NOUN/PROPN/VERB/ADJ, minus stopwords, generic words and the city's own name."),
 "Most common word count": ("Its count", "Frequency of that lemma."),
 "Cliches used": ("Which of 12 tracked clichés appear", "Regex group match; labels of groups that hit."),
 "Cliche count": ("How many distinct clichés (0–12)", "Number of groups that hit, not total uses."),
 "Cliches per 1k words": ("Cliché rate", "Total matches across all groups × 1000 / Word count."),
 "Personality": ("The rhetorical move it over-uses", "Z-score each vocabulary rate, average within each of 9 dimensions, take the highest. Below 0.5 sd → The Understated."),
 "Personality strength": ("That z-score", "Standard deviations above the corpus mean."),
 "Theme focus": ("Specialist (1.0) vs generalist (0.1)", "Herfindahl index: square each theme's share of the total, sum them."),
 "Archetype": ("What the city talks about", "Fixed label mapped from Dominant theme."),
 "Dominant theme": ("The theme behind the archetype", "Highest rate÷corpus-mean ratio among themes scoring ≥9.0 per 1k words."),
 "Theme over-index": ("How far above corpus average", "That winning ratio. Below 1.0 means under-average even on its best theme."),
 "Comparisons": ("Sentences measuring the city against a named rival", "Needs a strong comparative cue AND a gazetteer place that is not itself."),
 "Comparison count": ("How many", "Number of such sentences."),
 "Comparisons per 1k words": ("Comparison rate", "count × 1000 / Word count."),
 "Compared to": ("The rivals named", "Gazetteer places from those sentences, de-duplicated."),
 "Nickname claims": ("Borrowed identities (\"the Silicon Valley of the East\")", "\"known as/nicknamed/dubbed\" + \"the\" + up to 70 chars, then trimmed."),
 "Distinctiveness": ("How unlike the average pitch", "1 − cosine(city, corpus centroid) on descriptive vectors. Correlates −0.73 with length."),
 "Sounds most like": ("Twin, method 1: same words (weighted)", "Highest cosine similarity among the other 49 descriptive TF-IDF vectors."),
 "Similarity to twin": ("That cosine value", "Corpus maximum is 0.169 — treat as a ranking, not a strength."),
 "Shared with twin": ("Words driving that pairing", "In both vectors, ranked by the product of the two TF-IDF weights, top 10."),
 "Twin region": ("The twin's world region", "Country looked up in the REGION map."),
 "Cross-region twin": ("yes/no", "Whether the two regions differ."),
 "Twin (vocabulary overlap)": ("Twin, method 2: same distinctive words", "Jaccard on each city's top-50 TF-IDF words: |A∩B| / |A∪B|, highest wins."),
 "Vocabulary overlap score": ("That Jaccard value", "Unweighted set overlap."),
 "Shared distinctive words": ("The overlapping top-50 words", "Intersection of the two sets, ordered by the product of TF-IDF weights, top 12."),
 "Twin (theme profile)": ("Twin, method 3: same subjects", "Smallest Euclidean distance on the 10 z-scored theme rates."),
 "Theme profile distance": ("That distance", "In standard deviations. Lower is closer."),
 "Twin (personality profile)": ("Twin, method 4: same rhetorical style", "Smallest Euclidean distance on the 9 z-scored personality dimensions."),
 "Personality profile distance": ("That distance", "In standard deviations. Lower is closer."),
 "Fingerprint words": ("Top distinctive words, names included", "TF-IDF top 8. Mostly proper nouns, so trivially unique."),
 "Descriptive fingerprint": ("Top distinctive words, names stripped", "Same with PROPN excluded and IDF recomputed. This is the similarity vector."),
 "Signature word": ("Most over-used word vs the rest of the corpus", "Highest lift: (share here) ÷ ((occurrences elsewhere + 1)/(other total + 1)); needs ≥2 uses."),
 "Vocabulary richness": ("Distinct ÷ total lemmas", "Type-token ratio. Length-sensitive (−0.72)."),
 "Rare word share": ("Share of words no other city uses", "Distinct descriptive lemmas with document frequency 1, ÷ distinct lemmas."),
 "Self reference per 1k words": ("How often it names itself", "Case-insensitive count of the City string × 1000 / Word count."),
}


def entry(col: str) -> tuple[str, str]:
    """Description and method for one column, by exact match then by pattern."""
    if col in EXACT:
        return EXACT[col]
    for t in THEMES:
        if col == f"{t} words":
            return (f"{t} keywords that matched", "Every match of the theme lexicon, de-duplicated, first-seen order.")
        if col == f"{t} count":
            return (f"Total {t} keyword matches", "Counts repeats, unlike the words column.")
        if col == f"theme: {t}":
            return (f"{t} mentions per 1k words", "All matches × 1000 / Word count.")
    for k in CATS:
        if col == k:
            return (CATDESC[k], "Regex alternation over the raw text, case-insensitive, longest pattern first.")
        if col == f"{k} count":
            return (f"Number of {k.lower()} matches", "Length of that list.")
        if col == f"{k} per 1k words":
            return (f"{k} rate", "count × 1000 / Word count.")
    for base, label in (("Adjectives", "adjective"), ("Superlatives", "superlative"),
                        ("Noun modifiers", "noun modifier"), ("High sentiment noun", "high-sentiment noun")):
        if col == f"{base} per 1k words":
            return (f"{label.capitalize()} rate", "count × 1000 / Word count.")
    m = re.match(r"Most common (adjective|superlative|noun modifier|sentiment noun)( count)?$", col)
    if m:
        if m.group(2):
            return ("Its count", "Frequency of that word.")
        return (f"Most repeated {m.group(1)}", "Lowercase the entries, count, take the highest.")
    return ("—", "—")


def block_of(index: int, col: str) -> str:
    """Which section a column belongs to, by position then by pattern."""
    if index < 3: return "Identity"
    if index < 6: return "Wikipedia popularity"
    if index < 12: return "Raw input"
    if index < 19: return "Word types — extractions"
    if index < 29: return "Word types — most common"
    if index < 33: return "Word types — counts"
    if index < 37: return "Word types — rates"
    if col in CATS or col == "Cliches used": return "Vocabulary categories — extractions"
    if col == "Cliche count" or any(col == f"{k} count" for k in CATS):
        return "Vocabulary categories — counts"
    if col == "Cliches per 1k words" or any(col == f"{k} per 1k words" for k in CATS):
        return "Vocabulary categories — rates"
    if col.startswith("Personality") and "profile" not in col: return "Personality"
    if any(col == f"{t} words" for t in THEMES): return "Themes — extractions"
    if any(col == f"{t} count" for t in THEMES): return "Themes — counts"
    if col.startswith("theme: "): return "Themes — rates"
    if col in ("Theme focus", "Archetype", "Dominant theme", "Theme over-index"): return "Theme summary"
    if col in ("Comparisons", "Comparison count", "Comparisons per 1k words",
               "Compared to", "Nickname claims"): return "Comparisons"
    return "Similarity and distinctiveness"


def main() -> int:
    with open(MASTER, encoding="utf-8") as fh:
        cols = list(next(csv.DictReader(fh)))

    lines = [f"# Column reference — all {len(cols)} columns in CSV order\n",
             f"`{MASTER}`. Within each family (word types, vocabulary categories, themes)",
             "every extraction comes first, then every count, then every rate. See",
             "METHODOLOGY.md for reasoning and limitations.",
             "",
             "Regenerate with `python make_columns.py` after any pipeline change."]
    current, unmapped = None, []
    for i, col in enumerate(cols):
        block = block_of(i, col)
        if block != current:
            current = block
            lines += [f"\n## {block}\n",
                      "| # | Column | What it is | How it is computed |",
                      "| --- | --- | --- | --- |"]
        desc, how = entry(col)
        if desc == "—":
            unmapped.append(col)
        lines.append(f"| {i + 1} | `{col}` | {desc} | {how} |")

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"wrote {OUT}: {len(cols)} columns")
    if unmapped:
        print(f"  WARNING: no description for {len(unmapped)}: {', '.join(unmapped)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
