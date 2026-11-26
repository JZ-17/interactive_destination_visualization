<script>
  /**
   * What each of two cities talks about, drawn the same way as how they sell:
   * ten themes, one row each, a dot per city at how many times as often it
   * mentions the theme as the average city, from zero, with a dashed line at
   * the average (1×). The same scale as the archetype chart. A small filled dot and a wider open ring, so the two differ
   * by shape as well as colour (two cities can share a ticket colour), and
   * when both land on one value the dot shows inside the ring.
   *
   * Each row is labelled with the theme's archetype emblem and name, the
   * labels the personality cards use. `compact` is the globe's narrow column:
   * a smaller headline and the labels above their rows.
   */
  import { scaleLinear } from 'd3-scale';
  import ArchetypeEmblem from './ArchetypeEmblem.svelte';
  import { THEMES, VOICE_TICKET, ARCHETYPE_OF_THEME } from './data.js';

  let { a, b, compact = false } = $props();

  let width = $state(760);
  let narrow = $derived(compact || width < 620);
  let labelW = $derived(narrow ? 0 : 240);
  const ROW = 44;
  const M = { top: 26, right: 18, bottom: 40, left: 18 };

  let rows = $derived(
    [...THEMES].sort(
      (p, q) => Math.max(b.themeRatio[q], a.themeRatio[q]) - Math.max(b.themeRatio[p], a.themeRatio[p])
    )
  );

  let x = $derived(
    scaleLinear()
      .domain([0, Math.max(2.5, ...THEMES.flatMap((t) => [a.themeRatio[t], b.themeRatio[t]]))])
      .range([labelW + M.left, width - M.right])
      .nice()
  );
  let ticks = $derived(x.ticks(5));
  let rowH = $derived(narrow ? ROW + 16 : ROW);
  let height = $derived(M.top + rows.length * rowH + M.bottom);
  const rowY = (i, h) => M.top + i * h + h - 16;

  /** The theme the two cities differ on most, for the heading. */
  let gap = $derived(
    [...THEMES].sort((p, q) => Math.abs(a.themeRatio[q] - b.themeRatio[q]) - Math.abs(a.themeRatio[p] - b.themeRatio[p]))[0]
  );
  let ahead = $derived(a.themeRatio[gap] >= b.themeRatio[gap] ? a : b);
  let behind = $derived(ahead === a ? b : a);

  let colorA = $derived(VOICE_TICKET[a.personality]);
  let colorB = $derived(VOICE_TICKET[b.personality]);
</script>

