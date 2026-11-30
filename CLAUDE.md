# City Marketing Language: project context

How 50 cities' official tourism sites describe themselves, and which cities sound alike.

## My question

- **Question:** What is each city trying to be known for, and which cities make
  that pitch in the same words — even when they are nowhere near each other?
- **Audience:** Prospective travellers comparing destinations. General-interest
  readers, moderate visualization literacy (maps, bars, scatter plots are fine;
  anything less common needs a label and a one-line introduction).
- **Measure:** Per-city theme rates (`theme: <Theme>`, mentions per 1,000 words)
  and the four twin/similarity measures. Rates, never raw counts — descriptions
  differ in length by ~17x.
- **Judging criteria:**
  1. A reader can name what a city over-indexes on, and find another city that
     sounds like it, without reading any prose.
  2. No view implies a precision the data does not support (see Claims below).

## Site structure

- `/` is **the main page and the only one under active design**: a scrollable
  flight that starts at the boarding pass. FROM is always Boston (printed, not
  a control); TO is the page's one dropdown at the gate, so a first-time reader
  makes exactly one choice. The destination gets a journey about how it
  compares to the other 49, in named parts (each opened by an interlude's
  `chapter` pill): its words (shared words, the two word boards, what is
  unique to it); **Its quirks** (`Postcards`: the word it leans on, the words
  no other site writes, the ground fact where it is most extreme); **Its
  labels** (what it talks about, how it sells); **On the ground** (`PitchPlace`,
  a slope chart of its talk rank against its ground rank per theme, then
  `GroundTwins`: three cards naming the closest of the other 49 on the place
  mix, the weather and size, none of it from the sites. A card per place count
  read as a dashboard, and the overall card already shows every count);
  then **Round trip**. **Rank the 50** comes last, after the round trip (or
  straight after the booking when there is none) and before the globe: it
  ranks on what is on the ground rather than on the site's words (the nine
  place counts, people, flyers per resident, altitude and this month's highs)
  and marks the reader's one or two cities. It is hover only, since a click
  that jumped to the comparison lost testers their place. The label key (`LabelKey`), the
  archetype scene ("Bali is The Sailor", `ArchetypeScene`) and the single-city
  "Who it sounds like" scene were cut from the single-city part to shorten it;
  the booking still suggests the city's twins as one-click picks. The label
  key and the twins came back in the round trip instead: `LabelKey` right
  after the personality cards (whose coined names it explains), and
  `PairTwins` (both cities' four twins on two rails) after the shared words. Only then does an arrival
  scene ("You've arrived in …", with the distance, weather, altitude and
  crowds the site never mentions) offer a second city, on two stacked passes
  leaving from that city: ROUND TRIP (in front) compares the two, adding a
  second leg below (personality cards, the label key, themes, on the ground,
  selling moves, shared words, who each sounds like);
  ONE WAY flies on and starts a fresh journey with the next city, its stamp
  and strip reading FROM the city just left. Do not reintroduce a second city at the gate: offering
  the comparison up front was found overwhelming. A stacked one-way /
  round-trip pair of passes was tried at the gate and moved to the arrival. Add new views slowly.
  The journey ends on Prototype B's globe ("Pick any two of the fifty",
  `GlobeExplorer`), in the light skin, where any two of the fifty can be
  compared; its two seats open on the reader's own cities. Then the data
  caveats, whose download link offers `city_descriptions.csv` (City, Country,
  Category, Site link, Description only). There is no repeat of the arrival's
  passes after the globe: it would be a third way to start a comparison.
- `/board`, `/prototype-a`, `/prototype-b` and `/story` are earlier drafts, still
  served at their URLs but no longer linked: there is no menu bar. Prototype B's
  dark skin predates the light-only rule and stays with the draft.

## Data pipeline

The Python pipeline that builds the dataset lives in `pipeline/` (scrape and
rank → word extraction → story analysis; `pipeline/README.md`). Its output,
`pipeline/3-story-analysis/city_master.csv`, is copied to `data/` and `static/`;
keep the three identical. The same goes for `pair_ranks.csv` and
`city_descriptions.csv`, the clean five-column table the download link offers. Its Python 3.12 environment (`pipeline/.venv`) and
caches are not committed; rebuild them from `pipeline/requirements.txt`.

## Stack

- SvelteKit (runs on Vite). Dev server: `npm run dev`, http://localhost:5173.
- Svelte 5 runes (`$state`, `$derived`, `$props`; never legacy `$:`).
- D3 for scales, axes, geo projection, and CSV loading. **Svelte renders the data
  marks with `{#each}`** — never `d3.select().append()` for marks. D3 axis and
  brush generators may use selections inside their own dedicated `<g>` elements.

