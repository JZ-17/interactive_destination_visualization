<script>
  /**
   * How two cities sell: nine moves, one row each, a dot per city at how many
   * times as often it uses that move as the average site, from zero. Dashed
   * lines mark the average (1×) and the 1.5× a move needs to be a personality. A small dot and a wider open ring, so
   * the two differ by shape as well as colour, and when both land on one value
   * the dot shows inside the ring instead of hiding behind it.
   */
  import { scaleLinear } from 'd3-scale';
  import Emblem from './Emblem.svelte';
  import { PERSONALITIES, VOICE_SHORT, VOICE_TICKET, VOICE_FLOOR } from './data.js';

  let { a, b } = $props();

  let width = $state(760);
  let narrow = $derived(width < 620);
  let labelW = $derived(narrow ? 0 : 240);
  const ROW = 44;
  const M = { top: 26, right: 18, bottom: 40, left: 18 };

  let rows = $derived(
    [...PERSONALITIES].sort(
      (p, q) => Math.max(b.voiceRatio[q], a.voiceRatio[q]) - Math.max(b.voiceRatio[p], a.voiceRatio[p])
    )
  );

  let extent = $derived.by(() => {
    const vals = PERSONALITIES.flatMap((p) => [a.voiceRatio[p], b.voiceRatio[p]]);
    return [0, Math.max(2.5, ...vals)];
  });
  let x = $derived(
    scaleLinear().domain(extent).range([labelW + M.left, width - M.right]).nice()
  );
  let ticks = $derived(x.ticks(5));
  let rowH = $derived(narrow ? ROW + 16 : ROW);
  let height = $derived(M.top + rows.length * rowH + M.bottom);
  const rowY = (i, h) => M.top + i * h + h - 16;

  /** The move the two cities differ on most, for the heading. */
  let gap = $derived(
    [...PERSONALITIES].sort((p, q) => Math.abs(a.voiceRatio[q] - b.voiceRatio[q]) - Math.abs(a.voiceRatio[p] - b.voiceRatio[p]))[0]
  );
  let ahead = $derived(a.voiceRatio[gap] >= b.voiceRatio[gap] ? a : b);
  let behind = $derived(ahead === a ? b : a);
  const times = (v) => `${v.toFixed(1)}×`;

  let colorA = $derived(VOICE_TICKET[a.personality]);
  let colorB = $derived(VOICE_TICKET[b.personality]);
</script>

<div class="voices">
  <!-- Headed by a finding, the way the theme duel before it is. -->
  <h2 class="headline">
    The widest gap is <strong>{gap.replace(/^The /, '')}</strong>: {ahead.city} at {times(ahead.voiceRatio[gap])},
    {behind.city} at {times(behind.voiceRatio[gap])}.
  </h2>
  <p class="intro">
    Each row is one way of selling, as a multiple of the average site. Past the darker
    dashed line ({VOICE_FLOOR}×), a move used at least 3 times per 1,000 words is strong enough to be a personality.
  </p>

  <div class="board">
  <p class="who">
    <span><i class="dot" style="background:{colorA}"></i>{a.city}</span>
    <span><i class="dot ring" style="border-color:{colorB}"></i>{b.city}</span>
  </p>

  <div class="plot" bind:clientWidth={width} style="height:{height}px">
    <svg {width} {height} role="img" aria-label="{a.city} and {b.city} on nine selling moves, as multiples of the fifty-city average">
      {#each ticks as t (t)}
        <line class="grid" class:zero={t === 0} x1={x(t)} x2={x(t)} y1={M.top - 8} y2={height - M.bottom + 4} />
        <text class="tick" x={x(t)} y={height - M.bottom + 18} text-anchor="middle">{t}×</text>
      {/each}
      <line class="avg-line" x1={x(1)} x2={x(1)} y1={M.top - 8} y2={height - M.bottom + 4} />
      <line class="bar-line" x1={x(VOICE_FLOOR)} x2={x(VOICE_FLOOR)} y1={M.top - 8} y2={height - M.bottom + 4} />
      <text class="axis" x={(x.range()[0] + x.range()[1]) / 2} y={height - 6} text-anchor="middle">times the fifty-city average</text>

      {#each rows as p, i (p)}
        {@const y = rowY(i, rowH)}
        <line class="link" x1={x(a.voiceRatio[p])} x2={x(b.voiceRatio[p])} y1={y} y2={y} />
        <circle cx={x(a.voiceRatio[p])} cy={y} r="5.5" fill={colorA}>
          <title>{a.city}, {p}: {a.voiceRatio[p].toFixed(1)}× the average</title>
        </circle>
        <circle cx={x(b.voiceRatio[p])} cy={y} r="9" fill="none" stroke={colorB} stroke-width="2.5">
          <title>{b.city}, {p}: {b.voiceRatio[p].toFixed(1)}× the average</title>
        </circle>
      {/each}
    </svg>

    {#each rows as p, i (p)}
      {@const y = rowY(i, rowH)}
      <div class="label" class:narrow style="top:{narrow ? y - 37 : y - 17}px">
        <span class="mini"><Emblem name={p} /></span>
        <span class="text">
          <strong class:lead={a.personality === p || b.personality === p}>{p.replace('The ', '')}</strong>
          <small>{VOICE_SHORT[p]}</small>
        </span>
      </div>
    {/each}
  </div>
  </div>
</div>

<style>
  .voices { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  .headline {
    max-width: 30ch;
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
  .avg-line { stroke: #a9aebd; stroke-width: 1; stroke-dasharray: 2 4; }
  .bar-line { stroke: #5d6378; stroke-width: 1.2; stroke-dasharray: 6 4; }
  .label { position: absolute; left: 0; display: flex; align-items: center; gap: 8px; height: 34px; }
  .label.narrow { height: 24px; }
  .mini { flex: none; width: 24px; height: 24px; color: var(--text-secondary); }
  .text { display: flex; flex-direction: column; line-height: 1.15; }
  .narrow .text { flex-direction: row; align-items: baseline; gap: 6px; padding-right: 6px; background: var(--surface, #f3f6fb); }
  strong { font-size: 0.86rem; font-weight: 500; }
  strong.lead { font-weight: 700; }
  small { font-size: 0.72rem; color: var(--text-secondary); }
</style>
