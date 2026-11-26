<script>
  /**
   * The words two cities share, and which of them each one leans on.
   *
   * Every content word both descriptions write, placed by how much more often
   * each city writes it than the fifty do on average (its rate in the city's
   * own text over its rate across all fifty). Both axes are logarithmic, so
   * twice as often is the same step anywhere. On the dashed diagonal the two
   * lean on a word equally; off it, one city leans harder. Words far out on
   * both axes are the pair's shared, unusual vocabulary.
   *
   * Points are one neutral ink: they are words, not cities, so they take no
   * ticket colour. The most over-used are labelled; the rest name themselves
   * on hover.
   */
  import { scaleLog } from 'd3-scale';

  let { a, b, cloudIndex } = $props();

  let W = $state(760);
  let H = $derived(Math.max(300, Math.min(460, W * 0.62)));
  const M = { top: 16, right: 24, bottom: 48, left: 58 };

  /** Every word's count across all fifty, and each city's total, once. */
  let corpus = $derived.by(() => {
    const count = new Map();
    const total = new Map();
    let all = 0;
    for (const [city, words] of cloudIndex.perCity) {
      let t = 0;
      for (const [w, n] of words) {
        count.set(w, (count.get(w) ?? 0) + n);
        t += n;
      }
      total.set(city, t);
      all += t;
    }
    return { count, total, all };
  });

  let points = $derived.by(() => {
    const wa = cloudIndex.perCity.get(a.city);
    const wb = cloudIndex.perCity.get(b.city);
    if (!wa || !wb) return [];
    const over = (n, city, w) => (n / corpus.total.get(city)) / (corpus.count.get(w) / corpus.all);
    return [...wa.keys()]
      .filter((w) => wb.has(w))
      .map((w) => ({ word: w, x: over(wa.get(w), a.city, w), y: over(wb.get(w), b.city, w) }))
      .sort((p, q) => q.x * q.y - p.x * p.y);
  });

  let lo = $derived(Math.min(0.5, ...points.flatMap((p) => [p.x, p.y])) / 1.2);
  let hi = $derived(Math.max(4, ...points.flatMap((p) => [p.x, p.y])) * 1.2);
  let x = $derived(scaleLog().base(2).domain([lo, hi]).range([M.left, W - M.right]));
  let y = $derived(scaleLog().base(2).domain([lo, hi]).range([H - M.bottom, M.top]));
  let ticks = $derived(
    [0.5, 1, 2, 4, 8, 16, 32, 64, 128].filter((t) => t >= lo && t <= hi)
  );
  const fmt = (t) => (t < 1 ? '½×' : `${t}×`);

  /** Labels for the most over-used words, skipping any that would collide. */
  let labelled = $derived.by(() => {
    const placed = [];
    for (const p of points.slice(0, 18)) {
      const px = x(p.x);
      const py = y(p.y);
      if (placed.some((q) => Math.abs(q.py - py) < 13 && Math.abs(q.px - px) < 70)) continue;
      placed.push({ ...p, px, py });
      if (placed.length >= 10) break;
    }
    return placed;
  });
</script>

<figure class="board">
  <h3>The words they share, and who leans on them</h3>
  <p class="sub">
    Each dot is a word both sites write, placed by how much more often each uses it than the
    fifty do on average. On the dashed line they lean on it equally.
  </p>

  {#if points.length}
    <div class="plot" bind:clientWidth={W}>
      <svg width={W} height={H} role="img" aria-label="{points.length} words {a.city} and {b.city} share, by how much each over-uses them">
        {#each ticks as t (t)}
          <line class="grid" class:one={t === 1} x1={x(t)} x2={x(t)} y1={M.top} y2={H - M.bottom} />
          <line class="grid" class:one={t === 1} x1={M.left} x2={W - M.right} y1={y(t)} y2={y(t)} />
          <text class="tick" x={x(t)} y={H - M.bottom + 16} text-anchor="middle">{fmt(t)}</text>
          <text class="tick" x={M.left - 8} y={y(t) + 4} text-anchor="end">{fmt(t)}</text>
        {/each}
        <line class="diag" x1={x(lo)} y1={y(lo)} x2={x(hi)} y2={y(hi)} />
        <text class="axis" x={(M.left + W - M.right) / 2} y={H - 8} text-anchor="middle">{a.city}: times the fifty-city rate</text>
        <text class="axis" transform="translate(14 {(M.top + H - M.bottom) / 2}) rotate(-90)" text-anchor="middle">{b.city}: times the fifty-city rate</text>

        {#each points as p (p.word)}
          <circle class="pt" cx={x(p.x)} cy={y(p.y)} r="4.5"><title>{p.word}: {p.x.toFixed(1)}× for {a.city}, {p.y.toFixed(1)}× for {b.city}</title></circle>
        {/each}
        {#each labelled as p (p.word)}
          <text class="word" x={p.px + 7} y={p.py + 4}>{p.word}</text>
        {/each}
      </svg>
    </div>
  {:else}
    <p class="none">{a.city} and {b.city} share no words beyond the everyday ones.</p>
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
  .plot { width: 100%; margin-top: 14px; }
  svg { display: block; overflow: visible; }
  .grid { stroke: rgba(25, 30, 59, 0.08); }
  .grid.one { stroke: rgba(25, 30, 59, 0.3); }
  .diag { stroke: rgba(25, 30, 59, 0.45); stroke-dasharray: 4 4; }
  .tick, .axis { font-size: 11px; fill: var(--text-secondary); }
  .pt { fill: rgba(25, 30, 59, 0.55); stroke: #fff; stroke-width: 1.5; }
  .pt:hover { fill: var(--text-primary); }
  .word { font-size: 12px; fill: var(--text-primary); paint-order: stroke; stroke: #fff; stroke-width: 4; stroke-linejoin: round; pointer-events: none; }
  .none { margin-top: 12px; color: var(--text-secondary); }
</style>
