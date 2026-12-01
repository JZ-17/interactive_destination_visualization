# Data pipeline

The Python that builds the dataset. It runs in three stages, and each stage
reads the previous one's output.

```
1-scraping-and-ranking/   choose the cities and scrape each tourism site
2-word-extraction/        pull describing words and tagged vocabulary out of the text
3-story-analysis/         themes, labels, signature words and similarity
```

## Setup

From this folder, once:

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m spacy download en_core_web_sm
```

Use Python 3.12: spaCy has no wheels for newer versions yet. Run every script
with `.venv/bin/python`.

## Stage 1: choose the cities and scrape the sites

`1-scraping-and-ranking/`

| File | What it does |
| --- | --- |
| `hidden_gems.py` | Ranks the cities a Reddit thread recommends, by how many people name them, their upvotes and how little-known they are |
| `reddit_api.py` | Read-only Reddit client |
| `wikipedia.py` | Wikipedia pageview lookups, used only for the hidden-gem ranking above |
| `places.py` | City aliases, country and region filters, rules for ambiguous names |
| `site_scraper.py` | Finds each city's official tourism site and scrapes its homepage |
| `countries.py` | City-to-country map and hand-checked tourism site URLs |

```bash
cd 1-scraping-and-ranking
../.venv/bin/python hidden_gems.py --from-file thread1.json
../.venv/bin/python site_scraper.py --popular popular.txt --hidden hidden.txt
```

Reddit blocks scripted access, so threads are saved from a browser and read
with `--from-file`. `hidden.txt` is not in the repo: pass a file with one
hidden-gem city per line. Pageviews and scraped pages are cached in `.cache/`.
The scraped text goes to `city_sites.csv`. `1-scraping-and-ranking/README.md`
has more detail.

## Stage 2: word extraction

`2-word-extraction/`

`parser.py` reads a CSV with a `Description` column. For each city it adds
adjectives, superlatives, noun modifiers, charged nouns, the most common words,
and counts and rates for every vocabulary category in `vocab.py` (rank words,
authority borrowing, UNESCO, urgency, second person and so on).

```bash
cd 2-word-extraction
../.venv/bin/python parser.py --csv city_sites_input.csv --out city_sites_v2_analysis.csv
../.venv/bin/python parser.py --csv city_sites_input.csv --only Bangkok   # one city, prints only
```

`export_vocab.py` writes every word list to `vocabulary.csv`, so the categories
can be checked by hand.

## Stage 3: story analysis

`3-story-analysis/`

`story.py` reads stage 2's output and works out each city's theme rates,
archetype, sales pitch, signature word, distinctive words and closest matches.

```bash
cd 3-story-analysis
../.venv/bin/python story.py                           # writes the four CSVs below
../.venv/bin/python story.py --inspect Ghent,Sydney    # prints detail, writes nothing
```

It writes:

- `city_master.csv`: every input column plus every computed one, one row per city
- `city_descriptions.csv`: just `City`, `Country`, `Category`, `Site link` and `Description`, for the site's download link
- `pair_ranks.csv`: each city's rank for every other city on the four similarity measures
- `city_story_data.csv`: a shorter summary table

## Into the site

The repo keeps two more copies of the outputs, in `data/` and `static/`. After
a re-run, from the repo root:

```bash
cp pipeline/3-story-analysis/city_master.csv data/city_master.csv
cp pipeline/3-story-analysis/city_master.csv static/city_master.csv
cp pipeline/3-story-analysis/pair_ranks.csv data/pair_ranks.csv
cp pipeline/3-story-analysis/pair_ranks.csv static/pair_ranks.csv
cp pipeline/3-story-analysis/city_descriptions.csv data/city_descriptions.csv
cp pipeline/3-story-analysis/city_descriptions.csv static/city_descriptions.csv
```

The pipeline writes `city_master.csv` without the 18 "On the ground" columns,
so add them back from the repo root (needs `pip install duckdb`; responses are
cached in `.ground-cache/`):

```bash
python3 scripts/collect_ground.py
```

Then regenerate the column reference with `python make_columns.py` and copy
`COLUMNS.md` to `data/`. `make_columns.py` does not know the 18 ground
columns, so keep their rows at the end of `COLUMNS.md` by hand.

A re-run can list the words in `Shared with twin` and `Shared distinctive
words` in a different order. The words themselves don't change.

## Documentation

- `METHODOLOGY.md`: how each measure works, with examples and limitations
- `COLUMNS.md`: every column in `city_master.csv`
