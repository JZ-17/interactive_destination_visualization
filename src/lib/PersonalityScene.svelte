<script>
  /**
   * How one city sells itself: its personality, proved from its own text,
   * beside its profile on all nine selling moves.
   *
   * Laid out like the themes scene above it: a heading and one line, then the
   * quotes as white cards with the numbers beside them, then the profile on a
   * full-width card below.
   *
   * The evidence: the personality is a way of talking,
   * so the proof is quotation: the sentences the site wrote, the phrase that
   * counts in bold, then the three numbers behind the label (how many such
   * words, the rate, and that rate against the fifty-city average). A short
   * description can earn a strong label from a single word, so when the count
   * is one or two on a site under 400 words, the scene says so.
   *
   * The profile: every move as a bar from zero, its length how many times as
   * often the city uses that move's vocabulary as the average site does. One
   * dashed line marks the average (1×), another the 1.5× a move needs to be a
   * personality (data/METHODOLOGY.md), so the longest bar past it is the
   * label, the same reading as the archetype chart. Only the leading move
   * wears the ticket colour; for The Understated that is the move it comes
   * closest on, which stops short of the line. An Understated city gets no
   * quotes or numbers: proving a move it barely makes would overstate it.
   */
  import { scaleLinear } from 'd3-scale';
  import { PERSONALITIES, VOICE_BLURB, VOICE_SHORT, VOICE_FLOOR, VOICE_RATE_FLOOR, voiceRate, voiceQuotes } from './data.js';
  import Emblem from './Emblem.svelte';

  let { city } = $props();

  const THRESHOLD = VOICE_FLOOR;

  let under = $derived(city.personality === 'The Understated');
  // Moves used under VOICE_RATE_FLOOR per 1,000 words cannot define the city, so
  // they sit in their own group under a dashed rule, as the archetype chart
  // sets rare themes apart: the longest bar above the rule is the label.
  let moves = $derived(
    PERSONALITIES.map((p) => ({ p, v: city.voiceRatio[p], ok: voiceRate(city, p) >= VOICE_RATE_FLOOR }))
      .sort((a, b) => b.ok - a.ok || b.v - a.v)
  );
  let counted = $derived(moves.filter((m) => m.ok));
  let lead = $derived(under ? (counted[0] ?? moves[0]).p : city.personality);
  let leadScore = $derived(city.voiceRatio[lead]);
  // At most two quotes; the rest are counted, not shown.
  let quotes = $derived(under ? [] : voiceQuotes(city, lead, 2));

  /** The source column that most sets the city apart on its leading move. */
  let best = $derived(
    under ? null : [...(city.voiceTerms?.[lead] ?? [])]
      .filter((t) => t.count > 0)
      .sort((a, b) => b.rate / (b.avg || 1) - a.rate / (a.avg || 1))[0] ?? null
  );
  let thin = $derived(!!best && best.count <= 2 && city.wordCount < 400);

  /**
   * The whole move, the same figures its bar in the chart below shows: every
   * matched word across the move's columns, its rate, and that rate against
   * the fifty-city average. Named by the columns that actually matched.
   */
  let distinct = $derived(under ? [] : (city.voiceTerms?.[lead] ?? []));
  let used = $derived(distinct.filter((t) => t.count > 0));
  let total = $derived(used.reduce((s, t) => s + t.count, 0));
  let passRate = $derived(distinct.reduce((s, t) => s + t.rate, 0));
  let moveAvg = $derived(distinct.reduce((s, t) => s + t.avg, 0));
  let shownHits = $derived(quotes.reduce((n, parts) => n + parts.filter((p) => p.hit).length, 0));
  let more = $derived(Math.max(0, total - shownHits));
  const words = (n) => n.toLocaleString('en-US');

  // --- the profile chart (D3 margin convention, marks drawn by Svelte) -----
  // Drawn at the card's real width, so labels keep their size at any width.
  // Each row is labelled the way the round trip's selling chart labels it:
  // the move's emblem, its name, and what it means underneath, so nothing
  // waits behind a hover. On a narrow screen the label sits above its bar.
  let W = $state(900);
  let narrow = $derived(W < 620);
  let labelW = $derived(narrow ? 0 : 240);
  let ROW = $derived(narrow ? 58 : 44);
  const M = { top: 4, right: 44, bottom: 44 };
  const GAP = 62; // the divider band between the two groups
  /** Every row's top; with both groups present the rare ones drop below a rule. */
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
  /** Where a row's bar sits: centred beside its label, or under it when narrow. */
  const barY = (i) => layout.tops[i] + (narrow ? ROW - 24 : ROW / 2 - 8);
  const name = (p) => p.replace(/^The /, '');
