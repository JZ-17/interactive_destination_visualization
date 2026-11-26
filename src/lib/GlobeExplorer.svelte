<script>
  /**
   * Prototype B's globe, brought onto the main page in its style: every one
   * of the fifty where it really is, after the reader's own journey is over.
   *
   *   globe dot or deck pass --SELECT--> the two seats, the arc, the comparison
   *   Show (category) ---------FILTER--> globe and deck drop the rest
   *   Highlight (archetype) ---LINK----> globe and deck dim the rest
   *   hover -------------------LINK----> globe, deck and seats
   *
   * The two seats belong to the page, which opens them on the reader's own
   * cities. Sorting, filtering, highlighting and hovering only steer this
   * section, so they live here.
   *
   * The deck is the same small boarding pass Rank the 50's draft used, and it
   * matters more here than there: half the globe is always round the back,
   * and the deck is how a city on the far side is reached.
   */
  import { AXIS_OPTIONS, axisById, greatCircleKm } from './data.js';
  import Globe from './Globe.svelte';
  import CardGrid from './CardGrid.svelte';
  import ThemeDuel from './ThemeDuel.svelte';

  let {
    cities = [],
    countries = null,
    /** The two seats, owned by the page. */
    slots = [null, null],
    /** Name -> ticket colour, for the reader's own cities. */
    spots = null,
    /** The measure the deck opens sorted on. */
    start = 'theme:Food',
    onslots = () => {}
  } = $props();

  let hovered = $state(null);
  let measureKey = $state('');
  let direction = $state('desc');
  let category = $state('all');
  let highlight = $state('');
  let dragOver = $state(null);
  let onFace = $state(0);

  let measure = $derived(axisById(measureKey || start) ?? AXIS_OPTIONS[0]);
  const groups = [...new Set(AXIS_OPTIONS.map((a) => a.group))];

  let byName = $derived(new Map(cities.map((c) => [c.city, c])));
  let picks = $derived(slots.filter(Boolean));
  let a = $derived(slots[0] ? byName.get(slots[0]) : null);
  let b = $derived(slots[1] ? byName.get(slots[1]) : null);
  let km = $derived(a && b ? greatCircleKm(a, b) : null);

  // One subset for the globe and the deck. A seated city stays on the globe
  // even when filtered out, so the arc always has both ends.
  let shown = $derived(category === 'all' ? cities : cities.filter((c) => c.category === category));
  let shownNames = $derived(new Set(shown.map((c) => c.city)));
  let onGlobe = $derived([...shown, ...picks.filter((n) => !shownNames.has(n)).map((n) => byName.get(n))]);

  let archetypes = $derived([...new Set(cities.map((c) => c.archetype))].sort((x, y) => x.localeCompare(y)));
  let highlightNames = $derived(
    highlight ? new Set(cities.filter((c) => c.archetype === highlight).map((c) => c.city)) : null
  );

  const CATEGORIES = [
    { id: 'all', label: 'All fifty' },
    { id: 'popular', label: 'Big destinations' },
    { id: 'hidden', label: 'Hidden gems' }
  ];

  function place(name, i) {
    const next = slots.map((v) => (v === name ? null : v));
    next[i] = name;
    onslots(next);
  }

  /** A click fills the first empty seat, or bumps the older pick; a seated city leaves. */
  function pick(name) {
    if (slots.includes(name)) return onslots(slots.map((v) => (v === name ? null : v)));
    const free = slots.indexOf(null);
    if (free !== -1) place(name, free);
    else onslots([slots[1], name]);
  }

  const clearSeat = (i) => onslots(slots.map((v, j) => (j === i ? null : v)));

  function drop(e, i) {
    e.preventDefault();
    dragOver = null;
    const name = e.dataTransfer.getData('text/plain');
    if (byName.has(name)) place(name, i);
  }
</script>

