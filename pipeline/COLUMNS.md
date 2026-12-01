# Column reference: all 154 columns in CSV order

`3-story-analysis/city_master.csv`. Within each family (word types, vocabulary categories, themes)
every extraction comes first, then every count, then every rate. See
METHODOLOGY.md for reasoning and limitations.

Regenerate with `python make_columns.py` after any pipeline change. Columns
137–154 are not the pipeline's: `scripts/collect_ground.py` in this repository
appends them, and they are listed by hand at the end.

## Identity

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 1 | `City` | City name | From the input CSV, unmodified. |
| 2 | `Country` | Country | From the input CSV, unmodified. |
| 3 | `Category` | popular or hidden | Hand-assigned in the input, so a gap between the two groups may come from how they were labelled. |

## Raw input

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 4 | `Site link` | Official tourism site scraped | From the input CSV. |
| 5 | `Annual tourists` | Visitor count | From the input CSV (currently empty). |
| 6 | `Annual international tourists` | International visitor count | From the input CSV (currently empty). |
| 7 | `Specific attractions?` | Input annotation | From the input CSV, passed through untouched. |
| 8 | `Word count` | Alphabetic tokens in Description | spaCy tokens where is_alpha is true. Denominator for every "per 1k words" column. |
| 9 | `Description` | Scraped homepage text | Source column for everything else. |

## Word types: extractions

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 10 | `Adjectives` | Every adjective, in order | Tokens tagged ADJ, plus VERB/AUX with dep amod ("chilling places"). ~25 quantifiers excluded. Duplicates kept. |
| 11 | `Adjective phrases` | Each adjective plus what it modifies | Attributive: span from adjective through its head noun. Predicative: adjective plus up to 2 following tokens. |
| 12 | `Superlatives` | Superlative forms only | Tokens tagged JJS or RBS. "most beautiful" merges to one entry. "most of them" excluded as a quantifier. |
| 13 | `Superlative phrases` | Each superlative plus what it modifies | As adjective phrases, but follows adverb→adjective→noun chains. |
| 14 | `Noun modifiers` | Nouns used adjectivally ("luxury level") | NOUN with dep compound, lowercase, noun head. Separate column because the class also catches "bus station". |
| 15 | `Noun modifier phrases` | Each modifier plus its noun | As adjective phrases. |
| 16 | `High sentiment nouns` | Emotionally charged nouns | NOUN tokens (never PROPN) in VADER ≥1.5 plus a curated travel list, minus an idiom blocklist. |

## Word types: most common

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 17 | `Most common adjective` | Most repeated adjective | Lowercase the entries, count, take the highest. |
| 18 | `Most common adjective count` | Its count | Frequency of that word. |
| 19 | `Most common superlative` | Most repeated superlative | Lowercase the entries, count, take the highest. |
| 20 | `Most common superlative count` | Its count | Frequency of that word. |
| 21 | `Most common noun modifier` | Most repeated noun modifier | Lowercase the entries, count, take the highest. |
| 22 | `Most common noun modifier count` | Its count | Frequency of that word. |
| 23 | `Most common sentiment noun` | Most repeated sentiment noun | Lowercase the entries, count, take the highest. |
| 24 | `Most common sentiment noun count` | Its count | Frequency of that word. |
| 25 | `Most common word` | Most repeated content word | Lemma counts over NOUN/PROPN/VERB/ADJ, minus stopwords, generic words and the city's own name. |
| 26 | `Most common word count` | Its count | Frequency of that lemma. |

## Word types: counts

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 27 | `Adjective count` | Number of adjectives | Length of the Adjectives list. |
| 28 | `Superlative count` | Number of superlatives | Length of the Superlatives list. |
| 29 | `Noun modifier count` | Number of noun modifiers | Length of the Noun modifiers list. |
| 30 | `High sentiment noun count` | Number of them | Length of that list. |

## Word types: rates

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 31 | `Adjectives per 1k words` | Adjective rate | count × 1000 / Word count. |
| 32 | `Superlatives per 1k words` | Superlative rate | count × 1000 / Word count. |
| 33 | `Noun modifiers per 1k words` | Noun modifier rate | count × 1000 / Word count. |
| 34 | `High sentiment noun per 1k words` | High-sentiment noun rate | count × 1000 / Word count. |

