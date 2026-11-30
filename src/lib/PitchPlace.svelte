<script>
  /**
   * Pitch against place: a slope chart with one line per theme. The left end
   * is where the city ranks among the fifty for talking about the theme, the
   * right end where it ranks for how much of what is round it is that thing
   * (see pitchVsPlace in data.js). A line that climbs is an undersell: more is
   * there than the site lets on.
   *
   * Rank 1 sits at the top of both axes. A theme the site never names, or a
   * place with none of the thing counted, drops to a shelf below rank 50, so a
   * tie at zero never passes for a standing.
   *
   *   hover a line  --LINK-->  that theme lit, the rest dimmed, both ranks read out
   *
   * The two widest gaps wear the reader's ticket colour; the rest are ink at
   * low contrast. No colour carries meaning on its own: the headline and the
   * labels name the themes.
   */
  import { pitchVsPlace } from './data.js';

  let { cities = [], city, ticket = 'var(--text-primary)' } = $props();

  let rows = $derived(pitchVsPlace(cities, city));
  let width = $state(760);
  let hovered = $state(null);

  const H = 430;
  const top = 40;
  const bottom = 352; // rank 50
  const shelf = 398;  // never mentioned / none there
  const yOf = (rank) => (rank == null ? shelf : top + ((rank - 1) / 49) * (bottom - top));

  // On a phone the left side keeps only its ranks and the right side names the
  // theme, so the plot between them keeps some width.
  let narrow = $derived(width < 640);
  let x0 = $derived(narrow ? 44 : 204);
  let x1 = $derived(width - (narrow ? 132 : 204));

  /** The two widest gaps either way, drawn in the ticket colour. */
  let loud = $derived(
    new Set(
      [...rows]
        .filter((r) => Math.abs(r.gap) >= 8)
        .sort((a, b) => Math.abs(b.gap) - Math.abs(a.gap))
        .slice(0, 2)
        .map((r) => r.theme)
    )
  );

  /** Spread one side's labels so none overlap: sorted by y, pushed apart. */
  function spread(key) {
    const items = rows.map((r) => ({ theme: r.theme, y: yOf(r[key]) })).sort((a, b) => a.y - b.y);
    const gap = 16;
    for (let i = 1; i < items.length; i++) items[i].y = Math.max(items[i].y, items[i - 1].y + gap);
    const over = items.length ? items[items.length - 1].y - (H - 6) : 0;
    if (over > 0) {
      items[items.length - 1].y -= over;
      for (let i = items.length - 2; i >= 0; i--) items[i].y = Math.min(items[i].y, items[i + 1].y - gap);
    }
    return new Map(items.map((d) => [d.theme, d.y]));
  }
  let leftY = $derived(spread('talkRank'));
  let rightY = $derived(spread('placeRank'));

  const rk = (r) => (r == null ? '–' : `#${r}`);
  const lower = (t) => t.replace('&', 'and').toLowerCase();

  // A headline needs a real strength on one side: being #37 for zoos is not
  // an undersell just because the site never mentions family.
  let under = $derived([...rows].filter((r) => r.placeRank != null && r.placeRank <= 20).sort((a, b) => b.gap - a.gap)[0]);
  let over = $derived([...rows].filter((r) => r.talkRank != null && r.talkRank <= 20).sort((a, b) => a.gap - b.gap)[0]);
  let sells = $derived(under && under.gap >= 10);
  let talks = $derived(over && over.gap <= -10);
</script>