<div class="explore">
  <header class="scene-head">
    <h2>Pick any two of the fifty</h2>
    <p class="lede">
      Every city, where it really is. Drag the globe to turn it, then click a city on it
      or a pass in the deck to seat it. With two seated, the globe draws the flight
      between them and their comparison opens beside it.
    </p>
  </header>

  <div class="board" class:paired={a && b}>
    <!-- The deck: every city on screen at once, so the ones round the back of
         the globe can still be reached. -->
    <aside class="deck" aria-label="All cities">
      <div class="controls">
        <label class="field">
          <span>Sort by</span>
          <select bind:value={() => measure.id, (v) => (measureKey = v)}>
            {#each groups as g (g)}
              <optgroup label={g}>
                {#each AXIS_OPTIONS.filter((o) => o.group === g) as o (o.id)}
                  <option value={o.id}>{o.label}</option>
                {/each}
              </optgroup>
            {/each}
          </select>
        </label>
        <div class="mode" role="group" aria-label="Order">
          <button aria-pressed={direction === 'desc'} onclick={() => (direction = 'desc')}>Most</button>
          <button aria-pressed={direction === 'asc'} onclick={() => (direction = 'asc')}>Least</button>
        </div>
        <label class="field">
          <span>Highlight a type</span>
          <select bind:value={highlight}>
            <option value="">None</option>
            {#each archetypes as t (t)}<option value={t}>{t}</option>{/each}
          </select>
        </label>
      </div>
      <p class="unit">{measure.unit}</p>

      <div class="cards">
        <CardGrid
          {cities}
          visibleNames={shownNames}
          {measure}
          {direction}
          hoveredCity={hovered}
          {picks}
          {highlightNames}
          {spots}
          ticket
          draggable
          onhovercity={(c) => (hovered = c)}
          onpickcity={pick}
        />
      </div>
    </aside>

    <div class="globe-col">
      <!-- Show removes; it is the one filter here, so it sits with the globe it empties. -->
      <div class="show" role="group" aria-label="Show">
        {#each CATEGORIES as c (c.id)}
          <button class={c.id} aria-pressed={category === c.id} onclick={() => (category = c.id)}>
            {#if c.id !== 'all'}<i></i>{/if}{c.label}
          </button>
        {/each}
      </div>

      <div class="globe" style="--ticket:{(a && spots?.get(a.city)) || 'var(--text-primary)'}">
        <Globe
          cities={onGlobe}
          {countries}
          {highlightNames}
          hoveredCity={hovered}
          {picks}
          focusCities={picks}
          showCaption={false}
          light
          onhovercity={(c) => (hovered = c)}
          onpickcity={pick}
          onvisiblecount={(n) => (onFace = n)}
        />
      </div>

      <!-- Two seats, filled by a click or by dragging a pass onto them. -->
      <div class="seats" aria-live="polite">
        {#each [0, 1] as i (i)}
          {@const held = slots[i] ? byName.get(slots[i]) : null}
          <div
            class="seat"
            class:filled={!!held}
            class:gem={held?.category === 'hidden'}
            class:over={dragOver === i}
            class:hovered={held && hovered === held.city}
            style={held && spots?.get(held.city) ? `--spot:${spots.get(held.city)}` : undefined}
            role="group"
            aria-label={held ? `Seat ${i + 1}: ${held.city}` : `Seat ${i + 1}, empty`}
            ondragover={(e) => { e.preventDefault(); e.dataTransfer.dropEffect = 'move'; dragOver = i; }}
            ondragleave={() => { if (dragOver === i) dragOver = null; }}
            ondrop={(e) => drop(e, i)}
          >
            {#if held}
              <i aria-hidden="true"></i>
              <span class="who"><strong>{held.city}</strong> <span>{held.country}</span></span>
              <button class="x" aria-label="Remove {held.city}" onclick={() => clearSeat(i)}>×</button>
            {:else}
              <span class="empty">{i === 0 ? 'Pick a city' : 'Pick a second city'}</span>
            {/if}
          </div>
          {#if i === 0}<span class="between">{km !== null ? `${Math.round(km).toLocaleString('en-US')} km` : '+'}</span>{/if}
        {/each}
      </div>

      <p class="foot">
        <span class="key"><i class="mk big"></i>Big destination</span>
        <span class="key"><i class="mk gem"></i>Hidden gem</span>
        <span class="face">{onFace} of {onGlobe.length} on this side</span>
        {#if picks.length || category !== 'all' || highlight}
          <button
            class="clear"
            onclick={() => { onslots([null, null]); category = 'all'; highlight = ''; }}
          >Clear all</button>
        {/if}
      </p>
    </div>

    {#if a && b}
      <!-- The comparison opens beside the globe, as in the prototype, so the
           pair and their charts share one screen. It is the round trip's own
           chart, so a pair picked here reads the same as the reader's own. -->
      <aside class="pair" aria-label="{a.city} and {b.city} compared">
        <p class="apart">
          {Math.round(km).toLocaleString('en-US')} km apart,
          {a.region === b.region ? `both in ${a.region}` : `${a.region} and ${b.region}`}
        </p>
        <ThemeDuel {a} {b} compact />
      </aside>
    {/if}
  </div>

  <p class="caveat">
    A dot’s fill is the city’s own colour, for telling neighbours apart; its ring is the
    category. Big destination and hidden gem are our own labels.
  </p>
</div>

<style>
  /* Full width, on the white the page gives this scene: no card, so the deck,
     the globe and the pair run edge to edge with only the page's gutters. */
  .explore { --surface: #fff; width: 100%; padding-inline: clamp(16px, 3.5vw, 56px); }
  .scene-head { width: 100%; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .lede { margin-top: 8px; max-width: 62ch; line-height: 1.5; color: var(--text-secondary); }

  .board {
    margin-top: 32px;
    display: grid;
    grid-template-columns: minmax(280px, 340px) minmax(0, 1fr);
    gap: clamp(18px, 3vw, 36px);
    --stage-h: clamp(520px, 84vh, 820px);
  }

  /* --- the deck ------------------------------------------------------------ */
  .deck { display: flex; flex-direction: column; min-height: 0; }
  .deck, .globe-col { height: var(--stage-h); }
  .controls { display: flex; flex-wrap: wrap; align-items: end; gap: 10px 12px; }
  .field { display: flex; flex-direction: column; gap: 4px; flex: 1 1 150px; font-size: 0.76rem; color: var(--text-muted); }
  .field select {
    width: 100%;
    padding: 7px 10px;
    border: none;
    border-radius: 10px;
    background: #fff;
    box-shadow: inset 0 0 0 1px #dfe5ef;
    font-size: 0.88rem;
    color: var(--text-primary);
  }
  .unit { margin-top: 10px; font-size: 0.76rem; color: var(--text-muted); }
  .cards {
    flex: 1 1 auto;
    min-height: 0;
    margin-top: 8px;
    padding: 4px 8px 4px 2px;
    overflow-y: auto;
    overscroll-behavior: contain;
    scrollbar-color: #c9d0e3 transparent;
    --card-min: 240px;
  }

  /* The same two-pill toggle as Rank the 50's. */
  .mode { display: inline-flex; padding: 3px; border-radius: 999px; background: #fff; box-shadow: inset 0 0 0 1px #dfe5ef; }
  .mode button { padding: 6px 14px; border: none; border-radius: 999px; background: transparent; color: var(--text-secondary); font-size: 0.85rem; }
  .mode button[aria-pressed='true'] { background: var(--text-primary); color: #fff; }

  /* --- the globe ------------------------------------------------------------ */
  .globe-col { display: flex; flex-direction: column; align-items: center; gap: 12px; min-width: 0; }
  .globe { width: 100%; flex: 1 1 auto; min-height: 0; display: flex; justify-content: center; }
  .globe :global(figure) { height: 100%; }
  .globe :global(.stage) { height: 100%; max-width: min(100%, 760px); }

  /* The category pills, as Rank the 50 draws them. */
  .show { display: flex; flex-wrap: wrap; justify-content: center; gap: 6px; }
  .show button {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 6px 13px; border: none; border-radius: 999px;
    background: #fff; box-shadow: inset 0 0 0 1px #dfe5ef;
    color: var(--text-primary); font-size: 0.85rem;
  }
  .show button[aria-pressed='true'] { background: var(--text-primary); color: #fff; box-shadow: none; }
  .show i { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
  .show .popular i { background: var(--big); }
  .show .hidden i { background: var(--gem); }
  .show button[aria-pressed='true'] i { box-shadow: 0 0 0 1.5px #fff; }

  /* --- the seats ------------------------------------------------------------ */
  .seats { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 8px 10px; }
  .seat {
    display: inline-flex; align-items: center; gap: 8px;
    min-width: 180px; height: 42px; padding: 0 8px 0 14px;
    border-radius: 999px;
    border: 1.5px dashed #c6cfde;
    font-size: 0.9rem;
    transition: border-color 120ms, background-color 120ms;
  }
  .seat.over { border-color: var(--text-primary); background: rgba(25, 30, 59, 0.05); }
  .seat.filled { border: 2px solid var(--big); background: #fff; }
  .seat.filled.gem { border-color: var(--gem); }
  .seat.hovered { background: rgba(25, 30, 59, 0.05); }
  .seat i { width: 12px; height: 12px; border-radius: 50%; flex: none; background: var(--spot, #c9d0e3); }
  .who { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .who span { font-size: 0.78rem; color: var(--text-muted); }
  .empty { color: var(--text-muted); font-size: 0.85rem; }
  .x { width: 26px; height: 26px; padding: 0; border: none; border-radius: 50%; background: transparent; color: var(--text-muted); font-size: 1.1rem; line-height: 1; }
  .x:hover { background: rgba(25, 30, 59, 0.07); color: var(--text-primary); }
  .between { font-size: 0.82rem; color: var(--text-muted); font-variant-numeric: tabular-nums; }

  .foot { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 6px 16px; font-size: 0.78rem; color: var(--text-secondary); }
  .key { display: inline-flex; align-items: center; gap: 6px; }
  /* The globe's own marker: grey for the city's hue, the ring for category. */
  .mk { width: 12px; height: 12px; border-radius: 50%; display: inline-block; box-sizing: border-box; background: #8d97a8; border: 2.5px solid; }
  .mk.big { border-color: #fff; box-shadow: 0 0 2px rgba(0, 0, 0, 0.95); }
  .mk.gem { border-color: #0a111c; box-shadow: 0 0 2px rgba(255, 255, 255, 0.95); }
  .face { color: var(--text-muted); font-variant-numeric: tabular-nums; }
  .clear { padding: 2px 4px; border: none; background: transparent; color: var(--text-primary); font-size: 0.8rem; text-decoration: underline; text-underline-offset: 3px; }

  /* --- the pair, beside the globe --------------------------------------- */
  .board.paired { grid-template-columns: minmax(260px, 320px) minmax(0, 1fr) minmax(340px, 440px); }
  .pair {
    height: var(--stage-h);
    overflow-y: auto;
    overscroll-behavior: contain;
    padding-right: 4px;
    scrollbar-color: #c9d0e3 transparent;
  }
  .apart { margin-bottom: 6px; font-size: 0.82rem; color: var(--text-muted); }

  /* Too narrow for three columns: the charts drop under the deck and globe. */
  @media (max-width: 1180px) {
    .board.paired { grid-template-columns: minmax(250px, 300px) minmax(0, 1fr); }
    .pair { grid-column: 1 / -1; height: auto; overflow: visible; max-width: 640px; width: 100%; justify-self: center; }
  }
  .caveat { margin-top: 18px; font-size: 0.76rem; color: var(--text-muted); }

  @media (max-width: 900px) {
    .board, .board.paired { grid-template-columns: 1fr; }
    .globe-col { order: -1; }
    .deck { height: 440px; }
    .globe-col { height: auto; }
    .globe { aspect-ratio: 1; max-height: 70vh; }
  }
</style>