## Conventions

- **No em dashes anywhere** in copy, comments or commit messages. Use a colon,
  a comma, parentheses or a full stop. (The ticket's `———` placeholder for a
  missing airport code is artwork, not punctuation, and stays.)
- One component per `.svelte` file in `src/lib/`; import with the `$lib` alias.
- `src/lib/data.js` owns all loading and derivation. Components receive plain
  arrays/objects through props and never load anything themselves.
- The dataset lives in `static/city_master.csv`; load it client-side with
  `d3.csv` through SvelteKit's `base` (see `asset()` in `data.js`). A bare
  leading-slash path breaks under the GitHub Pages sub-path.
- Every value loads as a string. Convert numeric columns on load.
- Multi-value cells are joined with ` | `. Split on `|` and trim.
- D3 margin convention. Label axes with units ("mentions per 1,000 words").

## Coordination rules

- Shared selection state lives in the route (`+page.svelte`), one owner per value.
  Components report interactions through callback props.
- **Linking = highlight.** Dim non-matches, remove nothing, aggregates unchanged.
- **Filtering = remove.** Non-matches leave the result views and aggregates
  recompute over the subset.
- Every filtered view reads the same `$derived` subset. Context views (the one
  being brushed/picked from) keep the full 50 cities so the selection can change.
- Every selection must be clearable.

## Encoding rules

- **Colour encodes city category and nothing else**: big destination
  `#1668e3` (Expedia blue), hidden gem `#c77a00` (amber). Validated for CVD
  and contrast — run the dataviz skill's `validate_palette.js` before changing
  either. Expedia's own yellow `#ffc94d` fails (1.49:1, lightness 0.863) and
  must not be used for data.
- **On the main page's globe, category is the marker's shape**: circle = big
  destination, diamond = hidden gem, as in Rank the 50. Each marker wears its
  city's ticket colour (`ticketPanel` in `data.js`, or the reader's
  `VOICE_TICKET`), the same colour as its pass in the deck, so a pass and its
  dot read as one city. That colour is identity only, with no legend; a thin
  white edge and soft dark halo keep every marker readable on sea and land.
  (Prototype B's dark globe keeps the older rule: hue fill, white ring for a
  big destination, near-black for a hidden gem.)
- **The reader's own cities are the one exception to "colour is category".**
  The boarding pass, the personality cards and the reader's two cities (their
  deck cards and comparison marks) wear `VOICE_TICKET` from `data.js`, chosen by
  personality. It is stationery, not an encoding: the personality is printed
  beside it, there is no legend, and the other 48 cards never use it. Every
  colour must keep white type at 4.5:1 or better.
  The ten ticket colours FAIL as a categorical palette (Bargain/Understated
  collapse under protanopia, Bargain/Good Citizen are near-identical even in
  full colour), so wherever two cities' ticket colours meet, identity must
  ride on something else too: position with names (theme duel), shape (the
  dumbbell's dot vs ring), or a name flag (Rank the 50).
- **In Prototype A each city carries its own hue** for its card wash and its
  value bar, with category moved to a translucent border round the card. Same
  device as the country tints: identity only, no legend, no meaning. Hues are
  assigned off alphabetical order so they never shift when the deck re-sorts.
  Rank the 50's dot strip on the main page keeps colour as category: a plain
  dot in blue or amber, and the reader's cities their ticket colour inside a
  ring in their category colour, flagged and named.
  The globe's deck draws each city as a small sideways boarding pass (`ticket`
  on CityCard), kept sparse: its code and name on a left panel in its ticket
  colour (the city's hue at low saturation, darkened until white type clears
  5:1), and on the stub its rank, its category as a circle or diamond, and its
  value with a bar. The last row is centred.
- **Country tints are basemap separation, not an encoding.** Golden-angle hues
  at fixed low saturation / high lightness, the way a political map gives
  neighbours different colours. There is no legend for them and nothing in the
  UI invites reading meaning into them. Never add one.
- Archetype (8 values) and theme (10 values) have too many levels for colour.
  They get **position, grouping, or text** — never an 8- or 10-hue ramp.
- Selection thickens the ring and adds an ink halo, never a new hue. Hover is
  opacity and scale.
- Legend present whenever two categories are on screen; direct-label where
  there is room. Identity is never carried by colour alone.
- **Light only. There is no dark mode.** The main page is pale sky `#eef3f9`
  (both category colours keep 3:1 on it); `#f7f1e8` tan stays the default token
  for the drafts.

## Data constraints (from data/METHODOLOGY.md — read it before adding a measure)

