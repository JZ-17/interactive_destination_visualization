<script>
  /**
   * How two cities sell: one row per move, a dot per city at uses per 1,000
   * words, from zero. A comparison, not a label, so no 1.5× line. Filled dot vs
   * open ring, so the two differ by shape as well as colour.
   */
  import { scaleLinear } from 'd3-scale';
  import Emblem from './Emblem.svelte';
  import { PERSONALITIES, VOICE_BLURB, VOICE_SHORT, VOICE_TICKET, voiceRate } from './data.js';

  let { a, b } = $props();
  /** How often a city uses a pitch, per 1,000 words. */
  const rate = (c, p) => voiceRate(c, p);
  /** The fifty-city average for a pitch, per 1,000 words (its columns' means summed). */
  const moveMean = (p) => (a.voiceTerms?.[p] ?? []).reduce((s, t) => s + t.avg, 0);

  let width = $state(760);
  let narrow = $derived(width < 620);
  let labelW = $derived(narrow ? 0 : 240);
  const ROW = 44;
  const M = { top: 26, right: 18, bottom: 40, left: 18 };

  let rows = $derived(
    [...PERSONALITIES].sort(
      (p, q) => Math.max(rate(b, q), rate(a, q)) - Math.max(rate(b, p), rate(a, p))
    )
  );

  let extent = $derived.by(() => {
    const vals = PERSONALITIES.flatMap((p) => [rate(a, p), rate(b, p), moveMean(p)]);
    return [0, Math.max(5, ...vals)];
  });
  let x = $derived(
    scaleLinear().domain(extent).range([labelW + M.left, width - M.right]).nice()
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

  /** The move the two cities differ on most, for the heading. */
  let gap = $derived(
    [...PERSONALITIES].sort((p, q) => Math.abs(rate(a, q) - rate(b, q)) - Math.abs(rate(a, p) - rate(b, p)))[0]
  );
  let ahead = $derived(rate(a, gap) >= rate(b, gap) ? a : b);
  let behind = $derived(ahead === a ? b : a);


  /** The pitch whose bubble is pinned open by a click; hover handles a mouse. */
  let openMove = $state(null);

  /** The hovered mark's tooltip, in the site's one tooltip style. */
  let tip = $state(null);
  const show = (x, y, city, text) => (tip = { x, y, city, text });

  let colorA = $derived(VOICE_TICKET[a.personality]);
  let colorB = $derived(VOICE_TICKET[b.personality]);
</script>

<div class="voices">
  <h2 class="headline">How {a.city} and {b.city} sell</h2>
  <p class="intro">
    The widest gap is <strong>{gap.replace(/^The /, '')}</strong>: {ahead.city} at {rate(ahead, gap).toFixed(1)},
    {behind.city} at {rate(behind, gap).toFixed(1)} uses per 1,000 words.
  </p>

  <div class="board">
  <h3 class="card-title">How often each sales pitch comes up</h3>
  <p class="card-hint">
    Each row is one sales pitch, placed by how often each site uses it per 1,000 words.
    Hover a pitch name to read what it means.
  </p>

  <div class="plot" bind:clientWidth={width} style="height:{height}px">
    <svg {width} {height} role="img" aria-label="{a.city} and {b.city} on nine selling moves, in uses per 1,000 words">
      {#each ticks as t (t)}
        <line class="grid" class:zero={t === 0} x1={x(t)} x2={x(t)} y1={M.top - 8} y2={height - M.bottom + 4} />
        <text class="tick" x={x(t)} y={height - M.bottom + 18} text-anchor="middle">{t}</text>
      {/each}
      <text class="axis" x={(x.range()[0] + x.range()[1]) / 2} y={height - 6} text-anchor="middle">uses per 1,000 words</text>

      {#each rows as p, i (p)}
        {@const y = rowY(i, rowH)}
        <!-- The fifty-city average for this pitch, a short dashed mark on its row. -->
        <line class="avg-mark" x1={x(moveMean(p))} x2={x(moveMean(p))} y1={y - 9} y2={y + 9} />
        {@const m = marks(x(rate(a, p)), x(rate(b, p)))}
        {#if m.link}<line class="link" x1={m.link.x1} x2={m.link.x2} y1={y} y2={y} />{/if}
        <circle cx={x(rate(a, p))} cy={y} r={R} fill={colorA} role="presentation"
          onmouseenter={() => show(x(rate(a, p)), y, a.city, `${p.replace(/^The /, '')}: ${rate(a, p).toFixed(1)} per 1,000 words`)}
          onmouseleave={() => (tip = null)} />
        <circle cx={x(rate(b, p))} cy={y} r={m.ring} fill="none" stroke={colorB} stroke-width={RING_W} pointer-events="all" role="presentation"
          onmouseenter={() => show(x(rate(b, p)), y, b.city, `${p.replace(/^The /, '')}: ${rate(b, p).toFixed(1)} per 1,000 words`)}
          onmouseleave={() => (tip = null)} />
      {/each}
    </svg>
    {#if tip}<div class="site-tip" style="left:{tip.x}px; top:{tip.y}px"><strong>{tip.city}</strong> · {tip.text}</div>{/if}

    {#each rows as p, i (p)}
      {@const y = rowY(i, rowH)}
      <!-- A button, not a div: the definition has to reach the keyboard and
           touch too. The same bubble as the single-city chart, so a pitch means
           the same thing on both. -->
      <button
        class="label"
        class:narrow
        class:open={openMove === p}
        style="top:{narrow ? y - 37 : y - 17}px"
        aria-describedby="duel-voice-{i}"
        aria-expanded={openMove === p}
        onclick={() => (openMove = openMove === p ? null : p)}
      >
        <span class="mini"><Emblem name={p} /></span>
        <span class="text">
          <strong class:lead={a.personality === p || b.personality === p}>{p.replace('The ', '')}</strong>
          <small>{VOICE_SHORT[p]}</small>
        </span>
        <!-- Below the first row, above the rest, so it never leaves the card. -->
        <span class="site-tip tip" class:down={i === 0} id="duel-voice-{i}" role="tooltip"
          ><strong>{p}</strong> {VOICE_BLURB[p]}.</span
        >
      </button>
    {/each}
  </div>
  <p class="who">
    <span><i class="dot" style="background:{colorA}"></i>{a.city}</span>
    <span><i class="dot ring" style="border-color:{colorB}"></i>{b.city}</span>
    <span class="avg-key"><svg width="10" height="16" aria-hidden="true"><line x1="5" x2="5" y1="1" y2="15" /></svg>fifty-city average for each pitch</span>
  </p>
  </div>
</div>

<style>
  .voices { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  .headline {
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
  .text small { font-size: 0.72rem; color: var(--text-secondary); }
</style>
