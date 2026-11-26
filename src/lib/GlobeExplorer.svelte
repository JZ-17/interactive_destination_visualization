<script>
  /**
   * Prototype B's globe, brought onto the main page in its style: every one
   * of the fifty where it really is, after the reader's own journey is over.
   *
   *   globe dot or deck pass --SELECT--> the two seats, the arc, the comparison
   *   two cities picked -------LINK----> globe and deck fade the rest
   *   hover -------------------LINK----> globe, deck and seats
   *
   * The two seats belong to the page, which opens them on the reader's own
   * cities. Sorting and hovering only steer this
   * section, so they live here.
   *
   * The deck is the same small boarding pass Rank the 50's draft used, and it
   * matters more here than there: half the globe is always round the back,
   * and the deck is how a city on the far side is reached.
   */
  import { RATE_OPTIONS, greatCircleKm, ticketPanel } from './data.js';
  import Globe from './Globe.svelte';
  import CardGrid from './CardGrid.svelte';
  import PersonalityCard from './PersonalityCard.svelte';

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
  let dragOver = $state(null);
  let onFace = $state(0);

  let measure = $derived(RATE_OPTIONS.find((o) => o.id === (measureKey || start)) ?? RATE_OPTIONS[0]);
  const groups = [...new Set(RATE_OPTIONS.map((a) => a.group))];

  let byName = $derived(new Map(cities.map((c) => [c.city, c])));
  let picks = $derived(slots.filter(Boolean));
  let a = $derived(slots[0] ? byName.get(slots[0]) : null);
  let b = $derived(slots[1] ? byName.get(slots[1]) : null);
  /** The chart beside the globe opens on one seated city and adds the second. */
  let first = $derived(a ?? b);
  let second = $derived(a ? b : null);
  let km = $derived(a && b ? greatCircleKm(a, b) : null);

  // One subset for the globe and the deck. A seated city stays on the globe
  // even when filtered out, so the arc always has both ends.
  let shown = $derived(cities);
  /** One colour per city: its ticket's, which its globe marker wears too. */
  const colorOf = (c) => spots?.get(c.city) ?? ticketPanel(c.hue);
  let shownNames = $derived(new Set(shown.map((c) => c.city)));
  let onGlobe = $derived([...shown, ...picks.filter((n) => !shownNames.has(n)).map((n) => byName.get(n))]);

  /* With two cities picked, everything else fades, on the deck and the globe
     alike, so the pair stands out. With one or none, nothing fades. */
  let lit = $derived(picks.length === 2 ? new Set(picks) : null);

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
    <h2>Compare any two of the fifty</h2>
    <p class="lede">
      Drag the globe to turn it. Click a city on the globe or in the deck to see its card.
    </p>
  </header>

  <div class="board">
    <!-- The deck: every city on screen at once, so the ones round the back of
         the globe can still be reached. -->
    <aside class="deck" aria-label="All cities">
      <div class="controls">
        <label class="field">
          <span>Sort by</span>
          <select bind:value={() => measure.id, (v) => (measureKey = v)}>
            {#each groups as g (g)}
              <optgroup label={g}>
                {#each RATE_OPTIONS.filter((o) => o.group === g) as o (o.id)}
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
          highlightNames={lit}
          {spots}
          ticket
          draggable
          onhovercity={(c) => (hovered = c)}
          onpickcity={pick}
        />
      </div>
    </aside>

    <!-- The two seats, as cards: a seated city shows its personality card in
         the colour of its pass and its dot, with a button to take it off; an
         empty seat says what to do, and a pass can be dragged onto it. -->
    <aside class="pair" aria-label="Seated cities">
      <p class="apart" aria-live="polite">
        {#if second}
          {Math.round(km).toLocaleString('en-US')} km apart,
          {first.region === second.region ? `both in ${first.region}` : `${first.region} and ${second.region}`}
        {:else if first}
          Pick a second city to set its card beside this one.
        {:else}
          Pick two cities to compare them.
        {/if}
      </p>
      <div class="cards-pair">
        {#each [0, 1] as i (i)}
          {@const held = slots[i] ? byName.get(slots[i]) : null}
          <div
            class="slot"
            class:over={dragOver === i}
            role="group"
            aria-label={held ? `Seat ${i + 1}: ${held.city}` : `Seat ${i + 1}, empty`}
            ondragover={(e) => { e.preventDefault(); e.dataTransfer.dropEffect = 'move'; dragOver = i; }}
            ondragleave={() => { if (dragOver === i) dragOver = null; }}
            ondrop={(e) => drop(e, i)}
          >
            {#if held}
              {#key held.city}<PersonalityCard city={held} color={colorOf(held)} />{/key}
              <button class="x" aria-label="Remove {held.city}" onclick={() => clearSeat(i)}>×</button>
            {:else}
              <div class="empty-card">
                <span>{i === 0 && !slots[1] ? 'Pick a city' : 'Pick a second city'}</span>
                <small>Click one on the globe or in the deck, or drag a pass here.</small>
              </div>
            {/if}
          </div>
        {/each}
      </div>
    </aside>

    <div class="globe-col">
      <div class="globe" style="--ticket:{(a && spots?.get(a.city)) || 'var(--text-primary)'}">
        <Globe
          cities={onGlobe}
          {countries}
          highlightNames={lit}
          hoveredCity={hovered}
          {picks}
          focusCities={picks}
          showCaption={false}
          light
          shapes
          {colorOf}
          onhovercity={(c) => (hovered = c)}
          onpickcity={pick}
          onvisiblecount={(n) => (onFace = n)}
        />
      </div>

      <p class="foot">
        <span class="key"><svg class="mk-key" viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="5" /></svg>Big destination</span>
        <span class="key"><svg class="mk-key" viewBox="0 0 12 12" aria-hidden="true"><path d="M6 0.6 11.4 6 6 11.4 0.6 6Z" /></svg>Hidden gem</span>
        <span class="face">{onFace} of {onGlobe.length} on this side</span>
        <!-- Always in the layout, only shown once a city is seated: appearing
             would make this line taller and shrink the globe above it. -->
        <button
          class="clear"
          class:hidden={!picks.length}
          disabled={!picks.length}
          aria-hidden={!picks.length}
          onclick={() => onslots([null, null])}
        >Clear all</button>
      </p>
    </div>

  </div>

  <p class="caveat">
    Each city’s marker wears its ticket’s colour, only to tell neighbours apart. Circles are
    big destinations and diamonds hidden gems, labels we gave by hand.
  </p>
</div>

<style>
  /* Full width, on the white the page gives this scene: no card, so the deck,
     the globe and the pair run edge to edge with only the page's gutters. */
  .explore { --surface: #fff; width: 100%; padding-inline: clamp(16px, 3.5vw, 56px); }
  .scene-head { width: 100%; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .lede { margin-top: 8px; max-width: 80ch; line-height: 1.5; color: var(--text-secondary); }

  .board {
    margin-top: 32px;
    display: grid;
    /* Deck, the two cards, then the globe in the widest column. */
    grid-template-columns: minmax(220px, 260px) minmax(420px, 540px) minmax(0, 1fr);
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
  /* A segmented toggle: a soft grey track, and the chosen side lifted out of
     it as a white button with the page's button shading. Shared with Rank
     the 50's By theme / By sales pitch, so the two read as one control. */
  .mode { display: inline-flex; gap: 2px; padding: 4px; border-radius: 999px; background: #e9edf5; }
  .mode button { padding: calc(6px + 0.14em) 15px calc(6px - 0.14em); border: none; border-radius: 999px; background: transparent; color: var(--text-secondary); font-size: 0.86rem; box-shadow: none; transition: background-color 0.15s ease, color 0.15s ease, box-shadow 0.15s ease; }
  .mode button:hover:not([aria-pressed='true']) { color: var(--text-primary); }
  .mode button[aria-pressed='true'] { background: #fff; color: var(--text-primary); box-shadow: var(--btn-shade); }

  /* --- the globe ------------------------------------------------------------ */
  .globe-col { display: flex; flex-direction: column; align-items: center; gap: 12px; min-width: 0; }
  .globe { width: 100%; flex: 1 1 auto; min-height: 0; display: flex; justify-content: center; }
  .globe :global(figure) { height: 100%; }
  .globe :global(.stage) { height: 100%; max-width: min(100%, 760px); }


  .foot { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 6px 16px; font-size: 0.78rem; color: var(--text-secondary); }
  .key { display: inline-flex; align-items: center; gap: 6px; }
  /* The key: category is the marker's shape, in one neutral ink. */
  .mk-key { width: 12px; height: 12px; fill: #8d95aa; }
  .face { color: var(--text-muted); font-variant-numeric: tabular-nums; }
  .clear.hidden { visibility: hidden; }
  .clear { padding: 2px 4px; border: none; background: transparent; color: var(--text-primary); font-size: 0.8rem; text-decoration: underline; text-underline-offset: 3px; }

  /* --- the pair, beside the globe --------------------------------------- */
  /* Two cards always fit, so the column never scrolls: a scrolling box would
     cut the cards' shadows off at its edges and show as a grey panel. */
  .pair { min-width: 0; }
  .apart { margin-bottom: 14px; font-size: 0.82rem; color: var(--text-muted); }
  /* The two seats side by side, each a card or an empty card-shaped slot. */
  .cards-pair { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; padding: 10px 8px 28px; }
  .slot { position: relative; }
  .slot .x {
    position: absolute; top: -9px; right: -9px; z-index: 3;
    width: 30px; height: 30px; padding: 0 0 0.1em; border: none; border-radius: 50%;
    background: #fff; box-shadow: var(--btn-shade);
    color: var(--text-primary); font-size: 1.15rem; line-height: 1;
    transition: transform 0.12s ease, box-shadow 0.12s ease;
  }
  .slot .x:hover { transform: translateY(-1px); box-shadow: var(--btn-shade-hover); }
  .slot .x:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 2px; }
  .empty-card {
    aspect-ratio: 5 / 7;
    box-sizing: border-box;
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px;
    padding: 18px; border: 1.5px dashed #c6cfde; border-radius: 18px;
    text-align: center; color: var(--text-secondary); font-size: 0.95rem;
    transition: border-color 120ms, background-color 120ms;
  }
  .empty-card small { font-size: 0.76rem; line-height: 1.4; color: var(--text-muted); }
  .slot.over .empty-card { border-color: var(--text-primary); background: rgba(25, 30, 59, 0.04); }

  /* Too narrow for three columns: the cards drop under the deck and globe. */
  @media (max-width: 1180px) {
    .board { grid-template-columns: minmax(250px, 300px) minmax(0, 1fr); }
    .pair { grid-column: 1 / -1; order: 3; height: auto; overflow: visible; max-width: 520px; width: 100%; justify-self: center; }
  }
  .caveat { margin-top: 18px; font-size: 0.76rem; color: var(--text-muted); }

  /* Wide enough for deck, globe and cards side by side: the whole section is
     one screen. The page gives it the viewport's height; the deck, the globe
     and the cards share whatever the headings leave, instead of a fixed
     share of the screen added on top of them. */
  @media (min-width: 1181px) {
    .explore { height: 100%; display: flex; flex-direction: column; }
    .board { flex: 1 1 auto; min-height: 0; margin-top: 18px; grid-template-rows: minmax(0, 1fr); }
    .deck, .globe-col, .pair { height: auto; min-height: 0; }
    .caveat { margin-top: 10px; }
  }

  @media (max-width: 900px) {
    .board { grid-template-columns: 1fr; }
    .globe-col { order: -1; }
    .deck { height: 440px; }
    .globe-col { height: auto; }
    .globe { aspect-ratio: 1; max-height: 70vh; }
  }
</style>
