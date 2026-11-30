<script>
  /**
   * Who a city is like on the ground: a deck of cards, each the closest of the
   * other 49 on one thing a traveller can feel (the mix of places, the weather
   * month by month, its size, and the two things it has most of). None of it
   * is from the sites. Derived in data.js (groundTwins).
   *
   * Each card draws the pair: the reader's city in its ticket colour, the twin
   * in neutral ink, and both always named beside their marks, so identity
   * never rides on colour alone.
   */
  import { groundTwins, GROUND_THEMES, MONTHS, IATA } from './data.js';

  let { cities = [], city, ticket = 'var(--text-primary)' } = $props();

  let t = $derived(groundTwins(cities, city));

  /** Each place count's fifty-city maximum, so a row's bars sit on one log scale. */
  let maxOf = $derived(
    Object.fromEntries(GROUND_THEMES.map((g) => [g.theme, Math.max(1, ...cities.map((c) => c.ground.counts[g.theme] ?? 0))]))
  );
  const logW = (v, max) => (v > 0 ? Math.max(3, (Math.log1p(v) / Math.log1p(max)) * 100) : 0);
  const us = (n) => Math.round(n).toLocaleString('en-US');
  const people = (n) => (n >= 1e6 ? `${(n / 1e6).toFixed(1)} million` : `${us(n / 1e3)},000`);

  // The weather sparkline: monthly highs, one shared °C scale for the pair.
  const SW = 260;
  const SH = 90;
  let spark = $derived.by(() => {
    if (!t.weather) return null;
    const a = city.ground.high;
    const b = t.weather.twin.ground.high;
    const lo = Math.min(...a, ...b) - 2;
    const hi = Math.max(...a, ...b) + 2;
    const x = (i) => 8 + (i / 11) * (SW - 16);
    const y = (v) => 8 + (1 - (v - lo) / (hi - lo)) * (SH - 22);
    const path = (vs) => vs.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(' ');
    return { a: path(a), b: path(b), x, y, lo, hi };
  });
</script>

