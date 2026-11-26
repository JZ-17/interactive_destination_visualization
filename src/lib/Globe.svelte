<script>
  /**
   * A large orthographic globe. Drag to spin it, click a city to select it.
   * Orthographic because a globe does not distort distance the way a flat map
   * does. Half the cities are always behind the sphere, so selecting a city
   * spins it to the front.
   */
  import { geoOrthographic, geoPath, geoDistance, geoInterpolate } from 'd3-geo';

  let {
    cities = [],
    /** GeoJSON FeatureCollection of countries. */
    countries = null,
    /** Names to keep emphasised; the rest stay drawn and clickable. */
    highlightNames = null,
    hoveredCity = null,
    picks = [],
    showPickArc = true,
    /** How far the arc bows off the surface, as a fraction of the radius. 0 is a plain great circle. */
    arcLift = 0.16,
    showCaption = true,
    /** The main page's skin: pale sea and the atlas's flat pink land. */
    light = false,
    /** One name faces that city; two face their midpoint so the pair and arc are both visible. */
    focusCities = [],
    /** Category as shape (circle = big destination, diamond = hidden gem) rather than ring tone. */
    shapes = false,
    /** Name -> fill, so a marker wears its ticket's colour. */
    colorOf = null,
    onhovercity = () => {},
    onpickcity = () => {},
    onvisiblecount = () => {}
  } = $props();

  const size = 720;
  const R = size / 2 - 22;

  /**
   * [yaw, pitch]. Pitch is fixed so the globe spins like a desk globe and keeps
   * a stable up. Every city is reachable by yaw alone: the furthest, Tasmania,
   * sits ~58 degrees from this centre latitude.
   */
  const PITCH = -15;
  let rotation = $state([20, PITCH]);
  let dragging = $state(false);

  let projection = $derived(
    geoOrthographic()
      .scale(R)
      .translate([size / 2, size / 2])
      .rotate([rotation[0], rotation[1], 0])
      .clipAngle(90)
  );
  let path = $derived(geoPath(projection));

  let centre = $derived([-rotation[0], -rotation[1]]);
  const onFront = (c) => geoDistance([c.lon, c.lat], centre) < Math.PI / 2 - 0.02;

  let byName = $derived(new Map(cities.map((c) => [c.city, c])));

  function faceCity(name) {
    const c = byName.get(name);
    if (!c) return;
    rotation = [-c.lon, PITCH];
  }

  function pick(name) {
    // Bring it to the front first, so a click on the rim does not feel random.
    faceCity(name);
    onpickcity(name);
  }

  // Without this, a city picked elsewhere could be selected but on the far side.
  $effect(() => {
    const names = focusCities.filter((n) => byName.has(n));
    if (!names.length) return;
    if (names.length === 1) {
      rotation = [-byName.get(names[0]).lon, PITCH];
      return;
    }
    const a = byName.get(names[0]);
    const b = byName.get(names[names.length - 1]);
    const mid = geoInterpolate([a.lon, a.lat], [b.lon, b.lat])(0.5);
    rotation = [-mid[0], PITCH];
  });

  let last = null;
  function down(e) {
    dragging = true;
    last = [e.clientX, e.clientY];
    e.currentTarget.setPointerCapture(e.pointerId);
  }
  function move(e) {
    if (!dragging || !last) return;
    const [px] = last;
    // Degrees per pixel. Vertical movement is ignored.
    const k = 0.25;
    rotation = [rotation[0] + (e.clientX - px) * k, PITCH];
    last = [e.clientX, e.clientY];
  }
  function up(e) {
    dragging = false;
    last = null;
    if (e.pointerId !== undefined && e.currentTarget.hasPointerCapture?.(e.pointerId)) {
      e.currentTarget.releasePointerCapture(e.pointerId);
    }
  }

  /**
   * The arc between the two picks, offset perpendicular to the chord by
   * sin(pi * t). A radial push would leave it straight, since a picked city is
   * rotated to the disc's centre. Far-side points are dropped, because the
   * orthographic projection would fold them over the near side.
   */
  let pickArc = $derived.by(() => {
    if (!showPickArc || picks.length < 2) return null;
    const a = byName.get(picks[0]);
    const b = byName.get(picks[1]);
    if (!a || !b) return null;

    const interp = geoInterpolate([a.lon, a.lat], [b.lon, b.lat]);
    const cx = size / 2;
    const cy = size / 2;
    const STEPS = 96;

    const pts = [];
    for (let i = 0; i <= STEPS; i++) {
      const t = i / STEPS;
      const geo = interp(t);
      if (geoDistance(geo, centre) >= Math.PI / 2) {
        pts.push(null);
        continue;
      }
      const xy = projection(geo);
      pts.push(xy ? { t, x: xy[0], y: xy[1] } : null);
    }

    const seen = pts.filter(Boolean);
    if (seen.length < 2) return null;

    const p0 = seen[0];
    const p1 = seen[seen.length - 1];
    const dx = p1.x - p0.x;
    const dy = p1.y - p0.y;
    const chord = Math.hypot(dx, dy);
    if (chord < 1) return null;

    let nx = -dy / chord;
    let ny = dx / chord;
    // Bow away from the globe's centre.
    const mid = seen[Math.floor(seen.length / 2)];
    if ((mid.x - cx) * nx + (mid.y - cy) * ny < 0) {
      nx = -nx;
      ny = -ny;
    }
    const amp = arcLift * chord;
    const span = p1.t - p0.t || 1;

    const runs = [];
    let run = [];
    for (const q of pts) {
      if (!q) {
        if (run.length > 1) runs.push(run);
        run = [];
        continue;
      }
      const u = (q.t - p0.t) / span;
      const k = amp * Math.sin(Math.PI * u);
      run.push([q.x + nx * k, q.y + ny * k]);
    }
    if (run.length > 1) runs.push(run);
    if (!runs.length) return null;

    const d = runs
      .map((r) => r.map((q, i) => `${i ? 'L' : 'M'}${q[0].toFixed(2)},${q[1].toFixed(2)}`).join(''))
      .join(' ');

    // Anchor the distance to the middle of the longest visible run, since the
    // true midpoint may be round the back.
    const longest = runs.reduce((a, b) => (b.length > a.length ? b : a));
    const m = longest[Math.floor(longest.length / 2)];

    // Near the rim the outward offset leaves the drawing: flip inward, then clamp.
    const PAD = 30;
    const inBounds = (q) =>
      q.x > PAD && q.x < size - PAD && q.y > PAD && q.y < size - PAD;
    let label = { x: m[0] + nx * 15, y: m[1] + ny * 15 };
    if (!inBounds(label)) label = { x: m[0] - nx * 15, y: m[1] - ny * 15 };
    label = {
      x: Math.min(size - PAD, Math.max(PAD, label.x)),
      y: Math.min(size - PAD, Math.max(PAD, label.y))
    };

    return { d, label };
  });

  let pickKm = $derived.by(() => {
    if (picks.length < 2) return null;
    const a = byName.get(picks[0]);
    const b = byName.get(picks[1]);
    if (!a || !b) return null;
    return 6371 * geoDistance([a.lon, a.lat], [b.lon, b.lat]);
  });

  /**
   * A tint per country, for separation only (not an encoding, no legend).
   * Golden-angle hues so neighbours differ, at fixed low saturation.
   */
  function countryFill(i) {
    return `hsl(${((i * 137.508) % 360).toFixed(1)} 20% 22%)`;
  }
  function countryStroke(i) {
    return `hsl(${((i * 137.508) % 360).toFixed(1)} 22% 34%)`;
  }

  const graticule = (() => {
    const lines = [];
    for (let lon = -180; lon < 180; lon += 30) {
      lines.push({
        type: 'LineString',
        coordinates: Array.from({ length: 37 }, (_, i) => [lon, -90 + i * 5])
      });
    }
    for (let lat = -60; lat <= 60; lat += 30) {
      lines.push({
        type: 'LineString',
        coordinates: Array.from({ length: 73 }, (_, i) => [-180 + i * 5, lat])
      });
    }
    return lines;
  })();

  let visible = $derived(cities.filter(onFront));
  // The far side is hidden, so this count is the only cue those cities exist.
  $effect(() => onvisiblecount(visible.length));
  let faded = (c) => (highlightNames ? !highlightNames.has(c.city) : false);
