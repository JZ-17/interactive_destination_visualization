<script>
  /**
   * What two cities talk about, drawn like how they sell: one row per theme, a
   * dot per city at mentions per 1,000 words, from zero. A comparison, not a
   * label, so no 1.5× bar. Filled dot vs open ring, since two cities can share a
   * ticket colour. `compact` is the globe's narrow column, labels above rows.
   */
  import { scaleLinear } from 'd3-scale';
  import ArchetypeEmblem from './ArchetypeEmblem.svelte';
  import { THEMES, VOICE_TICKET, ARCHETYPE_OF_THEME, THEME_SHORT, THEME_BLURB } from './data.js';

  /** `b` may be null: one city alone draws its dots with no links, and a
      second city adds its rings and the line between them. */
  let { a, b = null, compact = false } = $props();
  let both = $derived(b ? [a, b] : [a]);

  let width = $state(760);
  let narrow = $derived(compact || width < 620);
  let labelW = $derived(narrow ? 0 : 266);
  const ROW = 44;
  const M = { top: 26, right: 18, bottom: 40, left: 18 };

  let rows = $derived(
    [...THEMES].sort(
      (p, q) => Math.max(...both.map((c) => c.themes[q])) - Math.max(...both.map((c) => c.themes[p]))
    )
  );

  let x = $derived(
    scaleLinear()
      .domain([0, Math.max(10, ...THEMES.flatMap((t) => [a.themeMean[t], ...both.map((c) => c.themes[t])]))])
      .range([labelW + M.left, width - M.right])
      .nice()
  );
  /* The ring widens only when the two marks overlap, so the dot shows inside
     it. The link runs between their edges, never into either mark. */
  const R = 5.5;
  const RING = 4.5;
  const RING_W = 2;
  const WIDE = 9.5;
  function marks(xa, xb) {
    const d = xb - xa;
    const together = Math.abs(d) < 4;
    const ring = together ? WIDE : RING;
    const room = R + RING + RING_W / 2;
    const s = Math.sign(d);
    return {
      ring,
      link: !together && Math.abs(d) > room ? { x1: xa + s * R, x2: xb - s * (RING + RING_W / 2) } : null
    };
  }

  let ticks = $derived(x.ticks(5));
  let rowH = $derived(narrow ? ROW + 16 : ROW);
  let height = $derived(M.top + rows.length * rowH + M.bottom);
  const rowY = (i, h) => M.top + i * h + h - 16;

  /** The theme the two cities differ on most, for the heading. */
  let gap = $derived(
    b ? [...THEMES].sort((p, q) => Math.abs(a.themes[q] - b.themes[q]) - Math.abs(a.themes[p] - b.themes[p]))[0] : null
  );
  let ahead = $derived(b && a.themes[gap] < b.themes[gap] ? b : a);
  let behind = $derived(ahead === a ? b : a);
  /** On its own, the theme the city mentions most. */
  let top = $derived(rows[0]);


  /** The theme whose bubble is pinned open by a click; hover handles a mouse. */
  let openTheme = $state(null);

  /** The hovered mark's tooltip, in the site's one tooltip style. */
  let tip = $state(null);
  const show = (x, y, city, text) => (tip = { x, y, city, text });

  let colorA = $derived(VOICE_TICKET[a.personality]);
  let colorB = $derived(b ? VOICE_TICKET[b.personality] : null);
</script>

