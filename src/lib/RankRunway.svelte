<script>
  /**
   * Every city as one dot along the measure, so the shape of the ranking and
   * where your cities stand in it are visible before reading a single card.
   * Dots stack where values coincide. Position is the value and colour is
   * category, nothing else: a plain dot in blue or amber. The reader's cities
   * are the one exception, their ticket colour inside a ring in their
   * category colour, flagged and named.
   */
  import { scaleLinear } from 'd3-scale';

  let {
    cities = [],
    measure,
    picks = [],
    /** The reader's cities and their ticket colours. */
    spots = new Map(),
    hoveredCity = null,
    onhover = () => {}
  } = $props();

  let width = $state(900);
  const STACK_H = 84;
  const M = { top: 52, right: 14, bottom: 42, left: 14 };
  const height = M.top + STACK_H + M.bottom;
  const BIN = 11;

  let x = $derived(
    scaleLinear()
      // From zero for a rate; from below zero for a score that can be negative.
      .domain([Math.min(0, ...cities.map(measure.get)), Math.max(1e-9, ...cities.map(measure.get))])
      .range([M.left, width - M.right])
      .nice()
  );
  let ticks = $derived(x.ticks(width < 520 ? 4 : 8));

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
      <text class="tick" x={x(t)} y={M.top + STACK_H + 21} text-anchor="middle">{t}</text>
    {/each}
    <text class="unit" x={M.left} y={height - 4}>{measure.label}, {measure.unit}</text>
    {#if x.domain()[0] < 0}
      <!-- The fifty-city average, when the scale runs either side of it. -->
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
        >
          {#if d.city.category === 'hidden'}
            <path class="ring" d="M{d.x} {d.y - 7} L{d.x + 7} {d.y} L{d.x} {d.y + 7} L{d.x - 7} {d.y} Z" />
          {:else}
            <circle class="ring" cx={d.x} cy={d.y} r="6.2" />
          {/if}
        </g>
      {/if}
    {/each}

    {#each flags as f (f.city.city)}
      <line class="flagpole" x1={f.x} x2={f.x} y1={f.y} y2={M.top - 10 - f.lift} />
      <g class="held" class:gem={f.city.category === 'hidden'} role="presentation">
        {#if f.city.category === 'hidden'}
          <path class="ring" d="M{f.x} {f.y - 10} L{f.x + 10} {f.y} L{f.x} {f.y + 10} L{f.x - 10} {f.y} Z" />
          <path class="core" d="M{f.x} {f.y - 6} L{f.x + 6} {f.y} L{f.x} {f.y + 6} L{f.x - 6} {f.y} Z" style="fill:{spots.get(f.city.city) ?? 'var(--text-primary)'}" />
        {:else}
          <circle class="ring" cx={f.x} cy={f.y} r="9" />
          <circle class="core" cx={f.x} cy={f.y} r="5.4" style="fill:{spots.get(f.city.city) ?? 'var(--text-primary)'}" />
        {/if}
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
  /* Category is the mark's shape, circle or diamond, in one quiet ink; the
     reader's own cities are the only colour, their ticket core inside a ring.
     The surface-coloured edge separates marks that stack. */
  /* Read-only: hovering names a city; nothing here starts a comparison. */
  .dot, .held { cursor: default; }
  .ring { fill: #8d95aa; stroke: var(--surface, #f3f6fb); stroke-width: 1.2; }
  .held .ring { fill: #fff; }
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