<section class="gt" style="--ticket:{ticket}">
  <h2>Who {city.city} is like on the ground</h2>
  <p class="lede">
    {#if t.place}
      Forget what the sites say. Counting what is actually there, {city.city} is most like
      <strong>{t.place.twin.city}</strong>.
    {/if}
    Each card below finds its closest match on one thing you would notice when you land.
  </p>

  <div class="key" aria-hidden="true">
    <span><i class="me"></i>{city.city}</span>
    <span><i class="them"></i>its match on that card</span>
  </div>

  <div class="cards">
    {#if t.place}
      <article class="card wide">
        <p class="kicker">Most alike overall</p>
        <p class="name">{t.place.twin.city} <span>{t.place.twin.country} · {IATA[t.place.twin.city] ?? ''}</span></p>
        <p class="fact">The closest mix of the nine kinds of place we counted, from restaurants to beaches.</p>
        <ul class="rows">
          {#each t.place.rows as r (r.theme)}
            <li>
              <span class="lab">{r.label}</span>
              <span class="pair">
                <span class="bar me" style="width:{logW(r.a, maxOf[r.theme])}%"></span>
                <span class="bar them" style="width:{logW(r.b, maxOf[r.theme])}%"></span>
              </span>
              <span class="vals"><b>{us(r.a)}</b> · {us(r.b)}</span>
            </li>
          {/each}
        </ul>
        <p class="note">Bars on a log scale, each row against that count’s highest of the fifty.</p>
      </article>
    {/if}

    {#if t.weather && spark}
      <article class="card">
        <p class="kicker">Same weather</p>
        <p class="name">{t.weather.twin.city} <span>{t.weather.twin.country}</span></p>
        <p class="fact">Month by month, its highs and lows sit within {t.weather.gap.toFixed(1)}°C of {city.city}’s on average.</p>
        <svg viewBox="0 0 {SW} {SH}" role="img" aria-label="Average monthly highs: {city.city} against {t.weather.twin.city}">
          <path class="line them" d={spark.b} />
          <path class="line me" d={spark.a} />
          {#each MONTHS as m, i (m)}
            <text x={spark.x(i)} y={SH - 2} text-anchor="middle">{m[0]}</text>
          {/each}
        </svg>
        <p class="note">Solid: {city.city}. Dashed: {t.weather.twin.city}. Average daily high, °C, 1991–2020.</p>
      </article>
    {/if}

    {#if t.size}
      <article class="card">
        <p class="kicker">Same size</p>
        <p class="name">{t.size.twin.city} <span>{t.size.twin.country}</span></p>
        <ul class="rows two">
          <li><span class="lab">{city.city}</span><span class="pair"><span class="bar me" style="width:{(t.size.a / Math.max(t.size.a, t.size.b)) * 100}%"></span></span><span class="vals"><b>{people(t.size.a)}</b></span></li>
          <li><span class="lab">{t.size.twin.city}</span><span class="pair"><span class="bar them" style="width:{(t.size.b / Math.max(t.size.a, t.size.b)) * 100}%"></span></span><span class="vals">{people(t.size.b)}</span></li>
        </ul>
        <p class="note">Residents. Bali, Penang and Tasmania are counted whole.</p>
      </article>
    {/if}

    {#each t.themes as th (th.theme)}
      <article class="card">
        <p class="kicker">{th.what}</p>
        <p class="name">{th.twin.city} <span>{th.twin.country}</span></p>
        <p class="fact">{city.city} is #{th.rank} of 50 here. {th.twin.city} is the nearest match.</p>
        <ul class="rows two">
          <li><span class="lab">{city.city}</span><span class="pair"><span class="bar me" style="width:{(th.a / Math.max(th.a, th.b)) * 100}%"></span></span><span class="vals"><b>{us(th.a)}</b></span></li>
          <li><span class="lab">{th.twin.city}</span><span class="pair"><span class="bar them" style="width:{(th.b / Math.max(th.a, th.b)) * 100}%"></span></span><span class="vals">{us(th.b)}</span></li>
        </ul>
        <p class="note">Within {th.within} km of the centre.</p>
      </article>
    {/each}
  </div>

  <p class="caveat">
    None of this is from the tourism sites. Each card is its own measure, so the matches disagree on purpose. Places
    come from open maps, which cover some countries more thoroughly than others, so treat a near tie as a tie.
  </p>
</section>

<style>
  .gt { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .lede { margin-top: 8px; max-width: 64ch; font-size: 1rem; line-height: 1.5; color: var(--text-secondary); }
  .lede strong { color: var(--text-primary); font-weight: 650; }
  .key { display: flex; flex-wrap: wrap; gap: 6px 18px; margin-top: 16px; font-size: 0.82rem; color: var(--text-secondary); }
  .key span { display: inline-flex; align-items: center; gap: 7px; }
  .key i { display: inline-block; width: 18px; height: 8px; border-radius: 4px; }
  i.me { background: var(--ticket); }
  i.them { background: #9aa1b5; }

  .cards { margin-top: 20px; display: grid; grid-template-columns: repeat(auto-fill, minmax(min(280px, 100%), 1fr)); gap: 18px; }
  .card { display: flex; flex-direction: column; padding: 20px 22px; border-radius: var(--card-radius); background: #fff; box-shadow: var(--card-shadow); }
  .card.wide { grid-row: span 2; }
  .kicker { font-size: 0.72rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--text-muted); }
  .name { margin-top: 6px; font-family: var(--display); font-size: 1.7rem; line-height: 1.1; }
  .name span { display: block; margin-top: 2px; font-family: var(--font); font-size: 0.8rem; color: var(--text-muted); }
  .fact { margin-top: 8px; font-size: 0.9rem; line-height: 1.45; color: var(--text-secondary); }
  .note { margin-top: auto; padding-top: 10px; font-size: 0.74rem; color: var(--text-muted); }

  .rows { display: grid; gap: 7px; margin: 14px 0 0; padding: 0; list-style: none; }
  .rows li { display: grid; grid-template-columns: 8.5em minmax(0, 1fr) auto; align-items: center; gap: 10px; font-size: 0.82rem; }
  .rows.two li { grid-template-columns: 6.5em minmax(0, 1fr) auto; }
  .lab { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text-secondary); }
  /* The overall card's nine labels wrap rather than clip. */
  .wide .rows { gap: 9px; }
  .wide .rows li { grid-template-columns: 7.6em minmax(0, 1fr) auto; font-size: 0.78rem; }
  .wide .lab { white-space: normal; line-height: 1.15; }
  .pair { display: grid; gap: 2px; }
  .bar { display: block; height: 6px; border-radius: 3px; }
  .rows.two .bar { height: 9px; border-radius: 4px; }
  .bar.me { background: var(--ticket); }
  .bar.them { background: #9aa1b5; }
  .vals { font-variant-numeric: tabular-nums; color: var(--text-muted); white-space: nowrap; }
  .vals b { color: var(--text-primary); font-weight: 600; }

  svg { display: block; width: 100%; height: auto; margin-top: 12px; overflow: visible; }
  .line { fill: none; stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }
  .line.me { stroke: var(--ticket); }
  .line.them { stroke: #9aa1b5; stroke-dasharray: 5 4; }
  svg text { font-size: 9px; fill: #a3a9b9; }

  .caveat { margin-top: 18px; font-size: 0.8rem; line-height: 1.5; color: var(--text-muted); }
</style>