<section class="pp">
  <h2>What {city.city} says, and what is there</h2>
  <p class="lede">
    {#if sells}
      For its size, {city.city} is #{under.placeRank} of the fifty for {under.what},
      {#if under.talkRank == null}yet its site never mentions {lower(under.theme)}.{:else}yet only #{under.talkRank} for talking about {lower(under.theme)}.{/if}
    {/if}
    {#if talks}
      {#if over.placeRank == null}
        It talks up {lower(over.theme)} (#{over.talkRank} of 50), though there are no {over.what} within {over.within} km.
      {:else}
        It talks up {lower(over.theme)} (#{over.talkRank} of 50) more than its {over.what} back it up (#{over.placeRank}).
      {/if}
    {/if}
    {#if !sells && !talks}
      {city.city}’s site talks about roughly what is there: no theme ranks more than ten places apart.
    {/if}
  </p>

  <div class="card">
    <h3 class="card-title">Pitch against place, theme by theme</h3>
    <p class="card-hint">
      A slope chart: each line is one theme. On the left, where {city.city} ranks among the 50 for <em>talking</em> about it.
      On the right, where it ranks for how much of that thing is on the ground, against what else is there (so a big
      city does not top every row). A line that climbs means more on the ground than the site lets on; a line that
      falls, a site that promises more than is there.
    </p>

    <div class="chart" bind:clientWidth={width}>
      <svg viewBox="0 0 {width} {H}" role="img" aria-label="Slope chart of {city.city}'s rank for talking about each theme against its rank for that theme on the ground">
        <g class="axis">
          <text class="head" x={narrow ? 0 : x0} y="14" text-anchor={narrow ? 'start' : 'middle'}>{narrow ? 'Site' : 'On its site'}</text>
          <text class="head" x={narrow ? width : x1} y="14" text-anchor={narrow ? 'end' : 'middle'}>{narrow ? 'Ground, for its size' : 'On the ground, for its size'}</text>
          <line class="guide" x1={x0} x2={x1} y1={top} y2={top} />
          <line class="guide" x1={x0} x2={x1} y1={bottom} y2={bottom} />
          {#each [x0, x1] as x (x)}
            <line x1={x} x2={x} y1={top} y2={bottom} />
            <line class="shelf" x1={x - 6} x2={x + 6} y1={shelf} y2={shelf} />
          {/each}
          <text class="tick" x={x0 + 8} y={top - 6}>#1 of 50</text>
          {#if !narrow}<text class="tick" x={x1 - 8} y={top - 6} text-anchor="end">#1 of 50</text>{/if}
          <text class="tick" x={x0 + 8} y={bottom + 14}>#50</text>
          {#if !narrow}<text class="tick" x={x1 - 8} y={bottom + 14} text-anchor="end">#50</text>{/if}
          <text class="tick" x={x0 + 8} y={shelf + 16}>{narrow ? 'none' : 'never mentioned'}</text>
          {#if !narrow}<text class="tick" x={x1 - 8} y={shelf + 16} text-anchor="end">none there</text>{/if}
        </g>

        {#each rows as r (r.theme)}
          {@const lit = hovered ? hovered === r.theme : loud.has(r.theme)}
          <g
            class="theme"
            class:lit
            class:dim={hovered && hovered !== r.theme}
            role="presentation"
            style="--c:{lit ? ticket : '#9aa1b5'}"
            onmouseenter={() => (hovered = r.theme)}
            onmouseleave={() => (hovered = null)}
          >
            <line class="hit" x1={x0} y1={yOf(r.talkRank)} x2={x1} y2={yOf(r.placeRank)} />
            <line class="slope" x1={x0} y1={yOf(r.talkRank)} x2={x1} y2={yOf(r.placeRank)} />
            <circle cx={x0} cy={yOf(r.talkRank)} r="4.5" />
            <circle cx={x1} cy={yOf(r.placeRank)} r="4.5" />
            <text class="lab" x={x0 - 12} y={leftY.get(r.theme) + 4} text-anchor="end">
              {#if !narrow}{r.theme}{/if}<tspan class="rk" dx={narrow ? 0 : 6}>{rk(r.talkRank)}</tspan>
            </text>
            <text class="lab" x={x1 + 12} y={rightY.get(r.theme) + 4}>
              <tspan class="rk">{rk(r.placeRank)}</tspan><tspan dx="6">{narrow ? r.theme : r.place}</tspan>
            </text>
          </g>
        {/each}
      </svg>
    </div>

    <p class="readout" class:muted={!hovered} aria-live="polite">
      {#if hovered}
        {@const r = rows.find((d) => d.theme === hovered)}
        <strong>{r.theme}.</strong>
        {r.talkRank ? `On its site, #${r.talkRank} of 50: ${r.rate.toFixed(1)} mentions per 1,000 words.` : 'Its site never mentions it.'}
        {r.placeRank ? `On the ground, #${r.placeRank} of 50 for its size: ${r.count.toLocaleString('en-US')} ${r.what} within ${r.within} km.` : `No ${r.what} within ${r.within} km.`}
      {:else}
        Hover a line to read both ranks.
      {/if}
    </p>

    <p class="caveat">
      Both sides are ranks among the 50. Places come from open maps (Overture Maps and Wikidata), which cover some
      countries more thoroughly than others, so a gap of a few places means little and a gap of twenty is worth a look.
      Architecture has no count of its own, so it is left out.
    </p>
  </div>
</section>

<style>
  .pp { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .lede { margin-top: 8px; max-width: 64ch; font-size: 1rem; line-height: 1.5; color: var(--text-secondary); }
  .card { margin-top: 24px; padding: var(--card-pad); border-radius: var(--card-radius); background: #fff; box-shadow: var(--card-shadow); }
  .chart { margin-top: 18px; }
  svg { display: block; width: 100%; height: auto; overflow: visible; }
  .axis line { stroke: #c9cfdc; stroke-width: 1.2; }
  .axis .guide { stroke: #e6e9f0; stroke-dasharray: 3 4; }
  .axis .shelf { stroke: #9aa1b5; }
  .head { font-family: var(--display); font-size: 13px; letter-spacing: 0.06em; text-transform: uppercase; fill: var(--text-muted); }
  .tick { font-size: 11px; fill: #a3a9b9; }
  .theme { transition: opacity 0.15s ease; }
  .theme.dim { opacity: 0.22; }
  .hit { stroke: transparent; stroke-width: 14; }
  .slope { stroke: var(--c); stroke-width: 1.6; }
  .theme.lit .slope { stroke-width: 3; }
  circle { fill: #fff; stroke: var(--c); stroke-width: 2; }
  .theme.lit circle { fill: var(--c); }
  .lab { font-size: 12.5px; fill: var(--text-secondary); }
  @media (max-width: 640px) { .lab { font-size: 11px; } .head { font-size: 11px; } }
  .theme.lit .lab { fill: var(--text-primary); font-weight: 650; }
  .rk { fill: var(--text-muted); font-variant-numeric: tabular-nums; font-weight: 400; }
  .readout { min-height: 3em; margin-top: 10px; font-size: 0.92rem; line-height: 1.5; color: var(--text-primary); }
  .readout.muted { color: var(--text-muted); }
  .caveat { margin-top: 6px; font-size: 0.8rem; line-height: 1.5; color: var(--text-muted); }
</style>
