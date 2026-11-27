<script>
  /**
   * The fifty cities on a world map. Pins are one neutral grey because nothing
   * here encodes category; only the reader's destination wears its ticket colour.
   * Each pin is a real <button> in an HTML layer, so it gets focus and a card
   * with a working link; tabbing runs pin, its link, next pin.
   */
  import { geoNaturalEarth1, geoPath } from 'd3-geo';
  import { PIN } from './ticketArt.js';

  let { cities = [], land = null, selected = '' } = $props();

  // Pins position in percentages of this box, so map and pins stay registered at any width.
  const W = 1000;
  const H = 500;

  const projection = geoNaturalEarth1().fitExtent([[6, 6], [W - 6, H - 6]], { type: 'Sphere' });
  const path = geoPath(projection);

  let shapes = $derived(land ? land.features.map((f) => path(f)).filter(Boolean) : []);

  // Crop to the land, not the sphere, so there is no empty band of sea below.
  const PAD = 8;
  let box = $derived.by(() => {
    if (!land) return { x: 0, y: 0, w: W, h: H };
    const [[x0, y0], [x1, y1]] = path.bounds(land);
    const x = Math.max(0, x0 - PAD);
    const y = Math.max(0, y0 - PAD);
    return { x, y, w: Math.min(W, x1 + PAD) - x, h: Math.min(H, y1 + PAD) - y };
  });

  // Sorted north to south so southern pins paint last and Europe's overlap reads as depth.
  let pins = $derived(
    cities
      .filter((c) => Number.isFinite(c.lon) && Number.isFinite(c.lat))
      .map((c) => {
        const [x, y] = projection([c.lon, c.lat]);
        return {
          city: c.city,
          country: c.country,
          gem: c.category === 'hidden',
          link: c.siteLink,
          x: ((x - box.x) / box.w) * 100,
          y: ((y - box.y) / box.h) * 100
        };
      })
      .sort((a, b) => a.y - b.y)
  );

  // `held` is a pin clicked open, so its card stays still on touch screens and in Europe's pile.
  let hovered = $state(null);
  let held = $state(null);
  let shown = $derived(held ?? hovered);

  let plate = $state(null);

  /**
   * Hover resolves to the nearest pin, not the art on top. In Europe some pins
   * show under 10% of their shape, so hit-testing the art leaves them unreachable.
   */
  const REACH = 38; // px; past this the pointer is over open sea

  function aim(e) {
    if (held) return;
    if (e.target.closest?.('.card, .tag')) return;
    const r = plate.getBoundingClientRect();
    const mx = e.clientX - r.left;
    const my = e.clientY - r.top;
    let best = null;
    let bestD = Infinity;
    for (const p of pins) {
      const dx = (p.x / 100) * r.width - mx;
      const dy = (p.y / 100) * r.height - my;
      const d = dx * dx + dy * dy;
      if (d < bestD) {
        bestD = d;
        best = p;
      }
    }
    hovered = best && bestD <= REACH * REACH ? best.city : null;
  }

  // Which way a card opens, so cards near an edge stay on screen.
  const sideOf = (p) => (p.x < 15 ? 'start' : p.x > 85 ? 'end' : 'mid');
  const placeOf = (p) => (p.y < 26 ? 'below' : 'above');

  /** visitlondon.com, not https://www.visitlondon.com/. */
  function host(url) {
    try {
      return new URL(url).hostname.replace(/^www\./, '');
    } catch {
      return url;
    }
  }

  function toggle(name) {
    held = held === name ? null : name;
    hovered = name;
  }
</script>

<!-- The wrapper's handlers only clear; the keyboard path runs through the pins. -->
<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<figure
  class="atlas-map"
  style="--aspect: {box.w / box.h}"
  onmouseleave={() => (hovered = null)}
  onkeydown={(e) => {
    if (e.key === 'Escape') {
      held = null;
      hovered = null;
    }
  }}
