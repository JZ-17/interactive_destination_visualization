# Central message

## What the data answers, and what it does not

Of the nine questions, seven are answerable from the 50-city corpus. **Q7 (how
marketing compares to actual reviews) is not** — there is no review data in the
project, and adding it would mean a second scrape. **Q4 (do hidden gems market
themselves differently) answers "barely"**: tested four ways, the popular/hidden
split produces almost nothing. That is worth saying out loud rather than
quietly dropping.

## The three insights

### 1. Geography predicts almost nothing about how a city talks (Q8, Q1)

**28 of 50 cities — 56% — have their closest-sounding twin in a different world
region.** Seoul's is Belgrade. Tbilisi's is Malmö, on shared words *bath,
restaurant, square, century*. Taipei's is Marseille, on *sea, beach, port*.

The sharper version: the corpus contains **seven pairs of cities in the same
country, and not one is a mutual twin under the main method.** Sydney/Tasmania,
Rome/Bologna, Paris/Marseille, Berlin/Hamburg, and all three US pairs — every
one of them sounds more like somewhere foreign than like its neighbour.

*Draws as:* arcs across a globe. Long lines everywhere, and no short ones.

### 2. Cities sell the same handful of ideas, in the same handful of words (Q3, Q6)

`cultural` appears in 30 of 50 cities, `unique` in 26, `historic` in 25,
`vibrant` in 22. Superlatives collapse onto a few claims: **best** (27 uses),
**largest** (27), **oldest** (16). Two thirds of cities make some rank claim.

*Draws as:* a word-by-city grid, dense down a few columns and empty everywhere
else — the shared shelf made visible.

### 3. Fame flattens vocabulary; themes are where cities actually differ (Q2, Q5)

The better known a city is, the fewer words it uses that nobody else uses.
London's vocabulary is **3.6%** its own — the lowest in the corpus — against
Marrakech at 30.9%, Ohrid 30.6%, Brno 29.2%. Yet themes swing enormously:
Tasmania mentions nature **111 times per 1,000 words**, Bucharest history 56,
The Hague water 56, while **London mentions food exactly zero times** — the only
city in the corpus that never does.

*Draws as:* a scatter of fame against unique-word share, and a theme ranking
with the extremes labelled.

## The central message

> **Where a city is tells you almost nothing about how it sells itself — more
> than half of these cities have their closest-sounding match on another
> continent, and not one pair of same-country cities matched each other — so the
> place that feels like the city you love is probably nowhere near it.**

## Why this one

It is the finding the globe was built to carry. Prototype A's whole physical
argument is the arc, and the arc is only interesting if the lines are long — 56%
cross-region makes every one of them long. The seven same-country pairs are the
control group, and they fail cleanly, which turns a correlation into something a
reader can check: *look, Paris and Marseille aren't even close.*

It is also the only insight that pays off the thing the project claims to do for
travellers. Compare a city you know to one you don't, and find the unfamiliar
one that sounds like it — that only has a point if the answer is somewhere
surprising. If language tracked geography, the tool would just be a map.

The other two support it rather than competing. Insight 2 explains *why*
geography fails — cities are drawing from one shared vocabulary, so proximity
cannot leave a fingerprint. Insight 3 says where the real variation hides —
in themes, not in words, which is what the comparison panel underneath the globe
is for.

## Two notes on the build

**The popularity measure.** Wikipedia traffic is a proxy for fame, not for
visitors, and it is doing real work here. Three alternatives, in order of
effort: UNWTO or Euromonitor arrival counts (the honest answer, needs manual
entry for 50 cities); airport passenger volume (easy to source, skews toward
hubs); or drop the measure and use the data's own `Rare word share` as the axis,
which needs nothing new and is what Insight 3 already rests on.

**Q9 is a game, not a chart.** 49 of 50 cities have more than 5% of their
vocabulary to themselves, so "guess the city from its words" works as an
interaction. Marrakech, Ohrid and Brno are easy. London, at 3.6%, is nearly
impossible — which is the whole thesis in one card.
