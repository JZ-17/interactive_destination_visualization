"""Tagged vocabulary for rhetorical moves in destination-marketing copy.

Three categories, each a list of patterns matched case-insensitively against a
city's description:

  RANK_WORDS          claims of position in an ordering -- "second largest",
                      "oldest", "first". A city asserting rank is competing on a
                      measurable axis.
  AUTHORITY_BORROWING an outside institution vouching for the city -- UNESCO,
                      Michelin, "voted", "award-winning". The credibility is
                      someone else's.
  DEFENSIVE_QUALIFIER pre-empting a low opinion -- "authentic", "underrated",
                      "more than just", "contrary to". These concede that the
                      reader may not already be persuaded.

Patterns are regular expressions, so multi-word phrases and variants work. Each
is wrapped in word boundaries at compile time; write them lowercase.
"""

from __future__ import annotations

import re

# Position in an ordering. Ordinals plus the superlatives that assert rank
# rather than simply describe ("largest" ranks, "beautiful" does not).
RANK_WORDS = [
    # Compound claims first, so "second largest" counts once rather than as
    # "second" plus "largest" (patterns are tried longest-first at each position).
    r"(?:first|second|third|fourth|fifth|1st|2nd|3rd) (?:largest|biggest|oldest|"
    r"longest|tallest|highest|busiest|most (?:visited|popular))",
    # "first-time visitors" is not a rank claim.
    r"first(?![- ]time)", r"second", r"third", r"fourth", r"fifth", r"sixth", r"seventh",
    r"eighth", r"ninth", r"tenth",
    # Numeric ordinals, but not centuries: "19th century" is a date, not a
    # rank claim, and centuries are everywhere in heritage copy.
    r"[0-9]+(?:st|nd|rd|th)(?!(?:\s+(?:and|to|-|\u2013)\s*[0-9]+(?:st|nd|rd|th))?"
    r"\s*[-\u2013 ]?centur(?:y|ies))",
    r"largest", r"biggest", r"smallest", r"longest", r"shortest", r"tallest",
    r"highest", r"deepest", r"widest", r"oldest", r"youngest", r"newest",
    r"greatest", r"finest", r"richest", r"busiest", r"fastest", r"leading",
    r"foremost", r"number one", r"no\.? 1", r"top (?:ten|10|five|5|three|3|20|100)",
    r"world'?s (?:best|largest|oldest|finest|most)", r"only .{0,20}in the world",
    r"one of the (?:best|largest|oldest|most|finest|greatest)",
]

# Named institutions, prizes and rankings, plus the verbs that invoke them.
AUTHORITY_BORROWING = [
    # Heritage and official designation
    r"unesco", r"world heritage", r"intangible cultural heritage",
    r"european capital of culture", r"capital of culture", r"blue flag",
    r"national monument", r"national park service", r"guinness world record",
    r"world monuments fund", r"ramsar",
    # Guides, awards and rankings
    r"michelin(?:[- ]starred)?", r"michelin guide", r"green star",
    r"tripadvisor", r"travell?ers'? choice", r"lonely planet",
    r"national geographic", r"cond[eé] nast", r"traveler'?s? choice",
    r"time out", r"forbes", r"new york times", r"the guardian", r"cnn",
    r"bbc", r"bloomberg", r"monocle", r"world'?s 50 best", r"50 best",
    r"james beard", r"pritzker", r"nobel", r"olympic", r"expo 20[0-9]{2}",
    r"mercer", r"economist intelligence unit", r"eurovision",
    # The act of borrowing authority
    r"award[- ]winning", r"voted", r"ranked", r"rated", r"named one of",
    r"recognised by", r"recognized by", r"listed by", r"certified",
    r"world[- ]renowned", r"internationally acclaimed", r"acclaimed by",
    r"crowned", r"accolade",
]

# Language that anticipates scepticism or a weak prior.
DEFENSIVE_QUALIFIER = [
    r"authentic(?:ally)?", r"genuine(?:ly)?", r"real(?:ly)? local",
    r"unspoil(?:ed|t)", r"untouched", r"unpretentious", r"uncrowded",
    r"underrated", r"undiscovered", r"overlooked", r"often missed",
    r"lesser[- ]known", r"little[- ]known", r"under the radar",
    r"hidden gem", r"best[- ]kept secret", r"well[- ]kept secret",
    r"off the beaten (?:path|track)", r"yet to be discovered",
    r"surprising(?:ly)?", r"unexpected(?:ly)?", r"you might not expect",
    r"you wouldn'?t expect", r"contrary to", r"unlike what you'?d think",
    r"don'?t be fooled", r"do not be fooled", r"don'?t let .{0,25} fool you",
    r"more than just", r"not just (?:a|an|the)", r"often described as",
    r"despite its", r"beyond the", r"than you'?d (?:think|expect)",
    r"deserves more", r"worth a second look", r"emerging", r"up[- ]and[- ]coming",
]