>
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div
    class="plate"
    style="aspect-ratio: {box.w} / {box.h}"
    bind:this={plate}
    onmousemove={aim}
  >
    <svg class="land" viewBox="{box.x} {box.y} {box.w} {box.h}" role="img" aria-label="World map">
      {#each shapes as d, i (i)}
        <path {d} />
      {/each}
    </svg>

    <div class="pins" class:picked={!!selected}>
      {#each pins as p (p.city)}
        <div
          class="pin-at"
          class:open={shown === p.city}
          class:chosen={p.city === selected}
          style="left:{p.x}%; top:{p.y}%"
        >
          {#if p.city === selected}
            <span class="halo" aria-hidden="true"></span>
          {/if}

          <button
            class="pin"
            class:lit={shown === p.city}
            aria-label="{p.city}, {p.country}"
            aria-expanded={shown === p.city}
            onfocus={() => (hovered = p.city)}
            onclick={() => toggle(p.city)}
          >
            <svg viewBox="0 0 46 53" aria-hidden="true"><path d={PIN} /></svg>
          </button>

          <!-- The destination's tag shows only at rest; any open card replaces
               it, so two name boxes never compete. The halo keeps it marked. -->
          {#if p.city === selected && !shown}
            <span class="tag {sideOf(p)} {placeOf(p)}">
              <span class="tag-kicker">Your destination</span>
              <span class="tag-city">{p.city}</span>
              <!-- Category, same dot-and-name pairing the hover card uses: the
                   chosen city was the one place it did not appear. -->
              <span class="kind"><i class:gem={p.gem}></i>{p.gem ? 'Hidden gem' : 'Big destination'}</span>
              {#if p.link}
                <a href={p.link} target="_blank" rel="noopener noreferrer">
                  {host(p.link)}
                  <svg class="out" viewBox="0 0 12 12" aria-hidden="true">
                    <path d="M4 2h6v6M10 2 2.6 9.4" />
                  </svg>
                </a>
              {/if}
            </span>
          {/if}

          {#if shown === p.city}
            <div class="card {sideOf(p)} {placeOf(p)}">
              <p class="city">{p.city}</p>
              <p class="country">{p.country}</p>
              <!-- Category: colour as a dot, always with its name beside it. -->
              <p class="kind"><i class:gem={p.gem}></i>{p.gem ? 'Hidden gem' : 'Big destination'}</p>
              {#if p.link}
                <a href={p.link} target="_blank" rel="noopener noreferrer">
                  {host(p.link)}
                  <svg class="out" viewBox="0 0 12 12" aria-hidden="true">
                    <path d="M4 2h6v6M10 2 2.6 9.4" />
                  </svg>
                </a>
              {/if}
            </div>
          {/if}
        </div>
      {/each}
    </div>
  </div>

</figure>

<style>
  .atlas-map {
    margin: 0;
    width: 100%;
  }

  .plate {
    position: relative;
    width: 100%;
  }

  .land {
    display: block;
    width: 100%;
    height: 100%;
  }
  /* One flat colour; the matching stroke closes antialiased seams between countries. */
  .land path {
    fill: #e0c5c5;
    stroke: #e0c5c5;
    stroke-width: 0.6;
  }

  .pins {
    position: absolute;
    inset: 0;
  }

  /* A zero-size point at the city. Everything hangs off it and sizes off
     `--pw`, so the chosen pin can grow without coming unstuck. */
  .pin-at {
    position: absolute;
    width: 0;
    height: 0;
    --pw: clamp(17px, 2.1vw, 24px);
  }
  .pin-at.chosen {
    --pw: clamp(23px, 2.8vw, 32px);
    z-index: 2;
  }
  .pin-at.open {
    z-index: 3;
  }

  .pin {
    position: absolute;
    left: 0;
    top: 0;
    /* The art's tip, not its box, sits on the city. */
    transform: translate(-50%, -84.15%);
    transform-origin: 50% 84.15%;
    width: var(--pw);
    padding: 0;
    border: none;
    background: none;
    line-height: 0;
    cursor: pointer;
    transition: transform 0.14s ease;
  }
  .pin svg {
    display: block;
    width: 100%;
    height: auto;
    fill: var(--ink-pin, #6b7084);
    filter: drop-shadow(0 0 4px rgba(0, 0, 0, 0.22));
    transition: fill 0.14s ease, opacity 0.14s ease;
  }

  /* Grey at 3.03:1 on land and 4.13:1 on sea, so every pin holds an edge;
     opacity would fade the shadow too. The destination wears its ticket colour. */
  .pins.picked .pin-at:not(.chosen) {
    --ink-pin: #6b7084;
  }
  .pin-at.chosen {
    --ink-pin: var(--ticket, #4a2d1c);
  }
  /* Keyed off the open card, not `:hover`: hover resolves by nearest centre,
     so the pointer is often not over the art. */
  .pins.picked .pin-at.open:not(.chosen) {
    --ink-pin: #191e3b;
  }
  .pin:hover,
  .pin.lit {
    transform: translate(-50%, -84.15%) scale(1.34);
  }
  .pin-at:not(.chosen) .pin.lit svg {
    fill: #191e3b;
  }
  .pin:focus-visible {
    outline: none;
  }
  .pin:focus-visible svg {
    filter: drop-shadow(0 0 0 2px #191e3b) drop-shadow(0 0 4px rgba(0, 0, 0, 0.3));
  }

  /* The selection ring and halo. Centred on the pin's head, which sits 21.6
     of 53 box-heights above the tip: the 0.47 below. */
  .halo {
    position: absolute;
    left: 0;
    top: 0;
    width: calc(var(--pw) * 2.05);
    aspect-ratio: 1;
    transform: translate(-50%, -50%) translateY(calc(var(--pw) * -0.47));
    border-radius: 50%;
    border: 2px solid color-mix(in srgb, var(--ticket, #4a2d1c) 42%, transparent);
    /* Part-filled so it lifts the pin off land and sea without becoming a dot. */
    background: rgba(255, 255, 255, 0.5);
    box-shadow:
      0 0 0 5px rgba(25, 30, 59, 0.05),
      0 6px 18px rgba(25, 30, 59, 0.12);
    pointer-events: none;
  }

  .tag {
    position: absolute;
    display: block;
    width: max-content;
    max-width: 190px;
    padding: 5px 12px 7px;
    background: #fff;
    border-radius: 12px;
    box-shadow:
      0 5px 16px rgba(0, 0, 0, 0.13),
      inset 0 -1.5px 0 rgba(0, 0, 0, 0.07);
    font-family: var(--display);
    text-align: center;
    white-space: nowrap;
    pointer-events: auto;
  }
  .tag a {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    margin-top: 2px;
    font-size: 0.74rem;
    color: var(--text-secondary, #4a5068);
    text-decoration-color: rgba(25, 30, 59, 0.35);
    text-underline-offset: 2px;
  }
  .tag a:hover { color: var(--text-primary, #191e3b); text-decoration-color: currentColor; }
  /* Names what the marker is, so the halo needs no legend. */
  .tag-kicker {
    display: block;
    font-size: 0.6rem;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #121212;
    opacity: 0.45;
  }
  .tag-city {
    display: block;
    margin-top: 1px;
    font-size: 0.86rem;
    font-weight: 700;
    color: var(--ticket, #4a2d1c);
  }
  .tag.above { bottom: calc(var(--pw) * 1.3); }
  .tag.below { top: calc(var(--pw) * 0.42); }
  .tag.mid   { left: 50%; transform: translateX(-50%); }
  .tag.start { left: -10px; }
  .tag.end   { right: -10px; }

  .card {
    position: absolute;
    width: max-content;
    max-width: 230px;
    padding: 9px 13px 10px;
    background: #fff;
    border-radius: 13px;
    box-shadow:
      0 10px 26px rgba(0, 0, 0, 0.12),
      inset 0 -1.5px 0 rgba(0, 0, 0, 0.08);
    text-align: left;
    pointer-events: auto;
  }
  /* Offset by `--pw`, since the pin stands about that high above its tip. */
  .card.above { bottom: calc(var(--pw) * 1.12); }
  .card.below { top: calc(var(--pw) * 0.34); }
  .card.mid   { left: 50%; transform: translateX(-50%); }
  .card.start { left: -8px; }
  .card.end   { right: -8px; }

  .card p {
    margin: 0;
    line-height: 1.25;
  }
  .city {
    font-family: var(--display);
    font-size: 1.02rem;
    font-weight: 700;
    color: #121212;
  }
  .country {
    font-size: 0.78rem;
    color: #121212;
    opacity: 0.6;
  }
  .card .kind {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 4px;
    font-size: 0.76rem;
    color: #121212;
  }
  /* The tag is centred, so its category line centres with it. */
  .tag .kind {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    margin-top: 3px;
    font-size: 0.72rem;
    color: #121212;
  }
  .kind i { width: 8px; height: 8px; border-radius: 50%; flex: none; background: var(--big, #1668e3); }
  .kind i.gem { background: var(--gem, #c77a00); }
  .card a {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    margin-top: 5px;
    font-size: 0.76rem;
    color: var(--text-secondary, #4a5068);
    text-decoration-color: rgba(25, 30, 59, 0.35);
    text-underline-offset: 2px;
  }
  .card a:hover {
    text-decoration-color: currentColor;
  }
  .out {
    width: 8px;
    height: 8px;
    flex: none;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.6;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  @media (prefers-reduced-motion: reduce) {
    .pin,
    .pin svg {
      transition: none;
    }
  }
</style>
