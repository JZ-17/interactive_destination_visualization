<script>
  /**
   * How close two cities are, measured against everyone else: on each of the
   * four twin measures, where the second city falls among the first city's 49
   * matches, and the other way round. Ranks, not scores, because similarity
   * here is only ever a ranking (CLAUDE.md), and a rank reads the same on all
   * four measures.
   *
   * Drawn like the two charts before it: a filled dot for the first city's
   * view, an open ring for the second's, joined when they differ. Ranks run
   * 1 (closest) at the left to 49 at the right.
   */
  import { scaleLinear } from 'd3-scale';
  import { TWIN_METHODS, VOICE_TICKET } from './data.js';

  let { a, b, pairRanks } = $props();

  let width = $state(760);
  let narrow = $derived(width < 620);
  let labelW = $derived(narrow ? 0 : 200);
  const ROW = 46;
  const M = { top: 20, right: 24, bottom: 40, left: 18 };

  let ab = $derived(pairRanks?.get(`${a.city}|${b.city}`));
  let ba = $derived(pairRanks?.get(`${b.city}|${a.city}`));
  let rows = $derived(ab && ba ? TWIN_METHODS.map((m) => ({ m, fromA: ab[m.id], fromB: ba[m.id] })) : []);

  let rowH = $derived(narrow ? ROW + 14 : ROW);
  let height = $derived(M.top + rows.length * rowH + M.bottom);
  let x = $derived(scaleLinear().domain([1, 49]).range([labelW + M.left, width - M.right]));
  const ticks = [1, 10, 20, 30, 40, 49];
  const rowY = (i, h) => M.top + i * h + h - 16;
  const ord = (n) => {
    const teen = n % 100 >= 11 && n % 100 <= 13;
    return n + (teen ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] ?? 'th');
  };
  const nameOf = (m) => m.label.replace(/^Same /, '');

  // The heading: the measure that puts them closest from the first city's side,
  // and the one that puts them furthest.
  let best = $derived(rows.length ? [...rows].sort((p, q) => p.fromA - q.fromA)[0] : null);
  let worst = $derived(rows.length ? [...rows].sort((p, q) => q.fromA - p.fromA)[0] : null);

  let colorA = $derived(VOICE_TICKET[a.personality]);
  let colorB = $derived(VOICE_TICKET[b.personality]);
</script>

<figure class="board">
  <h3>How close they are among the fifty</h3>
  {#if rows.length}
    <p class="sub">
      For {a.city}, {b.city} is the {best.fromA === 1 ? 'closest match' : `${ord(best.fromA)} closest`} on
      {nameOf(best.m)}{#if worst.m !== best.m}, but only {ord(worst.fromA)} on {nameOf(worst.m)}{/if}.
      Each measure ranks all 49 other cities, so 1 is the nearest.
    </p>
    <p class="who">
      <span><i class="dot" style="background:{colorA}"></i>where {b.city} ranks for {a.city}</span>
      <span><i class="dot ring" style="border-color:{colorB}"></i>where {a.city} ranks for {b.city}</span>
    </p>

    <div class="plot" bind:clientWidth={width} style="height:{height}px">
      <svg {width} {height} role="img" aria-label="{a.city} and {b.city}'s ranks for each other on four similarity measures">
        {#each ticks as t (t)}
          <line class="grid" x1={x(t)} x2={x(t)} y1={M.top - 6} y2={height - M.bottom + 4} />
          <text class="tick" x={x(t)} y={height - M.bottom + 18} text-anchor="middle">{t === 1 ? '1st' : ord(t)}</text>
        {/each}
        <text class="axis" x={labelW + M.left} y={height - 6}>closest</text>
        <text class="axis" x={width - M.right} y={height - 6} text-anchor="end">furthest of 49</text>
        {#each rows as r, i (r.m.id)}
          {@const y = rowY(i, rowH)}
          <line class="link" x1={x(r.fromA)} x2={x(r.fromB)} y1={y} y2={y} />
          <circle cx={x(r.fromA)} cy={y} r="5.5" fill={colorA}><title>{b.city} is {a.city}’s {ord(r.fromA)} closest on {nameOf(r.m)}</title></circle>
          <circle cx={x(r.fromB)} cy={y} r="9" fill="none" stroke={colorB} stroke-width="2.5"><title>{a.city} is {b.city}’s {ord(r.fromB)} closest on {nameOf(r.m)}</title></circle>
        {/each}
      </svg>
      {#each rows as r, i (r.m.id)}
        {@const y = rowY(i, rowH)}
        <div class="label" class:narrow style="top:{narrow ? y - 36 : y - 10}px">
          <strong>{r.m.label}</strong>
          <small>{ord(r.fromA)} · {ord(r.fromB)}</small>
        </div>
      {/each}
    </div>
  {:else}
    <p class="sub">The pair rankings did not load.</p>
  {/if}
</figure>

<style>
  .board {
    --surface: #fff;
    width: min(var(--scene-w), 100%);
    margin: 0 auto;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
    text-align: left;
  }
  h3 { font-family: var(--display); font-size: 1.45rem; font-weight: 400; line-height: 1.15; }
  .sub { margin-top: 6px; font-size: 0.9rem; line-height: 1.5; color: var(--text-secondary); }
  .who { display: flex; flex-wrap: wrap; gap: 6px 22px; margin-top: 14px; font-size: 0.86rem; color: var(--text-secondary); }
  .who span { display: inline-flex; align-items: center; gap: 8px; }
  .dot { width: 12px; height: 12px; border-radius: 50%; display: inline-block; box-sizing: border-box; flex: none; }
  .dot.ring { background: none; border: 2.5px solid; }
  .plot { position: relative; margin-top: 10px; }
  svg { position: absolute; inset: 0; overflow: visible; }
  .grid { stroke: rgba(25, 30, 59, 0.1); }
  .tick, .axis { font-size: 11px; fill: var(--text-secondary); }
  .link { stroke: rgba(25, 30, 59, 0.3); stroke-width: 2; }
  .label { position: absolute; left: 0; display: flex; flex-direction: column; line-height: 1.2; }
  .label.narrow { flex-direction: row; align-items: baseline; gap: 8px; }
  .label strong { font-size: 0.9rem; font-weight: 500; color: var(--text-primary); }
  .label small { font-size: 0.72rem; color: var(--text-secondary); }
</style>
