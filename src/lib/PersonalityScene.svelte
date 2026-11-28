<script>
  /**
   * A city's personality, proved with quotes from its own site, beside a bar
   * profile of all nine moves as times the average, with lines at 1x and the
   * 1.5x floor. An Understated city gets no quotes: proving a move it barely
   * makes would overstate it. A label carried by one or two words is flagged.
   */
  import { scaleLinear } from 'd3-scale';
  import { PERSONALITIES, VOICE_BLURB, VOICE_SHORT, VOICE_FLOOR, VOICE_RATE_FLOOR, voiceRate, voiceQuotes } from './data.js';
  import Emblem from './Emblem.svelte';

  let { city } = $props();

  const THRESHOLD = VOICE_FLOOR;

  let under = $derived(city.personality === 'The Understated');
  // Moves under VOICE_RATE_FLOOR cannot define the city, so they sit below a
  // rule; the longest bar above it is the label.
  let moves = $derived(
    PERSONALITIES.map((p) => ({ p, v: city.voiceRatio[p], ok: voiceRate(city, p) >= VOICE_RATE_FLOOR }))
      .sort((a, b) => b.ok - a.ok || b.v - a.v)
  );
  let counted = $derived(moves.filter((m) => m.ok));
  let lead = $derived(under ? (counted[0] ?? moves[0]).p : city.personality);
  let leadScore = $derived(city.voiceRatio[lead]);
  let quotes = $derived(under ? [] : voiceQuotes(city, lead, 2));

  /** The source column that most sets the city apart on its leading move. */
  let best = $derived(
    under ? null : [...(city.voiceTerms?.[lead] ?? [])]
      .filter((t) => t.count > 0)
      .sort((a, b) => b.rate / (b.avg || 1) - a.rate / (a.avg || 1))[0] ?? null
  );
  let thin = $derived(!!best && best.count <= 2 && city.wordCount < 400);

  /** The move whose bubble is pinned open by a click; hover handles a mouse. */
  let openMove = $state(null);

  // The same figures the move's bar shows in the chart below.
  let distinct = $derived(under ? [] : (city.voiceTerms?.[lead] ?? []));
  let used = $derived(distinct.filter((t) => t.count > 0));
  let total = $derived(used.reduce((s, t) => s + t.count, 0));
  let passRate = $derived(distinct.reduce((s, t) => s + t.rate, 0));
  let moveAvg = $derived(distinct.reduce((s, t) => s + t.avg, 0));
  let shownHits = $derived(quotes.reduce((n, parts) => n + parts.filter((p) => p.hit).length, 0));
  let more = $derived(Math.max(0, total - shownHits));
  const words = (n) => n.toLocaleString('en-US');

  // Drawn at the card's real width, so labels keep their size. On a narrow
  // screen each label sits above its bar.
  let W = $state(900);
  let narrow = $derived(W < 620);
  let labelW = $derived(narrow ? 0 : 240);
  let ROW = $derived(narrow ? 58 : 44);
  const M = { top: 4, right: 44, bottom: 44 };
  const GAP = 62; // the divider band between the two groups
  let layout = $derived.by(() => {
    const split = counted.length > 0 && counted.length < moves.length;
    const divider = split ? M.top + counted.length * ROW + 10 : null;
    return {
      divider,
      tops: moves.map((m, i) => M.top + i * ROW + (split && !m.ok ? GAP : 0))
    };
  });
  let H = $derived(M.top + moves.length * ROW + (layout.divider ? GAP : 0) + M.bottom);
  let x = $derived(
    scaleLinear()
      .domain([0, Math.max(2.5, ...moves.map((m) => m.v)) * 1.04])
      .range([labelW + 18, W - M.right])
  );
  const barY = (i) => layout.tops[i] + (narrow ? ROW - 24 : ROW / 2 - 8);
</script>

