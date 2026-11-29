<script>
  /**
   * The key to the two labels, placed before the first city ever wears one.
   * Forty tooltips answer "what is this one?"; nothing answered "what are
   * these?". It borrows the personality card's own device (talks × sells) so
   * the card the reader meets later is already familiar, and it shows the
   * whole set of emblems rather than naming one, which is the shape of the
   * answer: there are ten of these and nine of those.
   */
  import ArchetypeEmblem from './ArchetypeEmblem.svelte';
  import Emblem from './Emblem.svelte';
  import { THEMES, PERSONALITIES, ARCHETYPE_OF_THEME, ARCHETYPE_FLOOR, ALL_ROUNDER } from './data.js';

  let { cities = [] } = $props();

  const UNDERSTATED = 'The Understated';
  /** Counted, not written down: the fallbacks move if the dataset does. */
  let noTheme = $derived(cities.filter((c) => c.archetype === ALL_ROUNDER).length);
  let noPitch = $derived(cities.filter((c) => c.personality === UNDERSTATED).length);

  const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
  const spell = (n) => WORDS[n] ?? n;
  const Spell = (n) => String(spell(n)).replace(/^./, (c) => c.toUpperCase());
</script>

<section class="key">
  <h2>Every city gets two labels, and we made them up</h2>
  <p class="lede">
    Neither label is a city’s own word for itself. Each one comes from counting words on its
    tourism site and setting the rate against the other forty-nine.
  </p>

  <div class="board">
    <div class="pair">
      <div class="side">
        <ul class="emblems" aria-hidden="true">
          {#each THEMES as t (t)}<li><ArchetypeEmblem name={ARCHETYPE_OF_THEME[t]} /></li>{/each}
        </ul>
        <h3>What it talks about</h3>
        <p>
          {Spell(THEMES.length)} themes: history, food, nature, nightlife and {spell(THEMES.length - 4)} more.
          Whichever one a city mentions furthest above the fifty-city average gives it its first
          label, so lean hardest on history and you are <strong>{ARCHETYPE_OF_THEME['History']}</strong>.
        </p>
      </div>

      <span class="times" aria-hidden="true">×</span>

      <div class="side">
        <ul class="emblems" aria-hidden="true">
          {#each PERSONALITIES as p (p)}<li><Emblem name={p} /></li>{/each}
        </ul>
        <h3>How it sells</h3>
        <p>
          {Spell(PERSONALITIES.length)} sales pitches: rankings, urgency, price, talking straight
          to “you” and {spell(PERSONALITIES.length - 4)} more. Whichever one it uses furthest above the average
          gives it its second, so reach for the stock travel phrases and you are
          <strong>The Cliche Machine</strong>.
        </p>
      </div>
    </div>

    <p class="floor">
      Furthest above still has to be far enough above: {ARCHETYPE_FLOOR}× the average, or no label
      sticks. For {noTheme} of the fifty cities no theme clears that bar, and for {noPitch} no pitch
      does. Those are the cities called <strong>{ALL_ROUNDER}</strong> and
      <strong>{UNDERSTATED}</strong>.
    </p>
  </div>
</section>

<style>
  .key { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  h2 {
    font-family: var(--display);
    font-size: var(--scene-h2);
    font-weight: 400;
    letter-spacing: -0.01em;
    line-height: 1.1;
    text-wrap: balance;
  }
  .lede { margin-top: 8px; max-width: 62ch; color: var(--text-secondary); line-height: 1.5; }

  /* The same white card as every chart on the page. */
  .board {
    margin-top: 28px;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  /* The personality card's own talks × sells device, at page width. */
  .pair { display: flex; align-items: flex-start; gap: clamp(16px, 3vw, 36px); }
  .side { flex: 1; min-width: 0; }
  .times {
    flex: none;
    margin-top: 42px;
    font-family: var(--display);
    font-size: 1.8rem;
    color: var(--text-muted);
  }
  /* The whole set, not one example: the point is how many there are. */
  .emblems { display: flex; flex-wrap: wrap; gap: 10px; margin: 0 0 14px; padding: 0; list-style: none; }
  .emblems li { width: 26px; height: 26px; color: var(--text-secondary); }
  .emblems :global(svg) { width: 100%; height: 100%; }
  h3 {
    font-family: var(--display);
    font-size: 1.15rem;
    font-weight: 400;
    letter-spacing: -0.005em;
  }
  .side p { margin-top: 6px; font-size: 0.95rem; line-height: 1.55; color: var(--text-secondary); }
  .side strong { font-weight: 650; color: var(--text-primary); }

  .floor {
    margin-top: 22px;
    padding-top: 16px;
    border-top: 1px solid rgba(25, 30, 59, 0.12);
    font-size: 0.88rem;
    line-height: 1.55;
    color: var(--text-muted);
  }
  .floor strong { font-weight: 650; color: var(--text-secondary); }

  @media (max-width: 680px) {
    .pair { flex-direction: column; gap: 22px; }
    /* Stacked, a lone centred × reads as a close button, so the two halves
       are separated by a rule instead. */
    .times { display: none; }
    .side:last-child { padding-top: 22px; border-top: 1px solid rgba(25, 30, 59, 0.12); }
  }
</style>
