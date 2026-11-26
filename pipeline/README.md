# CS171 final project — how cities sell themselves

Three stages, each in its own folder. Each stage's output is the next one's
input, and each can be re-run on its own.

```
1-scraping-and-ranking/   collect the data and decide which cities are hidden gems
2-word-extraction/        pull adjectives, superlatives and tagged vocabulary out of the text
3-story-analysis/         themes, fingerprints and similarity for the narrative
```

## Setup (once, from this folder)

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m spacy download en_core_web_sm
```

Python 3.12 specifically: the system default here is 3.14, which has no spaCy
wheels. Run every script through `.venv/bin/python`.

## Stage 1 — scraping and ranking

`1-scraping-and-ranking/`

| file | what it does |
| --- | --- |
| `hidden_gems.py` | ranks the cities a Reddit thread agrees on |
| `reddit_api.py` | read-only Reddit client (see the stage README on access) |
| `wikipedia.py` | pageview lookups, used only to rank hidden-gem candidates in this stage |
| `places.py` | city aliases, country/region filters, ambiguous-name rules |
| `site_scraper.py` | finds each city's official tourism site and scrapes its homepage |
| `countries.py` | city→country map and hand-pinned tourism site URLs |

```bash
cd 1-scraping-and-ranking
../.venv/bin/python hidden_gems.py --from-file thread1.json
../.venv/bin/python site_scraper.py --popular popular.txt --hidden hidden.txt
```

Reddit blocks scripted access, so threads are saved from a logged-in browser and
read with `--from-file`. `1-scraping-and-ranking/README.md` has the detail.
Stage 1's Wikipedia pageviews and scraped site text are cached under `.cache/`, so re-runs
are fast. Rankings are in `out/`, `out1/`, `out2/`; scraped site text is
`city_sites.csv`.

Note: `hidden.txt` is no longer present — regenerate it, or pass the city list
you want, before re-running `site_scraper.py`.

## Stage 2 — word extraction

`2-word-extraction/`

The corpus is `city_sites_input.csv` (50 cities, 25 popular / 25 hidden) —
replace that file to run the pipeline on new data.

`parser.py` reads a CSV with a `Description` column and adds adjectives,
adjective phrases, superlatives, noun modifiers, high-sentiment nouns, the most
common content word, and the three tagged vocabulary categories defined in
`vocab.py` (rank words, authority borrowing, defensive qualifiers).

```bash
cd 2-word-extraction
../.venv/bin/python parser.py --csv city_sites_input.csv --out city_sites_v2_analysis.csv
../.venv/bin/python parser.py --csv city_sites_input.csv --only Bangkok  # inspect one city
```

## Stage 3 — story analysis

`3-story-analysis/`

`story.py` works at the city level: theme mix and archetype, TF-IDF
fingerprints with and without proper nouns, distinctiveness against the corpus
average, nearest-twin similarity, cliché counts and signature words.

```bash
cd 3-story-analysis
../.venv/bin/python story.py                      # writes city_story_data.csv
../.venv/bin/python story.py --inspect Ghent,Sydney   # detail for named cities, writes nothing
```

It imports `vocab.py` from stage 2 and defaults to reading stage 2's
`city_sites_v2_analysis.csv`, so run stage 2 first.

### Into the site

This folder is `pipeline/` inside the visualization repo. The site reads
`3-story-analysis/city_master.csv` from two copies, so after a re-run copy it
over both (from the repo root):

```bash
cp pipeline/3-story-analysis/city_master.csv data/city_master.csv
cp pipeline/3-story-analysis/city_master.csv static/city_master.csv
cp pipeline/3-story-analysis/pair_ranks.csv data/pair_ranks.csv
cp pipeline/3-story-analysis/pair_ranks.csv static/pair_ranks.csv
```

`pair_ranks.csv` is every ordered pair's rank (1 = closest of 49) on the four
twin measures; each city's rank-1 rows are its twin columns in the master CSV.

The story stage no longer reads Wikipedia: the master CSV has no pageview or
obscurity columns. Some list columns (`Shared with twin`, `Shared distinctive
words`) can still come out in a different order on a re-run.

## Documentation

`METHODOLOGY.md` explains every column in both output CSVs, with worked
examples, and lists the known limitations.
