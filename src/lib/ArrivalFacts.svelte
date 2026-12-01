<script>
  /**
   * What the captain says on landing: how far you came, the weather, the
   * altitude, and how busy the place is. Four tiles on one white card under
   * "You've arrived". None of it is from the tourism site, which is why it
   * waits until the journey through the site's words is over.
   *
   * The weather tile is the one chart: twelve floating bars from the usual low
   * to the usual high, this month in the ticket's colour. Its scale is fixed
   * across all fifty (−15 to 40 °C), so one city's year can be held against
   * another's from memory. Hovering a month reads it out in the tile's big
   * line. Every other tile is a number and its rank among the fifty, which is
   * the comparison a reader can actually use.
   */
  import { scaleLinear } from 'd3-scale';
  import { PLANE } from './ticketArt.js';
  import { BOSTON, MONTHS, greatCircleKm, flightHours, rankBy, toF, toFeet } from './data.js';

  let { cities = [], city, from = null, month = new Date().getMonth() } = $props();

  // Bali, Penang and Tasmania are an island and two states, not cities, and
  // their population is the whole region's. Ghent and Mecca have no airport.
  const PEOPLE_IN = { Bali: 'on the island', Penang: 'in the state', Tasmania: 'in the state' };
  const LANDS_AT = { Ghent: 'Brussels', Mecca: 'Jeddah' };

  let origin = $derived(from ?? BOSTON);
  let km = $derived(greatCircleKm(origin, city));
  let hours = $derived(flightHours(km));

  let shown = $state(null);
  let m = $derived(shown ?? month);
  let hi = $derived(city.ground.high[m]);
  let lo = $derived(city.ground.low[m]);

  const W = 240;
  const H = 74;
  const y = scaleLinear().domain([-15, 40]).range([H - 14, 4]);
  const bx = (i) => 4 + i * ((W - 8) / 12);
  const bw = (W - 8) / 12 - 4;

  let altitude = $derived(rankBy(cities, (c) => c.ground.elevation));
  let busy = $derived(rankBy(cities, (c) => c.ground.perResident));

  const round = (n) => Math.round(n).toLocaleString('en-US');
  /** 428,000 / 3.1 million: never more figures than the sources can carry. */
  function people(n) {
    if (n >= 1e6) return `${(n / 1e6).toFixed(n >= 1e7 ? 0 : 1)} million`;
    if (n >= 1e4) return `${Math.round(n / 1e3).toLocaleString('en-US')},000`;
    return round(n);
  }
  function ord(n) {
    const v = n % 100;
    const s = ['th', 'st', 'nd', 'rd'];
    return n + (s[(v - 20) % 10] || s[v] || s[0]);
  }
  /** "the busiest", "the 3rd busiest". */
  const nth = (n, word) => (n === 1 ? `the ${word}` : `the ${ord(n)} ${word}`);
  const deg = (c) => `${Math.round(c)}°`;
</script>

<div class="facts">
  <div class="tile">
    <span class="tag"><svg class="jet" viewBox="188 107 38 37" aria-hidden="true"><path d={PLANE} /></svg>Flown</span>
    <span class="big">{round(km)} km</span>
    <span class="sub">{round(km * 0.621371)} miles from {origin.city}, about {Math.round(hours) <= 1 ? 'an hour' : `${Math.round(hours)} hours`} in the air</span>
  </div>

  <div class="tile weather">
    <span class="tag">{shown == null ? `Usually, in ${MONTHS[m]}` : `In ${MONTHS[m]}`}</span>
    <span class="big">{deg(hi)} / {deg(lo)}C</span>
    <span class="sub">{deg(toF(hi))} / {deg(toF(lo))}F, the average high and low</span>
    <svg class="year" viewBox="0 0 {W} {H}" role="img" aria-label="Average high and low by month, from {deg(Math.min(...city.ground.low))}C to {deg(Math.max(...city.ground.high))}C" onpointerleave={() => (shown = null)}>
      <line class="zero" x1="0" x2={W} y1={y(0)} y2={y(0)} />
      {#each MONTHS as name, i (name)}
        <g role="presentation" onpointerenter={() => (shown = i)} onclick={() => (shown = shown === i ? null : i)}>
          <rect class="hit" x={bx(i)} y="0" width={bw + 4} height={H} />
          <rect
            class="bar"
            class:now={i === month}
            class:on={i === shown}
            x={bx(i) + 2}
            y={y(city.ground.high[i])}
            width={bw}
            height={Math.max(2, y(city.ground.low[i]) - y(city.ground.high[i]))}
            rx="3"
          />
          <text x={bx(i) + 2 + bw / 2} y={H - 2} text-anchor="middle" class:now={i === month}>{name[0]}</text>
        </g>
      {/each}
    </svg>
  </div>

  <div class="tile">
    <span class="tag">Altitude</span>
    <span class="big">{round(city.ground.elevation)} m</span>
    <span class="sub">
      {round(toFeet(city.ground.elevation))} ft above sea level,
      {altitude.rank.get(city.city) === altitude.n ? 'the lowest' : nth(altitude.rank.get(city.city), 'highest')} of the fifty
    </span>
  </div>

  <div class="tile">
    <span class="tag">Crowds</span>
    <span class="big">{people(city.ground.population)}</span>
    <span class="sub">
      people {PEOPLE_IN[city.city] ?? 'in the city'}.
      {#if city.ground.passengers != null}
        Its airports see {people(city.ground.passengers)} passengers a year,
        {city.ground.perResident < 10 ? city.ground.perResident.toFixed(1) : Math.round(city.ground.perResident)} for every resident
        ({nth(busy.rank.get(city.city), 'busiest')} of the {busy.n} with an airport).
      {:else}
        No airport of its own: most visitors land in {LANDS_AT[city.city]}.
      {/if}
    </span>
  </div>
</div>

<style>
  .facts {
    width: min(var(--scene-w), 100%);
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    margin: 6px 0 4px;
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
    text-align: left;
    overflow: hidden;
  }
  /* Tiles split by hairlines, like the fields of a ticket. */
  .tile {
    display: flex;
    flex-direction: column;
    gap: 3px;
    padding: 18px 20px 20px;
    box-shadow: -1px 0 0 #e3e8f1, 0 -1px 0 #e3e8f1;
  }
  .tag {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: var(--display);
    font-size: 0.74rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--text-muted);
  }
  .jet { width: 13px; fill: currentColor; transform: rotate(-45deg); }
  .big { font-family: var(--display); font-size: clamp(1.6rem, 2.6vw, 2rem); line-height: 1.1; font-variant-numeric: tabular-nums; }
  .sub { font-size: 0.82rem; line-height: 1.45; color: var(--text-secondary); }

  .year { display: block; width: 100%; height: auto; margin-top: 8px; overflow: visible; }
  .zero { stroke: #d6ddea; stroke-dasharray: 2 3; }
  .hit { fill: transparent; }
  .bar { fill: #cdd7e8; transition: fill 0.15s ease; cursor: pointer; }
  .bar.now { fill: var(--ticket); }
  .bar.on { fill: var(--text-primary); }
  .year text { font-size: 9px; fill: var(--text-muted); }
  .year text.now { fill: var(--text-primary); font-weight: 700; }

  @media (prefers-reduced-motion: reduce) {
    .bar { transition: none; }
  }
</style>