## Vocabulary categories: extractions

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 35 | `Rank words` | Claims of position in an ordering | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 36 | `Numeric scale` | Quantified boasting ("over 300 museums") | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 37 | `Authority borrowing` | Outside institutions vouching for the city | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 38 | `UNESCO` | World Heritage and related designations | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 39 | `Urgency` | Scarcity and deadline pressure | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 40 | `Imperatives` | Sentence-initial commands | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 41 | `Second person` | Direct address to the reader | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 42 | `Sensory` | Appeals to taste, smell, sound, touch, sight | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 43 | `Defensive qualifiers` | Language pre-empting a low opinion | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 44 | `Surprise` | Conceding the reader expected less | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 45 | `Price and value` | Cost framing | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 46 | `Sustainability` | Green credentials | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 47 | `Inclusivity` | Who the city says it is for | Regex alternation over the raw text, case-insensitive, longest pattern first. |
| 48 | `Cliches used` | Which of 12 tracked clichés appear | Regex group match; labels of groups that hit. |

## Vocabulary categories: counts

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 49 | `Rank words count` | Number of rank words matches | Length of that list. |
| 50 | `Numeric scale count` | Number of numeric scale matches | Length of that list. |
| 51 | `Authority borrowing count` | Number of authority borrowing matches | Length of that list. |
| 52 | `UNESCO count` | Number of unesco matches | Length of that list. |
| 53 | `Urgency count` | Number of urgency matches | Length of that list. |
| 54 | `Imperatives count` | Number of imperatives matches | Length of that list. |
| 55 | `Second person count` | Number of second person matches | Length of that list. |
| 56 | `Sensory count` | Number of sensory matches | Length of that list. |
| 57 | `Defensive qualifiers count` | Number of defensive qualifiers matches | Length of that list. |
| 58 | `Surprise count` | Number of surprise matches | Length of that list. |
| 59 | `Price and value count` | Number of price and value matches | Length of that list. |
| 60 | `Sustainability count` | Number of sustainability matches | Length of that list. |
| 61 | `Inclusivity count` | Number of inclusivity matches | Length of that list. |
| 62 | `Cliche count` | How many distinct clichés (0–12) | Number of groups that hit, not total uses. |

## Vocabulary categories: rates

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 63 | `Rank words per 1k words` | Rank words rate | count × 1000 / Word count. |
| 64 | `Numeric scale per 1k words` | Numeric scale rate | count × 1000 / Word count. |
| 65 | `Authority borrowing per 1k words` | Authority borrowing rate | count × 1000 / Word count. |
| 66 | `UNESCO per 1k words` | UNESCO rate | count × 1000 / Word count. |
| 67 | `Urgency per 1k words` | Urgency rate | count × 1000 / Word count. |
| 68 | `Imperatives per 1k words` | Imperatives rate | count × 1000 / Word count. |
| 69 | `Second person per 1k words` | Second person rate | count × 1000 / Word count. |
| 70 | `Sensory per 1k words` | Sensory rate | count × 1000 / Word count. |
| 71 | `Defensive qualifiers per 1k words` | Defensive qualifiers rate | count × 1000 / Word count. |
| 72 | `Surprise per 1k words` | Surprise rate | count × 1000 / Word count. |
| 73 | `Price and value per 1k words` | Price and value rate | count × 1000 / Word count. |
| 74 | `Sustainability per 1k words` | Sustainability rate | count × 1000 / Word count. |
| 75 | `Inclusivity per 1k words` | Inclusivity rate | count × 1000 / Word count. |
| 76 | `Cliches per 1k words` | Cliché rate | Total matches across all groups × 1000 / Word count. |

## Personality

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 77 | `Personality` | The rhetorical move it over-uses | Z-score each vocabulary rate, average within each of 9 dimensions, take the highest. Below 0.5 sd → The Understated. |
| 78 | `Personality strength` | That z-score | Standard deviations above the corpus mean. |

## Themes: extractions

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 79 | `Food words` | Food keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |
| 80 | `History words` | History keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |
| 81 | `Art & Culture words` | Art & Culture keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |
| 82 | `Nature words` | Nature keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |
| 83 | `Beach & Water words` | Beach & Water keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |
| 84 | `Nightlife words` | Nightlife keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |
| 85 | `Shopping words` | Shopping keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |
| 86 | `Architecture words` | Architecture keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |
| 87 | `Modern & Business words` | Modern & Business keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |
| 88 | `Family words` | Family keywords that matched | Every match of the theme lexicon, de-duplicated, first-seen order. |

