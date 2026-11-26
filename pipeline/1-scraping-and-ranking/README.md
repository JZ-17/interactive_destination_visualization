# Reddit hidden-gem city ranker

Scrapes a Reddit thread, pulls city names out of the comments, and ranks them by
how much the thread agrees on them.

## Setup

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m spacy download en_core_web_sm
```

## Credentials

Reddit has closed its anonymous `.json` endpoint. `www.reddit.com` returns 403 to
scripted requests whatever User-Agent you send, and `old.reddit.com` redirects to
a login wall. Reading a thread needs an OAuth token.

The scraper uses **application-only** auth: a client ID and secret, no account
password, and read-only access to public posts.

1. Go to <https://www.reddit.com/prefs/apps>
2. **create another app...** → type **script** → redirect uri `http://localhost:8080`
3. Copy the id (the short string under the app name) and the secret
4. Create a `.env` file next to the script:

```
REDDIT_CLIENT_ID=your_id_here
REDDIT_CLIENT_SECRET=your_secret_here
```

`.env` is gitignored. The script reads credentials from the environment first,
then from `.env`, and never logs them.

## Run

```bash
.venv/bin/python hidden_gems.py "https://www.reddit.com/r/travel/comments/.../hidden_gems/"
```

Options:

| flag | default | meaning |
| --- | --- | --- |
| `--alpha` | `0.4` | weight on breadth (how many different people named the city) |
| `--beta` | `0.3` | weight on endorsement (upvotes, log-damped) |
| `--gamma` | `0.3` | weight on obscurity (inverse Wikipedia popularity). `0` ranks on Reddit agreement alone |
| `--min-authors` | `2` | cities named by fewer distinct people are flagged single-source and left unranked |
| `--max-more` | `800` | how many "load more comments" stubs to expand (100 per request) |
| `--outdir` | `out` | where the CSV and JSON go |
| `--top` | `25` | rows printed to the terminal |
| `--from-file` | none | score saved thread `.json` file(s) instead of calling the API |
| `--include-post` | off | also score the submission's own text (its score is not comparable to comment scores) |
| `--keep-comparisons` | off | keep mentions where the city is a foil or a dismissal |
| `--no-pageviews` | off | skip the Wikipedia popularity lookup |

You can pass several thread URLs. Each thread is scored and normalised on its
own, then the per-thread scores are averaged. Raw upvote counts are not
comparable across threads, so pooling them would be meaningless.

## The formula

For each city `c`, over the set of comments `M(c)` that mention it:

```
B(c) = number of distinct authors who mentioned c
E(c) = sum over i in M(c) of log(1 + max(score_i, 0))

B_hat(c) = B(c) / max_c B(c)          breadth, normalised within the thread
E_hat(c) = E(c) / max_c E(c)          endorsement, normalised within the thread
O(c)     = clamp01( (log(10^7) - log(views_c)) / (log(10^7) - log(10^4)) )

Score(c) = 100 * ( alpha*B_hat(c) + beta*E_hat(c) + gamma*O(c) )
```

Defaults are `alpha=0.4` (breadth), `beta=0.3` (upvotes), `gamma=0.3`
(obscurity). Any positive triple works and is normalised, so
`--alpha 2 --beta 1 --gamma 1` is the same as `0.5 / 0.25 / 0.25`.
`--gamma 0` ranks on consensus alone.

Design choices:

- **Distinct authors, not raw mentions.** One keen person naming Tbilisi five
  times should not count as five people agreeing.
- **Log-damped upvotes.** Reddit scores are heavy-tailed. Without damping, a
  single +4000 comment outweighs thirty people quietly agreeing.
- **Downvoted comments floor at zero** (`max(score, 0)`). They add breadth but
  no endorsement.
- **Endorsement is summed, not averaged**, so breadth still compounds within it.
- **Max-normalisation for the two consensus terms**, so the least popular city
  is not forced to exactly zero. Breadth and endorsement are normalised *within
  a thread*, because upvote counts are not comparable between threads.
- **Obscurity uses fixed anchors** (10k and 10M annual pageviews), not the
  thread's own min and max. A relative scale would give the same city a
  different obscurity in each thread, and two rankings could not be compared.
- **Single-source cities are set apart, not ranked.** One person is not
  consensus. They stay in the CSV with a blank rank and `single_source=True`.
- **A city with no usable pageview lookup keeps its consensus-only score.**
  Dropping gamma and renormalising ranks it on breadth and endorsement alone, so
  missing data neither helps nor hurts it.

The CSV holds every component (`B`, `E`, both normalised terms, obscurity,
pageviews, mention count, raw upvotes), so you can audit the ranking and
re-weight it without scraping again.

### Obscurity, in detail

1. Resolve the city name to its Wikipedia article, following redirects
   (`Gdansk` -> `Gdansk` with diacritics, `Des Moines` -> `Des Moines, Iowa`).
2. Sum monthly pageviews over the last 12 complete months, English Wikipedia,
   all-access, all-agents.
3. Log-scale and map onto the fixed 10k-10M anchors above, clamped to 0-1.

**Disambiguation pages are refused.** A bare "Columbus" or "Portland" resolves
to a disambiguation page with a few thousand views. That would make a large city
look very obscure and, once gamma is in the ranking, push it up. These cities
get no obscurity value and fall back to consensus-only scoring, and the run
prints each one. To fix a case, add it to `ALIASES` in `places.py` with the full
title (e.g. `"columbus": "Columbus, Ohio"`).

## Output

- `out/ranked_cities.csv`: the ranking with all score components.
- `out/raw_mentions.json`: every city with its source comments, authors, scores
  and permalinks, so you can check what the extractor matched.

## How cities are identified

spaCy NER (`en_core_web_sm`), with two fixes found in testing:

1. **An `EntityRuler` runs before the statistical NER.** The small model misses
   many cities in short comments. It caught `"Tbilisi, Georgia is the real hidden
   gem"` but missed `"Seconding Tbilisi!"` and `"Porto. Just Porto."` The ruler
   matches the ~350 known city names in `places.py` every time, and the
   statistical model still catches cities the rules don't know.
2. **Case-sensitive matching for city names that are also English words.** Nice,
   Split, Bath, Reading, Hull, Mobile, York. `"that was a nice trip"` stays
   prose; `"nicer than Nice"` is a city.

`places.py` also filters out countries, continents, regions and US states (spaCy
tags all of these `GPE`). It maps aliases to one name, so CDMX, Mexico City and
Ciudad de Mexico score as one entry.

Comment text is cleaned before extraction. Code blocks, URLs and **quoted
lines** are removed, so quoting someone else's recommendation does not count as
your own mention.

### Tuning

Edit `places.py` once you see what a thread produces. Check `raw_mentions.json`
for anything extracted by mistake, then add it to `NON_CITY` (not a city),
`ALIASES` (a spelling variant), or `HARD_CITIES` (a city whose name is also a
common word).
