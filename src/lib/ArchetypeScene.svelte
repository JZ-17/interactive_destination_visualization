<script>
  /**
   * Why a city is its archetype: one bar per theme at its rate ÷ the fifty-city
   * average. Only themes at 9+ per 1,000 words can win (data/METHODOLOGY.md), so
   * those under the floor sit paler in a group below, and the longest bar in the
   * top group is the archetype. With nothing over the floor (São Paulo) there is one group.
   */
  import { scaleLinear } from 'd3-scale';
  import { THEMES, ARCHETYPE_FLOOR, ALL_ROUNDER, ARCHETYPE_OF_THEME, THEME_SHORT, THEME_BLURB } from './data.js';
  import ArchetypeEmblem from './ArchetypeEmblem.svelte';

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
  let counted = $derived(rows.filter((r) => r.eligible));
  let under = $derived(rows.filter((r) => !r.eligible));
  let win = $derived(rows.find((r) => r.theme === city.dominantTheme));
  let fallback = $derived(!rows.some((r) => r.eligible));
  let allRounder = $derived(city.archetype === ALL_ROUNDER);
  let mostMentioned = $derived([...rows].sort((a, b) => b.rate - a.rate)[0]);
  const times = (v) => `${v.toFixed(1)}×`;
  const lower = (t) => t.replace('&', 'and').toLowerCase();

  /** The theme whose bubble is pinned open by a click; hover handles a mouse. */
  let openTheme = $state(null);

  // Labelled like the personality chart: each theme's archetype emblem, the
  // theme, and what it counts underneath; above the bar on a narrow screen.
  let W = $state(900);
  let narrow = $derived(W < 620);
  let labelW = $derived(narrow ? 0 : 266);
  let ROW = $derived(narrow ? 58 : 44);
  let M = $derived({ top: 4, right: 64, bottom: 44, left: labelW + 18 });
  const GAP = 52; // the band that sets the rare themes apart
  /** Every row's top, with the under-the-floor group pushed down past its divider. */
  let layout = $derived.by(() => {
    if (fallback) return { rows: rows.map((r, i) => ({ ...r, y: M.top + i * ROW })), divider: null };
    const top = counted.map((r, i) => ({ ...r, y: M.top + i * ROW }));
    const divider = M.top + counted.length * ROW + 6;
    const rest = under.map((r, i) => ({ ...r, y: divider + GAP - 6 + i * ROW }));
    return { rows: [...top, ...rest], divider };
  });
  let H = $derived(M.top + rows.length * ROW + (layout.divider ? GAP : 0) + M.bottom);
  let x = $derived(
    scaleLinear()
      .domain([0, Math.max(2, ...rows.map((r) => r.ratio))])
      .range([M.left, W - M.right])
  );
</script>