## Themes: counts

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 89 | `Food count` | Total Food keyword matches | Counts repeats, unlike the words column. |
| 90 | `History count` | Total History keyword matches | Counts repeats, unlike the words column. |
| 91 | `Art & Culture count` | Total Art & Culture keyword matches | Counts repeats, unlike the words column. |
| 92 | `Nature count` | Total Nature keyword matches | Counts repeats, unlike the words column. |
| 93 | `Beach & Water count` | Total Beach & Water keyword matches | Counts repeats, unlike the words column. |
| 94 | `Nightlife count` | Total Nightlife keyword matches | Counts repeats, unlike the words column. |
| 95 | `Shopping count` | Total Shopping keyword matches | Counts repeats, unlike the words column. |
| 96 | `Architecture count` | Total Architecture keyword matches | Counts repeats, unlike the words column. |
| 97 | `Modern & Business count` | Total Modern & Business keyword matches | Counts repeats, unlike the words column. |
| 98 | `Family count` | Total Family keyword matches | Counts repeats, unlike the words column. |

## Themes: rates

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 99 | `theme: Food` | Food mentions per 1k words | All matches × 1000 / Word count. |
| 100 | `theme: History` | History mentions per 1k words | All matches × 1000 / Word count. |
| 101 | `theme: Art & Culture` | Art & Culture mentions per 1k words | All matches × 1000 / Word count. |
| 102 | `theme: Nature` | Nature mentions per 1k words | All matches × 1000 / Word count. |
| 103 | `theme: Beach & Water` | Beach & Water mentions per 1k words | All matches × 1000 / Word count. |
| 104 | `theme: Nightlife` | Nightlife mentions per 1k words | All matches × 1000 / Word count. |
| 105 | `theme: Shopping` | Shopping mentions per 1k words | All matches × 1000 / Word count. |
| 106 | `theme: Architecture` | Architecture mentions per 1k words | All matches × 1000 / Word count. |
| 107 | `theme: Modern & Business` | Modern & Business mentions per 1k words | All matches × 1000 / Word count. |
| 108 | `theme: Family` | Family mentions per 1k words | All matches × 1000 / Word count. |

## Theme summary

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 109 | `Theme focus` | Specialist (1.0) vs generalist (0.1) | Herfindahl index: square each theme's share of the total, sum them. |
| 110 | `Archetype` | What the city talks about | Fixed label mapped from Dominant theme. |
| 111 | `Dominant theme` | The theme behind the archetype | Highest rate÷corpus-mean ratio among themes scoring ≥9.0 per 1k words. |
| 112 | `Theme over-index` | How far above corpus average | That winning ratio. Below 1.0 means under-average even on its best theme. |

## Comparisons

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 113 | `Comparisons` | Sentences measuring the city against a named rival | Needs a strong comparative cue AND a gazetteer place that is not itself. |
| 114 | `Comparison count` | How many | Number of such sentences. |
| 115 | `Comparisons per 1k words` | Comparison rate | count × 1000 / Word count. |
| 116 | `Compared to` | The rivals named | Gazetteer places from those sentences, de-duplicated. |
| 117 | `Nickname claims` | Borrowed identities ("the Silicon Valley of the East") | "known as/nicknamed/dubbed" + "the" + up to 70 chars, then trimmed. |

