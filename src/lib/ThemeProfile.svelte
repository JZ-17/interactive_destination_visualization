<script>
  /**
   * What one city talks about: each strip is its description, first word to
   * last, with a tick per theme word, so a row shows how often and where. The
   * tick card is drawn by the page because SVG <title> is slow and absent on touch.
   * Mentioned themes come first, then rows run by rank among all fifty (a
   * never-mentioned theme can still rank well when most sites skip it too).
   */
  import ArchetypeEmblem from './ArchetypeEmblem.svelte';
  import {
    THEMES, THEME_BLURB, THEME_SHORT, ARCHETYPE_OF_THEME, ALL_ROUNDER,
    axisById, rankCities, themeMentions, mentionWords
  } from './data.js';

  let { cities = [], city } = $props();

  const PAD = 6;

  /**
   * The card's width, so the labels can carry the emblem and the gloss where
   * there is room for them, as the theme duel's do. Measured, not a media
   * query, because the columns are set from the same number.
   */
  let cardW = $state(0);
  let narrow = $derived(cardW > 0 && cardW < 620);

  /** The theme this city is named for, bolded as it is in the other two charts. */
  let leadTheme = $derived(city.archetype === ALL_ROUNDER ? '' : city.dominantTheme);

  /** The strips' width in px, measured. Every row shares the grid column. */
  let trackW = $state(0);
  let W = $derived(Math.max(1, trackW));
  /**
   * The least space two ticks may sit apart: wide enough to count them and to
   * give each its own hit target, narrow enough that the nudge is worth a word
   * or two of the description. Shrinks with the strip on a phone.
   */
  let gap = $derived(Math.max(4, Math.min(8, W / 135)));

  /**
   * Drawn at their exact spots, repeated mentions fuse into one blob and their
   * hit targets stack, so only the last one drawn can be hovered. Push any run
   * tighter than `gap` out to exactly `gap`, keeping the run centred on where
   * its ticks really sat, then hold the result inside the strip. Positions
   * arrive sorted, so one pass of merges settles it.
   */
  function spread(xs, gap, lo, hi) {
    if (xs.length < 2) return xs;
    const blocks = [];
    for (const x of xs) {
      let b = { n: 1, sum: x, start: x };
      // Merge back into any block this one would now overlap.
      while (blocks.length) {
        const prev = blocks[blocks.length - 1];
        if (prev.start + prev.n * gap <= b.start) break;
        blocks.pop();
        b = { n: prev.n + b.n, sum: prev.sum + b.sum, start: 0 };
        b.start = b.sum / b.n - ((b.n - 1) * gap) / 2;
      }
      blocks.push(b);
    }
    const out = [];
    for (const b of blocks) for (let k = 0; k < b.n; k++) out.push(b.start + k * gap);
    const shift = Math.min(0, hi - out[out.length - 1]) + Math.max(0, lo - out[0]);
    return out.map((v) => v + shift);
  }

  let mentions = $derived(themeMentions(city));

  /** The theme whose bubble is pinned open by a click; hover handles a mouse. */
  let openTheme = $state(null);

  /** The tick being read: its theme and its index in that theme's mentions. */
  let tip = $state(null);
  const isTip = (theme, i) => tip?.theme === theme && tip?.i === i;
  const toggle = (theme, i) => (tip = isTip(theme, i) ? null : { theme, i });

  let placed = $derived((ms) => {
    const lo = PAD;
    const hi = Math.max(lo + 1, W - PAD);
    // Never ask for more room than the strip has. On a phone a busy row holds
    // more marks than fit at the full gap; take whatever is left over rather
    // than give up on where the words actually are.
    const g = Math.min(gap, (hi - lo) / Math.max(1, ms.length - 1));
    const x = spread(ms.map((m) => lo + m.at * (hi - lo)), g, lo, hi);
    // Hit targets exactly tile the gap, so a tap lands on the nearest tick.
    return { hit: g, ticks: ms.map((m, i) => ({ ...m, i, x: x[i] })) };
  });

  let rows = $derived(
    THEMES.map((theme) => {
      const measure = axisById(`theme:${theme}`);
      const { rank } = rankCities(cities, measure);
      const { ticks, hit } = placed(mentions[theme]);
      return {
        theme,
        value: measure.get(city),
        rank: rank.get(city.city),
        words: mentionWords(mentions[theme]),
        ticks,
        hit
      };
    }).sort((a, b) => (b.ticks.length > 0) - (a.ticks.length > 0) || a.rank - b.rank || b.value - a.value)
  );
  let top = $derived(rows[0]);
