#!/usr/bin/env python3
"""Story analysis for the city-marketing piece.

Produces the numbers behind a five-act narrative:

  Act 1  the shared sales language every city uses
  Act 2  the cliches -- how many different cities use the same word
  Act 3  thematic personalities (the Historian, the Foodie, ...)
  Act 4  each city's linguistic fingerprint once shared language is removed,
         and which other city it most sounds like
  Act 5  whether hidden cities sound more distinctive than famous ones

Writes city_story_data.csv with per-city themes, fingerprints and similarity.
TF-IDF and cosine similarity are implemented directly; no sklearn needed.
"""

from __future__ import annotations

import argparse
import collections
import csv
import math
import os
import re
import sys

# vocab.py lives with the word extractor, one stage upstream in the pipeline.
# The folder name is not a valid identifier, so it is added to the path rather
# than imported as a package.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "2-word-extraction"))
import vocab

# The city/country gazetteer lives with the scraper, two stages upstream. It is
# used to tell a rival city ("outnumbering Amsterdam") from a neighbourhood
# ("markets like the Naschmarkt"), which spaCy tags identically as GPE.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "1-scraping-and-ranking"))
from countries import COUNTRY_OF

SEP = " | "

# The cliches the piece calls out, plus close variants that mean the same move.
CLICHES = {
    "vibrant": [r"vibrant"],
    "iconic": [r"iconic"],
    "unforgettable": [r"unforgettable", r"memories to last"],
    "world-class": [r"world[- ]class", r"world[- ]renowned", r"world[- ]famous"],
    "rich history": [r"rich (?:history|heritage|past|cultural)", r"steeped in history",
                     r"centuries of history"],
    "authentic": [r"authentic"],
    "breathtaking": [r"breathtaking", r"stunning", r"spectacular"],
    "diverse": [r"diverse", r"diversity", r"melting pot"],
    "hidden gem": [r"hidden gem", r"best[- ]kept secret"],
    "something for everyone": [r"something for everyone", r"whatever you'?re looking for"],
    "charming": [r"charming", r"charm"],
    "bustling": [r"bustling", r"lively"],
}

# Thematic lexicons. A city's personality is whichever theme it over-indexes on
# relative to the corpus, not simply whichever it mentions most -- food words are
# common everywhere, so raw counts would make every city a Foodie.
# Every theme pattern starts at a word boundary. Without it a pattern matched
# from the middle of a word: "eat" in great/features/theatre, "art" in heart,
# "port" in airport, "shop" in bishop, "mall" in small -- 172 of 512 Food
# matches were of that kind. A pattern is still a stem ("histor" finds history
# and historic); five carry an exclusion for a word the stem would otherwise
# catch: operations, trailer, techniques, designated, Canaletto.
THEMES = {
    "Food": [r"\brestaurant", r"\bcuisine", r"\bfood", r"\bdish", r"\bchef", r"\bmarket",
             r"\bstreet food", r"\bculinary", r"\bgastronom", r"\bdining", r"\beat",
             r"\bbar\b", r"\bcafe", r"\bcaf[eé]", r"\bbeer", r"\bwine", r"\bbrewery",
             r"\bmichelin", r"\btaste", r"\bflavou?r", r"\bdelicac"],
    "History": [r"\bhistor", r"\bcentur", r"\bmedieval", r"\bancient", r"\bheritage",
                r"\bmonument", r"\bcastle", r"\bpalace", r"\bruins", r"\bempire",
                r"\bdynasty", r"\bwar\b", r"\bold town", r"\bunesco", r"\btradition",
                r"\bfounded", r"\bbaroque", r"\bgothic", r"\brenaissance"],
    "Art & Culture": [r"\bmuseum", r"\bgallery", r"\bart\b", r"\bartist", r"\btheatre",
                      r"\btheater", r"\bopera(?!tion)", r"\bconcert", r"\bmusic", r"\bfestival",
                      r"\bexhibition", r"\bsculpture", r"\bcultural", r"\bliterature",
                      r"\bcinema", r"\bfilm"],
    "Nature": [r"\bpark", r"\bgarden", r"\bmountain", r"\blake", r"\briver", r"\bforest",
               r"\bhike", r"\bhiking", r"\bnature", r"\bgreen", r"\bwildlife", r"\btrail(?!er)",
               r"\bisland", r"\bvalley", r"\bscenic", r"\blandscape", r"\boutdoor"],
    "Beach & Water": [r"\bbeach", r"\bcoast", r"\bsea\b", r"\bocean", r"\bharbou?r",
                      r"\bsail", r"\bswim", r"\bsurf", r"\bwaterfront", r"\bbay\b",
                      r"\bcanal(?!etto)", r"\bport\b", r"\bcruise"],
    "Nightlife": [r"\bnightlife", r"\bclub\b", r"\bclubbing", r"\bparty", r"\bpub\b",
                  r"\bcocktail", r"\bdance", r"\blate[- ]night", r"\bafter dark", r"\bdjs?\b"],
    "Shopping": [r"\bshopping", r"\bshop\b", r"\bboutique", r"\bmall", r"\bstore",
                 r"\bsouvenir", r"\bbazaar", r"\bdesigner", r"\bfashion", r"\bretail"],
    "Architecture": [r"\barchitect", r"\bskyline", r"\btower", r"\bbuilding", r"\bfacade",
                     r"\bcathedral", r"\bchurch", r"\bmosque", r"\btemple", r"\bbridge",
                     r"\bskyscraper", r"\bdesign(?!at)"],
    "Modern & Business": [r"\bbusiness", r"\binnovation", r"\btech(?!niqu)", r"\bstartup",
                          r"\bconference", r"\bfinancial", r"\bmodern", r"\bcontemporary",
                          r"\beconomy", r"\bindustry", r"\bsmart city"],
    "Family": [r"\bfamily", r"\bkids", r"\bchildren", r"\bzoo", r"\baquarium",
               r"\btheme park", r"\bplayground", r"\bamusement"],
}

