<script>
  /**
   * Where the compared city falls among the first city's 49 others, on each of
   * the four twin measures. Each row lines up all 49 other cities as dots,
   * from closest at the left to furthest at the right, in one neutral ink with
   * category as shape (circle = big destination, diamond = hidden gem, as in
   * Rank the 50). The compared city is the one mark in colour, its ticket's,
   * and named; the first city's closest match is named in grey.
   *
   * Ranks, not scores, because similarity is only ever a ranking (CLAUDE.md).
   * Cities tied on a rank (on distinctive words most of the 49 share none with
   * the first city) take consecutive places in name order, and a bracket under
   * them says how many are tied, so the order inside it is not read as a rank.
   */
  import { scaleLinear } from 'd3-scale';
  import { TWIN_METHODS, VOICE_TICKET } from './data.js';

  let { a, b, pairRanks, cities = [] } = $props();

  let byName = $derived(new Map(cities.map((c) => [c.city, c])));
  let width = $state(760);
  let narrow = $derived(width < 620);
  let labelW = $derived(narrow ? 0 : 200);
  const ROW = 70;
  const M = { top: 28, right: 24, bottom: 40, left: 18 };

  const ord = (n) => {
    const teen = n % 100 >= 11 && n % 100 <= 13;
    return n + (teen ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] ?? 'th');
  };
  const nameOf = (m) => m.label.replace(/^Same /, '').toLowerCase();

  /** Every other city's rank for the first city, per measure, in line-up order. */
  let rows = $derived.by(() => {
    if (!pairRanks) return [];
    const prefix = `${a.city}|`;
    const others = [];
    for (const [key, ranks] of pairRanks) {
      if (key.startsWith(prefix)) others.push({ name: key.slice(prefix.length), ranks });
    }
    if (!others.length) return [];
    return TWIN_METHODS.map((m) => {
      const line = others
        .map((o) => ({ name: o.name, rank: o.ranks[m.id] }))
        .sort((p, q) => p.rank - q.rank || p.name.localeCompare(q.name))
        .map((o, i) => ({ ...o, slot: i + 1 }));
      // Runs of three or more on one rank get a bracket.
      const ties = [];
      for (let i = 0; i < line.length; ) {
        let j = i;
        while (j + 1 < line.length && line[j + 1].rank === line[i].rank) j++;
        if (j - i + 1 >= 3) ties.push({ from: line[i].slot, to: line[j].slot, n: j - i + 1, rank: line[i].rank });
        i = j + 1;
      }
      const target = line.find((o) => o.name === b.city);
      const tied = target ? line.filter((o) => o.rank === target.rank).length : 0;
      return { m, line, ties, target, tied };
    });
  });

  let rowH = $derived(narrow ? ROW + 14 : ROW);
  let height = $derived(M.top + rows.length * rowH + M.bottom);
  let x = $derived(scaleLinear().domain([1, 49]).range([labelW + M.left, width - M.right]));
  const ticks = [1, 10, 20, 30, 40, 49];
  const rowY = (i, h) => M.top + i * h + h - 30;

  const R = 4.2;
  const shape = (cx, cy, r, gem) =>
    gem
      ? `M${cx} ${cy - r * 1.3}L${cx + r * 1.3} ${cy}L${cx} ${cy + r * 1.3}L${cx - r * 1.3} ${cy}Z`
      : `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`;
  const isGem = (name) => byName.get(name)?.category === 'hidden';
  const place = (r) => (r.tied > 1 ? `tied ${ord(r.target.rank)} with ${r.tied - 1} other${r.tied > 2 ? 's' : ''}` : ord(r.target.rank));

  /** The hovered dot's tooltip, in the site's one tooltip style. */
  let tip = $state(null);
  const show = (cx, cy, o, m) =>
    (tip = { x: cx, y: cy, city: o.name, text: `is ${a.city}’s ${ord(o.rank)} closest on ${nameOf(m)}` });

  let colorB = $derived(VOICE_TICKET[b.personality]);
</script>