<section class="persona-scene">
  <header>
    <!-- The other half of the pair the archetype scene opened. -->
    <p class="kicker">How it sells · label 2 of 2</p>
    <h2>{city.city} is <span class="persona">{city.personality}</span></h2>
    <p class="lede">
      {#if under}
        No sales pitch stands out. Its strongest, <strong>{lead}</strong>, comes up {leadScore.toFixed(1)}× as
        often as on the average site, under the {THRESHOLD}× bar we set for calling a pitch a city’s own.
      {:else}
        It {VOICE_BLURB[lead]}, {city.voiceRatio[lead].toFixed(1)} times as often as the average site.
      {/if}
    </p>
  </header>

  {#if quotes.length && total}
    <!-- The multiple is in the lede, so the pass carries the count and two rates. -->
    <div class="pass" style="--pass:var(--ticket)">
      <div class="pass-stub">
        <div class="stub-top">
          <p class="count">{words(total)}</p>
          <p class="what">mentioned in {words(city.wordCount)} words</p>
        </div>
        <div class="fields">
          <div><span class="k">Per 1,000 words</span><span class="v">{passRate.toFixed(1)}</span></div>
          <div><span class="k">Average site</span><span class="v">{moveAvg.toFixed(1)}</span></div>
        </div>
      </div>
      <div class="pass-body">
        <p class="k">In its own words</p>
        {#each quotes as parts, i (i)}
          <blockquote>“{#each parts as part, j (j)}{#if part.hit}<strong>{part.text}</strong>{:else}{part.text}{/if}{/each}”</blockquote>
        {/each}
        {#if more}
          <p class="more">and {more} more like {more === 1 ? 'this' : 'these'} on {city.city}’s site</p>
        {/if}
      </div>
    </div>
    {#if thin}
      <p class="caveat">
        {city.city}’s description is {words(city.wordCount)} words long, so
        {best.count === 1 ? 'a single word' : 'two words'} can carry the whole label.
      </p>
    {/if}
  {/if}

  <figure class="profile">
    <figcaption>
      <h3 class="card-title">Each sales pitch against the fifty-city average</h3>
      <p class="card-hint">
        Each bar is how often {city.city} uses a sales pitch (per 1,000 words), as a multiple of
        the fifty-city average for that pitch. Hover a pitch name to read what it means.
      </p>
    </figcaption>
    <div class="plot" bind:clientWidth={W}>
      <svg width={W} height={H} role="img" aria-label="{city.city} on the nine selling moves, as multiples of the fifty-city average">
        <line class="zero" x1={x(0)} x2={x(0)} y1={M.top} y2={H - M.bottom} />
        <line class="avg-line" x1={x(1)} x2={x(1)} y1={M.top} y2={H - M.bottom} />
        <line class="bar-line" x1={x(THRESHOLD)} x2={x(THRESHOLD)} y1={M.top} y2={H - M.bottom} />
        {#if layout.divider}
          <text class="divider" x="0" y={layout.divider + 21}>Too rare to count</text>
          <text class="divider-note" x="0" y={layout.divider + 38}>&lt;{VOICE_RATE_FLOOR} mentions/1,000 words</text>
        {/if}
        {#each moves as m, i (m.p)}
          {@const y = barY(i)}
          <g class:lead={m.p === lead} class:rare={!m.ok}>
            <rect class="bar" x={x(0)} y={y} width={Math.max(1.5, x(m.v) - x(0))} height="16" rx="3" />
            <text class="value" x={x(m.v) + 6} y={y + 12}>{m.v.toFixed(1)}×<tspan class="rate" dx="5">({voiceRate(city, m.p).toFixed(1)}/1k)</tspan></text>
          </g>
        {/each}
        <text class="tick" x={x(1)} y={H - M.bottom + 16} text-anchor="end">average</text>
        <text class="tick" x={x(THRESHOLD) + 4} y={H - M.bottom + 16} text-anchor="start">{THRESHOLD}×: defines its sales pitch</text>
        <text class="axis" x={labelW + 18} y={H - 6}>times the fifty-city average</text>
      </svg>
      <!-- A button, not a div: the bubble has to reach the keyboard and touch
           too, and hover alone reaches neither. -->
      {#each moves as m, i (m.p)}
        <button
          class="label"
          class:narrow
          class:rare={!m.ok}
          class:open={openMove === m.p}
          style="top:{narrow ? layout.tops[i] + 2 : barY(i) - 9}px"
          aria-describedby="voice-tip-{i}"
          aria-expanded={openMove === m.p}
          onclick={() => (openMove = openMove === m.p ? null : m.p)}
        >
          <span class="mini"><Emblem name={m.p} /></span>
          <span class="text">
            <!-- The full name, as the theme chart's rows carry theirs, so the
                 row reads back the headline word for word. -->
            <strong class:lead={m.p === lead}>{m.p}</strong>
            <small>{VOICE_SHORT[m.p]}</small>
          </span>
          <!-- One sentence saying what the move is, from the glosses in
               data.js, led by the move's name in bold as the theme chart does.
               Below the first row, above the rest, so it never leaves the card. -->
          <span class="site-tip tip" class:down={i === 0} id="voice-tip-{i}" role="tooltip"
            ><strong>{m.p}</strong> {VOICE_BLURB[m.p]}.</span
          >
        </button>
      {/each}
    </div>
  </figure>
</section>

<style>
  .persona-scene { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }

  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .persona { color: var(--ticket); transition: color 0.4s ease; }
  .lede { margin-top: 8px; color: var(--text-secondary); line-height: 1.5; }
  .kicker { font-size: 0.74rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--text-muted); }
  .lede strong { color: var(--text-primary); font-weight: 650; }

  /* Two pieces with large outer and small inner corners, under one shadow. */
  .pass {
    margin-top: 28px;
    display: grid;
    grid-template-columns: minmax(230px, 320px) minmax(0, 1fr);
    filter: drop-shadow(0 6px 16px rgba(25, 30, 59, 0.12));
  }
  .pass-stub {
    display: flex;
    flex-direction: column;
    border-radius: 26px 16px 16px 26px;
    background: var(--pass);
    color: #fff;
    text-transform: uppercase;
  }
  .stub-top { display: flex; flex-direction: column; gap: 6px; padding: 28px 30px 22px; }
  .pass .k { font-family: var(--display); font-size: 0.78rem; letter-spacing: 0.1em; text-transform: uppercase; }
  .count { font-family: var(--display); font-size: 4.4rem; line-height: 0.9; }
  .what { font-family: var(--display); font-size: 0.95rem; letter-spacing: 0.06em; line-height: 1.35; }
  .fields { display: flex; flex-wrap: wrap; gap: 10px 34px; margin-top: auto; padding: 18px 30px 24px; border-top: 1.5px solid rgba(255, 255, 255, 0.7); }
  .fields div { display: flex; flex-direction: column; gap: 4px; }
  .fields .v { font-family: var(--display); font-size: 1.15rem; letter-spacing: 0.04em; }
  .pass-body { display: flex; flex-direction: column; gap: 14px; padding: 28px 34px 26px; border-radius: 16px 26px 26px 16px; background: #fff; }
  .pass-body .k { color: var(--text-primary); font-size: 0.9rem; }
  blockquote { margin: 0; font-size: 1.02rem; line-height: 1.6; color: var(--text-secondary); }
  blockquote + blockquote { padding-top: 14px; border-top: 1px solid #edf0f5; }
  blockquote strong { color: var(--text-primary); font-weight: 650; }
  .more { font-size: 0.86rem; color: var(--text-muted); }
  @media (max-width: 680px) {
    .pass { grid-template-columns: minmax(0, 1fr); }
    .pass-stub { border-radius: 26px 26px 16px 16px; }
    .pass-body { border-radius: 16px 16px 26px 26px; }
  }
  .caveat { margin-top: 14px; font-size: 0.86rem; line-height: 1.5; color: var(--text-secondary); }

  .profile {
    margin: 28px 0 0;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  figcaption { margin-bottom: 4px; }
  .plot { position: relative; width: 100%; }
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
  @media (prefers-reduced-motion: reduce) {
    .tip { transition: none; }
  }
  .label.narrow { height: 24px; padding-right: 6px; background: #fff; }
  .mini { flex: none; width: 24px; height: 24px; color: var(--text-secondary); }
  /* The gap is the underline's clearance: without it the dots land on the
     gloss below. .narrow sets its own gap for the one-line layout. */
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
  .text strong.lead { font-weight: 700; }
  .text small { font-size: 0.72rem; color: var(--text-secondary); }
  svg { display: block; overflow: visible; }
  .zero { stroke: #8b90a3; stroke-width: 1; }
  .divider { font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; fill: var(--text-secondary); }
  .divider-note { font-size: 11px; fill: var(--text-muted); }
  .rare .bar { fill: #e4e8f0; }
  .label.rare strong { color: var(--text-muted); }
  .lead .value { fill: var(--text-primary); font-weight: 650; }
  .rate { fill: var(--text-muted); font-weight: 400; }
  .avg-line { stroke: #a9aebd; stroke-width: 1; stroke-dasharray: 2 4; }
  .bar-line { stroke: #5d6378; stroke-width: 1.2; stroke-dasharray: 6 4; }
  .bar { fill: #c3cbdb; }
  .lead .bar { fill: var(--ticket); transition: fill 0.4s ease; }
  /* A white halo, so the threshold line passes behind a value, not through it. */
  .value { font-size: 11px; fill: var(--text-muted); paint-order: stroke; stroke: #fff; stroke-width: 4; stroke-linejoin: round; }
  .tick { font-size: 11px; fill: var(--text-muted); }
  .axis { font-size: 11px; fill: var(--text-secondary); }
</style>