## Similarity and distinctiveness

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 118 | `Distinctiveness` | How unlike the average pitch | 1 − cosine(city, corpus centroid) on descriptive vectors. Correlates −0.73 with length. |
| 119 | `Sounds most like` | Twin, method 1: same words (weighted) | Highest cosine similarity among the other 49 descriptive TF-IDF vectors. |
| 120 | `Similarity to twin` | That cosine value | Corpus maximum is 0.169, so treat it as a ranking, not a strength. |
| 121 | `Shared with twin` | Words driving that pairing | In both vectors, ranked by the product of the two TF-IDF weights, top 10. |
| 122 | `Twin region` | The twin's world region | Country looked up in the REGION map. |
| 123 | `Cross-region twin` | yes/no | Whether the two regions differ. |
| 124 | `Fingerprint words` | Top distinctive words, names included | TF-IDF top 8. Mostly proper nouns, so trivially unique. |
| 125 | `Descriptive fingerprint` | Top distinctive words, names stripped | Same with PROPN excluded and IDF recomputed. This is the similarity vector. |
| 126 | `Twin (vocabulary overlap)` | Twin, method 2: same distinctive words | Jaccard on each city's top-50 TF-IDF words: |A∩B| / |A∪B|, highest wins. |
| 127 | `Vocabulary overlap score` | That Jaccard value | Unweighted set overlap. |
| 128 | `Shared distinctive words` | The overlapping top-50 words | Intersection of the two sets, ordered by the product of TF-IDF weights, top 12. |
| 129 | `Twin (theme profile)` | Twin, method 3: same subjects | Smallest Euclidean distance on the 10 z-scored theme rates. |
| 130 | `Theme profile distance` | That distance | In standard deviations. Lower is closer. |
| 131 | `Twin (personality profile)` | Twin, method 4: same rhetorical style | Smallest Euclidean distance on the 9 z-scored personality dimensions. |
| 132 | `Personality profile distance` | That distance | In standard deviations. Lower is closer. |
| 133 | `Signature word` | The word it repeats most that few other sites use | Noun or adjective with the most uses (≥2) among words on ≤3 other sites, praise words excluded; ties to fewer sites, then first in the text; else the repeated word on the fewest other sites. |
| 134 | `Vocabulary richness` | Distinct ÷ total lemmas | Type-token ratio. Length-sensitive (−0.72). |
| 135 | `Rare word share` | Share of words no other city uses | Distinct descriptive lemmas with document frequency 1, ÷ distinct lemmas. |
| 136 | `Self reference per 1k words` | How often it names itself | Case-insensitive count of the City string × 1000 / Word count. |

## On the ground (not from the sites)

See METHODOLOGY.md, "On the ground". The counts support a rank among the fifty, not a ratio.

| # | Column | What it is | How it is computed |
| --- | --- | --- | --- |
| 137 | `Population` | Residents | Wikidata P1082 on the city's Wikipedia item; preferred rank, else latest. City proper. Bali, Penang, Tasmania: the whole region. |
| 138 | `Population year` | Year of that figure | The statement's point in time. |
| 139 | `Airports` | IATA codes counted | Hand list in the script. Empty for Ghent and Mecca (no airport of their own). |
| 140 | `Air passengers` | Passengers a year, all those airports | Sum of each airport's English Wikipedia infobox figure. Empty, not zero, without an airport. |
| 141 | `Air passengers year` | Year(s) of those figures | Mostly 2024–2025; a few infoboxes date from 2017–2019. |
| 142 | `Air passengers per resident` | How busy with flights for its size | Air passengers ÷ Population. Counts residents and transfers too; a stand-in for the empty Annual tourists. |
| 143 | `Elevation (m)` | Height of the centre | Open-Meteo elevation API (Copernicus DEM, 90 m). |
| 144 | `Average high by month (°C)` | 12 values, Jan–Dec | Mean daily maximum 2 m temperature, 1991–2020, Open-Meteo archive (ERA5). |
| 145 | `Average low by month (°C)` | 12 values, Jan–Dec | Mean daily minimum, same source. |
| 146 | `Restaurants and cafes within 10 km` | Food on the ground | Overture Maps places of the eatery categories within 10 km. |
| 147 | `Bars and clubs within 10 km` | Nightlife on the ground | Overture Maps bar, club, lounge and music-venue categories within 10 km. |
| 148 | `Museums, galleries and theatres within 10 km` | Art & Culture on the ground | Overture Maps museum, gallery, theatre and cultural-centre categories within 10 km. |
| 149 | `Shops within 10 km` | Shopping on the ground | Overture Maps shops a visitor browses (not hardware, car parts or groceries) within 10 km. |
| 150 | `Buildings 150 m+ within 10 km` | Modern & Business on the ground | Wikidata buildings with a normalised height ≥ 150 m within 10 km. Patchy outside Europe and North America. |
| 151 | `UNESCO World Heritage Sites within 50 km` | History on the ground | Wikidata items with a World Heritage ID within 50 km, folded to one per inscription. |
| 152 | `Parks, peaks, lakes and trails within 50 km` | Nature on the ground | Overture Maps park, reserve, forest, mountain, lake, waterfall, hot-spring and trail categories within 50 km. |
| 153 | `Beaches within 50 km` | Beach & Water on the ground | Overture Maps beach category within 50 km. |
| 154 | `Zoos, aquariums and amusement parks within 50 km` | Family on the ground | Overture Maps zoo, aquarium, amusement and science-attraction categories within 50 km. |