# Rough regions, used to judge how surprising a similarity is: two European
# capitals sounding alike is expected, Seoul and Belgrade is not.
REGION = {
    "USA": "North America", "Canada": "North America", "Mexico": "North America",
    "Brazil": "South America", "Argentina": "South America", "Colombia": "South America",
    "Peru": "South America", "Chile": "South America", "Uruguay": "South America",
    "UK": "Europe", "United Kingdom": "Europe", "Ireland": "Europe", "France": "Europe",
    "Spain": "Europe", "Portugal": "Europe", "Italy": "Europe", "Germany": "Europe",
    "Austria": "Europe", "Switzerland": "Europe", "Netherlands": "Europe",
    "Belgium": "Europe", "Denmark": "Europe", "Sweden": "Europe", "Norway": "Europe",
    "Finland": "Europe", "Iceland": "Europe", "Poland": "Europe", "Czechia": "Europe",
    "Czech Republic": "Europe", "Slovakia": "Europe", "Hungary": "Europe",
    "Romania": "Europe", "Bulgaria": "Europe", "Serbia": "Europe", "Croatia": "Europe",
    "Slovenia": "Europe", "Bosnia": "Europe", "Bosnia and Herzegovina": "Europe",
    "Montenegro": "Europe", "N. Macedonia": "Europe", "North Macedonia": "Europe",
    "Albania": "Europe", "Greece": "Europe", "Estonia": "Europe", "Latvia": "Europe",
    "Lithuania": "Europe", "Ukraine": "Europe", "Russia": "Europe", "Turkey": "Europe",
    "Japan": "Asia", "South Korea": "Asia", "China": "Asia", "Taiwan": "Asia",
    "Hong Kong": "Asia", "Singapore": "Asia", "Thailand": "Asia", "Vietnam": "Asia",
    "Malaysia": "Asia", "Indonesia": "Asia", "Philippines": "Asia", "India": "Asia",
    "Nepal": "Asia", "Sri Lanka": "Asia", "Kazakhstan": "Asia", "Uzbekistan": "Asia",
    "Georgia": "Asia", "Armenia": "Asia", "Azerbaijan": "Asia", "Israel": "Asia",
    "Jordan": "Asia", "Lebanon": "Asia", "UAE": "Middle East", "Qatar": "Middle East",
    "Saudi Arabia": "Middle East", "Oman": "Middle East",
    "Egypt": "Africa", "Morocco": "Africa", "Tunisia": "Africa", "Kenya": "Africa",
    "South Africa": "Africa", "Tanzania": "Africa", "Ghana": "Africa",
    "Nigeria": "Africa", "Senegal": "Africa", "Rwanda": "Africa", "Ethiopia": "Africa",
    "Australia": "Oceania", "New Zealand": "Oceania", "Fiji": "Oceania",
}


# A theme must be mentioned at least this often (per 1,000 words) before it can
# define a city's personality. Rescaled from the old character-based floor of
# 1.5 by the corpus median of ~6.2 characters per word.
THEME_FLOOR = 9.0
# And the winning theme must reach this many times the corpus average, the
# same bar a personality must clear (VOICE_FLOOR). A city whose strongest
# theme falls short is The All-Rounder: it spreads its attention evenly.
ARCHETYPE_FLOOR = 1.5
ALL_ROUNDER = "The All-Rounder"

ARCHETYPES = {
    "Food": "The Gourmand", "History": "The Historian",
    "Art & Culture": "The Aesthete", "Nature": "The Naturalist",
    "Beach & Water": "The Sailor", "Nightlife": "The Night Owl",
    "Shopping": "The Shopper", "Architecture": "The Architect",
    "Modern & Business": "The Executive", "Family": "The Family Host",
}


# Comparative frames strong enough to be a real comparison. Weak cues are
# deliberately excluded: "like" is almost always illustrative ("markets like the
# Naschmarkt") and "as ... as" is usually "as well as".
COMPARISON_CUE = re.compile(
    r"\b(?:than|out(?:number|rank|pace|shine|class)\w*|rival\w*|compared to|"
    r"comparable to|on par with|second only to|surpass\w*|unlike|combined)\b",
    re.IGNORECASE)

# Borrowing another place's identity outright: "the Silicon Valley of the East".
# Capture generously, then trim: nicknames contain commas and abbreviations
# ("the learned, the fat and the red", "The Pearl of L.A.'s South Bay"), so
# stopping at the first punctuation mark cuts them in half.
NICKNAME_CUE = re.compile(
    r"(?:known as|nicknamed|dubbed|called)\s+[\"\u201c\']?the\s+.{3,70}",
    re.IGNORECASE)


def trim_nickname(text: str) -> str:
    """Cut a captured nickname at its natural end.

    Nicknames run on into the rest of the sentence, so the capture has to be
    trimmed rather than bounded. A comma ends it -- unless the next fragment
    also starts with "the", which means a list of nicknames ("the learned, the
    fat and the red"). Apostrophes are never a boundary: "L.A.'s South Bay".
    """
    # Drop the opening quote first, or splitting on the closing one truncates
    # at the opening: 'known as "The Pearl of L.A.'s South Bay"'.
    text = re.sub(r"((?:known as|nicknamed|dubbed|called)\s+)[\"\u201c\u2018']",
                  r"\1", text, count=1, flags=re.IGNORECASE)
    for closer in ("\u201d", '"', "\u2019"):
        if closer in text and not re.search(r"\w\u2019\w", text):
            text = text.split(closer)[0]
    text = re.split(r"[:;]", text)[0]
    text = re.split(r",(?!\s*the\b)", text)[0]
    text = re.split(r"\.\s+(?=[A-Z])", text)[0]
    # Drop a trailing relative clause the capture may have swallowed.
    text = re.split(r"\s+(?:which|that|where|these|this)\b", text)[0]
    return text.strip(" ,;:\u2014-\u201c\"")


# Regions and continents cities measure themselves against, beyond the gazetteer.
EXTRA_PLACES = {"europe", "asia", "africa", "america", "north america",
                "south america", "scandinavia", "the balkans", "balkans",
                "the alps", "alps", "the mediterranean", "mediterranean",
                "the baltics", "baltics", "the world", "the eu"}


def known_places() -> set[str]:
    """Cities, countries and regions that count as a comparison target."""
    return ({c.lower() for c in COUNTRY_OF}
            | {v.lower() for v in COUNTRY_OF.values()}
            | EXTRA_PLACES)


