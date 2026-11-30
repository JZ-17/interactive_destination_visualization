<script>
  /**
   * Every city as one dot along the measure, so the shape of the ranking and
   * where your cities stand in it are visible before reading a single card.
   * Dots stack where values coincide. Position is the value and colour is
   * category, nothing else: a plain dot in blue or amber. The reader's cities
   * are the one exception, their ticket colour inside a ring in their
   * category colour, flagged and named.
   *
   * A measure marked `log` is spaced in tenfold steps (see measureScale).
   */
  import { measureScale } from './data.js';

  let {
    cities = [],
    measure,
    picks = [],
    /** The reader's cities and their ticket colours. */
    spots = new Map(),
    hoveredCity = null,
    onhover = () => {},
    onpick = () => {}
  } = $props();

  let width = $state(900);
  const STACK_H = 84;
  const M = { top: 52, right: 14, bottom: 42, left: 14 };
  const height = M.top + STACK_H + M.bottom;
  const BIN = 11;

  let axis = $derived(measureScale(measure, cities.map(measure.get), [M.left, width - M.right]));
  let x = $derived(axis.scale);
  let ticks = $derived(measure.log || width >= 520 ? axis.ticks : x.ticks(4));
  const tickText = (t) =>
    measure.log && t >= 1e6 ? `${t / 1e6}M` : measure.log && t >= 1e3 ? `${t / 1e3}k` : t.toLocaleString('en-US');
  const say = (c) => (measure.fmt ? measure.fmt(measure.get(c)) : measure.get(c).toFixed(1));

  let dots = $derived.by(() => {
    const bins = new Map();
    for (const c of cities) {
      const key = Math.round(x(measure.get(c)) / BIN);
      if (!bins.has(key)) bins.set(key, []);
      bins.get(key).push(c);
    }
    const tallest = Math.max(1, ...[...bins.values()].map((b) => b.length));
    const step = Math.min(13, STACK_H / tallest);
    const out = [];
    for (const group of bins.values()) {
      group.forEach((c, i) => {
        out.push({ city: c, x: x(measure.get(c)), y: M.top + STACK_H - 5 - i * step });
      });
    }
    return out;
  });

  /** Labels for the held cities; the second steps up if they would collide. */
  let flags = $derived.by(() => {
    const held = dots.filter((d) => picks.includes(d.city.city)).sort((p, q) => p.x - q.x);
    return held.map((d, i) => ({
      ...d,
      lift: i === 1 && Math.abs(held[1].x - held[0].x) < 110 ? 18 : 0,
      anchor: d.x < 60 ? 'start' : d.x > width - 60 ? 'end' : 'middle'
    }));
  });

  let hoverDot = $derived(
    dots.find((d) => d.city.city === hoveredCity && !picks.includes(d.city.city)) ?? null
  );
</script>

<div class="runway" bind:clientWidth={width}>
  <svg {width} {height} role="img" aria-label="All {cities.length} cities along {measure.label}, {measure.unit}">
    <line class="base" x1={M.left} x2={width - M.right} y1={M.top + STACK_H + 3} y2={M.top + STACK_H + 3} />
    {#each ticks as t (t)}
      <line class="tickmark" x1={x(t)} x2={x(t)} y1={M.top + STACK_H + 3} y2={M.top + STACK_H + 8} />
      <text class="tick" x={x(t)} y={M.top + STACK_H + 21} text-anchor="middle">{tickText(t)}</text>
    {/each}
    <text class="unit" x={M.left} y={height - 4}>{measure.unit}{measure.log ? ', spaced in tenfold steps' : ''}</text>
    {#if x.domain()[0] < 0}
      <!-- Zero, when the scale runs either side of it. -->
      <line class="avg" x1={x(0)} x2={x(0)} y1={M.top - 6} y2={M.top + STACK_H + 3} />
    {/if}

    {#each dots as d (d.city.city)}
      {#if !picks.includes(d.city.city)}
        <g
          class="dot"
          class:gem={d.city.category === 'hidden'}
          class:hovered={hoveredCity === d.city.city}
          role="presentation"
          onmouseenter={() => onhover(d.city.city)}
          onmouseleave={() => onhover(null)}
          onclick={() => onpick(d.city.city)}
        >
          <title>{d.city.city}: {say(d.city)}</title>
          <circle class="ring" cx={d.x} cy={d.y} r="6.2" />
        </g>
      {/if}
    {/each}

    {#each flags as f (f.city.city)}
      <line class="flagpole" x1={f.x} x2={f.x} y1={f.y} y2={M.top - 10 - f.lift} />
      <g class="held" class:gem={f.city.category === 'hidden'} role="presentation" onclick={() => onpick(f.city.city)}>
        <title>{f.city.city}: {say(f.city)}</title>
        <circle class="ring" cx={f.x} cy={f.y} r="9" />
        <circle class="core" cx={f.x} cy={f.y} r="5.4" style="fill:{spots.get(f.city.city) ?? 'var(--text-primary)'}" />
      </g>
      <text class="flag" x={f.x} y={M.top - 14 - f.lift} text-anchor={f.anchor}>{f.city.city}</text>
    {/each}

    {#if hoverDot}
      <text class="hover-label" x={hoverDot.x} y={hoverDot.y - 10} text-anchor="middle">{hoverDot.city.city}</text>
    {/if}
  </svg>
</div>

<style>
  .runway { width: 100%; }
  svg { display: block; overflow: visible; }
  .base { stroke: var(--axis); }
  .tickmark { stroke: var(--axis); }
  .tick, .unit { font-size: 11px; fill: var(--text-secondary); }
  .avg { stroke: var(--axis); stroke-dasharray: 3 3; }
  /* The dot is the category. The page-coloured edge separates dots that
     stack; a held city's ticket core sits inside its ring behind a white gap. */
  .dot, .held { cursor: pointer; }
  .ring { fill: var(--big); stroke: var(--surface, #f3f6fb); stroke-width: 1.2; }
  .gem .ring { fill: var(--gem); }
  .core { stroke: #fff; stroke-width: 1.1; }
  .dot.hovered .ring { stroke: var(--text-primary); stroke-width: 2; }
  .held .ring { stroke: var(--text-primary); stroke-width: 2.5; }
  .flagpole { stroke: var(--text-primary); stroke-width: 1.2; }
  /* The halo keeps a neighbour's flagpole off the letters. */
  .flag {
    font-family: var(--display); font-size: 16px; fill: var(--text-primary);
    paint-order: stroke; stroke: var(--surface, #f3f6fb); stroke-width: 5; stroke-linejoin: round;
  }
  .hover-label {
    font-size: 12px; font-weight: 650; fill: var(--text-primary);
    paint-order: stroke; stroke: var(--surface, #f3f6fb); stroke-width: 4; stroke-linejoin: round;
    pointer-events: none;
  }
</style>