<div class="duel" class:compact>
  <h2 class="headline">{b ? `What ${a.city} and ${b.city} talk about` : `What ${a.city} talks about`}</h2>
  <p class="intro">
    {#if b}
      The widest gap is <strong>{gap}</strong>: {ahead.city} at {ahead.themes[gap].toFixed(1)},
      {behind.city} at {behind.themes[gap].toFixed(1)} mentions per 1,000 words.
    {:else}
      It mentions <strong>{top}</strong> most, {a.themes[top].toFixed(1)} times per 1,000 words.
    {/if}
  </p>

  <div class="board">
  <h3 class="card-title">How often each theme comes up</h3>
  <p class="card-hint">
    Each row is one theme, placed by how often each site mentions it per 1,000 words.
    Each row is named for the label that theme awards; hover one to read what it counts.
  </p>

  <div class="plot" bind:clientWidth={width} style="height:{height}px">
    <svg {width} {height} role="img" aria-label="{b ? `${a.city} and ${b.city}` : a.city} on ten themes, in mentions per 1,000 words">
      {#each ticks as t (t)}
        <line class="grid" class:zero={t === 0} x1={x(t)} x2={x(t)} y1={M.top - 8} y2={height - M.bottom + 4} />
        <text class="tick" x={x(t)} y={height - M.bottom + 18} text-anchor="middle">{t}</text>
      {/each}
      <text class="axis" x={(x.range()[0] + x.range()[1]) / 2} y={height - 6} text-anchor="middle">mentions per 1,000 words</text>

      {#each rows as t, i (t)}
        {@const y = rowY(i, rowH)}
        <!-- The fifty-city average for this theme, a short dashed mark on its row. -->
        <line class="avg-mark" x1={x(a.themeMean[t])} x2={x(a.themeMean[t])} y1={y - 9} y2={y + 9} />
        {@const m = b ? marks(x(a.themes[t]), x(b.themes[t])) : null}
        {#if m?.link}<line class="link" x1={m.link.x1} x2={m.link.x2} y1={y} y2={y} />{/if}
        <circle cx={x(a.themes[t])} cy={y} r={R} fill={colorA} role="presentation"
          onmouseenter={() => show(x(a.themes[t]), y, a.city, `${t}: ${a.themes[t].toFixed(1)} per 1,000 words`)}
          onmouseleave={() => (tip = null)} />
        {#if b}
          <circle cx={x(b.themes[t])} cy={y} r={m.ring} fill="none" stroke={colorB} stroke-width={RING_W} pointer-events="all" role="presentation"
            onmouseenter={() => show(x(b.themes[t]), y, b.city, `${t}: ${b.themes[t].toFixed(1)} per 1,000 words`)}
            onmouseleave={() => (tip = null)} />
        {/if}
      {/each}
    </svg>
    {#if tip}<div class="site-tip" style="left:{tip.x}px; top:{tip.y}px"><strong>{tip.city}</strong> · {tip.text}</div>{/if}

    {#each rows as t, i (t)}
      {@const y = rowY(i, rowH)}
      <!-- A button, not a div: the definition has to reach the keyboard and
           touch too. The same bubble as the single-city theme chart, so a theme
           means the same thing on both. -->
      <button
        class="label"
        class:narrow
        class:open={openTheme === t}
        style="top:{narrow ? y - 37 : y - 17}px"
        aria-describedby="duel-theme-{i}"
        aria-expanded={openTheme === t}
        onclick={() => (openTheme = openTheme === t ? null : t)}
      >
        <!-- Beside the globe there is no room for the emblem and the gloss,
             so the row keeps the name and its theme; the bubble carries both. -->
        {#if !compact}<span class="mini"><ArchetypeEmblem name={ARCHETYPE_OF_THEME[t]} /></span>{/if}
        <!-- Named for the label the theme awards, as the single-city theme
             chart names its rows, so the two read the same way. -->
        <span class="text">
          <strong class:lead={both.some((c) => c.dominantTheme === t && c.archetype !== 'The All-Rounder')}
            >{ARCHETYPE_OF_THEME[t]}</strong
          >
          <small>{compact ? t : `${t} \u00b7 ${THEME_SHORT[t]}`}</small>
        </span>
        <!-- Below the first row, above the rest, so it never leaves the card. -->
        <span class="site-tip tip" class:down={i === 0} id="duel-theme-{i}" role="tooltip"
          ><strong>{ARCHETYPE_OF_THEME[t]}</strong> is what a city is called when it leads on {t},
          which counts words like {THEME_BLURB[t]}.</span
        >
      </button>
    {/each}
  </div>
  <p class="who">
    <span><i class="dot" style="background:{colorA}"></i>{a.city}</span>
    {#if b}<span><i class="dot ring" style="border-color:{colorB}"></i>{b.city}</span>{/if}
    <span class="avg-key"><svg width="10" height="16" aria-hidden="true"><line x1="5" x2="5" y1="1" y2="15" /></svg>fifty-city average for each theme</span>
  </p>
  </div>
</div>

<style>
  .duel { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  .headline {
    margin: 0;
    font-family: var(--display);
    font-size: var(--scene-h2);
    font-weight: 400;
    letter-spacing: -0.01em;
    line-height: 1.1;
    text-wrap: balance;
  }
  .intro strong { font-weight: 700; color: var(--text-primary); }
  .intro { margin-top: 8px; font-size: 1rem; line-height: 1.5; color: var(--text-secondary); }
  .board {
    --surface: #fff;
    margin-top: 28px;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  .who { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 8px 24px; margin-top: 14px; font-family: var(--display); font-size: 1.05rem; }
  .who span { display: inline-flex; align-items: center; gap: 8px; }
  .who .avg-key { gap: 7px; color: var(--text-secondary); }
  /* The fifty-city average: a short solid notch on each row. */
  .avg-key line, .avg-mark { stroke: #7d8296; stroke-width: 2; stroke-linecap: round; }
  .dot { width: 14px; height: 14px; border-radius: 50%; display: inline-block; box-sizing: border-box; }
  .dot.ring { background: none; border: 2.5px solid; }
  .plot { position: relative; margin-top: 8px; }
  .plot > svg { position: absolute; inset: 0; overflow: visible; }
  .grid { stroke: rgba(25, 30, 59, 0.1); }
  .grid.zero { stroke: rgba(25, 30, 59, 0.5); }
  .tick, .axis { font-size: 11px; fill: var(--text-secondary); }
  .link { stroke: rgba(25, 30, 59, 0.3); stroke-width: 2; }
  .label {
    position: absolute;
    left: 0;
    display: flex;
    align-items: center;
    gap: 8px;
    height: 34px;
    /* Reset the button; .label.narrow still wins on its own background. */
    padding: 0;
    border: none;
    background: none;
    text-align: left;
    cursor: pointer;
  }
  .label:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 3px; border-radius: 6px; }
  .label:hover .text strong, .label.open .text strong, .label:focus-visible .text strong {
    text-decoration: underline solid;
    text-decoration-color: currentColor;
  }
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
  .label:hover .tip, .label:focus-visible .tip, .label.open .tip { opacity: 1; visibility: visible; }
  .tip strong { font-size: 1em; font-weight: 700; color: var(--text-primary); }
  @media (prefers-reduced-motion: reduce) {
    .tip { transition: none; }
  }
  .label.narrow { height: 24px; }
  .mini { flex: none; width: 24px; height: 24px; color: var(--text-secondary); }
  /* The gap is the underline's clearance: without it the dots land on the
     gloss below. .narrow sets its own gap for the one-line layout. */
  .text { display: flex; flex-direction: column; gap: 3px; line-height: 1.15; }
  .narrow .text { flex-direction: row; align-items: baseline; gap: 6px; padding-right: 6px; background: var(--surface, #f3f6fb); }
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
  .text strong.lead { font-weight: 700; }
  .text small { font-size: 0.7rem; color: var(--text-secondary); }

  /* Beside the globe: already on the globe's white background, so no card of
     its own, and a heading sized to a column a third as wide. */
  .compact { width: 100%; padding-inline: 0; }
  .compact .headline { max-width: none; font-size: clamp(1.15rem, 1.6vw, 1.4rem); }
  .compact .board { margin-top: 12px; padding: 0; border-radius: 0; background: none; box-shadow: none; }
  .compact .who { font-size: 0.92rem; gap: 6px 16px; }
</style>