<div class="duel" class:compact>
  <!-- Headed by a finding, the way the selling chart after it is. -->
  <h2 class="headline">
    The widest gap is <strong>{gap}</strong>: {ahead.city} at {ahead.themeRatio[gap].toFixed(1)}×,
    {behind.city} at {behind.themeRatio[gap].toFixed(1)}× the average.
  </h2>
  {#if !compact}
    <p class="intro">
      Each row is one theme, as a multiple of the average city. Bold marks the theme each
      city stands out for.
    </p>
  {/if}

  <div class="board">
  <p class="who">
    <span><i class="dot" style="background:{colorA}"></i>{a.city}</span>
    <span><i class="dot ring" style="border-color:{colorB}"></i>{b.city}</span>
  </p>

  <div class="plot" bind:clientWidth={width} style="height:{height}px">
    <svg {width} {height} role="img" aria-label="{a.city} and {b.city} on ten themes, as multiples of the fifty-city average">
      {#each ticks as t (t)}
        <line class="grid" class:zero={t === 0} x1={x(t)} x2={x(t)} y1={M.top - 8} y2={height - M.bottom + 4} />
        <text class="tick" x={x(t)} y={height - M.bottom + 18} text-anchor="middle">{t}×</text>
      {/each}
      <line class="avg-line" x1={x(1)} x2={x(1)} y1={M.top - 8} y2={height - M.bottom + 4} />
      <text class="axis" x={(x.range()[0] + x.range()[1]) / 2} y={height - 6} text-anchor="middle">times the fifty-city average</text>

      {#each rows as t, i (t)}
        {@const y = rowY(i, rowH)}
        <line class="link" x1={x(a.themeRatio[t])} x2={x(b.themeRatio[t])} y1={y} y2={y} />
        <circle cx={x(a.themeRatio[t])} cy={y} r="5.5" fill={colorA}>
          <title>{a.city}, {t}: {a.themeRatio[t].toFixed(1)}× the average ({a.themes[t].toFixed(1)} per 1,000 words)</title>
        </circle>
        <circle cx={x(b.themeRatio[t])} cy={y} r="9" fill="none" stroke={colorB} stroke-width="2.5">
          <title>{b.city}, {t}: {b.themeRatio[t].toFixed(1)}× the average ({b.themes[t].toFixed(1)} per 1,000 words)</title>
        </circle>
      {/each}
    </svg>

    {#each rows as t, i (t)}
      {@const y = rowY(i, rowH)}
      <div class="label" class:narrow style="top:{narrow ? y - 37 : y - 17}px">
        <span class="mini"><ArchetypeEmblem name={ARCHETYPE_OF_THEME[t]} /></span>
        <span class="text">
          <strong class:lead={(a.dominantTheme === t && a.archetype !== 'The All-Rounder') || (b.dominantTheme === t && b.archetype !== 'The All-Rounder')}>{t}</strong>
          <small>{ARCHETYPE_OF_THEME[t]}</small>
        </span>
      </div>
    {/each}
  </div>
  </div>
</div>

<style>
  .duel { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  .headline {
    max-width: 30ch;
    margin: 0;
    font-family: var(--display);
    font-size: var(--scene-h2);
    font-weight: 400;
    letter-spacing: -0.01em;
    line-height: 1.1;
    text-wrap: balance;
  }
  /* inherit: the row labels below set `strong` small, and that must not reach the heading. */
  .headline strong { font-size: inherit; font-weight: 700; }
  .intro { max-width: 62ch; margin-top: 8px; font-size: 1rem; line-height: 1.5; color: var(--text-secondary); }
  .board {
    --surface: #fff;
    margin-top: 28px;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  .who { display: flex; justify-content: center; gap: 24px; font-family: var(--display); font-size: 1.3rem; }
  .who span { display: inline-flex; align-items: center; gap: 8px; }
  .dot { width: 14px; height: 14px; border-radius: 50%; display: inline-block; box-sizing: border-box; }
  .dot.ring { background: none; border: 3px solid; }
  .plot { position: relative; margin-top: 8px; }
  svg { position: absolute; inset: 0; overflow: visible; }
  .grid { stroke: rgba(25, 30, 59, 0.1); }
  .grid.zero { stroke: rgba(25, 30, 59, 0.5); }
  .tick, .axis { font-size: 11px; fill: var(--text-secondary); }
  .link { stroke: rgba(25, 30, 59, 0.3); stroke-width: 2; }
  .avg-line { stroke: #8b90a3; stroke-width: 1; stroke-dasharray: 3 3; }
  .label { position: absolute; left: 0; display: flex; align-items: center; gap: 8px; height: 34px; }
  .label.narrow { height: 24px; }
  .mini { flex: none; width: 24px; height: 24px; color: var(--text-secondary); }
  .text { display: flex; flex-direction: column; line-height: 1.15; }
  .narrow .text { flex-direction: row; align-items: baseline; gap: 6px; padding-right: 6px; background: var(--surface, #f3f6fb); }
  strong { font-size: 0.86rem; font-weight: 500; }
  strong.lead { font-weight: 700; }
  small { font-size: 0.72rem; color: var(--text-secondary); }

  /* Beside the globe: already on the globe's white background, so no card of
     its own, and a heading sized to a column a third as wide. */
  .compact { width: 100%; padding-inline: 0; }
  .compact .headline { max-width: none; font-size: clamp(1.15rem, 1.6vw, 1.4rem); }
  .compact .board { margin-top: 12px; padding: 0; border-radius: 0; background: none; box-shadow: none; }
  .compact .who { font-size: 1.05rem; }
</style>
