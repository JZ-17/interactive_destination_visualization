<script>
  /**
   * Why a city is the archetype it is, without the card.
   *
   * An archetype is not the most-mentioned theme. Each theme's rate is divided
   * by the fifty-city average for that theme, and the highest ratio wins, among
   * themes mentioned at least 9 times per 1,000 words (data/METHODOLOGY.md).
   * The chart draws exactly that: one bar per theme at its ratio, a line at
   * the average, and the themes under the floor paler, since they could not
   * win however high they reach. The winner wears the ticket colour.
   *
   * One city, São Paulo, clears the floor on nothing. The pipeline then falls
   * back to its most-mentioned theme, and there five themes tie at one mention
   * each, so the label comes down to list order. The lede says so rather than
   * dressing a tie-break up as a finding.
   */
  import { scaleLinear } from 'd3-scale';
  import { THEMES } from './data.js';

  let { cities = [], city } = $props();

  const FLOOR = 9;

  let mean = $derived(
    Object.fromEntries(THEMES.map((t) => [t, cities.reduce((s, c) => s + c.themes[t], 0) / Math.max(1, cities.length)]))
  );
  let rows = $derived(
    THEMES.map((t) => ({
      theme: t,
      rate: city.themes[t],
      ratio: mean[t] ? city.themes[t] / mean[t] : 0,
      eligible: city.themes[t] >= FLOOR
    })).sort((a, b) => b.ratio - a.ratio || b.rate - a.rate)
  );
  let win = $derived(rows.find((r) => r.theme === city.dominantTheme));
  let fallback = $derived(!rows.some((r) => r.eligible));
  let topRate = $derived(Math.max(...rows.map((r) => r.rate)));
  let tied = $derived(rows.filter((r) => r.rate === topRate));
  let mostMentioned = $derived([...rows].sort((a, b) => b.rate - a.rate)[0]);
  const times = (v) => `${v.toFixed(1)}×`;
  const WORDS = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten'];
  const lower = (t) => t.replace('&', 'and').toLowerCase();

  // --- the chart (D3 margin convention, marks drawn by Svelte) ---------------
  let W = $state(900);
  const ROW = 30;
  const M = { top: 4, right: 64, bottom: 44, left: 140 };
  let H = $derived(M.top + rows.length * ROW + M.bottom);
  let x = $derived(
    scaleLinear()
      .domain([0, Math.max(2, ...rows.map((r) => r.ratio))])
      .range([M.left, W - M.right])
  );
</script>

<section class="arch-scene">
  <header>
    <h2>{city.city} is <span class="persona">{city.archetype}</span></h2>
    <p class="lede">
      {#if fallback}
        No theme comes up often enough to define it, so it takes its most-mentioned one. {tied.length > 1
          ? `${WORDS[tied.length] ?? tied.length} themes tie at ${topRate.toFixed(1)} per 1,000 words, and ${city.dominantTheme} is listed first.`
          : `That is ${city.dominantTheme}, at ${topRate.toFixed(1)} per 1,000 words.`}
      {:else}
        It talks about {lower(city.dominantTheme)} {times(win.ratio)} as much as the average city{#if mostMentioned.theme !== city.dominantTheme},
        even though {lower(mostMentioned.theme)} comes up more often{/if}.
      {/if}
    </p>
  </header>

  <figure class="profile">
    <figcaption>
      Each bar is how often {city.city} mentions a theme, against the fifty-city average.
      Pale bars come up fewer than {FLOOR} times per 1,000 words, too rarely to define a city.
    </figcaption>
    <div class="plot" bind:clientWidth={W}>
      <svg width={W} height={H} role="img" aria-label="{city.city}’s ten themes as multiples of the fifty-city average">
        <line class="avg" x1={x(1)} x2={x(1)} y1={M.top} y2={H - M.bottom} />
        {#each rows as r, i (r.theme)}
          {@const y = M.top + i * ROW}
          <g class:win={r.theme === city.dominantTheme} class:under={!r.eligible}>
            <text class="label" x={M.left - 12} y={y + 19} text-anchor="end">{r.theme}</text>
            <rect class="bar" x={x(0)} y={y + 7} width={Math.max(1.5, x(r.ratio) - x(0))} height="16" rx="3" />
            <text class="value" x={x(r.ratio) + 6} y={y + 19}>{times(r.ratio)}<tspan class="rate" dx="6">{r.rate.toFixed(1)}/1k</tspan></text>
          </g>
        {/each}
        <line class="zero" x1={x(0)} x2={x(0)} y1={M.top} y2={H - M.bottom} />
        <text class="tick" x={x(1)} y={H - M.bottom + 16} text-anchor="middle">average</text>
        <text class="axis" x={M.left} y={H - 6}>times the fifty-city average for that theme</text>
      </svg>
    </div>
  </figure>
</section>

<style>
  .arch-scene { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .persona { color: var(--ticket); transition: color 0.4s ease; }
  /* One line wherever the measure allows; it wraps only on narrow screens. */
  .lede { margin-top: 8px; color: var(--text-secondary); line-height: 1.5; }

  /* The same white card and chart as the personality scene after it. */
  .profile {
    margin: 28px 0 0;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  figcaption { font-size: 0.9rem; line-height: 1.5; color: var(--text-secondary); margin-bottom: 14px; }
  .plot { width: 100%; }
  svg { display: block; overflow: visible; }
  .zero { stroke: #8b90a3; stroke-width: 1; }
  .avg { stroke: #8b90a3; stroke-width: 1; stroke-dasharray: 3 3; }
  /* Eligible themes in the chart grey, the winner in the ticket colour, and
     themes under the floor paler still: lightness, so every eye reads it. */
  .bar { fill: #c3cbdb; }
  .under .bar { fill: #e4e8f0; }
  .win .bar { fill: var(--ticket); transition: fill 0.4s ease; }
  .label { font-size: 13px; fill: var(--text-secondary); }
  .under .label { fill: var(--text-muted); }
  .win .label { fill: var(--text-primary); font-weight: 650; }
  .value { font-size: 11px; fill: var(--text-muted); paint-order: stroke; stroke: #fff; stroke-width: 4; stroke-linejoin: round; font-variant-numeric: tabular-nums; }
  .win .value { fill: var(--text-primary); font-weight: 650; }
  .rate { font-weight: 400; fill: var(--text-muted); }
  .tick { font-size: 11px; fill: var(--text-muted); }
  .axis { font-size: 11px; fill: var(--text-secondary); }
</style>
