# Column reference and methodology

`3-story-analysis/city_master.csv` — 50 cities × 139 columns. Produced by two
programs from one input column, `Description` (the scraped homepage text of each
city's official tourism site):

* `2-word-extraction/parser.py` — word-level extraction and tagged vocabulary
* `3-story-analysis/story.py` — city-level measures, comparisons, and the merge

The input is `2-word-extraction/city_sites_input.csv` (50 cities, 25 popular and
25 hidden). Any column it carries — including `Specific attractions?` — is
passed through untouched to the master.

Text processing uses spaCy `en_core_web_sm`. Multi-value cells are joined with
` | `; any literal `|` in the source is converted to `/` first so the separator
is always safe to split on. Two normalisations are provided for every count. Columns ending **"per 1k"**
are per 1,000 characters; columns ending **"per 1k words"** are per 1,000
alphabetic tokens. Word-based rates are the steadier of the two, since character
counts are inflated by markup and punctuation that survived scraping.

Columns are grouped by *kind* within each family: for word types, vocabulary
categories and themes alike, every extraction comes first, then every
most-common, then every count, then every rate. Overall the order runs:
identity → raw input → word types → tagged vocabulary →
personality → themes → archetype → comparisons → similarity. The order is an
explicit list in `story.py`; any column missing from that list is appended at
the end rather than dropped.

Examples below use **Ghent** (hidden, 1,167 chars) and **Mecca** (popular, 1,400 chars).

---

## Identity and input (9)

| column | meaning |
| --- | --- |
| `City`, `Country`, `Category` | as supplied in the input; Category is popular or hidden |
| `Annual tourists`, `Annual international tourists` | as supplied (empty in the current input) |
| `Site link` | the official tourism site the text came from |
| `Specific attractions?` | as supplied in the input |
| `Word count` | alphabetic tokens; the denominator for every rate |
| `Description` | the source text |

## Word types (25)

| column | meaning |
| --- | --- |
| `Adjectives` | every adjective, in order, duplicates kept so frequency survives |
| `Adjective phrases` | each adjective plus what it modifies |
| `Superlatives` | superlative forms only |
| `Superlative phrases` | each superlative plus what it modifies |
| `Noun modifiers` | nouns used adjectivally |
| `Noun modifier phrases` | each one plus the noun it modifies |
| `High sentiment nouns` + `count` | emotionally charged nouns |
| `Most common word` + `count` | most frequent content lemma |
| `Most common adjective` + `count` | most repeated adjective, case-insensitive |
| `Most common sentiment noun` + `count` | most repeated high-sentiment noun |
| `Most common superlative` + `count` | most repeated superlative |
| `Most common noun modifier` + `count` | most repeated noun modifier |
| `Adjective count`, `Superlative count`, `Noun modifier count` | list lengths, exposed as numbers for charting |
| `<type> per 1k words` | each of the four types as a rate |

**Adjectives** are tokens tagged `ADJ`, plus participles (`VERB` with dependency
`amod`) — "chilling places" and "leading department stores" are adjectival but
spaCy tags them `VERB`. About 25 quantifier-like words (`other`, `many`, `such`,
`first`, `only`) are excluded: tagged `ADJ`, but they describe nothing.

**Phrases** follow grammar, not a word count. An attributive adjective runs
through the noun it attaches to, picking up anything between — `major` yields
"major tourist attractions". A predicative adjective has no such noun, so up to
two following words are taken: "important in history".

**Superlatives** are `JJS` or `RBS`. "most beautiful" is `RBS` + `ADJ`, so the
pair is merged into one superlative and the adjective is not counted twice.
Quantifier uses are excluded: "**most** of them are historical" modifies nothing,
so `JJS` "most"/"least" followed by "of" is skipped. Superlatives never appear in
`Adjectives`, so nothing is double counted.

**Noun modifiers** are their own column because the class is unavoidably noisy:
the same grammar gives "luxury level" and "bus station". Capitalised modifiers
are skipped as probable proper names ("Weekend Market").

**High sentiment nouns** come from VADER (score ≥ 1.5) plus a curated travel
supplement — VADER was built for social media and lacks `gem`, `haven`, `oasis`,
`magic`, `wonder`. Matched against `NOUN` only, never `PROPN`, or "Champs"
(Champs-Élysées) and "Grand" (Grand Palais) score as sentiment. Idioms
(`thanks to`, `on the other hand`) are blocklisted.

**Most common word** is lemmatised, with spaCy's stop list plus a `GENERIC_WORDS`
list removing words that would otherwise win everywhere (`city`, `place`,
`visitor`) and scraping residue (`div`, `span`). Each city's own name and country
are excluded — otherwise "Prague" trivially wins for Prague.

## Tagged vocabulary (39) — 13 categories × 3 columns

Each category yields three columns: the matched terms, a `count`, and a
`per 1k words` rate. Earlier `present` flags and per-category "most common"
columns were dropped as low-value; filter on `count > 0` instead.
All patterns are in `2-word-extraction/vocab.py` and exported in full to
`2-word-extraction/vocabulary.csv`.

| category | what it captures | coverage |
| --- | --- | --- |
| `Rank words` | position claims: `largest`, `second largest`, `top ten`, `one of the best` | 33/50 |
| `Authority borrowing` | outside validation: UNESCO, Michelin, Lonely Planet, `voted`, `award-winning` | 25/50 |
| `Defensive qualifiers` | pre-empting a low opinion: `authentic`, `underrated`, `hidden gem`, `more than just` | 26/50 |
| `Second person` | direct address: `you`, `your`, `you'll` | 44/50 |
| `Sensory` | taste, smell, sound, touch, sight words | 41/50 |
| `Imperatives` | sentence-initial commands: `Discover`, `Explore`, `Wander` | 35/50 |
| `Numeric scale` | quantified boasting: "over 300 museums", "more than 200 years" | 22/50 |
| `Inclusivity` | who it is for: LGBTQ, accessible, halal, vegan, family-friendly | 18/50 |
| `Urgency` | scarcity: `don't miss`, `must-see`, `book now` | 15/50 |
| `Price and value` | cost framing: `free`, `affordable`, `budget` | 14/50 |
| `Sustainability` | green credentials: `sustainable`, `eco-friendly`, `car-free` | 7/50 |
| `UNESCO` | World Heritage and related designations: `UNESCO`, `World Heritage Site`, `biosphere reserve`, `geopark` | 15/50 |
| `Surprise` | conceding low expectations: `surprising`, `unexpected`, `who knew`, `defies expectation` | 14/50 |

`UNESCO` and `Surprise` each sit inside a broader parent: every UNESCO pattern
is also an `Authority borrowing` pattern, and every Surprise pattern a
`Defensive qualifiers` one (`vocab.py` folds the child's patterns into the
parent's single regex, so a phrase both would match is counted once). The two
child columns exist so a city can be filtered on them directly. **Never add a
child to its parent**: that counts the same words twice. Luxembourg City's one
"Unesco World Heritage" came out as four mentions when the sales pitch added
them, two in each column.

Two exclusions worth knowing. **Centuries are not rank words**: "19th century"
and "19th and 20th century" are dates, but "14th greenest city in the world" is
kept. **"first-time visitors"** is not a rank claim. Imperatives need sentence
anchors, so they compile without word boundaries (`RAW_CATEGORIES` in `vocab.py`).

## Clichés, personality and story measures (33)

| column | meaning |
| --- | --- |
| `Archetype`, `Dominant theme`, `Theme over-index` | what a city talks *about*: the theme it over-indexes on, and by how much |
| `Personality`, `Personality strength` | *how* it talks: the rhetorical move it over-uses, and how many times the average site it uses it |
| `Distinctiveness` | how unlike the average city's pitch |
| `Sounds most like`, `Similarity to twin` | nearest city by descriptive language, and the score |
| `Shared with twin` | the words doing the most work in that pairing |
| `Twin (vocabulary overlap)`, `Vocabulary overlap score`, `Shared distinctive words` | twin by Jaccard on top-50 distinctive words |
| `Twin (theme profile)`, `Theme profile distance` | twin by what the city talks about |
| `Twin (personality profile)`, `Personality profile distance` | twin by how the city talks |
| `Twin region`, `Cross-region twin` | the twin's region, and whether it differs |
| `Fingerprint words` | top TF-IDF terms including proper nouns |
| `Descriptive fingerprint` | top TF-IDF terms with proper nouns stripped |
| `Cliches used`, `Cliche count` | which of 12 tracked clichés appear, and how many distinct ones |
| `Comparisons`, `Comparison count` | sentences measuring the city against a named rival, and how many |
| `Compared to` | the rival places named |
| `Nickname claims` | borrowed identities ("the Silicon Valley of the East") |
| `Signature word` | the word it repeats most that few other sites use |
| `Vocabulary richness` | unique lemmas ÷ total lemmas |
| `Rare word share` | share of a city's words no other city uses |
| `Theme focus` | 1.0 = single-theme specialist, 0.1 = even generalist |
| `Self reference per 1k words` | how often the city names itself |

**Archetype is not the most-mentioned theme.** History, Nature and Food lead
corpus-wide (17.3, 16.8 and 14.3 per 1,000 words), and each is the most-mentioned
theme for 13 cities, so raw counts would split nearly everyone between three
labels. Each theme is
divided by its corpus average and the highest ratio wins — the theme that makes
a city *unusual*. A theme must also be mentioned at least **9 times per 1,000 words**
before it can define a city; without that floor, Athens was labelled "The Night
Owl" on a handful of nightlife mentions while its history rate was far higher.
The floor was rescaled from an earlier character-based 1.5 when rates moved to a
word denominator; no city's archetype changed as a result.

> Ghent: Nightlife 8.16/1k vs corpus average 1.28 = **6.37×**, but under the floor.
> Shopping 12.24/1k vs 2.74 = **4.47×** clears it → The Shopper.

The winning theme must also reach **1.5×** its corpus average, the same bar a
personality must clear. A city whose strongest eligible theme falls short (or
that has no theme over the floor at all) is **The All-Rounder**: it spreads its
attention evenly, and `Dominant theme` still records the theme it leans on
most. Seven cities are All-Rounders: Zagreb (Food 0.72×), Rome (Food 0.75×),
Cusco (History 1.11×), London (History 1.12×), Dubai (History 1.14×), São Paulo
(Architecture 1.18×, nothing over the floor) and Berlin (Food 1.43×). Before
this bar, Zagreb and Rome were "The Gourmand" while mentioning food less than
the average city.

**Personality is the rhetorical counterpart to Archetype.** Archetype is built
from the ten theme lexicons and says what a city discusses; Personality is built
from the tagged vocabulary rates and says how it sells. Nine personalities, each
defined by the columns that characterise it:

| personality | built from |
| --- | --- |
| The Braggart | rank words + numeric scale |
| The Name-Dropper | authority borrowing (UNESCO included) |
| The Closer | urgency + imperatives |
| The Host | second person |
| The Sensualist | sensory + high-sentiment nouns |
| The Underdog | defensive qualifiers (surprise included) |
| The Bargain | price and value |
| The Good Citizen | sustainability + inclusivity |
| The Cliche Machine | cliché rate |

Each move is scored as a ratio to the corpus: the city's rate on the move's
columns over the average city's rate (summed when a move has two columns), so
2× means twice as often as the average site. Dividing by the average puts moves
with very different base rates on one scale — second person averages ~13 per
1,000 words, sustainability ~0.5. The personality is the move with the highest
ratio, the same "longest bar" rule as the archetype, among moves the city uses
at least **3 times per 1,000 words** — the same unit as the archetype's
9-per-1,000 floor, set lower because selling words are far rarer (price words
average ~1 per 1,000 words; a 9-per-1,000 floor would rule out The Bargain, The
Good Citizen and The Underdog everywhere). If no such move reaches **1.5×** the
average, the city is not really leaning on anything and is labelled **The
Understated** (12 of 50 cities).

The floor moved three cities whose leading move was too rare to count: Tokyo
(Bargain → Understated), Reykjavík (Bargain → Sensualist) and Helsinki (Good
Citizen → Understated).

This replaced an earlier rule (highest mean z-score, cut at 0.5 standard
deviations) so that the chart the site draws, bars from zero against the
average, always shows the label as its longest bar past the 1.5× line. Nine
cities changed: Dubai (Closer → Understated), Singapore and Prague (Cliche
Machine → Name-Dropper), Taipei (Cliche Machine → Understated), Reykjavík
(Sensualist → Bargain), Helsinki (Braggart → Good Citizen), Hamburg (Braggart →
Name-Dropper), Ghent (Bargain → Good Citizen) and Luxembourg City (Host →
Name-Dropper). The z-scores are still computed for the personality twin, which
measures distance on the z-scored profile.

The Name-Dropper and The Underdog used to add their child column to their
parent (authority borrowing + UNESCO, defensive qualifiers + surprise), which
counted every UNESCO or surprise phrase twice. Each now reads its parent alone,
with the child's patterns folded into it. Six cities changed: Prague (Name-
Dropper → Cliche Machine), Hamburg (Name-Dropper → Braggart), Luxembourg City
(Name-Dropper → Underdog), Rome (Braggart → Underdog), Marrakech (Underdog →
Good Citizen) and Almaty (Sensualist → Underdog).

> Berlin is The Host, on 46 uses of "you": 3.79× the average site. Ottawa is
> The Good Citizen at 2.42×. Hamburg's "2,500 bridges — outnumbering even
> Amsterdam and Venice combined" makes it The Braggart, at 2.99× the average
> site on rank words and big numbers.

**Four definitions of "twin", and they disagree.** The original — cosine on
TF-IDF vectors — asks which cities use the same words. Three alternatives ask
different questions, and are kept alongside rather than replacing it:

| method | question | measure |
| --- | --- | --- |
| `Sounds most like` | same words, weighted | cosine on descriptive TF-IDF |
| `Twin (vocabulary overlap)` | same distinctive words, unweighted | Jaccard on each city's top 50 TF-IDF words |
| `Twin (theme profile)` | same subjects | Euclidean distance on 10 z-scored theme rates |
| `Twin (personality profile)` | same rhetorical style | Euclidean distance on 9 z-scored personality dimensions |

Theme and personality profiles are z-scored per dimension first, or Food (mean
~20 per 1,000 words) would swamp Family (~0.9) on scale alone. The two distance
columns are **lower-is-closer**, unlike the two similarity columns.

Of 50 cities the methods agree rarely: TF-IDF and vocabulary overlap pick the
same twin for 8, TF-IDF and theme for 4, TF-IDF and personality for 1. Treat any
single twin column as one defensible choice among four, not as a fact.
Paris↔Bucharest is the exception, surviving on two methods.

**Two fingerprints.** Both are TF-IDF (term frequency × `log(50 / cities using
the word)`), implemented directly. With proper nouns it is trivially unique —
only Mecca says "Makkah". The **descriptive** one strips proper nouns and the
city's own name, and is the one used for similarity and distinctiveness, because
it compares pitches rather than place names.

> Mecca, descriptive: `mosque, spiritual, pilgrim, islamic, revelation, sacred`.

**Distinctiveness** = `1 − cosine(city, corpus centroid)` on descriptive vectors.
**Similarity** is cosine between two descriptive vectors; the corpus maximum is
0.20, so treat it as a ranking, not a percentage.

> Ghent → Sydney at 0.200 (Europe/Oceania) is the strongest pair in the data.
> Mecca → Bucharest at 0.083 is better read as *Mecca has no twin*.

**Signature word** is the noun or adjective a city repeats most, among words that
3 or fewer other sites use. A word must appear at least twice. A tie goes to the
word fewer other sites use, then to the one the description uses first. If no
repeated word is that rare, the repeated word the fewest other sites use stands
in (Istanbul's `spirit`, on 7 other sites). Praise words such as `incredible`,
`stunning` and `excellent` never count: they say nothing about the city's
subject, and the sales-pitch measures already count them.

This replaced a lift score (the word's share of this city ÷ its share of all
other cities). Lift gave any word used exactly twice and nowhere else the top
score, so short sites were decided by ties: Tasmania's word was `epic`, tied
with `abundant`, over `wildlife` (4 uses) and `wilderness` (3). Verbs were
dropped earlier for the same kind of reason (Istanbul's two "Let …" sentences
made its word `let`). The new rule changed eleven cities: Tasmania (epic →
wildlife), Mecca (pilgrim → mosque), Sydney (mate → ferry), Taipei (sorghum →
delicacy), Mendoza (snowy → winery), Marseille (aperitif → fish), Prague
(excellent → castle), Belgrade (confluence → film), Bucharest (romanian →
institution), Malmö (melting → contrast) and Vilnius (republic → eye). Seoul's
`gil` is a leak from street names ("Songridan gil"), and Bangkok has no
signature word, because no noun or adjective on its site appears twice.

**Theme focus** is a Herfindahl index: the sum of squared theme shares.

**Comparisons** are found at sentence level, not by keyword. A sentence counts
only if it has a strong comparative cue (`than`, `outnumber`, `rival`,
`second only to`, `combined`, `unlike`) **and** names a place that appears in the
gazetteer in `1-scraping-and-ranking/countries.py`. The gazetteer requirement is
what makes it usable: spaCy tags Montmartre and the Naschmarkt as `GPE` exactly
like Amsterdam, so without it a looser pattern returned 39 hits that were mostly
neighbourhoods and "markets like the ...". With it, 10 real comparisons remain
across 12 cities. Weak cues (`like`, `as ... as`) are excluded for the same reason.

> Hamburg: "over 2,500 bridges—outnumbering even Amsterdam and Venice combined!"
> → `Compared to` = Amsterdam, Venice.

**Nickname claims** capture a different move — borrowing another place's
identity rather than beating it ("the Silicon Valley of the East", "the Gate of
the Balkans"). The capture is generous and then trimmed, because nicknames
contain commas and abbreviations: a comma ends the claim unless the next
fragment also begins "the" ("the learned, the fat and the red"), and apostrophes
are never boundaries ("L.A.'s South Bay").

## Themes (30)

Two columns per theme, for all ten themes (Food, History, Art & Culture, Nature,
Beach & Water, Nightlife, Shopping, Architecture, Modern & Business, Family):

| column | meaning |
| --- | --- |
| `<Theme> words` | the actual words that matched, de-duplicated, first-seen order |
| `<Theme> count` | total keyword matches, counting repeats |
| `theme: <Theme>` | that theme's mentions per 1,000 words |

Theme patterns are stems that must start a word: `\bhistor` finds *history*
and *historic*, but `\beat` no longer finds *great*, *features* or *theatre*.
Before that boundary was added (15 November 2026), 172 of 512 Food matches,
35 "art" matches inside *heart* and 13 "port" matches inside *airport* were
counted, and five archetypes moved when it was fixed: Rome (Historian →
Gourmand), Paris (Architect → Aesthete), Marrakech (Shopper → Executive),
Zagreb (Naturalist → Gourmand) and Malmö (Executive → Architect). The cost is
a handful of real mentions inside compounds (*rainforest*, *prehistoric*,
*multicultural*, Swedish *-parken* names).

Note `<Theme> count` counts every occurrence while `<Theme> words` lists only
distinct ones — Mendoza matched Nature 16 times but shows 8 words, because
"mountain" appears 7 times.

The word columns exist so a score can be audited. Mendoza's `Nature words` reads
*landscape, Mountain, river, valley, lake, Park, nature, outdoor* — which is the
evidence behind its Naturalist label at 6.5× the corpus average.

Patterns are in `3-story-analysis/story.py`.

---


## How each value is computed

Exact procedure per column. "token" means a spaCy token from the `Description`
text; "lemma" is its lowercased dictionary form.

### Identity and input (9)

| column | procedure |
| --- | --- |
| `City`, `Country`, `Category`, `Annual tourists`, `Annual international tourists`, `Site link`, `Specific attractions?`, `Description` | copied verbatim from `city_sites_input.csv`; never modified |

### Word types (25)

| column | procedure |
| --- | --- |
| `Adjectives` | walk every token in order. Keep it if `pos_ == "ADJ"`, or `pos_ in (VERB, AUX)` with `dep_ == "amod"`. Skip tokens under 3 characters, with no letter, in `STOP_ADJECTIVES`, already claimed by a superlative, or classified as a superlative. Append the token's surface text. Join with ` \| ` |
| `Adjective phrases` | for each kept adjective: if its syntactic head is a `NOUN`/`PROPN` positioned after it, take the text span from adjective through head inclusive. Otherwise take the adjective plus up to 2 following tokens, stopping at punctuation. One phrase per adjective, same order |
| `Superlatives` | tokens with `tag_` of `JJS` or `RBS`. Excluded when the token is "most"/"least" **and** `tag_ == JJS` **and** the next token is "of" or absent. If `tag_ == RBS` and its head is an `ADJ`, emit `"<adverb> <adjective>"` as one entry and mark the adjective as claimed |
| `Superlative phrases` | same phrase rule as adjectives, with one addition: if the token's head is an `ADJ` whose own head is a later `NOUN`/`PROPN`, follow that chain so the noun is included ("most beautiful temple") |
| `Noun modifiers` | tokens with `pos_ == "NOUN"`, `dep_ == "compound"`, a lowercase first letter, and a `NOUN`/`PROPN` head. Only reached if the token was not already an adjective |
| `Noun modifier phrases` | same phrase rule as adjectives |
| `High sentiment nouns` | tokens with `pos_ == "NOUN"` (never `PROPN`) whose surface form **or** lemma is in the sentiment vocabulary: VADER entries scoring >= 1.5 that are alphabetic, plus `TRAVEL_SENTIMENT_NOUNS`, minus `SENTIMENT_BLOCKLIST` |
| `High sentiment noun count` | length of that list |
| `Most common word` | count lemmas where `pos_` is `NOUN`/`PROPN`/`VERB`/`ADJ`, `is_stop` is false, `is_alpha` is true, lemma longer than 2 characters, and the lemma is not in `GENERIC_WORDS` nor in the city's own name/country words. Take the single highest count; ties resolve to first-seen |
| `Most common word count` | that word's count |
| `Most common adjective` | lowercase every entry in `Adjectives`, count, take the highest |
| `Most common adjective count` | that adjective's count |
| `Most common superlative` / `Most common superlative count`, `Most common noun modifier` / `Most common noun modifier count`, `Most common sentiment noun` / `Most common sentiment noun count` | same procedure, over the corresponding list |
| `Word count` | number of tokens where spaCy's `is_alpha` is true. Counted in the same pass, before any filtering, so it is the raw length of the prose |
| `Adjective count`, `Superlative count`, `Noun modifier count` | length of the corresponding list |

### Tagged vocabulary (39 = 13 categories × 3)

Identical procedure for all 13 categories:

| column | procedure |
| --- | --- |
| `<Category>` | build one regex per category: sort its patterns longest-first, join with `\|`, and wrap in `\b(?:...)\b` — except `Imperatives`, which carries its own sentence anchors and compiles unwrapped. Run `finditer` over the raw `Description`, case-insensitive. Emit each match's text in order of appearance |
| `<Category> count` | number of matches |
| `<Category> per 1k words` | count × 1000 / `Word count` |

Longest-first ordering matters: it makes "second largest" match as one rank claim
rather than as "second" plus "largest".

### Clichés, personality and story measures (33)

| column | procedure |
| --- | --- |
| `theme: X` (10 columns) | run theme X's regex over the `Description`, count matches, multiply by 1000, divide by `Word count`. Every theme pattern starts at a word boundary (`\beat`, not `eat`), so a pattern never matches from inside another word; five carry an exclusion: `opera(?!tion)`, `trail(?!er)`, `tech(?!niqu)`, `design(?!at)`, `canal(?!etto)` |
| `Dominant theme` | divide each of the 10 theme rates by that theme's corpus-wide mean. Among themes whose own rate is >= `THEME_FLOOR` (9.0 per 1k words), take the highest ratio. If no theme clears the floor, fall back to the highest raw rate |
| `Archetype` | the fixed label mapped to `Dominant theme` (History → The Historian, and so on) |
| `Personality` | for each personality, sum the city's values on the columns named in the `VOICE` map and divide by the sum of their corpus means; among personalities whose summed rate is at least 3 per 1,000 words, take the highest. If none qualifies or that ratio is < 1.5, return `The Understated` |
| `Personality strength` | that highest ratio: how many times the average site's rate |
| `Theme over-index` | the winning theme's rate divided by that theme's corpus mean |
| `Theme focus` | divide each theme rate by the sum of all ten, square each share, sum them (Herfindahl). 1.0 = one theme only |
| `Fingerprint words` | tokenize to content lemmas **including** `PROPN`, excluding stopwords, `GENERIC_WORDS`, `NAV_WORDS` and the city's own name/country. TF-IDF = (lemma count / total lemmas) × `log(50 / cities using that lemma)`. Take the top 8 |
| `Descriptive fingerprint` | identical, but `PROPN` tokens are excluded before counting, and IDF is recomputed over this proper-noun-free vocabulary. Top 8 |
| `Distinctiveness` | average all 50 descriptive TF-IDF vectors into a centroid, then `1 − cosine(city vector, centroid)` |
| `Sounds most like` | cosine similarity between this city's descriptive vector and each other city's; the highest-scoring city |
| `Similarity to twin` | that cosine value |
| `Shared with twin` | words present in both cities' descriptive vectors, ranked by the product of the two TF-IDF weights, top 10. A word scores only when *both* cities use it more than the corpus does |
| `Twin region` | the twin's country looked up in `REGION` |
| `Cross-region twin` | `yes` if the two cities' regions differ, else `no` |
| `Twin (vocabulary overlap)` | build each city's set of its 50 highest-TF-IDF words; score every pair by `|A ∩ B| / |A ∪ B|`; take the highest |
| `Vocabulary overlap score` | that Jaccard value |
| `Shared distinctive words` | the intersection of the two top-50 sets, ordered by the product of the two TF-IDF weights, top 12 |
| `Twin (theme profile)` | z-score each of the 10 theme rates across the corpus, then take the city with the smallest Euclidean distance |
| `Theme profile distance` | that distance, in standard deviations |
| `Twin (personality profile)` | same, over the 9 z-scored personality dimensions |
| `Personality profile distance` | that distance |
| `Cliches used` | for each of the 12 cliché groups, test whether any of its patterns matches the `Description`; emit the group labels that hit |
| `Cliche count` | how many distinct groups hit (0–12) |
| `Signature word` | the noun or adjective repeated most (>= 2 uses) among words on <= 3 other sites, praise words excluded; ties to fewer other sites, then first in the text; if none qualifies, the repeated word on the fewest other sites |
| `Vocabulary richness` | distinct lemmas ÷ total lemmas, over the fingerprint token list (proper nouns included) |
| `Rare word share` | of this city's distinct **descriptive** lemmas, the fraction whose corpus document frequency is exactly 1 |
| `Self reference per 1k words` | case-insensitive count of the `City` string inside the `Description` × 1000 / `Word count` |
| `Comparisons` | split into sentences. Keep a sentence if it matches `COMPARISON_CUE` **and** contains a `GPE`/`LOC` entity whose lowercase text is in the gazetteer (cities + countries from `countries.py`, plus continents and regions) and is not the city's own name or country. Emit the whitespace-normalised sentence |
| `Comparison count` | number of such sentences |
| `Compared to` | the sorted, de-duplicated gazetteer places named in those sentences |
| `Nickname claims` | sentences not already counted as comparisons that match `NICKNAME_CUE` (`known as`/`nicknamed`/`dubbed`/`called` + optional quote + "the" + up to 70 characters). Trim the capture: drop the opening quote, cut at a closing quote, at `:` or `;`, at a comma **not** followed by "the", at a sentence break, or before a relative pronoun |

## Limitations

1. **Popular vs hidden does not separate on most measures.** Frequency metrics,
   per-word log-odds and vector distinctiveness were each tested on the balanced
   25/25 corpus; none reached significance.
2. **The `Category` label is hand-assigned.** We chose which 25 cities are big
   destinations and which 25 are hidden gems, so any finding stated against
   `Category` is partly measuring that choice. An earlier version of the dataset
   checked the labels against Wikipedia pageviews and found about one city in
   five on the wrong side of the median (Chicago, marked hidden, had 3.6M views a
   year); that measure has since been removed from the data.
3. **No external measure of how known a city is.** Without it, a claim about
   hidden gems against big destinations is a claim about our labels, and the
   site says so wherever the two groups are compared.
4. **Pooled and per-city rates disagree, and per-city is the honest one.**
   Pooled rates (total hits / total characters) over-weight long descriptions;
   imperatives looked like a split when pooled but are level per-city.
5. **Distinctiveness largely measures length.** It correlates −0.76 with
   description length, and vocabulary richness −0.72: a short text has fewer
   words available to overlap with anyone. Do not put either on an axis without
   controlling for length. `Rare word share` is the more robust choice.
6. **Website furniture** (`tab`, `panel`, `image`) survived scraping in some rows
   and is filtered by `NAV_WORDS`, which is unlikely to be exhaustive.
7. **spaCy tags inconsistently**: "Best Things" is `JJ` while "Best things" is
   `JJS`, so one word can land in both `Adjectives` and `Superlatives` from
   different occurrences.
8. **Lexicons are hand-built** and therefore choices, not measurements. They are
   fully auditable in `vocabulary.csv`.
9. **Self reference misses renamed cities**: Mecca scores 0.00 because its site
   writes "Makkah". The column matches the spelling in the `City` column.
10. **Sustainability is thin** (7/50 cities) — use it as a flag, not a rate.