- 50 cities, 25 `popular` / 25 `hidden`, one row each. 154 columns: the
  pipeline's 136, then 18 "on the ground" columns.
- **`Category` is hand-assigned, and the dataset has no external measure of
  how known a city is** (the Wikipedia pageview and obscurity columns were
  removed). We still *show* Category because the project's question is framed
  around it, but any claim about "hidden gems vs big destinations" is a claim
  about our labels. Say so in the UI.
- **Similarity is cosine on descriptive TF-IDF and its corpus maximum is 0.169.**
  It is a *ranking*, not a percentage. Never render it as "95% similar" or as a
  percentage of anything. Show rank and the shared words instead.
- **`Distinctiveness` correlates −0.76 with description length** and
  `Vocabulary richness` −0.72. Do not put either on an axis. Use
  `Rare word share` when we need a distinctiveness-like measure.
- **Four twin definitions disagree on purpose** — `Sounds most like` (cosine
  TF-IDF), `Twin (vocabulary overlap)` (Jaccard), `Twin (theme profile)` and
  `Twin (personality profile)` (Euclidean, **lower is closer**). They agree for
  at most 8 of 50 cities. Never present one as "the" twin; show them together
  so the disagreement is visible.
- `pair_ranks.csv` (pipeline output, copied to `data/` and `static/`) holds every
  ordered pair's rank on those four measures (1 = closest of 49). Its rank-1
  rows reproduce the twin columns for all 50 cities; the round trip's "How close
  they are among the fifty" reads it. Ranks, never scores.
- **`Archetype` is not the most-mentioned theme.** It is the theme with the
  highest rate ÷ corpus-mean ratio, among themes clearing 9.0 mentions/1k words.
  The winner must also reach 1.5× its average (`ARCHETYPE_FLOOR`, matching
  `VOICE_FLOOR`); otherwise the city is **The All-Rounder** (7 of 50), with
  `Dominant theme` still naming the theme it leans on most.
  History, Nature and Food lead corpus-wide (13 cities each by raw rate), so raw
  counts would split nearly everyone between three labels.
- The page shows two personalities under kinder names than the CSV's
  (`SHOWN_AS` in `data.js`): The Braggart is **The Headliner** and The Cliche
  Machine is **The Postcard**. A tester read "The Braggart" as a verdict on the
  city. The measures are unchanged.
- **Word size means "how many of the fifty sites use it"** (the word flight)
  or "how often this one site uses it" (the word fingerprint), and each card
  says which. Nowhere does bigger mean rarer: shared words in the round trip
  are one size with a rarity bar.
- `Personality` is the rhetorical counterpart: how a city sells, from the tagged
  vocabulary rates: the move with the highest ratio to the fifty-city average,
  among moves at 3+ per 1,000 words (`VOICE_RATE_FLOOR`), if it reaches 1.5×
  (`VOICE_FLOOR`). 9 personalities + **The Understated** (12 of 50 cities). A single city's charts draw moves and
  themes as × the average from zero, never as signed z-scores. The round
  trip's two comparison charts draw mentions per 1,000 words from zero, with no
  average or 1.5× line: they compare two cities, they do not assign a label.
- `Annual tourists` and `Annual international tourists` are **empty for all 50
  rows**. Do not build a view on them.
- `UNESCO` is also inside `Authority borrowing`; `Surprise` is also inside
  `Defensive qualifiers` (the pipeline folds each child's patterns into its
  parent). **Never sum those columns together**: The Name-Dropper reads
  Authority borrowing alone and The Underdog Defensive qualifiers alone.
- `<Theme> count` counts repeats; `<Theme> words` lists distinct matches only.
  They are expected to differ.
- `Sustainability` appears for 7/50 cities — a flag, not a rate.
- Self-reference misses renamed cities (Mecca scores 0.00 because the site
  writes "Makkah").
- **The 18 "on the ground" columns are not from the sites** (population,
  airports, climate, elevation, and one Overture Maps/Wikidata count per
  theme). They come from `scripts/collect_ground.py`; see "On the ground" in
  METHODOLOGY.md. The counts support a **rank among the fifty, not a ratio**:
  map coverage varies by country. Architecture has no counterpart. Ghent and
  Mecca have no airport, so their passenger columns are empty (not zero), and
  Bali, Penang and Tasmania are regions counted whole.

## Definition of done

- `npm run dev` runs with no console errors, including during interaction.
- The main page has at least one link (highlight) and one filter (remove), and
  every selection can be cleared.
- Rates are labelled with units; the similarity caveat is visible in the UI, not
  just in this file.