CATEGORIES: dict[str, list[str]] = {
    "Rank words": RANK_WORDS,
    "Authority borrowing": AUTHORITY_BORROWING,
    "Defensive qualifiers": DEFENSIVE_QUALIFIER,
}


def compile_categories() -> dict[str, re.Pattern]:
    """One alternation regex per category.

    Most categories are wrapped in word boundaries. A few (imperatives) carry
    their own sentence anchors and must not be, since a \b before ^ does not
    behave sensibly.
    """
    compiled = {}
    for name, patterns in ALL_CATEGORIES.items():
        # Longest first, so "second largest" wins over "largest" at the same spot.
        ordered = sorted(patterns, key=len, reverse=True)
        joined = "|".join(f"(?:{p})" for p in ordered)
        if name in RAW_CATEGORIES:
            compiled[name] = re.compile(joined, re.IGNORECASE | re.MULTILINE)
        else:
            compiled[name] = re.compile(rf"\b(?:{joined})\b", re.IGNORECASE)
    return compiled


def tag(text: str, compiled: dict[str, re.Pattern]) -> dict[str, list[str]]:
    """Return the matched terms per category, in order of appearance."""
    return {name: [m.group(0).strip() for m in pattern.finditer(text or "")]
            for name, pattern in compiled.items()}


# --------------------------------------------------------------------------
# High-sentiment nouns
# --------------------------------------------------------------------------

# VADER scores 7,500 terms but was built for social media, so it misses the
# nouns destination marketing leans on hardest: "gem", "haven", "oasis",
# "magic", "wonder" are all absent from it. This supplement fills that gap.
TRAVEL_SENTIMENT_NOUNS = {
    "gem", "gems", "haven", "oasis", "magic", "wonder", "wonders", "paradise",
    "jewel", "treasure", "treasures", "delight", "delights", "charm", "charms",
    "beauty", "splendour", "splendor", "marvel", "marvels", "icon", "icons",
    "masterpiece", "masterpieces", "highlight", "highlights", "escape",
    "retreat", "sanctuary", "bliss", "dream", "dreams", "adventure",
    "adventures", "discovery", "discoveries", "soul", "heart", "gateway",
    "hub", "mecca", "hotspot", "legend", "legends", "spectacle", "feast",
    "labyrinth", "panorama", "vista", "vistas", "sunset", "sunsets",
}

# Below this VADER score a word is only mildly positive and adds noise.
SENTIMENT_THRESHOLD = 1.5

# VADER scores these positively, but in destination copy they are idiom or
# filler: "thanks to the river", "on the other hand", "a kind of market".
SENTIMENT_BLOCKLIST = {
    "thank", "thanks", "hand", "hands", "kind", "kinds", "united", "grand",
    "please", "sort", "matter", "share", "shares", "interest", "interests",
    "care", "help", "want", "wants", "need", "needs", "chance", "case",
    "member", "members", "party", "parties", "settlement", "save", "saving",
}


def high_sentiment_vocabulary(threshold: float = SENTIMENT_THRESHOLD) -> set[str]:
    """Positive-sentiment words from VADER, plus the travel supplement.

    Only positives are collected: these are marketing texts, and a negative
    noun in one is rare enough to be noise rather than signal.
    """
    words = set(TRAVEL_SENTIMENT_NOUNS)
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        words |= {w.lower() for w, score in SentimentIntensityAnalyzer().lexicon.items()
                  if score >= threshold and w.isalpha()}
    except ImportError:
        pass  # curated list alone still works
    return words - SENTIMENT_BLOCKLIST


# Words that are grammatical or so generic they say nothing about a city.
# spaCy's own stop list covers the function words; these are the content words
# that would otherwise win "most common word" in every single row.
GENERIC_WORDS = {
    "city", "cities", "town", "place", "places", "area", "areas", "world",
    "year", "years", "time", "times", "day", "days", "people", "visitor",
    "visitors", "tourist", "tourists", "travel", "traveller", "travellers",
    "traveler", "travelers", "trip", "visit", "way", "ways", "thing", "things",
    "lot", "lots", "kind", "part", "parts", "number", "home", "site", "sites",
    "information", "page", "website", "read", "more", "find", "see", "know",
    "offer", "offers", "experience", "experiences", "guide", "guides",
    # Markup and boilerplate that survived scraping; not words anyone wrote.
    "div", "span", "href", "img", "nbsp", "amp", "javascript", "css", "http",
    "https", "www", "com", "cookie", "cookies", "menu", "nav", "footer",
    "header", "click", "sep", "jan", "feb", "mar", "apr", "jun", "jul", "aug",
    "oct", "nov", "dec",
}


