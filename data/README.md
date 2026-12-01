# Data

## Files

| File | Rows | What it is |
| --- | --- | --- |
| `city_descriptions.csv` | 50, one per city | The clean version: `City`, `Country`, `Category`, `Site link` and `Description` (the text we read from the site). This is what the site's download link offers. |
| `city_master.csv` | 50, one per city | Everything measured for each city: its site text, the words pulled from it, theme and sales-pitch rates, its labels and its closest matches, then 18 facts about the place itself. 154 columns. |
| `pair_ranks.csv` | 2,450, one per ordered pair | How close each city is to every other on the four "sounds like" measures |
| `COLUMNS.md` | | Every column in `city_master.csv`: what it is and how it is computed |
| `METHODOLOGY.md` | | How the data was collected and measured, with worked examples and known limitations |

The same three CSVs are in `static/` (what the site serves) and in
`pipeline/3-story-analysis/` (where the pipeline writes them). All three copies
are identical.

## Where it comes from

- **Text:** the homepage of each city's official tourism website, read in
  September 2026 by `pipeline/1-scraping-and-ranking/site_scraper.py`.
- **Cities:** 25 well-known destinations, picked from a list of the most-visited
  cities (`pipeline/1-scraping-and-ranking/popular.txt`), and 25 hidden gems,
  picked from cities that Reddit travel threads called underrated. Which group a
  city is in is our label.
- **Everything measured from the text** is computed by the pipeline in `pipeline/`.
- **The 18 facts about the place** (population, airports, elevation, climate
  and counts of places nearby) come from Wikidata, Wikipedia, Open-Meteo and
  Overture Maps, collected by `scripts/collect_ground.py`. The site shows them
  on the arrival screen and, as ranks among the fifty, in the "says vs. has"
  chart.
- **Map outlines** in `static/` are Natural Earth 1:110m country and land shapes
  from the `world-atlas` package.

## Reading `city_master.csv`

- A cell that holds a list separates its items with ` | `.
- A "per 1k words" column is a count divided by `Word count`, times 1,000.
  Sites differ in length by about 17 times, so compare rates, not counts.
- `Category` is `popular` or `hidden`.
- `Annual tourists` and `Annual international tourists` are empty.
- `UNESCO` matches are also counted in `Authority borrowing`, and `Surprise`
  matches in `Defensive qualifiers`. Don't add those pairs together.
- A word-list column such as `Food words` lists each word once. Its count
  column (`Food count`) counts every use.

## `pair_ranks.csv` fields

| Column | Meaning |
| --- | --- |
| `City` | The city doing the ranking |
| `Other` | One of the other 49 cities |
| `Same words` | Where `Other` ranks among `City`'s 49 by shared words (TF-IDF cosine similarity) |
| `Same distinctive words` | The same, by overlap of the two cities' distinctive words |
| `Same themes` | The same, by how similar their theme rates are |
| `Same sales pitch` | The same, by how similar their sales-pitch rates are |

Ranks run from 1 (closest) to 49. Tied cities share the better rank. A city's
rank for another can differ from that city's rank for it. The rank-1 rows match
the twin columns in `city_master.csv`.