</script>

<section class="profile">
  <h2>What {city.city} talks about</h2>
  <p class="lede">
    {#if top && top.ticks.length}
      Its highest-ranked theme is {top.theme.replace('&', 'and').toLowerCase()}: {top.value.toFixed(1)} mentions per 1,000 words, #{top.rank} of 50.
    {:else}
      It barely names any of the ten themes.
    {/if}
  </p>

  <div
    class="board"
    bind:clientWidth={cardW}
    style="--label-w:{narrow ? '7.2rem' : '17.5rem'}; --rank-w:{narrow ? '3.2rem' : '4.5rem'}"
  >
  <h3 class="card-title">Theme words through {city.city}’s description</h3>
  <p class="card-hint">
    Each strip is {city.city}’s whole description read left to right: the left end is
    its opening words, the right end its last. A tick marks each spot where that row’s
    theme comes up. Each row is named for the label that theme awards; hover a tick to
    read the sentence around it, or a row name to read what it counts.
  </p>
  <div class="head" aria-hidden="true">
    <span></span>
    <span class="ends"><span>first word</span><span>last word</span></span>
    <span class="r">rank of 50</span>
  </div>

  <ul>
    {#each rows as r, i (r.theme)}
      {@const silent = r.ticks.length === 0}
      <li class="row" class:silent aria-label="{ARCHETYPE_OF_THEME[r.theme]}, {r.theme}: {r.ticks.length} {r.ticks.length === 1 ? 'mention' : 'mentions'}, {r.value.toFixed(1)} per 1,000 words, number {r.rank} of 50">
        <!-- A button, not a span: the bubble has to reach the keyboard and
             touch too. The row's own name is already in its aria-label. A theme
             the city never names has an empty strip, so there is nothing to
             explain: it is disabled and drops its cue with the rest of the row. -->
        <button
          class="label"
          class:open={openTheme === r.theme}
          disabled={silent}
          aria-describedby={silent ? undefined : `strip-tip-${r.theme}`}
          aria-expanded={silent ? undefined : openTheme === r.theme}
          onclick={() => (openTheme = openTheme === r.theme ? null : r.theme)}
        >
          <!-- Named and dressed like the theme duel's rows and the archetype
               chart's: the emblem, the label the theme awards, then the theme
               and the words it counts. Beside a narrow card the emblem and
               the gloss go, and the theme's own name takes the small line. -->
          {#if !narrow}<span class="mini"><ArchetypeEmblem name={ARCHETYPE_OF_THEME[r.theme]} /></span>{/if}
          <span class="text">
            <strong class:win={r.theme === leadTheme}>{ARCHETYPE_OF_THEME[r.theme]}</strong>
            <small>{narrow ? r.theme : `${r.theme} \u00b7 ${THEME_SHORT[r.theme]}`}</small>
          </span>
          {#if !silent}
            <!-- Below the first row, above the rest, so it never covers the hint. -->
            <span class="site-tip name-tip" class:down={i === 0} id="strip-tip-{r.theme}" role="tooltip"
              ><strong>{ARCHETYPE_OF_THEME[r.theme]}</strong> is what a city is called when it leads
              on {r.theme}, which counts words like {THEME_BLURB[r.theme]}.</span
            >
          {/if}
        </button>
        <span class="track" aria-hidden="true" bind:clientWidth={trackW}>
          <!-- One unit is one px, so a tick keeps its width and its gap at
               any strip width. -->
          <svg viewBox="0 0 {W} 24">
            <line class="base" x1="0" x2={W} y1="12" y2="12" />
            {#each r.ticks as t (t.i)}
              <g
                class="mention"
                class:on={isTip(r.theme, t.i)}
                role="presentation"
                onpointerenter={(e) => { if (e.pointerType === 'mouse') tip = { theme: r.theme, i: t.i }; }}
                onpointerleave={(e) => { if (e.pointerType === 'mouse' && isTip(r.theme, t.i)) tip = null; }}
                onclick={() => toggle(r.theme, t.i)}
              >
                <rect class="hit" x={t.x - r.hit / 2} y="0" width={r.hit} height="24" />
                <line class="tick" x1={t.x} x2={t.x} y1="3" y2="21" />
              </g>
            {/each}
          </svg>
          {#if tip?.theme === r.theme}
            {@const t = r.ticks[tip.i]}
            {#if t}
              <span
                class="tip"
                class:start={t.at < 0.18}
                class:end={t.at > 0.82}
                style="left: {(t.x / W) * 100}%"
              >{t.context.pre}<strong>{t.context.hit}</strong>{t.context.post}</span>
            {/if}
          {/if}
        </span>
        <span class="rank" aria-hidden="true">#{r.rank}</span>
        <span class="words" aria-hidden="true">
          {#if r.words.length}
            {#each r.words.slice(0, 6) as w (w)}<span>{w}</span>{/each}
            {#if r.words.length > 6}<span class="more">+{r.words.length - 6}</span>{/if}
            <!-- The rate follows the words it is counted from, now that the
                 label carries the name and the gloss instead. -->
            <span class="rate">{r.value.toFixed(1)} per 1,000 words</span>
          {:else}
            <span class="none">never mentioned</span>
          {/if}
        </span>
      </li>
    {/each}
  </ul>

  </div>
</section>

<style>
  .profile { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .lede { margin-top: 8px; color: var(--text-secondary); line-height: 1.5; }

  /* One grid template shared by the header and every row, so the columns line
     up: the label, the strip and its evidence, the rank alone at the right.
     The two widths come from the card's own measure, set on .board. */
  .head, .row {
    display: grid;
    /* rem, not em: .head sets a smaller font-size, and em would resolve its
       columns against that, pulling the end labels off the ends of the strips. */
    grid-template-columns: var(--label-w, 17.5rem) minmax(0, 1fr) var(--rank-w, 4.5rem);
    column-gap: 18px;
  }
  /* Everything under the subtitle sits on one white card, so the strips read
     as one instrument rather than lines loose on the page. */
  .board {
    margin-top: 28px;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  .head { padding: 0 0 6px; font-size: 0.76rem; color: var(--text-muted); }
  .ends { display: flex; justify-content: space-between; }
  .r { text-align: right; white-space: nowrap; }

  ul { list-style: none; margin: 0; padding: 0; display: grid; }
  .row {
    grid-template-rows: auto auto;
    row-gap: 4px;
    padding: 12px 0;
    color: var(--text-primary);
  }

  /* Themes the site never mentions step back, so the ones it does lead. */
  .row.silent { opacity: 0.42; }
  /* The theme duel's label, to the pixel: emblem, the name the theme awards,
     the theme and what it counts underneath. */
  .label {
    position: relative;
    grid-row: 1 / 3;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 1px 0 0;
    border: none;
    background: none;
    text-align: left;
    cursor: pointer;
  }
  .label:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 3px; border-radius: 6px; }
  .mini { flex: none; width: 24px; height: 24px; color: var(--text-secondary); }
  .text { display: flex; flex-direction: column; gap: 3px; min-width: 0; line-height: 1.15; }
  /* A dotted underline is the usual sign that a word carries a definition. */
  .text strong {
    font-size: 0.86rem;
    font-weight: 500;
    color: var(--text-primary);
    text-decoration: underline dotted;
    text-decoration-color: var(--text-muted);
    text-underline-offset: 2px;
  }
  .text strong.win { font-weight: 700; }
  .text small { font-size: 0.7rem; color: var(--text-secondary); }
  .label:hover .text strong, .label.open .text strong, .label:focus-visible .text strong {
    text-decoration: underline solid;
    text-decoration-color: currentColor;
  }
  /* Nothing to read, so nothing to invite a reader in. */
  .label:disabled { cursor: default; }
  .label:disabled .text strong { text-decoration: none; }

  /* The shared tooltip look, re-anchored on the name and let to wrap. */
  .name-tip {
    left: 0;
    white-space: normal;
    max-width: min(280px, 60vw);
    transform: translateY(calc(-100% - 10px));
    opacity: 0;
    visibility: hidden;
    transition: opacity 0.12s ease;
  }
  .name-tip.down { top: 100%; transform: translateY(10px); }
  .label:hover .name-tip, .label:focus-visible .name-tip, .label.open .name-tip { opacity: 1; visibility: visible; }
  @media (prefers-reduced-motion: reduce) {
    .name-tip { transition: none; }
  }
  /* The rank is the row's comparable number, so it is broken out and set large. */
  .rank {
    grid-column: 3;
    grid-row: 1 / 3;
    align-self: center;
    text-align: right;
    font-family: var(--display);
    font-size: clamp(1.5rem, 2.6vw, 2rem);
    line-height: 1;
    font-variant-numeric: tabular-nums;
  }

  .track { position: relative; display: block; height: 24px; }
  .track svg { display: block; width: 100%; height: 24px; overflow: visible; }
  /* The strip stretches with the row, so strokes keep a fixed width. */
  .base { stroke: #d6ddea; stroke-width: 1; vector-effect: non-scaling-stroke; }
  .tick { stroke: var(--ticket); stroke-width: 2.4; stroke-linecap: round; vector-effect: non-scaling-stroke; transition: stroke 0.4s ease; }
  /* A wider, invisible target than the 2px stroke, so a tick can be hovered. */
  .hit { fill: transparent; }
  .mention { cursor: pointer; }
  .mention:hover .tick, .mention.on .tick { stroke: var(--text-primary); }

  /* The sentence around a tick, floated above the strip. Anchored on the tick,
     then shifted so it never runs past either end of the row. */
  .tip {
    position: absolute;
    bottom: calc(100% + 8px);
    z-index: 5;
    width: max-content;
    max-width: min(340px, 80vw);
    padding: 8px 11px;
    border-radius: 10px;
    background: #fff;
    box-shadow: 0 6px 20px rgba(25, 30, 59, 0.16), 0 0 0 1px rgba(25, 30, 59, 0.08);
    font-size: 0.82rem;
    line-height: 1.4;
    color: var(--text-secondary);
    transform: translateX(-50%);
    pointer-events: none;
  }
  .tip.start { transform: translateX(-12px); }
  .tip.end { transform: translateX(calc(-100% + 12px)); }
  .tip strong { color: var(--text-primary); font-weight: 650; }

  /* The words sit under the strip, in its column, so they read as its evidence. */
  .words { grid-column: 2; grid-row: 2; display: flex; flex-wrap: wrap; gap: 4px; }
  .words span { font-size: 0.78rem; padding: calc(1px + 0.14em) 8px calc(1px - 0.14em); border-radius: 6px; background: #e8edf5; color: var(--text-secondary); }
  .words .more, .words .none, .words .rate { background: none; padding-inline: 2px; color: var(--text-muted); }
  /* Set off from the chips it is counted from, not another chip. */
  .words .rate { margin-left: 6px; font-variant-numeric: tabular-nums; }


  /* The columns themselves come from --label-w / --rank-w; only the gutter
     between them is a question of viewport. */
  @media (max-width: 600px) {
    .head, .row { column-gap: 10px; }
  }
</style>