<figure class="board">
  <h3 class="card-title">Where {b.city} falls among {a.city}’s 49</h3>
  {#if rows.length}
    <p class="card-hint">
      Each dot is one of the other 49 cities, lined up by how close it is to {a.city} on each measure,
      closest on the left. Hover a dot to see which city it is.
    </p>

    <div class="plot" bind:clientWidth={width} style="height:{height}px">
      <svg {width} {height} role="img" aria-label="Where {b.city} ranks among {a.city}'s 49 other cities on four similarity measures">
        {#each ticks as t (t)}
          <line class="grid" x1={x(t)} x2={x(t)} y1={M.top - 14} y2={height - M.bottom + 4} />
          <text class="tick" x={x(t)} y={height - M.bottom + 18} text-anchor="middle">{t === 1 ? '1st' : ord(t)}</text>
        {/each}
        <text class="axis" x={labelW + M.left} y={height - 6}>closest</text>
        <text class="axis" x={width - M.right} y={height - 6} text-anchor="end">furthest</text>

        {#each rows as r, i (r.m.id)}
          {@const y = rowY(i, rowH)}
          <line class="rail" x1={x(1)} x2={x(49)} y1={y} y2={y} />
          {#each r.ties as t (t.from)}
            <path class="tie" d="M{x(t.from)} {y + 10}v4H{x(t.to)}v-4" />
            <text class="tie-label" x={(x(t.from) + x(t.to)) / 2} y={y + 25} text-anchor="middle">{t.n} tied at {ord(t.rank)}</text>
          {/each}
          {#each r.line as o (o.name)}
            {#if o.name !== b.city}
              <path
                class="other"
                d={shape(x(o.slot), y, R, isGem(o.name))}
                role="presentation"
                onmouseenter={() => show(x(o.slot), y, o, r.m)}
                onmouseleave={() => (tip = null)}
              />
            {/if}
          {/each}
          {#if r.line[0].name !== b.city}
            <text class="first" x={x(1)} y={y - 11} text-anchor="start">{r.line[0].name}</text>
          {/if}
          {#if r.target}
            <path
              class="target"
              d={shape(x(r.target.slot), y, R + 2.4, isGem(b.city))}
              style="fill:{colorB}"
              role="presentation"
              onmouseenter={() => show(x(r.target.slot), y, r.target, r.m)}
              onmouseleave={() => (tip = null)}
            />
            <text
              class="target-name"
              x={x(r.target.slot)}
              y={y - 13}
              text-anchor={r.target.slot < 6 ? 'start' : r.target.slot > 44 ? 'end' : 'middle'}
            >{b.city}</text>
          {/if}
        {/each}
      </svg>
      {#if tip}<div class="site-tip" style="left:{tip.x}px; top:{tip.y}px"><strong>{tip.city}</strong> {tip.text}</div>{/if}
      {#each rows as r, i (r.m.id)}
        {@const y = rowY(i, rowH)}
        <div class="label" class:narrow style="top:{narrow ? y - 44 : y - 12}px">
          <strong>{r.m.label}</strong>
          {#if r.target}<small>{b.city} is {place(r)}</small>{/if}
        </div>
      {/each}
    </div>

    <!-- The key, under the chart it explains. -->
    <p class="who">
      <span><svg viewBox="0 0 14 14" aria-hidden="true"><path d={shape(7, 7, 5, isGem(b.city))} style="fill:{colorB}" /></svg>{b.city}</span>
      <span><svg viewBox="0 0 14 14" aria-hidden="true"><path class="key-other" d={shape(7, 7, 4.6, false)} /></svg>big destination</span>
      <span><svg viewBox="0 0 14 14" aria-hidden="true"><path class="key-other" d={shape(7, 7, 4.6, true)} /></svg>hidden gem</span>
    </p>
  {:else}
    <p class="card-hint">The pair rankings did not load.</p>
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
  .plot { position: relative; margin-top: 10px; }
  .plot > svg { position: absolute; inset: 0; overflow: visible; }
  .grid { stroke: rgba(25, 30, 59, 0.07); }
  .rail { stroke: rgba(25, 30, 59, 0.12); stroke-width: 1; }
  .tick, .axis { font-size: 11px; fill: var(--text-secondary); }
  .other { fill: #b3b9c8; stroke: #fff; stroke-width: 1; transition: fill 120ms; }
  .other:hover { fill: #6b7084; }
  .target { stroke: #fff; stroke-width: 1.6; filter: drop-shadow(0 0 1.6px rgba(25, 30, 59, 0.55)); }
  .target-name { font-size: 12px; font-weight: 650; fill: var(--text-primary); paint-order: stroke; stroke: #fff; stroke-width: 3px; }
  .first { font-size: 11px; fill: var(--text-muted); paint-order: stroke; stroke: #fff; stroke-width: 3px; }
  .tie { fill: none; stroke: #c3c8d4; stroke-width: 1; }
  .tie-label { font-size: 10.5px; fill: var(--text-muted); }
  .label { position: absolute; left: 0; display: flex; flex-direction: column; line-height: 1.2; }
  .label.narrow { flex-direction: row; align-items: baseline; gap: 8px; }
  .label strong { font-size: 0.9rem; font-weight: 500; color: var(--text-primary); }
  .label small { font-size: 0.74rem; color: var(--text-secondary); }
  .who { display: flex; flex-wrap: wrap; justify-content: center; gap: 6px 22px; margin-top: 14px; font-size: 0.86rem; color: var(--text-secondary); }
  .who span { display: inline-flex; align-items: center; gap: 7px; }
  .who svg { width: 14px; height: 14px; overflow: visible; }
  .key-other { fill: #b3b9c8; }
</style>
