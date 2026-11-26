<script>
  /**
   * Rank the 50: all fifty on one theme or one selling move. Mode, theme and
   * move belong to the route; changes go out through `onby`, `ontheme` and
   * `onvoice`. A move is scored as × the fifty-city average, from zero.
   *
   *   mode toggle   --SWAP---->  which chips show, and the measure
   *   chips         --SORT---->  strip, standing line, summary
   *   legend        --FILTER-->  strip + summary (removes a category)
   *   hover         --LINK---->  strip (highlight, nothing removed)
   *
   * Category is shape (circle or diamond) in one ink; only the reader's cities
   * wear their ticket colour.
   */
  import { THEMES, PERSONALITIES, axisById, rankCities, rankSummary, VOICE_TICKET } from './data.js';
  import RankRunway from './RankRunway.svelte';

  let {
    cities = [],
    dest = '',
    compare = '',
    by = 'theme',
    theme = 'Food',
    voice = 'The Braggart',
    onby = () => {},
    ontheme = () => {},
    onvoice = () => {}
  } = $props();

  // The legend is the filter. One category always stays on, so the strip is
  // never empty and turning both on again is the clear.
  let show = $state({ popular: true, hidden: true });
  function toggle(cat) {
    const next = { ...show, [cat]: !show[cat] };
    if (!next.popular && !next.hidden) return;
    show = next;
  }
  let filtering = $derived(!show.popular || !show.hidden);

  let hoveredCity = $state(null);

  let isTheme = $derived(by === 'theme');
  /** A selling move as a measure, shaped like the theme measures in data.js. */
  const pitchName = (p) => p.replace(/^The /, '');
  const voiceMeasure = (p) => ({
    id: `voice:${p}`,
    label: `${pitchName(p)} pitch`,
    unit: '× the fifty-city average',
    get: (c) => c.voiceRatio[p]
  });
  let measure = $derived(isTheme ? axisById(`theme:${theme}`) : voiceMeasure(voice));
  let filtered = $derived(cities.filter((c) => show[c.category]));
  let summary = $derived(rankSummary(filtered, measure));
  const fmt = (v) => (isTheme ? v.toFixed(1) : `${v.toFixed(1)}×`);

  // Ranks stay out of all fifty whatever is filtered, so a city's number never
  // changes under it; the filter only takes rows away.
  let rank = $derived(rankCities(cities, measure).rank);
  let picks = $derived([dest, compare].filter(Boolean));
  let held = $derived(cities.filter((c) => picks.includes(c.city)));
  let heldLine = $derived(
    picks
      .map((n) => held.find((c) => c.city === n))
      .filter(Boolean)
      .map((c) => `${c.city} is #${rank.get(c.city)} of 50 at ${fmt(measure.get(c))}`)
      .join(', and ')
  );
  let spots = $derived(new Map(held.map((c) => [c.city, VOICE_TICKET[c.personality]])));

</script>

