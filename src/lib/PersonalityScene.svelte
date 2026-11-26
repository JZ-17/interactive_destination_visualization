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
  let quotes = $derived(under ? [] : voiceQuotes(city, lead, 3));

  /** The source column that most sets the city apart on its leading move. */
  let best = $derived(
    under ? null : [...(city.voiceTerms?.[lead] ?? [])]
      .filter((t) => t.count > 0)
      .sort((a, b) => b.rate / (b.avg || 1) - a.rate / (a.avg || 1))[0] ?? null
  );
  let thin = $derived(!!best && best.count <= 2 && city.wordCount < 400);
  const words = (n) => n.toLocaleString('en-US');
  /** "surprise words" -> "surprise word" when there is exactly one. */
  const unit = (label, n) => (n === 1 ? label.replace(/ies$/, 'y').replace(/s$/, '') : label);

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
        No selling move stands out. Its strongest, <strong>{lead}</strong>, runs only
        {leadScore.toFixed(1)}× the average site, short of the {THRESHOLD}× that would make it a personality.
      {:else}
        It {VOICE_BLURB[lead]}{#if best}, using {best.label} at {(best.rate / best.avg).toFixed(1)}
        times the fifty-city average{/if}.
      {/if}
    </p>
  </header>

  {#if quotes.length || best}
    <div class="evidence">
      <div class="quotes">
        {#each quotes as parts, i (i)}
          <blockquote>
            {#each parts as part, j (j)}{#if part.hit}<strong>{part.text}</strong>{:else}{part.text}{/if}{/each}
          </blockquote>
        {/each}
      </div>

      <aside class="facts">
        {#if best}
          <!-- One headline count, then what it means in a sentence: three big
               numbers in a column read as three separate facts. -->
          <dl class="stats">
            <div><dt>{unit(best.label, best.count)} in {words(city.wordCount)} words</dt><dd>{words(best.count)}</dd></div>
          </dl>
          <p class="translate">
            That translates to <strong>{best.rate.toFixed(1)}</strong> per 1,000 words,
            <strong>{(best.rate / best.avg).toFixed(1)}×</strong> the fifty-city average of
            {best.avg.toFixed(1)}.
          </p>
        {/if}
        {#if thin}
          <p class="caveat">
            Keep in mind that {city.city}’s description is {words(city.wordCount)} words long, so
            {best.count === 1 ? 'a single word' : 'two words'} can carry the whole label.
          </p>
        {/if}
      </aside>
    </div>
  {/if}

  <figure class="profile">
    <figcaption>Each bar is how often {city.city} uses one selling move, as a multiple of the fifty-city average.</figcaption>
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
            <text class="value" x={x(m.v) + 6} y={y + 12}>{m.v.toFixed(1)}×</text>
          </g>
        {/each}
        <text class="tick" x={x(1)} y={H - M.bottom + 16} text-anchor="end">average</text>
        <text class="tick" x={x(THRESHOLD) + 4} y={H - M.bottom + 16} text-anchor="start">{THRESHOLD}×: a personality</text>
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

  /* Quotes on the left, the numbers that back them in a column on the right. */
  .evidence {
    margin-top: 28px;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(200px, 260px);
    gap: clamp(20px, 3.5vw, 44px);
    align-items: start;
  }
  @media (max-width: 760px) { .evidence { grid-template-columns: minmax(0, 1fr); } }

  .quotes { display: grid; gap: 14px; }
  blockquote {
    margin: 0;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
    font-size: 0.98rem;
    line-height: 1.55;
    color: var(--text-secondary);
  }
  blockquote strong { color: var(--text-primary); font-weight: 650; }

  .facts { display: grid; gap: 20px; }
  .stats { margin: 0; display: grid; gap: 18px; }
  /* dt before dd, as a <dl> requires; shown number-first. */
  .stats div { display: flex; flex-direction: column-reverse; gap: 2px; }
  .stats dd { margin: 0; font-family: var(--display); font-size: 2.2rem; line-height: 1; font-variant-numeric: tabular-nums; }
  .stats dt { font-size: 0.8rem; line-height: 1.35; color: var(--text-muted); }

  .translate { margin-top: -6px; font-size: 0.95rem; line-height: 1.5; color: var(--text-secondary); }
  .translate strong { color: var(--text-primary); font-weight: 650; }
  .caveat { font-size: 0.86rem; line-height: 1.5; color: var(--text-secondary); }

  .profile {
    margin: 28px 0 0;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  figcaption { font-size: 0.9rem; color: var(--text-secondary); margin-bottom: 14px; }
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
  .avg-line { stroke: #a9aebd; stroke-width: 1; stroke-dasharray: 2 4; }
  .bar-line { stroke: #5d6378; stroke-width: 1.2; stroke-dasharray: 6 4; }
  .bar { fill: #c3cbdb; }
  .lead .bar { fill: var(--ticket); transition: fill 0.4s ease; }
  /* A white halo, so the threshold line passes behind a value, not through it. */
  .value { font-size: 11px; fill: var(--text-muted); paint-order: stroke; stroke: #fff; stroke-width: 4; stroke-linejoin: round; }
  .tick { font-size: 11px; fill: var(--text-muted); }
  .axis { font-size: 11px; fill: var(--text-secondary); }
</style>