</script>

<figure>
  <div class="stage">
    <svg
      viewBox="0 0 {size} {size}"
      class:dragging
      class:light
      class:shapes
      role="application"
      aria-label="Rotatable globe of 50 tourism-board cities. Click a city to select it for comparison."
      onpointerdown={down}
      onpointermove={move}
      onpointerup={up}
      onpointerleave={up}
    >
      <defs>
        <radialGradient id="globeShade" cx="35%" cy="32%" r="78%">
          <stop offset="0%" stop-color="var(--ocean-hi)" />
          <stop offset="100%" stop-color="var(--ocean-lo)" />
        </radialGradient>
      </defs>

      <circle cx={size / 2} cy={size / 2} r={R + 5} class="glow" />
      <circle cx={size / 2} cy={size / 2} r={R + 1} class="glow-inner" />
      <circle cx={size / 2} cy={size / 2} r={R} class="ocean" fill="url(#globeShade)" />

      {#each graticule as g}
        <path class="grat" d={path(g)} />
      {/each}

      {#if countries}
        {#each countries.features as f, i (f.id ?? i)}
          <path class="country" d={path(f)} fill={light ? null : countryFill(i)} stroke={light ? null : countryStroke(i)} />
        {/each}
      {/if}

      <circle cx={size / 2} cy={size / 2} r={R} class="rim" />

      {#if pickArc}
        <path class="arc" d={pickArc.d} />
      {/if}

      {#each visible as c (c.city)}
        {@const p = projection([c.lon, c.lat])}
        {#if p}
          {@const r = picks.includes(c.city) ? 7.5 : shapes ? 5.5 : 5}
          {@const fill = colorOf?.(c) ?? (c.hue !== undefined ? `hsl(${c.hue} 70% 58%)` : null)}
          <path
            style={fill ? `--dot-city: ${fill};` : undefined}
            d={shapes && c.category === 'hidden'
              ? `M${p[0]} ${p[1] - r * 1.3}L${p[0] + r * 1.3} ${p[1]}L${p[0]} ${p[1] + r * 1.3}L${p[0] - r * 1.3} ${p[1]}Z`
              : `M${p[0] - r} ${p[1]}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`}
            class="dot"
            class:gem={c.category === 'hidden'}
            class:faded={faded(c)}
            class:picked={picks.includes(c.city)}
            class:hovered={hoveredCity === c.city}
            role="button"
            tabindex="0"
            aria-label="{c.city}, {c.country}"
            onclick={(e) => { e.stopPropagation(); pick(c.city); }}
            onkeydown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(c.city); }
            }}
            onpointerdown={(e) => e.stopPropagation()}
            onmouseenter={() => onhovercity(c.city)}
            onmouseleave={() => onhovercity(null)}
            onfocus={() => onhovercity(c.city)}
            onblur={() => onhovercity(null)}
          ></path>
        {/if}
      {/each}

      {#if pickArc && pickKm !== null}
        <text
          class="arclabel"
          x={pickArc.label.x}
          y={pickArc.label.y}
          text-anchor="middle"
          dominant-baseline="middle"
        >{Math.round(pickKm).toLocaleString()} km</text>
      {/if}

      {#each visible.filter((c) => picks.includes(c.city) || hoveredCity === c.city) as c (c.city)}
        {@const p = projection([c.lon, c.lat])}
        {#if p}
          <text class="label" x={p[0] + 10} y={p[1] + 4}>{c.city}</text>
        {/if}
      {/each}
    </svg>
  </div>

  {#if showCaption}
    <figcaption>
      <p class="note">
        <strong>Drag to spin.</strong> Click a city to select it, and the globe turns
        to bring it to the front. Pick two to compare them below.
        <span class="count">{visible.length} of {cities.length} cities on this face</span>
      </p>
    </figcaption>
  {/if}
</figure>

<style>
  /* width:100% stops a centred flex column shrinking the globe to its content;
     min-height:0 lets .stage shrink in a height-constrained parent. */
  figure {
    margin: 0; width: 100%; min-height: 0;
    display: flex; flex-direction: column; gap: 10px; align-items: center;
  }
  /* Square, with height driving width, so it grows until either runs out. */
  .stage {
    flex: 1 1 auto;
    min-height: 0;
    aspect-ratio: 1;
    width: auto;
    max-width: min(100%, var(--globe-max, 720px));
    margin-inline: auto;
  }

  svg {
    width: 100%;
    height: 100%;
    display: block;
    cursor: ew-resize;
    touch-action: pan-y;
    /* Dark, low-chroma scenery so the markers' hues stay the most saturated
       thing on screen and a white or black ring reads by luminance. */
    --ocean-hi: #1d4a6b;
    --ocean-lo: #060f1c;
  }
  svg.dragging { cursor: ew-resize; }

  .ocean { stroke: none; }
  .glow { fill: none; stroke: #7fc4ff; stroke-opacity: 0.45; stroke-width: 9; }
  .glow-inner { fill: none; stroke: #bfe4ff; stroke-opacity: 0.3; stroke-width: 2.5; }
  .rim { fill: none; stroke: rgba(150, 200, 255, 0.3); stroke-width: 1; }
  .grat { fill: none; stroke: #9fd0ff; stroke-opacity: 0.12; stroke-width: 0.6; pointer-events: none; }
  .country { stroke-width: 0.45; pointer-events: none; }

  .arc {
    fill: none;
    stroke: #cfe9ff;
    stroke-width: 2.2;
    stroke-opacity: 0.95;
    stroke-linecap: round;
    pointer-events: none;
  }

  /* Fill is the city's hue; the ring is category, white or near-black.
     Luminance survives any terrain and colour blindness, and the
     opposite-toned halo keeps each ring readable on ocean and desert. */
  .dot {
    fill: var(--dot-city, var(--big));
    stroke: #ffffff;
    stroke-width: 2.6;
    cursor: pointer;
    filter: drop-shadow(0 0 1.6px rgba(0, 0, 0, 0.95));
  }
  .dot.gem {
    stroke: #0a111c;
    filter: drop-shadow(0 0 1.6px rgba(255, 255, 255, 0.95));
  }
  .dot.faded { opacity: 0.25; }
  /* Selection thickens the ring and adds a halo, never a new hue. */
  .dot.picked, .dot.hovered { stroke-width: 4.2; }
  .dot.picked { filter: drop-shadow(0 0 6px rgba(140, 200, 255, 0.95)); }
  .dot.gem.picked { filter: drop-shadow(0 0 6px rgba(255, 205, 130, 0.95)); }
  .dot:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 2px; }

  .arclabel {
    font-size: 12.5px;
    font-weight: 700;
    fill: #eaf4ff;
    paint-order: stroke;
    stroke: rgba(4, 10, 20, 0.92);
    stroke-width: 5;
    stroke-linejoin: round;
    pointer-events: none;
    font-variant-numeric: tabular-nums;
  }

  .label {
    font-size: 13px;
    font-weight: 650;
    fill: #eaf4ff;
    paint-order: stroke;
    stroke: rgba(4, 10, 20, 0.9);
    stroke-width: 3.5;
    pointer-events: none;
  }

  /* The main page's skin: the atlas's land on a pale sea. */
  svg.light { --ocean-hi: #f4f8fd; --ocean-lo: #d3e0f0; }
  svg.light .glow { stroke: #b9cde6; stroke-opacity: 0.5; stroke-width: 8; }
  svg.light .glow-inner { stroke: #ffffff; stroke-opacity: 0.7; }
  svg.light .rim { stroke: rgba(25, 30, 59, 0.12); }
  svg.light .grat { stroke: #5d7aa3; stroke-opacity: 0.14; }
  svg.light .country { fill: #e0c5c5; stroke: #f1e3e3; stroke-width: 0.6; }
  svg.light .arc { stroke: var(--ticket, var(--text-primary)); stroke-width: 2.4; stroke-dasharray: 2 6; }
  svg.light .dot.picked { filter: drop-shadow(0 0 1.6px rgba(0, 0, 0, 0.95)) drop-shadow(0 0 5px rgba(25, 30, 59, 0.45)); }
  svg.light .dot.gem.picked { filter: drop-shadow(0 0 1.6px rgba(255, 255, 255, 0.95)) drop-shadow(0 0 5px rgba(25, 30, 59, 0.45)); }
  /* With shapes, category is the outline, so every marker gets the same edge. */
  svg.shapes .dot, svg.shapes .dot.gem { stroke: #ffffff; stroke-width: 1.6; filter: drop-shadow(0 0 1.4px rgba(0, 0, 0, 0.55)); }
  svg.shapes .dot.picked, svg.shapes .dot.hovered { stroke-width: 2.6; }
  svg.shapes .dot.picked, svg.shapes .dot.gem.picked { filter: drop-shadow(0 0 1.6px rgba(0, 0, 0, 0.9)) drop-shadow(0 0 5px rgba(25, 30, 59, 0.45)); }
  svg.light .label, svg.light .arclabel { fill: var(--text-primary); stroke: rgba(255, 255, 255, 0.92); }
  /* Drawn 720 units wide but shown at ~450-550px, so labels are set larger
     to land near 14px on screen. */
  svg.light .label { font-size: 21px; }
  svg.light .arclabel { font-size: 18px; }

  figcaption { max-width: 60ch; text-align: center; }
  .count { display: block; color: var(--text-muted); margin-top: 3px; }
</style>