<section class="rank">
  <header>
    <div class="title-row">
      <h2>Rank the 50</h2>
      <div class="mode" role="group" aria-label="Rank by">
        <button aria-pressed={isTheme} onclick={() => onby('theme')}>By theme</button>
        <button aria-pressed={!isTheme} onclick={() => onby('personality')}>By sales pitch</button>
      </div>
    </div>
    <p class="lede" aria-live="polite">
      {#if isTheme}On {theme}, {heldLine} mentions per 1,000 words.{:else}On the {pitchName(voice)} pitch, {heldLine} the average site.{/if}
      {#if summary}
        {summary.leader.city} leads at {fmt(measure.get(summary.leader))}{#if isTheme && measure.get(summary.lowest[0]) === 0}, and {summary.lowest.length === 1 ? `${summary.lowest[0].city} never mentions it` : `${summary.lowest.length} never mention it`}{/if}.
      {/if}
    </p>
  </header>

  <div class="board">
    <h3 class="card-title">{isTheme ? `Every city on ${theme}` : `Every city on the ${pitchName(voice)} pitch`}</h3>
    <p class="card-hint">
      {isTheme
        ? 'Each mark is a tourism site, placed by how often it mentions the theme. Hover a mark to see which city it is.'
        : 'Each mark is a tourism site, placed by how hard it leans on the pitch against the average site. Hover a mark to see which city it is.'}
    </p>

    {#if isTheme}
      <div class="themes" role="group" aria-label="Rank by theme">
        {#each THEMES as t (t)}
          <button aria-pressed={theme === t} onclick={() => ontheme(t)}>{t}</button>
        {/each}
      </div>
    {:else}
      <div class="themes" role="group" aria-label="Rank by sales pitch">
        {#each PERSONALITIES as p (p)}
          <button aria-pressed={voice === p} onclick={() => onvoice(p)}>{p.replace(/^The /, '')}</button>
        {/each}
      </div>
    {/if}

    <RankRunway
      cities={filtered}
      {measure}
      {picks}
      {spots}
      {hoveredCity}
      onhover={(c) => (hoveredCity = c)}
    />

    <div class="legend" role="group" aria-label="Show category">
      <!-- These pills are the category key and the filter at once. -->
      <span class="show-label">Show</span>
      <button class="big" aria-pressed={show.popular} onclick={() => toggle('popular')}><svg viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="5" /></svg>Big destinations</button>
      <button class="gem" aria-pressed={show.hidden} onclick={() => toggle('hidden')}><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M6 0.6 11.4 6 6 11.4 0.6 6Z" /></svg>Hidden gems</button>
      {#if filtering}
        <button class="clear" onclick={() => (show = { popular: true, hidden: true })}>Show all 50</button>
      {/if}
    </div>
  </div>
  <p class="caveat">
    We labelled each city a big destination or a hidden gem by hand, so a gap between the
    groups may come from how we labelled them. Ranks are out of all 50, and ties share one.
  </p>
</section>

<style>
  .rank { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  .board {
    --surface: #fff;
    margin-top: 20px;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  .title-row { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 20px; }
  /* A segmented toggle, the same as the globe's Most / Least: the chosen side
     lifts out of a grey track as a white button. */
  .mode { display: inline-flex; gap: 2px; padding: 4px; border-radius: 999px; background: #e9edf5; }
  .mode button { padding: calc(6px + 0.14em) 15px calc(6px - 0.14em); border: none; border-radius: 999px; background: transparent; color: var(--text-secondary); font-size: 0.86rem; box-shadow: none; transition: background-color 0.15s ease, color 0.15s ease, box-shadow 0.15s ease; }
  .mode button:hover:not([aria-pressed='true']) { color: var(--text-primary); }
  .mode button[aria-pressed='true'] { background: #fff; color: var(--text-primary); box-shadow: var(--btn-shade); }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; }
  .lede { margin-top: 8px; font-size: 1rem; line-height: 1.5; color: var(--text-secondary); }
  .themes { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
  .themes button { font-size: 0.88rem; padding: calc(7px + 0.14em) 14px calc(7px - 0.14em); border-radius: 999px; background: #fff; box-shadow: var(--btn-shade); transition: transform 0.12s ease, box-shadow 0.12s ease; }
  .themes button:hover { transform: translateY(-1px); box-shadow: var(--btn-shade-hover); }
  .themes button[aria-pressed='true'] { background: var(--text-primary); }

  .legend { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; margin-top: 8px; }
  /* Same on/off system as the theme chips: shown is a navy pill; off is a white
     pill with a hollow mark and muted label, so it reads as clickable. */
  .show-label { font-size: 0.8rem; color: var(--text-muted); }
  .legend button {
    display: inline-flex; align-items: center; gap: 8px;
    padding: calc(6px + 0.14em) 14px calc(6px - 0.14em); border: none; border-radius: 999px;
    background: var(--text-primary); color: #fff; box-shadow: var(--btn-shade); font-size: 0.85rem;
    transition: transform 0.12s ease, box-shadow 0.12s ease, background-color 0.12s ease, color 0.12s ease;
  }
  .legend button:hover { transform: translateY(-1px); box-shadow: var(--btn-shade-hover); }
  .legend button:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 2px; }
  .legend svg { width: 12px; height: 12px; fill: #fff; }
  .legend button[aria-pressed='false'] { background: #fff; color: var(--text-secondary); }
  .legend button[aria-pressed='false'] svg { fill: none; stroke: #7d859b; stroke-width: 1.4; }
  .legend .clear, .legend .clear:hover { background: transparent; color: var(--text-primary); box-shadow: none; transform: none; text-decoration: underline; text-underline-offset: 3px; padding-inline: 4px; }


  .caveat { margin-top: 12px; font-size: 0.8rem; line-height: 1.5; color: var(--text-muted); }

</style>
