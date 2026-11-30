<script>
  /**
   * The key to the two labels, placed before the first city wears one. Every
   * label is listed with its emblem, what it counts and how many of the fifty
   * wear it, so the reader sees the whole set at a glance. It borrows the
   * personality card's talks × sells device so that card is already familiar.
   */
  import ArchetypeEmblem from './ArchetypeEmblem.svelte';
  import Emblem from './Emblem.svelte';
  import { THEMES, PERSONALITIES, ARCHETYPE_OF_THEME, ARCHETYPE_FLOOR, ALL_ROUNDER, VOICE_SHORT } from './data.js';

  let { cities = [] } = $props();

  const UNDERSTATED = 'The Understated';

  const tally = (key) => {
    const n = new Map();
    for (const c of cities) n.set(c[key], (n.get(c[key]) ?? 0) + 1);
    return n;
  };
  let byArchetype = $derived(tally('archetype'));
  let byPersonality = $derived(tally('personality'));

  let sides = $derived([
    {
      title: 'What it talks about',
      rule: `The theme it mentions most above the fifty-city average.`,
      emblem: ArchetypeEmblem,
      rows: THEMES.map((t) => ({ name: ARCHETYPE_OF_THEME[t], what: t })),
      none: { name: ALL_ROUNDER, what: `no theme reaches ${ARCHETYPE_FLOOR}×` },
      count: byArchetype
    },
    {
      title: 'How it sells',
      rule: `The sales pitch it uses most above the average.`,
      emblem: Emblem,
      rows: PERSONALITIES.map((p) => ({ name: p, what: VOICE_SHORT[p] })),
      none: { name: UNDERSTATED, what: `no pitch reaches ${ARCHETYPE_FLOOR}×` },
      count: byPersonality
    }
  ]);
</script>

<section class="key">
  <h2>We assigned two labels to each city, based on what it talks about and how it sells.</h2>
  <p class="lede">
    A label sticks only when the city uses those words at least {ARCHETYPE_FLOOR}× as often as the fifty-city average.
  </p>

  <div class="board">
    {#each sides as s, i (s.title)}
      {#if i === 1}<span class="times" aria-hidden="true">×</span>{/if}
      <div class="side">
        <h3>{s.title}</h3>
        <p class="rule">{s.rule}</p>
        <ul>
          {#each [...s.rows, s.none] as r (r.name)}
            {@const n = s.count.get(r.name) ?? 0}
            <li class:none={r === s.none}>
              <span class="mark" aria-hidden="true"><s.emblem name={r.name} /></span>
              <span class="label"><strong>{r.name}</strong><span class="what">{r.what}</span></span>
              <span class="n" aria-label="{n} {n === 1 ? 'city' : 'cities'}">
                <span class="dots" aria-hidden="true">{#each { length: n } as _, k (k)}<i></i>{/each}</span>
                {n}
              </span>
            </li>
          {/each}
        </ul>
      </div>
    {/each}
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
  .lede { margin-top: 8px; color: var(--text-secondary); line-height: 1.5; }

  /* The same white card as every chart on the page. */
  .board {
    display: flex;
    align-items: flex-start;
    gap: clamp(16px, 3vw, 36px);
    margin-top: 28px;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  .side { flex: 1; min-width: 0; }
  .times {
    flex: none;
    align-self: center;
    font-family: var(--display);
    font-size: 1.8rem;
    color: var(--text-muted);
  }
  h3 {
    font-family: var(--display);
    font-size: 1.15rem;
    font-weight: 400;
    letter-spacing: -0.005em;
  }
  .rule { margin-top: 2px; font-size: 0.86rem; color: var(--text-muted); }

  ul {
    display: grid;
    grid-template-columns: 24px max-content 1fr;
    column-gap: 14px;
    margin: 12px 0 0;
    padding: 0;
    list-style: none;
  }
  li {
    display: grid;
    grid-column: 1 / -1;
    grid-template-columns: subgrid;
    align-items: center;
    padding: 4px 0;
    font-size: 0.92rem;
  }
  /* The fallback label sits apart: it is what a city gets when nothing stands out. */
  li.none { margin-top: 6px; padding-top: 11px; border-top: 1px dashed rgba(25, 30, 59, 0.18); }
  .mark { width: 22px; height: 22px; color: var(--text-secondary); }
  .mark :global(svg) { width: 100%; height: 100%; }
  .label { display: flex; flex-direction: column; line-height: 1.25; }
  strong { font-weight: 650; color: var(--text-primary); white-space: nowrap; }
  .what { color: var(--text-muted); font-size: 0.8rem; white-space: nowrap; }
  .n {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 0.8rem;
    font-variant-numeric: tabular-nums;
    color: var(--text-muted);
  }
  /* One dot per city wearing the label. */
  .dots { display: flex; gap: 3px; }
  .dots i { width: 7px; height: 7px; border-radius: 50%; background: #8d95aa; }

  @media (max-width: 860px) {
    .board { flex-direction: column; gap: 22px; }
    /* Stacked, a lone × reads as a close button, so a rule separates them. */
    .times { display: none; }
    .side ~ .side { padding-top: 22px; border-top: 1px solid rgba(25, 30, 59, 0.12); }
  }
  @media (max-width: 480px) {
    .dots { gap: 2px; }
    .dots i { width: 5px; height: 5px; }
  }
</style>