# Website furniture that survived scraping: menu labels, UI controls and image
# credits. These are not words anyone wrote about a city, but they are frequent
# enough to win signature-word and theme scores if left in.
NAV_WORDS = {
    "tab", "panel", "min", "image", "images", "photo", "photos", "caption",
    "credit", "copyright", "alt", "icon", "button", "toggle", "dropdown",
    "search", "filter", "sort", "close", "open", "next", "previous", "back",
    "skip", "scroll", "slide", "slider", "carousel", "gallery", "view",
    "load", "loading", "select", "submit", "newsletter", "subscribe",
    "sign", "login", "register", "account", "password", "email", "form",
    "required", "optional", "accept", "decline", "settings", "preferences",
    "sitemap", "terms", "privacy", "policy", "disclaimer", "rights",
    "reserved", "follow", "share", "tweet", "like", "comment", "print",
}


# --------------------------------------------------------------------------
# Rhetorical-move categories added after reviewing what the corpus contains
# --------------------------------------------------------------------------

# Direct address. The strongest signal in the corpus (42 of 50 cities): it
# separates brochure voice ("your perfect weekend") from institutional voice
# ("the city contains 40 museums").
SECOND_PERSON = [
    r"you", r"your", r"yours", r"yourself", r"yourselves",
    r"you'?ll", r"you'?re", r"you'?ve", r"you'?d",
]

# Numbers used as boasting -- a different move from ranking. "Over 300 museums"
# claims scale; "the largest museum" claims rank.
NUMERIC_SCALE = [
    r"(?:over|more than|nearly|almost|around|some|upwards of|no fewer than)\s+"
    r"[\d,\.]+(?:\s*(?:million|billion|thousand|k\b))?",
    r"\d{2,}(?:,\d{3})*\s*(?:\+|plus)?\s*(?:museums?|restaurants?|bars?|cafes?|"
    r"parks?|galleries|churches|temples?|shops?|stores?|hotels?|beaches|islands?|"
    r"bridges?|kilometres?|kilometers?|km|miles|hectares?|species|events?|"
    r"festivals?|years? of|centuries)",
    r"\d+(?:st|nd|rd|th)[- ]century",  # counted here rather than as a rank claim
]

# Cost framing. In the earlier 78-city corpus "free" was a top-five word for
# hidden cities, so this may be a real differentiator.
PRICE_VALUE = [
    r"free(?:\s+(?:entry|admission|access|of charge|to visit))?", r"affordable",
    r"budget(?:[- ]friendly)?", r"cheap(?:er|est)?", r"inexpensive",
    r"value for money", r"low[- ]cost", r"no charge", r"bargain", r"reasonably priced",
    r"without spending", r"on a shoestring", r"discount(?:s|ed)?", r"save money",
]

# Who the city says it is for.
INCLUSIVITY = [
    r"lgbtq?[a-z+]*", r"queer", r"gay[- ]friendly", r"pride\b",
    r"accessib\w+", r"wheelchair", r"step[- ]free", r"barrier[- ]free",
    r"inclusive(?:ness)?", r"inclusion", r"diversity", r"welcoming to all",
    r"halal", r"kosher", r"vegan", r"vegetarian", r"plant[- ]based",
    r"family[- ]friendly", r"child[- ]friendly", r"pet[- ]friendly", r"dog[- ]friendly",
    r"solo travell?er", r"female travell?er",
]

# Scarcity and deadline pressure.
URGENCY = [
    r"don'?t miss", r"do not miss", r"not to be missed", r"must[- ](?:see|visit|do|try)",
    r"book now", r"right now", r"while you can", r"before it'?s too late",
    r"limited (?:time|edition|availability)", r"last chance", r"hurry",
    r"don'?t wait", r"act fast", r"selling out", r"once[- ]in[- ]a[- ]lifetime",
]

# Green credentials. Deliberately narrow: an earlier, looser pattern matched
# "economic" and "Economy", which have nothing to do with sustainability.
SUSTAINABILITY = [
    r"sustainab\w+", r"eco[- ]friendly", r"eco[- ]?tourism", r"ecolog\w+",
    r"green space", r"green travel", r"green city", r"responsible (?:tourism|travel)",
    r"carbon[- ](?:neutral|free|footprint)", r"zero[- ]waste", r"renewable",
    r"bike[- ]friendly", r"cycling city", r"car[- ]free", r"climate[- ]neutral",
    r"locally sourced", r"farm[- ]to[- ]table", r"conservation",
]