def find_comparisons(doc, city: str, country: str, gazetteer: set[str]) -> list[dict]:
    """Sentences where a city measures itself against somewhere else.

    Two kinds are kept separately:
      head-to-head  a named rival inside a comparative frame
                    ("outnumbering even Amsterdam and Venice combined")
      nickname      borrowing another place's identity
                    ("the Silicon Valley of the East")
    """
    own = {city.lower(), country.lower()}
    own |= {w.lower() for w in re.split(r"[\s,]+", city) if len(w) > 2}
    out: list[dict] = []
    for sent in doc.sents:
        text = re.sub(r"\s+", " ", sent.text).strip()
        if not text:
            continue
        rivals = sorted({e.text for e in sent.ents
                         if e.label_ in ("GPE", "LOC")
                         and e.text.lower() in gazetteer
                         and e.text.lower() not in own})
        if rivals and COMPARISON_CUE.search(text):
            out.append({"kind": "head-to-head", "rivals": rivals, "sentence": text})
            continue
        nickname = NICKNAME_CUE.search(text)
        if nickname:
            out.append({"kind": "nickname", "rivals": [],
                        "sentence": text,
                        "claim": trim_nickname(re.sub(r"\s+", " ", nickname.group(0)))})
    return out


# Rhetorical personality: not what a city talks about (that is Archetype, driven
# by themes) but how it talks. Each personality is defined by the tagged
# vocabulary rates that characterise it, and a city is assigned the one it
# over-indexes on most relative to the corpus.
VOICE = {
    "The Braggart":     ["Rank words per 1k words", "Numeric scale per 1k words"],
    # UNESCO and Surprise are folded into these two parents in vocab.py, so the
    # parent alone counts each mention once; adding the child counted it twice.
    "The Name-Dropper": ["Authority borrowing per 1k words"],
    "The Closer":       ["Urgency per 1k words", "Imperatives per 1k words"],
    "The Host":         ["Second person per 1k words"],
    "The Sensualist":   ["Sensory per 1k words", "High sentiment noun per 1k words"],
    "The Underdog":     ["Defensive qualifiers per 1k words"],
    "The Bargain":      ["Price and value per 1k words"],
    "The Good Citizen": ["Sustainability per 1k words", "Inclusivity per 1k words"],
    "The Cliche Machine": ["Cliches per 1k words"],
}

# A move counts as a city's personality only if it uses that move's vocabulary
# at least this many times as often as the average city does. Below it, the
# city is not really leaning on anything and is called understated instead.
VOICE_FLOOR = 1.5
# And the move must come up at least this often (per 1,000 words), so a stray
# word cannot decide a city's personality. The counterpart of THEME_FLOOR, in
# the same unit, set lower because selling words are much rarer than theme
# words (price words average ~1 per 1k, theme words ~10).
VOICE_RATE_FLOOR = 3.0

# Signature word: the most repeated noun or adjective among words this many or
# fewer other sites use.
SIGNATURE_MAX_OTHERS = 3
# Praise carries no subject, and the sales-pitch measures already count it, so
# it never stands as a city's signature word.
SIGNATURE_STOP = {
    "amazing", "awesome", "beautiful", "best", "breathtaking", "charming",
    "dazzling", "delightful", "enchanting", "epic", "exceptional", "excellent",
    "exciting", "extraordinary", "fabulous", "famous", "fantastic", "gorgeous",
    "great", "iconic", "impressive", "incredible", "legendary", "lovely",
    "magical", "magnificent", "marvellous", "marvelous", "outstanding",
    "perfect", "remarkable", "renowned", "spectacular", "splendid", "stunning",
    "superb", "unforgettable", "unique", "unmissable", "vibrant", "wonderful",
}


def assign_voices(rows: list[dict], extra: dict[str, dict[str, float]]) -> dict[str, tuple]:
    """Label each city by the rhetorical move it over-uses most.

    The label is the move with the highest ratio to the corpus: the city's rate
    on the move's columns over the average city's (summed when a move has two
    columns), so "3x" means three times as often as the average site. The move
    must reach VOICE_FLOOR times the average to count. This is the same rule
    as the archetype -- the longest bar against the average -- and it is what
    the site draws.

    The z-scores are still computed and returned: the personality twin measures
    distance on the z-scored profile, so categories with very different base
    rates (second person ~13 per 1k words, sustainability ~0.5) weigh the same.
    A personality made of two columns takes their mean z.
    """
    def value(r, col):
        if col in r:
            return float(r[col] or 0)
        return extra.get(r["City"], {}).get(col, 0.0)

    columns = sorted({c for cols in VOICE.values() for c in cols})
    stats = {}
    for col in columns:
        vals = [value(r, col) for r in rows]
        mean = sum(vals) / len(vals)
        sd = (sum((v - mean) ** 2 for v in vals) / len(vals)) ** 0.5 or 1e-9
        stats[col] = (mean, sd)

    out = {}
    for r in rows:
        scores, ratios = {}, {}
        for label, cols in VOICE.items():
            zs = [(value(r, c) - stats[c][0]) / stats[c][1] for c in cols]
            scores[label] = sum(zs) / len(zs)
            avg = sum(stats[c][0] for c in cols)
            ratios[label] = sum(value(r, c) for c in cols) / avg if avg else 0.0
        eligible = [k for k, cols in VOICE.items()
                    if sum(value(r, c) for c in cols) >= VOICE_RATE_FLOOR]
        best = max(eligible or list(ratios), key=lambda k: ratios[k])
        if not eligible or ratios[best] < VOICE_FLOOR:
            out[r["City"]] = ("The Understated", ratios[best], scores)
        else:
            out[r["City"]] = (best, ratios[best], scores)
    return out


def clean_theme(matches: list[str]) -> list[str]:
    """De-duplicate a theme's matched words, keeping first-seen order."""
    seen, out = set(), []
    for m in matches:
        key = re.sub(r"\s+", " ", m).strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(re.sub(r"\s+", " ", m).strip())
    return out


def compile_map(mapping: dict[str, list[str]]) -> dict[str, re.Pattern]:
    return {name: re.compile("|".join(f"(?:{p})" for p in pats), re.IGNORECASE)
            for name, pats in mapping.items()}


def tokenize(text: str, nlp, drop_names: bool = False,
             skip: set[str] | None = None,
             pos: tuple[str, ...] | None = None) -> list[str]:
    """Content lemmas only: the words a city actually chose.

    With drop_names, proper nouns are excluded. Without that, a TF-IDF
    fingerprint is just the city's own name and its landmarks -- true but
    trivially so. Dropping them leaves the descriptive language, which is what
    "sounds like another city" should actually mean.
    """
    skip = skip or set()
    allowed = pos or (("NOUN", "VERB", "ADJ") if drop_names else ("NOUN", "PROPN", "VERB", "ADJ"))
    return [t.lemma_.lower() for t in doc_of(text, nlp)
            if t.is_alpha and not t.is_stop and len(t.lemma_) > 2
            and t.pos_ in allowed
            and t.lemma_.lower() not in vocab.GENERIC_WORDS
            and t.lemma_.lower() not in vocab.NAV_WORDS
            and t.lemma_.lower() not in skip]