</script>

<section class="persona-scene">
  <header>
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
    <!-- The evidence as a boarding pass, built the way the gate's is: a
         rounded coloured panel laid over a rounded white stub, the panel's
         heading, its big figure, a rule edge to edge, and a row of small
         labelled fields under it. The multiple is in the line above, so the
         pass carries the count and the two rates behind it. -->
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
        the fifty-city average for that pitch.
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
      {#each moves as m, i (m.p)}
        <div class="label" class:narrow class:rare={!m.ok} style="top:{narrow ? layout.tops[i] + 2 : barY(i) - 9}px">
          <span class="mini"><Emblem name={m.p} /></span>
          <span class="text">
            <strong class:lead={m.p === lead}>{name(m.p)}</strong>
            <small>{VOICE_SHORT[m.p]}</small>
          </span>
        </div>
      {/each}
    </div>
  </figure>
</section>

<style>
  .persona-scene { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }

  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .persona { color: var(--ticket); transition: color 0.4s ease; }
  /* One line wherever the measure allows; it wraps only on narrow screens. */
  .lede { margin-top: 8px; color: var(--text-secondary); line-height: 1.5; }
  .lede strong { color: var(--text-primary); font-weight: 650; }

  /* The evidence pass, built as the gate's boarding pass is: two separate
     pieces side by side, each with large outer corners and smaller inner
     ones, under one soft shadow. */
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
  /* The gate pass's small capitals: letter-spaced, in the display face. */
  .pass .k { font-family: var(--display); font-size: 0.78rem; letter-spacing: 0.1em; text-transform: uppercase; }
  .count { font-family: var(--display); font-size: 4.4rem; line-height: 0.9; }
  .what { font-family: var(--display); font-size: 0.95rem; letter-spacing: 0.06em; line-height: 1.35; }
  /* The rule runs edge to edge across the panel, as the gate pass's does. */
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
  /* The round trip's row label: emblem, name, and what the move means. */
  .label { position: absolute; left: 0; display: flex; align-items: center; gap: 8px; height: 34px; }
  .label.narrow { height: 24px; padding-right: 6px; background: #fff; }
  .mini { flex: none; width: 24px; height: 24px; color: var(--text-secondary); }
  .text { display: flex; flex-direction: column; line-height: 1.15; }
  .narrow .text { flex-direction: row; align-items: baseline; gap: 6px; }
  .text strong { font-size: 0.86rem; font-weight: 500; color: var(--text-primary); }
  .text strong.lead { font-weight: 700; }
  .text small { font-size: 0.72rem; color: var(--text-secondary); }
  svg { display: block; overflow: visible; }
  .zero { stroke: #8b90a3; stroke-width: 1; }
  /* Two dashed lines, told apart by dash and weight: the average is the
     quieter one, the personality threshold the stronger. */
  .divider { font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; fill: var(--text-secondary); }
  .divider-note { font-size: 11px; fill: var(--text-muted); }
  .rare .bar { fill: #e4e8f0; }
  .label.rare strong { color: var(--text-muted); }
  /* As in the archetype chart: the leading move's multiple in bold, its rate quiet. */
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
