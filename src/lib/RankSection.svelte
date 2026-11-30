<script>
  /**
   * Rank the 50, where the journey lands: all fifty sorted by something you
   * would find on the ground, never by what the site says. Nine counts of
   * places in a fixed circle round each centre, then four facts about the
   * place itself. See GROUND_MEASURES in data.js.
   *
   * The measure is the route's; this section reports a change through `onby`.
   * Counts come from open maps whose coverage varies by country, so the rank
   * is the claim and the printed number is the evidence behind it.
   *
   *   chips    --SORT---->  strip, standing line, summary, list
   *   legend   --FILTER-->  strip + summary + list (removes a category)
   *   hover    --LINK---->  strip + list (highlight, nothing removed)
   *
   * Where a count stands beside one of the ten themes, the standing line adds
   * where the city ranked for talking about it, the claim beside the ground.
   * Colour is category and nothing else, plus the reader's own cities in their
   * ticket colour. The list is the leaders, the reader's city with a neighbour
   * each side, and the last one.
   */
  import { GROUND_MEASURES, axisById, measureScale, rankBy, rankCities, VOICE_TICKET } from './data.js';
  import RankRunway from './RankRunway.svelte';

  let {
    cities = [],
    dest = '',
    compare = '',
    by = GROUND_MEASURES[0].id,
    onby = () => {},
    onpick = () => {}
  } = $props();

  const GROUPS = [...new Set(GROUND_MEASURES.map((m) => m.group))];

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

  let measure = $derived(GROUND_MEASURES.find((m) => m.id === by) ?? GROUND_MEASURES[0]);
  // Ghent and Mecca have no airport, so they drop out of the passenger ranking.
  let counted = $derived(cities.filter((c) => measure.get(c) != null));
  let missing = $derived(cities.filter((c) => measure.get(c) == null));
  let filtered = $derived(counted.filter((c) => show[c.category]));

  // Ranks stay out of every city with a figure, whatever is filtered, so a
  // city's number never changes under it; the filter only takes rows away.
  let ranking = $derived(rankBy(cities, measure.get));
  let rank = $derived(ranking.rank);
  let picks = $derived([dest, compare].filter(Boolean));
  let held = $derived(picks.map((n) => counted.find((c) => c.city === n)).filter(Boolean));
  let spots = $derived(new Map(held.map((c) => [c.city, VOICE_TICKET[c.personality]])));
  let heldLine = $derived(
    picks
      .map((n) => cities.find((c) => c.city === n))
      .filter(Boolean)
      .map((c) => (measure.get(c) == null ? `${c.city} has no airport of its own` : `${measure.say(c)}: #${rank.get(c.city)} of ${ranking.n}`))
      .join('. ')
  );

  /** The claim beside the ground: where each held city ranks for talking about the theme. */
  let talkLine = $derived.by(() => {
    if (!measure.theme || !held.length) return '';
    const talk = rankCities(cities, axisById(`theme:${measure.theme}`)).rank;
    const parts = held.map((c, i) => `${c.city} is #${talk.get(c.city)}${i === held.length - 1 ? ' of 50' : ''}`);
    return `On ${held.length > 1 ? 'their sites' : 'its site'}, ${parts.join(' and ')} for talking about ${measure.theme}.`;
  });

  let sorted = $derived(
    [...filtered].sort((a, b) => measure.get(b) - measure.get(a) || a.city.localeCompare(b.city))
  );
  let summary = $derived.by(() => {
    if (!sorted.length) return null;
    const vals = sorted.map(measure.get);
    const mid = vals.length / 2;
    const median = vals.length % 2 ? vals[Math.floor(mid)] : (vals[mid - 1] + vals[mid]) / 2;
    return { n: vals.length, leader: sorted[0], median, none: vals.filter((v) => v === 0).length };
  });

  /** Leaders, each held city with a neighbour either side, and the last. */
  let list = $derived.by(() => {
    if (!sorted.length) return [];
    const keep = new Set([0, 1, 2, 3, 4, sorted.length - 1].filter((i) => i < sorted.length));
    for (const name of picks) {
      const at = sorted.findIndex((c) => c.city === name);
      if (at >= 0) for (let i = at - 1; i <= at + 1; i++) if (i >= 0 && i < sorted.length) keep.add(i);
    }
    // Bars use the strip's spacing, so a bar and its dot agree.
    const w = measureScale(measure, sorted.map(measure.get), [0, 100]).scale;
    const out = [];
    let prev = -1;
    for (const i of [...keep].sort((a, b) => a - b)) {
      if (i > prev + 1) out.push({ gap: true, key: `gap-${i}` });
      const c = sorted[i];
      out.push({ key: c.city, c, value: measure.get(c), width: w(measure.get(c)) });
      prev = i;
    }
    return out;
  });