def doc_of(text, nlp, _cache={}):
    if text not in _cache:
        _cache[text] = nlp(text)
    return _cache[text]


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    shared = set(a) & set(b)
    num = sum(a[w] * b[w] for w in shared)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return num / (na * nb) if na and nb else 0.0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv",
                    default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "..", "2-word-extraction",
                                         "city_sites_v2_analysis.csv"),
                    help="analysis CSV from the word-extraction stage")
    ap.add_argument("--out", default="city_story_data.csv")
    ap.add_argument("--inspect", help="comma-separated cities: print detail, write nothing")
    ap.add_argument("--master", default="city_master.csv",
                    help="combined CSV: every input column plus every story column")
    ap.add_argument("--pairs", default="pair_ranks.csv",
                    help="every ordered pair's rank on the four twin measures")
    args = ap.parse_args()

    import spacy
    # NER stays enabled: find_comparisons needs GPE/LOC entities.
    nlp = spacy.load("en_core_web_sm")

    with open(args.csv, encoding="utf-8-sig", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["Description"].strip()]
    n = len(rows)
    print(f"corpus: {n} cities "
          f"({sum(1 for r in rows if r['Category']=='popular')} popular / "
          f"{sum(1 for r in rows if r['Category']=='hidden')} hidden)\n")

    def own_names(r):
        return {w.lower() for f in ("City", "Country")
                for w in re.split(r"[\s,]+", r.get(f, "")) if len(w) > 2}

    tokens = {r["City"]: tokenize(r["Description"], nlp, skip=own_names(r)) for r in rows}
    # Descriptive-only vectors: no proper nouns at all.
    desc_tokens = {r["City"]: tokenize(r["Description"], nlp, drop_names=True,
                                       skip=own_names(r)) for r in rows}
    # The signature word is chosen from nouns and adjectives only: a verb wins
    # on sentence shape rather than subject ("Let the vibrant spirit...", "Let
    # Istanbul surround..." made Istanbul's word "let").
    sig_tokens = {r["City"]: tokenize(r["Description"], nlp, drop_names=True,
                                      skip=own_names(r), pos=("NOUN", "ADJ")) for r in rows}
    sig_df = collections.Counter(w for ws in sig_tokens.values() for w in set(ws))
    city_sets = {c: set(t) for c, t in tokens.items()}

    # ---------------- Act 1 & 2: shared language and cliches ----------------
    doc_freq = collections.Counter(w for s in city_sets.values() for w in s)
    print("ACT 1 -- words used by the most different cities (of "
          f"{n}):")
    for word, df in doc_freq.most_common(20):
        print(f"   {word:<16}{df:>3} cities ({100*df/n:.0f}%)")

    cliche_re = compile_map(CLICHES)
    print("\nACT 2 -- cliche coverage (how many cities use each):")
    cliche_rows = []
    for label, pattern in cliche_re.items():
        users = [r["City"] for r in rows if pattern.search(r["Description"])]
        hits = sum(len(pattern.findall(r["Description"])) for r in rows)
        pop = sum(1 for r in rows if r["Category"] == "popular" and pattern.search(r["Description"]))
        hid = len(users) - pop
        cliche_rows.append((label, len(users), hits, pop, hid))
    for label, u, hits, pop, hid in sorted(cliche_rows, key=lambda x: -x[1]):
        print(f"   {label:<24}{u:>3}/{n} cities ({100*u/n:>3.0f}%)  {hits:>3} uses"
              f"   popular {pop:>2} / hidden {hid:<2}")

    # ---------------- Act 3: thematic personalities ----------------
    theme_re = compile_map(THEMES)
    theme_rate = {}
    theme_words: dict[str, dict[str, list[str]]] = {}
    for r in rows:
        words = max(int(r.get("Word count") or 0) or len(r["Description"].split()), 1)
        theme_rate[r["City"]] = {t: 1000 * len(p.findall(r["Description"])) / words
                                 for t, p in theme_re.items()}
        # Keep the matched words themselves, not just the score, so a theme can
        # be audited: "why is this city a Naturalist?"
        theme_words[r["City"]] = {t: [m.group(0) for m in p.finditer(r["Description"])]
                                  for t, p in theme_re.items()}
    corpus_mean = {t: sum(theme_rate[c][t] for c in theme_rate) / n for t in THEMES}
    personality = {}
    for city, scores in theme_rate.items():
        # Over-index against the corpus average, so the theme that makes a city
        # unusual wins rather than the theme everyone writes about -- but only
        # among themes the city actually discusses. Pure lift labelled Athens a
        # Night Owl on 0.6 nightlife mentions per 1k while its history rate was
        # 5.0, because the corpus baseline for nightlife is tiny.
        rel = {t: (scores[t] / corpus_mean[t] if corpus_mean[t] else 0) for t in scores}
        eligible = [t for t in scores if scores[t] >= THEME_FLOOR]
        # The strongest theme: furthest above its corpus average among themes
        # the city discusses enough, or across all ten when none does. It
        # names the archetype only if it reaches ARCHETYPE_FLOOR times the
        # average; otherwise the city is an all-rounder, and Dominant theme
        # still records the theme it leans on most.
        best = max(eligible or list(scores), key=lambda t: rel[t])
        label = ARCHETYPES[best] if eligible and rel[best] >= ARCHETYPE_FLOOR else ALL_ROUNDER
        personality[city] = (best, label, rel[best], scores[best])

    print("\nACT 3 -- theme mix across the corpus (mean mentions per 1k words):")
    for t, v in sorted(corpus_mean.items(), key=lambda kv: -kv[1]):
        print(f"   {t:<20}{v:>6.2f}")
    print("\n   strongest personalities (over-index vs corpus):")
    for city, (theme, arche, rel, raw) in sorted(personality.items(),
                                                 key=lambda kv: -kv[1][2])[:12]:
        cat = next(r["Category"] for r in rows if r["City"] == city)
        print(f"   {city:<16}{arche:<16}{theme:<16}{rel:>5.1f}x corpus avg  ({cat})")
    print("\n   archetype counts:", dict(collections.Counter(a for _, a, _, _ in personality.values())))

    # ---------------- Act 4: fingerprints and look-alikes ----------------
    idf = {w: math.log(n / df) for w, df in doc_freq.items()}
    tfidf = {}
    for city, toks in tokens.items():
        tf = collections.Counter(toks)
        total = sum(tf.values()) or 1
        tfidf[city] = {w: (c / total) * idf.get(w, 0) for w, c in tf.items()}

    fingerprints = {c: [w for w, _ in sorted(v.items(), key=lambda kv: -kv[1])[:8]]
                    for c, v in tfidf.items()}

    # Second vector space, descriptive words only.
    desc_df = collections.Counter(w for toks in desc_tokens.values() for w in set(toks))
    desc_idf = {w: math.log(n / df) for w, df in desc_df.items()}
    desc_tfidf = {}
    for city, toks in desc_tokens.items():
        tf = collections.Counter(toks)
        total = sum(tf.values()) or 1
        desc_tfidf[city] = {w: (c / total) * desc_idf.get(w, 0) for w, c in tf.items()}
    desc_fingerprints = {c: [w for w, _ in sorted(v.items(), key=lambda kv: -kv[1])[:8]]
                         for c, v in desc_tfidf.items()}
    print("\nACT 4a -- fingerprints including names (trivially unique):")
    for r in rows[:5]:
        print(f"   {r['City']:<16}{', '.join(fingerprints[r['City']])}")
    print("\nACT 4b -- DESCRIPTIVE fingerprints (proper nouns stripped):")
    for r in rows[:14]:
        print(f"   {r['City']:<16}{', '.join(desc_fingerprints[r['City']])}")

    cities = [r["City"] for r in rows]
    cat = {r["City"]: r["Category"] for r in rows}
    pairs = []
    for i, a in enumerate(cities):
        for b in cities[i + 1:]:
            pairs.append((cosine(desc_tfidf[a], desc_tfidf[b]), a, b))
    pairs.sort(reverse=True)
    print("\n   cities that sound most like each other:")
    for s, a, b in pairs[:12]:
        tag = "same category" if cat[a] == cat[b] else "CROSS-CATEGORY"
        print(f"   {s:.3f}  {a} <-> {b}   ({cat[a]}/{cat[b]}) {tag}")

    nearest = {}
    for c in cities:
        best = max(((cosine(desc_tfidf[c], desc_tfidf[o]), o) for o in cities if o != c),
                   default=(0, ""))
        nearest[c] = best

    def shared_terms(a: str, b: str, k: int = 10) -> list[str]:
        """Words doing the most work in a pairing.

        Ranked by the product of the two cities' TF-IDF weights, so a word only
        scores when both use it more than the corpus does. This is what makes a
        twin legible: Paris and Bucharest pair on "palace, residence, grandeur",
        not on the fact that both are cities.
        """
        if not b:
            return []
        common = set(desc_tfidf[a]) & set(desc_tfidf[b])
        ranked = sorted(common, key=lambda w: -(desc_tfidf[a][w] * desc_tfidf[b][w]))
        return ranked[:k]

    twin_vocabulary = {c: shared_terms(c, nearest[c][1]) for c in cities}


    # ---------------- Act 5: is anyone actually distinctive? ----------------
    # Distinctiveness on descriptive language only: a city's own name being
    # unique says nothing about whether its *pitch* is unique.
    centroid: dict[str, float] = collections.defaultdict(float)
    for c in cities:
        for w, v in desc_tfidf[c].items():
            centroid[w] += v / n
    distinctiveness = {c: 1 - cosine(desc_tfidf[c], centroid) for c in cities}
    print("\nACT 5 -- distinctiveness (1 = nothing in common with the average city):")
    for label in ("popular", "hidden"):
        vals = [distinctiveness[c] for c in cities if cat[c] == label]
        sims = [nearest[c][0] for c in cities if cat[c] == label]
        print(f"   {label:<8} mean distinctiveness {sum(vals)/len(vals):.3f} | "
              f"mean similarity to nearest twin {sum(sims)/len(sims):.3f}")
    ranked = sorted(cities, key=lambda c: -distinctiveness[c])
    print(f"\n   most distinctive: " +
          ", ".join(f"{c} ({cat[c][:3]})" for c in ranked[:8]))
    print(f"   most generic    : " +
          ", ".join(f"{c} ({cat[c][:3]})" for c in ranked[-8:]))

    # ---------------- Act 5 (reworked): surprising twins ----------------
    region = {r["City"]: REGION.get(r["Country"].strip(), "Other") for r in rows}
    country = {r["City"]: r["Country"].strip() for r in rows}

    surprising = [(sim, a, b) for sim, a, b in pairs
                  if region[a] != region[b] and region[a] != "Other" and region[b] != "Other"]
    print("\nACT 5 -- surprisingly similar: same pitch, different continent")
    for sim, a, b in surprising[:14]:
        shared = sorted(set(desc_fingerprints[a]) & set(desc_fingerprints[b]))
        overlap = f"  shared: {', '.join(shared)}" if shared else ""
        print(f"   {sim:.3f}  {a} ({region[a]}, {cat[a]}) <-> {b} ({region[b]}, {cat[b]}){overlap}")

    print("\n   and the reverse -- neighbours that sound nothing alike:")
    same_region = [(sim, a, b) for sim, a, b in pairs if country[a] == country[b]]
    for sim, a, b in sorted(same_region)[:6]:
        print(f"   {sim:.3f}  {a} <-> {b}  (both {country[a]})")

    # words that drive each surprising pair, for annotation in the viz
    def shared_drivers(a, b, k=6):
        return shared_terms(a, b, k)
    print("\n   drivers for the top 5 surprising pairs:")
    for sim, a, b in surprising[:5]:
        print(f"   {a} <-> {b}: {', '.join(shared_drivers(a, b))}")

    # ---------------- extra storytelling metrics ----------------

    gazetteer = known_places()
    comparisons = {r["City"]: find_comparisons(doc_of(r["Description"], nlp),
                                               r["City"], r["Country"], gazetteer)
                   for r in rows}

    metrics = {}
    for r in rows:
        c = r["City"]
        toks = tokens[c]
        dtoks = desc_tokens[c]
        chars = max(len(r["Description"]), 1)
        used = [lab for lab, p in cliche_re.items() if p.search(r["Description"])]
        rare = sum(1 for w in set(dtoks) if desc_df.get(w, 0) == 1)
        # signature word: the noun or adjective the city repeats most, among
        # words that 3 or fewer other sites use (SIGNATURE_MAX_OTHERS). A tie
        # goes to the word fewer other sites use, then to the one the
        # description uses first. Praise words (SIGNATURE_STOP) never count. If
        # no repeated word is that rare, the repeated word the fewest other
        # sites use stands in. A word must appear at least twice.
        counts = collections.Counter(sig_tokens[c])
        repeated = [(w, k, sig_df[w] - 1) for w, k in counts.items()
                    if k >= 2 and w not in SIGNATURE_STOP]
        uncommon = [t for t in repeated if t[2] <= SIGNATURE_MAX_OTHERS]
        if uncommon:
            # max() keeps the first of equal keys: first in the text.
            signature, best, _ = max(uncommon, key=lambda t: (t[1], -t[2]))
        elif repeated:
            signature, best, _ = min(repeated, key=lambda t: (t[2], -t[1]))
        else:
            signature, best = "", 0
        theme_vals = [theme_rate[c][t] for t in THEMES]
        total_theme = sum(theme_vals) or 1
        focus = sum((v / total_theme) ** 2 for v in theme_vals)  # 1 = single-theme
        # Word count comes from the extraction stage; fall back to a split when
        # story.py is run on a CSV that predates that column.
        wordcount = int(r.get("Word count") or 0) or max(len(r["Description"].split()), 1)
        metrics[c] = {
            "comparison_per_1kw": 1000 * len([v for v in comparisons[c]
                                              if v["kind"] == "head-to-head"]) / wordcount,
            "cliche_per_1kw": 1000 * sum(len(p.findall(r["Description"]))
                                         for p in cliche_re.values()) / wordcount,
            "cliche_count": len(used),
            "vocab_richness": len(set(toks)) / max(len(toks), 1),
            "rare_word_share": rare / max(len(set(dtoks)), 1),
            "theme_focus": focus,
            "signature_word": signature,
            "signature_count": best,
            "self_reference": 1000 * len(re.findall(re.escape(c), r["Description"], re.I)) / wordcount,
        }

    voices = assign_voices(rows, {c: {"Cliches per 1k words": metrics[c]["cliche_per_1kw"]}
                                  for c in metrics})

    # ---- alternative twin definitions -------------------------------------
    # The TF-IDF cosine above asks "which cities use the same words". These ask
    # three different questions, and disagree with it often enough to be worth
    # having side by side.

    # 1. Vocabulary overlap: Jaccard on each city's 50 most distinctive words.
    #    Unweighted, so it is blunter than cosine but the shared set IS the
    #    explanation -- no weighting to justify in a caption.
    top50 = {c: {w for w, _ in sorted(desc_tfidf[c].items(), key=lambda kv: -kv[1])[:50]}
             for c in cities}

    def jaccard(a: str, b: str) -> float:
        union = top50[a] | top50[b]
        return len(top50[a] & top50[b]) / len(union) if union else 0.0

    # 2. Theme profile: which cities sell the same THINGS, ignoring wording.
    # 3. Personality profile: which cities TALK the same way, ignoring subject.
    #    Both are z-scored per dimension first, or Food (mean ~20 per 1k words)
    #    would drown out Family (mean ~0.9) purely on scale.
    def zprofile(vectors: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
        dims = sorted({d for v in vectors.values() for d in v})
        stats = {}
        for d in dims:
            vals = [vectors[c].get(d, 0.0) for c in vectors]
            mean = sum(vals) / len(vals)
            sd = (sum((v - mean) ** 2 for v in vals) / len(vals)) ** 0.5 or 1e-9
            stats[d] = (mean, sd)
        return {c: {d: (vectors[c].get(d, 0.0) - stats[d][0]) / stats[d][1] for d in dims}
                for c in vectors}

    theme_profile = zprofile({c: theme_rate[c] for c in cities})
    voice_profile = zprofile({c: voices[c][2] for c in cities})

    def euclid(a: dict[str, float], b: dict[str, float]) -> float:
        return math.sqrt(sum((a[d] - b.get(d, 0.0)) ** 2 for d in a))

    def closest(profile: dict[str, dict[str, float]], c: str) -> tuple[str, float]:
        best = min(((euclid(profile[c], profile[o]), o) for o in cities if o != c),
                   default=(0.0, ""))
        return best[1], best[0]

    twin_alt = {}
    for c in cities:
        jbest = max(((jaccard(c, o), o) for o in cities if o != c), default=(0.0, ""))
        shared = sorted(top50[c] & top50[jbest[1]],
                        key=lambda w: -(desc_tfidf[c][w] * desc_tfidf[jbest[1]][w])) if jbest[1] else []
        tname, tdist = closest(theme_profile, c)
        pname, pdist = closest(voice_profile, c)
        twin_alt[c] = {
            "Twin (vocabulary overlap)": jbest[1],
            "Vocabulary overlap score": f"{jbest[0]:.4f}",
            "Shared distinctive words": SEP.join(shared[:12]),
            "Twin (theme profile)": tname,
            "Theme profile distance": f"{tdist:.3f}",
            "Twin (personality profile)": pname,
            "Personality profile distance": f"{pdist:.3f}",
        }

    agree = sum(1 for c in cities if twin_alt[c]["Twin (vocabulary overlap)"] == nearest[c][1])
    print(f"\nEXTRA -- twin methods: vocabulary-overlap twin agrees with the TF-IDF twin "
          f"for {agree}/{len(cities)} cities")
    for c in sorted(cities)[:6]:
        print(f"   {c:<16}tfidf={nearest[c][1]:<14}overlap={twin_alt[c]['Twin (vocabulary overlap)']:<14}"
              f"theme={twin_alt[c]['Twin (theme profile)']:<14}voice={twin_alt[c]['Twin (personality profile)']}")

    print("\nEXTRA -- rhetorical personality (how a city talks, not what about):")
    tally = collections.Counter(v[0] for v in voices.values())
    for label, count in tally.most_common():
        who = [c for c in voices if voices[c][0] == label]
        print(f"   {label:<20}{count:>3}  {', '.join(sorted(who)[:6])}")

    head = [(c, v) for c, vs in comparisons.items() for v in vs if v["kind"] == "head-to-head"]
    nick = [(c, v) for c, vs in comparisons.items() for v in vs if v["kind"] == "nickname"]
    print(f"\nEXTRA -- comparisons: {len(head)} head-to-head, {len(nick)} borrowed identities, "
          f"across {len([c for c, v in comparisons.items() if v])} cities")
    for c, v in head:
        print(f"   {c:<12}vs {', '.join(v['rivals']):<28}{v['sentence'][:88]}")
    for c, v in nick[:6]:
        print(f"   {c:<12}{'(nickname)':<31}{v.get('claim', '')[:88]}")

    print("\nEXTRA -- most and least cliched cities (distinct cliches used of 12):")
    by_cliche = sorted(cities, key=lambda c: -metrics[c]["cliche_count"])
    print("   most : " + ", ".join(f"{c} {metrics[c]['cliche_count']}" for c in by_cliche[:8]))
    print("   least: " + ", ".join(f"{c} {metrics[c]['cliche_count']}" for c in by_cliche[-8:]))

    print("\nEXTRA -- specialists (one theme) vs generalists (everything):")
    by_focus = sorted(cities, key=lambda c: -metrics[c]["theme_focus"])
    print("   specialists: " + ", ".join(f"{c} ({personality[c][1]}, {metrics[c]['theme_focus']:.2f})"
                                         for c in by_focus[:5]))
    print("   generalists: " + ", ".join(f"{c} ({metrics[c]['theme_focus']:.2f})" for c in by_focus[-5:]))

    print("\nEXTRA -- signature words (most repeated word few other sites use):")
    for c in sorted(cities, key=lambda c: -metrics[c]["signature_count"])[:12]:
        print(f"   {c:<16}{metrics[c]['signature_word']:<16}{metrics[c]['signature_count']:>3}x")

    if args.inspect:
        wanted = [c.strip().lower() for c in args.inspect.split(",")]
        print("\n" + "=" * 62)
        for r in rows:
            c = r["City"]
            if c.lower() not in wanted:
                continue
            print(f"\n{c} ({r['Country']}, {r['Category']}) -- {len(r['Description']):,} chars")
            print(f"  archetype        {personality[c][1]} / {personality[c][0]} "
                  f"({personality[c][2]:.1f}x corpus avg)")
            print(f"  signature word   {metrics[c]['signature_word']} "
                  f"({metrics[c]['signature_count']}x)")
            print(f"  fingerprint      {', '.join(desc_fingerprints[c])}")
            print(f"  distinctiveness  {distinctiveness[c]:.3f}")
            print(f"  sounds most like {nearest[c][1]} ({nearest[c][0]:.3f})")
            print(f"  cliches ({metrics[c]['cliche_count']}): "
                  f"{', '.join(lab for lab, p in cliche_re.items() if p.search(r['Description'])) or 'none'}")
            top = sorted(theme_rate[c].items(), key=lambda kv: -kv[1])[:4]
            print(f"  top themes       " + ", ".join(f"{t} {v:.1f}" for t, v in top))
            print(f"  text opens       {r['Description'][:180].strip()!r}")
        print("\n(inspect mode: no CSV written)")
        return 0

    # ---------------- output ----------------
    # Story columns, keyed by city, so they can be written slim or merged.
    story_columns = {}
    for r in rows:
        c = r["City"]
        used = [lab for lab, p in cliche_re.items() if p.search(r["Description"])]
        story_columns[c] = {
            "Archetype": personality[c][1],
            "Dominant theme": personality[c][0],
            "Theme over-index": f"{personality[c][2]:.2f}",
            "Distinctiveness": f"{distinctiveness[c]:.4f}",
            "Sounds most like": nearest[c][1],
            "Similarity to twin": f"{nearest[c][0]:.4f}",
            "Shared with twin": SEP.join(twin_vocabulary[c]),
            **twin_alt[c],
            "Twin region": region.get(nearest[c][1], ""),
            "Cross-region twin": "yes" if region.get(c) != region.get(nearest[c][1]) else "no",
            "Fingerprint words": SEP.join(fingerprints[c]),
            "Descriptive fingerprint": SEP.join(desc_fingerprints[c]),
            "Cliches used": SEP.join(used),
            "Cliche count": len(used),
            "Personality": voices[c][0],
            "Personality strength": f"{voices[c][1]:.2f}",
            "Comparisons": SEP.join(v["sentence"] for v in comparisons[c]
                                    if v["kind"] == "head-to-head"),
            "Comparison count": len([v for v in comparisons[c] if v["kind"] == "head-to-head"]),
            "Compared to": SEP.join(sorted({r for v in comparisons[c] for r in v["rivals"]})),
            "Nickname claims": SEP.join(v.get("claim", "") for v in comparisons[c]
                                        if v["kind"] == "nickname"),
            "Comparisons per 1k words": f"{metrics[c]['comparison_per_1kw']:.2f}",
            "Cliches per 1k words": f"{metrics[c]['cliche_per_1kw']:.2f}",
            "Signature word": metrics[c]["signature_word"],
            "Vocabulary richness": f"{metrics[c]['vocab_richness']:.3f}",
            "Rare word share": f"{metrics[c]['rare_word_share']:.3f}",
            "Theme focus": f"{metrics[c]['theme_focus']:.3f}",
            "Self reference per 1k words": f"{metrics[c]['self_reference']:.2f}",
        }
        story_columns[c].update({f"theme: {t}": f"{theme_rate[c][t]:.2f}" for t in THEMES})
        story_columns[c].update({f"{t} words": SEP.join(clean_theme(theme_words[c][t]))
                                 for t in THEMES})
        for t in THEMES:
            story_columns[c][f"{t} count"] = len(theme_words[c][t])

    # One big CSV: everything the word extractor produced, plus everything here.
    # Description goes last so the wide analysis columns stay readable.
    # Explicit column order, grouped by KIND of column rather than by item:
    # every extraction first, then every most-common, then every count, then
    # every rate. Within each kind the items stay in a fixed order.
    word_types = ["Adjective", "Superlative", "Noun modifier", "High sentiment noun"]
    extraction_cols = ["Adjectives", "Adjective phrases",
                       "Superlatives", "Superlative phrases",
                       "Noun modifiers", "Noun modifier phrases",
                       "High sentiment nouns"]
    # Categories in the order they feed the personality dimensions.
    category_order = ["Rank words", "Numeric scale", "Authority borrowing", "UNESCO",
                      "Urgency", "Imperatives", "Second person", "Sensory",
                      "Defensive qualifiers", "Surprise", "Price and value",
                      "Sustainability", "Inclusivity"]

    order: list[str] = ["City", "Country", "Category"]
    order += ["Site link", "Annual tourists", "Annual international tourists",
              "Specific attractions?", "Word count", "Description"]

    # word types: extractions -> most commons -> counts -> rates
    order += extraction_cols
    order += ["Most common adjective", "Most common adjective count",
              "Most common superlative", "Most common superlative count",
              "Most common noun modifier", "Most common noun modifier count",
              "Most common sentiment noun", "Most common sentiment noun count",
              "Most common word", "Most common word count"]
    order += ["Adjective count", "Superlative count", "Noun modifier count",
              "High sentiment noun count"]
    order += ["Adjectives per 1k words", "Superlatives per 1k words",
              "Noun modifiers per 1k words", "High sentiment noun per 1k words"]

    # vocabulary categories: same four passes
    order += category_order + ["Cliches used"]
    order += [f"{cat} count" for cat in category_order] + ["Cliche count"]
    order += [f"{cat} per 1k words" for cat in category_order] + ["Cliches per 1k words"]
    order += ["Personality", "Personality strength"]

    # themes: same four passes
    order += [f"{t} words" for t in THEMES]
    order += [f"{t} count" for t in THEMES]
    order += [f"theme: {t}" for t in THEMES]
    order += ["Theme focus", "Archetype", "Dominant theme", "Theme over-index"]

    order += ["Comparisons", "Comparison count", "Comparisons per 1k words",
              "Compared to", "Nickname claims"]
    order += ["Distinctiveness", "Sounds most like", "Similarity to twin",
              "Shared with twin", "Twin region", "Cross-region twin",
              "Fingerprint words", "Descriptive fingerprint",
              "Twin (vocabulary overlap)", "Vocabulary overlap score",
              "Shared distinctive words",
              "Twin (theme profile)", "Theme profile distance",
              "Twin (personality profile)", "Personality profile distance",
              "Signature word", "Vocabulary richness",
              "Rare word share", "Self reference per 1k words"]

    available = set(rows[0]) | set(next(iter(story_columns.values())))
    master_fields = [c for c in order if c in available]
    master_fields += [c for c in available if c not in master_fields]

    # One big CSV: every extraction column plus every story column, in the
    # order defined above.
    with open(args.master, "w", newline="", encoding="utf-8") as fh:
        mw = csv.DictWriter(fh, fieldnames=master_fields)
        mw.writeheader()
        for r in rows:
            merged = {f: r.get(f, "") for f in rows[0]}
            merged.update(story_columns[r["City"]])
            mw.writerow({f: merged.get(f, "") for f in master_fields})
    print(f"wrote {args.master}: {len(rows)} rows x {len(master_fields)} columns")

    # Every ordered pair's rank on the four twin measures: where Other falls
    # among City's 49 matches, 1 = closest. The twin columns above are each
    # city's rank-1 row of this; the site uses the rest to say how close any
    # two picked cities are. Ties share the better rank.
    def ranks(c: str, score, closer_is_higher: bool) -> dict[str, int]:
        vals = {o: score(c, o) for o in cities if o != c}
        ordered = sorted(vals.values(), reverse=closer_is_higher)
        return {o: ordered.index(v) + 1 for o, v in vals.items()}

    with open(args.pairs, "w", newline="", encoding="utf-8") as fh:
        pw = csv.writer(fh)
        pw.writerow(["City", "Other", "Same words", "Same distinctive words",
                     "Same themes", "Same sales pitch"])
        for c in cities:
            rw = ranks(c, lambda a, b: round(cosine(desc_tfidf[a], desc_tfidf[b]), 10), True)
            rj = ranks(c, lambda a, b: round(jaccard(a, b), 10), True)
            rt = ranks(c, lambda a, b: round(euclid(theme_profile[a], theme_profile[b]), 10), False)
            rp = ranks(c, lambda a, b: round(euclid(voice_profile[a], voice_profile[b]), 10), False)
            for o in cities:
                if o != c:
                    pw.writerow([c, o, rw[o], rj[o], rt[o], rp[o]])
    print(f"wrote {args.pairs}: {len(cities) * (len(cities) - 1)} ordered pairs")
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["City", "Country", "Category", "Archetype", "Dominant theme",
                    "Theme over-index", "Distinctiveness", "Sounds most like",
                    "Similarity to twin", "Shared with twin", "Twin region",
              "Cross-region twin",
                    "Fingerprint words", "Descriptive fingerprint",
                    "Cliches used", "Cliche count",
                    "Personality", "Personality strength",
                    "Comparisons", "Comparison count", "Compared to",
                    "Nickname claims",
                    "Comparisons per 1k words", "Cliches per 1k words",
                    "Twin (vocabulary overlap)", "Vocabulary overlap score",
              "Shared distinctive words",
              "Twin (theme profile)", "Theme profile distance",
              "Twin (personality profile)", "Personality profile distance",
              "Signature word", "Vocabulary richness",
                    "Rare word share", "Theme focus", "Self reference per 1k words"]
                   + [f"theme: {t}" for t in THEMES])
        for r in rows:
            c = r["City"]
            used = [lab for lab, p in cliche_re.items() if p.search(r["Description"])]
            w.writerow([c, r["Country"], r["Category"], personality[c][1],
                        personality[c][0], f"{personality[c][2]:.2f}",
                        f"{distinctiveness[c]:.4f}", nearest[c][1],
                        f"{nearest[c][0]:.4f}", region.get(nearest[c][1], ""),
                        "yes" if region.get(c) != region.get(nearest[c][1]) else "no",
                        SEP.join(fingerprints[c]), SEP.join(desc_fingerprints[c]),
                        SEP.join(used), len(used),
                        metrics[c]["signature_word"],
                        f"{metrics[c]['vocab_richness']:.3f}",
                        f"{metrics[c]['rare_word_share']:.3f}",
                        f"{metrics[c]['theme_focus']:.3f}",
                        f"{metrics[c]['self_reference']:.2f}"]
                       + [f"{theme_rate[c][t]:.2f}" for t in THEMES])
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