# Which sense the copy appeals to. Grouped by sense in the source so the
# exported vocabulary shows the breakdown, while the CSV keeps one column.
SENSORY = (
    # taste
    [r"taste", r"tasting", r"flavou?r\w*", r"savou?r\w*", r"delicious", r"sweet",
     r"spicy", r"savoury", r"mouthwatering", r"palate"]
    # smell
    + [r"aroma\w*", r"scent\w*", r"fragran\w+", r"smell\w*", r"perfum\w+"]
    # sound
    + [r"sound\w*", r"music\w*", r"melod\w+", r"rhythm\w*", r"hum of", r"buzz\w*",
       r"silen\w+", r"quiet", r"noisy", r"echo\w*", r"chime\w*"]
    # touch
    + [r"texture\w*", r"velvet\w*", r"smooth", r"rough", r"warmth", r"breeze",
       r"crisp air", r"sun[- ]?drenched", r"cool\w* water"]
    # sight (kept narrow: "beautiful" is already an adjective)
    + [r"glow\w*", r"shimmer\w*", r"gleam\w*", r"sparkl\w*", r"neon", r"panoram\w+",
       r"vista\w*", r"skyline"]
)

# Sentence-initial commands. These need their own anchor, so they cannot use
# the plain word-boundary wrapper the other categories share.
IMPERATIVES = [
    r"(?:^|[.!?\n]\s*)(?:discover|explore|experience|visit|come|enjoy|imagine|"
    r"find|taste|wander|dive|step|escape|uncover|see|walk|stroll|join|"
    r"immerse|indulge|savou?r|let|take|meet|get|start|plan|book|follow|"
    r"breathe|relax|unwind|feel)\b",
]

CATEGORIES.update({
    "Second person": SECOND_PERSON,
    "Numeric scale": NUMERIC_SCALE,
    "Price and value": PRICE_VALUE,
    "Inclusivity": INCLUSIVITY,
    "Urgency": URGENCY,
    "Sustainability": SUSTAINABILITY,
    "Sensory": SENSORY,
})

# Categories whose patterns carry their own anchors and must not be wrapped in
# word boundaries.
RAW_CATEGORIES: dict[str, list[str]] = {
    "Imperatives": IMPERATIVES,
}

ALL_CATEGORIES: dict[str, list[str]] = {**CATEGORIES, **RAW_CATEGORIES}


# UNESCO gets its own category as well as sitting inside Authority borrowing:
# it is the single most-invoked outside authority in destination marketing, and
# a World Heritage listing is a specific, checkable status rather than a vague
# claim. Counting it separately means a city can be filtered on it directly.
UNESCO = [
    r"unesco", r"world heritage(?: site| list(?:ing|ed)?| status)?",
    r"intangible cultural heritage", r"heritage site",
    r"tentative list", r"biosphere reserve", r"creative cit(?:y|ies) (?:of|network)",
    r"memory of the world", r"geopark",
]

CATEGORIES["UNESCO"] = UNESCO
ALL_CATEGORIES["UNESCO"] = UNESCO


# "Surprise" gets its own category as well as sitting inside Defensive
# qualifiers. It is the tell of a city that expects you to arrive with low
# expectations -- "a surprising city" concedes that you were not expecting much.
SURPRISE = [
    r"surpris\w+",                      # surprise, surprising, surprisingly, surprised
    r"unexpected(?:ly)?", r"you'?d never (?:guess|expect|know)",
    r"who knew", r"didn'?t expect", r"more than (?:you|we)'?d expect",
    r"catch(?:es)? you off guard", r"defies expectation\w*",
    r"belies? its", r"hidden depths",
]

CATEGORIES["Surprise"] = SURPRISE
ALL_CATEGORIES["Surprise"] = SURPRISE


# Each of those two sits inside its parent, so the parent must match everything
# the child does. Folding the child's patterns into the parent's one regex makes
# that exactly true, and a span of text that both would match is counted once.
# A sales pitch then reads the parent alone (UNESCO is never added to Authority
# borrowing, nor Surprise to Defensive qualifiers): adding them counted the same
# words twice -- Luxembourg's single "Unesco World Heritage" came out as four.
def _fold(parent: list[str], child: list[str]) -> list[str]:
    return parent + [p for p in child if p not in parent]


for _parent, _child in (("Authority borrowing", UNESCO), ("Defensive qualifiers", SURPRISE)):
    CATEGORIES[_parent] = _fold(CATEGORIES[_parent], _child)
    ALL_CATEGORIES[_parent] = CATEGORIES[_parent]