<section class="arch-scene">
  <header>
    <!-- Which of the two labels this is. The key before these scenes sets out
         both halves; without this the reader has no sign which one they are in. -->
    <p class="kicker">What it talks about · label 1 of 2</p>
    <h2>{city.city} is <span class="persona">{city.archetype}</span></h2>
    <p class="lede">
      {#if allRounder}
        No theme stands out. Its strongest, {lower(city.dominantTheme)}, comes up {times(win.ratio)} as often
        as on the average city’s site, under the {ARCHETYPE_FLOOR}× bar we set for calling a theme a city’s own.
      {:else}
        It talks about {lower(city.dominantTheme)} {times(win.ratio)} as much as the average city{#if mostMentioned.theme !== city.dominantTheme},
        even though {lower(mostMentioned.theme)} comes up more often{/if}.
      {/if}
    </p>
    <p class="next">Its other label, how {city.city} sells, comes next.</p>
  </header>

  <figure class="profile">
    <figcaption>
      <h3 class="card-title">Each theme against the fifty-city average</h3>
      <p class="card-hint">
        Each bar is how often {city.city} mentions a theme (per 1,000 words), as a multiple of
        the fifty-city average for that theme. Each row is named for the label that theme
        awards; hover one to read what it counts.
      </p>
    </figcaption>
    <div class="plot" bind:clientWidth={W}>
      <svg width={W} height={H} role="img" aria-label="{city.city}’s ten themes as multiples of the fifty-city average">
        <line class="avg" x1={x(1)} x2={x(1)} y1={M.top} y2={H - M.bottom} />
        <line class="bar-line" x1={x(ARCHETYPE_FLOOR)} x2={x(ARCHETYPE_FLOOR)} y1={M.top} y2={H - M.bottom} />
        {#if layout.divider}
          <!-- The label and its reason stacked in the gap, so the pale group
               below reads as set apart. -->
          <text class="divider" x="0" y={layout.divider + 18}>Too rare to count</text>
          <text class="divider-note" x="0" y={layout.divider + 35}>&lt;{FLOOR} mentions/1,000 words</text>
        {/if}
        {#each layout.rows as r (r.theme)}
          {@const y = r.y + (narrow ? ROW - 24 : ROW / 2 - 8)}
          <g class:win={r.theme === city.dominantTheme} class:under={!r.eligible}>
            <rect class="bar" x={x(0)} y={y} width={Math.max(1.5, x(r.ratio) - x(0))} height="16" rx="3" />
            <text class="value" x={x(r.ratio) + 6} y={y + 12}>{times(r.ratio)}<tspan class="rate" dx="5">({r.rate.toFixed(1)}/1k)</tspan></text>
          </g>
        {/each}
        <line class="zero" x1={x(0)} x2={x(0)} y1={M.top} y2={H - M.bottom} />
        <text class="tick" x={x(1)} y={H - M.bottom + 16} text-anchor="end">average</text>
        <text class="tick" x={x(ARCHETYPE_FLOOR) + 4} y={H - M.bottom + 16} text-anchor="start">{ARCHETYPE_FLOOR}×: defines its theme</text>
        <text class="axis" x={M.left} y={H - 6}>times the fifty-city average</text>
      </svg>
      <!-- A button, not a div: the bubble has to reach the keyboard and touch
           too. The small line says what the theme counts; the archetype it
           would earn a city is in the bubble, where there is room to say so. -->
      {#each layout.rows as r, i (r.theme)}
        <button
          class="row-label"
          class:narrow
          class:under={!r.eligible}
          class:open={openTheme === r.theme}
          style="top:{narrow ? r.y + 2 : r.y + ROW / 2 - 17}px"
          aria-describedby="theme-tip-{i}"
          aria-expanded={openTheme === r.theme}
          onclick={() => (openTheme = openTheme === r.theme ? null : r.theme)}
        >
          <span class="mini"><ArchetypeEmblem name={ARCHETYPE_OF_THEME[r.theme]} /></span>
          <!-- The name the row awards, not the theme: this chart's question is
               which label the city gets, so the longest bar reads back the
               headline. The theme and the words it counts sit underneath, and
               the sales-pitch chart names its rows the same way. -->
          <span class="text">
            <strong class:win={r.theme === city.dominantTheme}>{ARCHETYPE_OF_THEME[r.theme]}</strong>
            <small>{r.theme} · {THEME_SHORT[r.theme]}</small>
          </span>
          <!-- Below the first row, above the rest, so it never leaves the card. -->
          <span class="site-tip tip" class:down={i === 0} id="theme-tip-{i}" role="tooltip"
            ><strong>{ARCHETYPE_OF_THEME[r.theme]}</strong> is what a city is called when it leads on
            {r.theme}, which counts words like {THEME_BLURB[r.theme]}.</span
          >
        </button>
      {/each}
    </div>
  </figure>
</section>

<style>
  .arch-scene { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .persona { color: var(--ticket); transition: color 0.4s ease; }
  .lede { margin-top: 8px; color: var(--text-secondary); line-height: 1.5; }
  .kicker { font-size: 0.74rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--text-muted); }
  .next { margin-top: 10px; font-size: 0.9rem; color: var(--text-muted); }

  /* The same white card and chart as the personality scene after it. */
  .profile {
    margin: 28px 0 0;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  figcaption { margin-bottom: 4px; }
  .plot { position: relative; width: 100%; }
  /* The personality chart's row label: emblem, theme, what it counts. */
  .row-label {
    position: absolute;
    left: 0;
    display: flex;
    align-items: center;
    gap: 8px;
    height: 34px;
    /* Reset the button; .row-label.narrow still wins on its own background. */
    padding: 0;
    border: none;
    background: none;
    text-align: left;
    cursor: pointer;
  }
  .row-label:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 3px; border-radius: 6px; }

  /* The shared tooltip look, re-anchored on the label and let to wrap. */
  .tip {
    left: 0;
    white-space: normal;
    max-width: min(280px, 60vw);
    transform: translateY(calc(-100% - 10px));
    opacity: 0;
    visibility: hidden;
    transition: opacity 0.12s ease;
  }
  .tip.down { top: 100%; transform: translateY(10px); }
  .row-label:hover .tip, .row-label:focus-visible .tip, .row-label.open .tip { opacity: 1; visibility: visible; }
  @media (prefers-reduced-motion: reduce) {
    .tip { transition: none; }
  }
  .row-label.narrow { height: 24px; padding-right: 6px; background: #fff; }
  .mini { flex: none; width: 24px; height: 24px; color: var(--text-secondary); }
  /* The gap is the underline's clearance: without it the dots land on the
     line below. .narrow sets its own gap for the one-line layout. */
  .text { display: flex; flex-direction: column; gap: 3px; line-height: 1.15; }
  .narrow .text { flex-direction: row; align-items: baseline; gap: 6px; }
  /* A dotted underline is the usual sign that a word carries a definition,
     so the bubble is findable without hovering to look for it. */
  .text strong {
    font-size: 0.86rem;
    font-weight: 500;
    color: var(--text-primary);
    text-decoration: underline dotted;
    text-decoration-color: var(--text-muted);
    text-underline-offset: 2px;
  }
  .row-label:hover .text strong, .row-label.open .text strong, .row-label:focus-visible .text strong {
    text-decoration: underline solid;
    text-decoration-color: currentColor;
  }
  .text strong.win { font-weight: 700; }
  .text small { font-size: 0.7rem; color: var(--text-secondary); }
  .row-label.under strong { color: var(--text-muted); }
  svg { display: block; overflow: visible; }
  .zero { stroke: #8b90a3; stroke-width: 1; }
  /* The same pair of lines as the personality chart: a quiet average and a
     stronger dashed bar a theme must pass to name the city. */
  .avg { stroke: #a9aebd; stroke-width: 1; stroke-dasharray: 2 4; }
  .bar-line { stroke: #5d6378; stroke-width: 1.2; stroke-dasharray: 6 4; }
  /* Eligible themes in the chart grey, the winner in the ticket colour, and
     themes under the floor paler still: lightness, so every eye reads it. */
  .bar { fill: #c3cbdb; }
  .under .bar { fill: #e4e8f0; }
  .win .bar { fill: var(--ticket); transition: fill 0.4s ease; }
  .value { font-size: 11px; fill: var(--text-muted); paint-order: stroke; stroke: #fff; stroke-width: 4; stroke-linejoin: round; font-variant-numeric: tabular-nums; }
  .win .value { fill: var(--text-primary); font-weight: 650; }
  .rate { font-weight: 400; fill: var(--text-muted); }
  .divider { font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; fill: var(--text-secondary); }
  .divider-note { font-size: 11px; fill: var(--text-muted); }
  .tick { font-size: 11px; fill: var(--text-muted); }
  .axis { font-size: 11px; fill: var(--text-secondary); }
</style>