</script>

<section class="rank">
  <header>
    <h2>Rank the 50</h2>
    <p>
      Every city sorted by what you would find there, not by what its site says. Places are counted in
      the same circle round each centre, so a bigger number means more of them close by.
    </p>
  </header>

  <div class="chips">
    {#each GROUPS as group (group)}
      <div class="group" role="group" aria-label={group}>
        <span class="group-name">{group}</span>
        {#each GROUND_MEASURES.filter((m) => m.group === group) as m (m.id)}
          <button aria-pressed={measure.id === m.id} onclick={() => onby(m.id)}>{m.label}</button>
        {/each}
      </div>
    {/each}
  </div>

  <p class="standing" aria-live="polite">{heldLine}.</p>
  {#if talkLine}<p class="talk">{talkLine}</p>{/if}

  <!-- The ranking itself on the same white card as every other chart. -->
  <div class="board">
  <RankRunway
    cities={filtered}
    {measure}
    {picks}
    {spots}
    {hoveredCity}
    onhover={(c) => (hoveredCity = c)}
    {onpick}
  />

  <div class="legend" role="group" aria-label="Show category">
    <button class="big" aria-pressed={show.popular} onclick={() => toggle('popular')}><i></i>Big destinations</button>
    <button class="gem" aria-pressed={show.hidden} onclick={() => toggle('hidden')}><i></i>Hidden gems</button>
    {#if filtering}
      <button class="clear" onclick={() => (show = { popular: true, hidden: true })}>Show all 50</button>
    {/if}
    <span class="hand">Categories are hand-labelled, so a gap between them partly measures the labels.</span>
  </div>

  {#if summary}
    <p class="summary" aria-live="polite">
      {summary.leader.city} leads at {measure.fmt(measure.get(summary.leader))}. The median of these {summary.n} is {measure.fmt(summary.median)}.
      {#if summary.none}
        {summary.none === 1 ? 'One has none.' : `${summary.none} have none.`}
      {/if}
      {#if missing.length}
        {missing.map((c) => c.city).join(' and ')} {missing.length === 1 ? 'has' : 'have'} no airport of {missing.length === 1 ? 'its' : 'their'} own and {missing.length === 1 ? 'is' : 'are'} left out.
      {/if}
    </p>
  {/if}

  <ol class="list">
    {#each list as row (row.key)}
      {#if row.gap}
        <li class="gap" aria-hidden="true">···</li>
      {:else}
        <li>
          <button
            class="r"
            class:mine={picks.includes(row.c.city)}
            class:hovered={hoveredCity === row.c.city}
            onmouseenter={() => (hoveredCity = row.c.city)}
            onmouseleave={() => (hoveredCity = null)}
            onclick={() => onpick(row.c.city)}
            disabled={row.c.city === dest}
          >
            <span class="n">#{rank.get(row.c.city)}</span>
            <span class="name">{row.c.city}</span>
            <span class="bar-track">
              <span
                class="bar"
                class:gem={row.c.category === 'hidden'}
                style="width: {Math.max(1.5, row.width)}%;{spots.has(row.c.city) ? ` background:${spots.get(row.c.city)}` : ''}"
              ></span>
            </span>
            <span class="v">{measure.fmt(row.value)}</span>
          </button>
        </li>
      {/if}
    {/each}
  </ol>
  <p class="hint">
    {compare ? `Click a city to compare it with ${dest} instead.` : `Click a city to compare it with ${dest}.`}
    Ranks are out of all {ranking.n}, and ties share one.
    {#if measure.theme}
      Counts come from open maps (Overture Maps and Wikidata), which some countries fill in more thoroughly than
      others, so read the rank, not the exact number.
    {/if}
  </p>
  </div>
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
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; }
  header p { margin-top: 8px; max-width: 62ch; font-size: 1rem; line-height: 1.5; color: var(--text-secondary); }
  .chips { display: grid; gap: 10px; margin-top: 20px; }
  .group { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
  .group-name {
    min-width: 9.5em;
    font-family: var(--display);
    font-size: 0.74rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--text-muted);
  }
  .group button { font-size: 0.88rem; padding: 7px 14px; border-radius: 999px; background: #fff; }
  .group button[aria-pressed='true'] { background: var(--text-primary); }
  .standing { margin: 24px 0 0; font-family: var(--display); font-size: clamp(1.25rem, 2.6vw, 1.8rem); line-height: 1.2; text-wrap: balance; }
  .talk { margin-top: 8px; font-size: 0.95rem; color: var(--text-secondary); }

  .legend { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; margin-top: 8px; }
  .legend button {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 5px 12px; border-radius: 999px; background: #fff; box-shadow: inset 0 0 0 1px #dfe5ef;
    color: var(--text-primary); font-size: 0.85rem;
  }
  .legend button[aria-pressed='false'] { opacity: 0.45; }
  .legend button[aria-pressed='false'] i { background: transparent; box-shadow: inset 0 0 0 2px currentColor; }
  .legend i { width: 11px; height: 11px; border-radius: 50%; display: inline-block; }
  .legend .big i { background: var(--big); color: var(--big); }
  .legend .gem i { background: var(--gem); color: var(--gem); }
  .legend .clear { background: transparent; text-decoration: underline; text-underline-offset: 3px; padding-inline: 4px; }
  .hand { font-size: 0.76rem; color: var(--text-muted); }

  .summary { margin-top: 12px; max-width: 86ch; font-size: 0.92rem; line-height: 1.5; color: var(--text-secondary); }

  .list { list-style: none; margin: 18px 0 0; padding: 0; display: grid; gap: 2px; max-width: 640px; }
  .r {
    width: 100%;
    display: grid;
    grid-template-columns: 2.6em 9em minmax(0, 1fr) 4em;
    align-items: center;
    gap: 10px;
    padding: 6px 8px;
    border: none;
    border-radius: 10px;
    background: transparent;
    color: var(--text-primary);
    font: inherit;
    font-size: 0.92rem;
    text-align: left;
    font-variant-numeric: tabular-nums;
    cursor: pointer;
  }
  .r:hover:not(:disabled), .r.hovered { background: rgba(25, 30, 59, 0.05); }
  .r:disabled { cursor: default; opacity: 1; }
  .r.mine { font-weight: 650; }
  .r:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 2px; }
  .n { color: var(--text-muted); text-align: right; }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .v { text-align: right; }
  .bar-track { display: block; height: 8px; border-radius: 4px; background: #e3e8f1; }
  .bar { display: block; height: 100%; border-radius: 4px; background: var(--big); }
  .bar.gem { background: var(--gem); }
  .gap { padding: 0 8px 0 3.4em; color: var(--text-muted); line-height: 1; }
  .hint { margin-top: 10px; font-size: 0.8rem; color: var(--text-muted); }

  @media (max-width: 520px) {
    .group-name { min-width: 100%; }
    .r { grid-template-columns: 2.4em 7em minmax(0, 1fr) 3.4em; gap: 8px; }
  }
</style>
