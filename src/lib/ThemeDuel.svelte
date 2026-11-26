<script>
  /**
   * What each of two cities talks about: themes down the middle, one bar out to
   * each side on one length scale, every value printed. Scaled to this pair, so
   * the bars fill the space; the printed numbers carry across pairs.
   */
  import { THEMES, VOICE_TICKET } from './data.js';

  /** compact: a narrow column beside the globe, with no card of its own. */
  let { a, b, compact = false } = $props();

  let top = $derived(Math.max(1, ...THEMES.flatMap((t) => [a.themes[t], b.themes[t]])));
  let gap = $derived(
    [...THEMES].sort(
      (x, y) => Math.abs(a.themes[y] - b.themes[y]) - Math.abs(a.themes[x] - b.themes[x])
    )[0]
  );
  let ahead = $derived(a.themes[gap] >= b.themes[gap] ? a : b);
  let behind = $derived(ahead === a ? b : a);
</script>

<div class="duel" class:compact>
  <p class="headline">
    The widest gap is <strong>{gap}</strong>: {ahead.city} at {ahead.themes[gap].toFixed(1)},
    {behind.city} at {behind.themes[gap].toFixed(1)}.
  </p>

  <div class="board">
  <div class="names">
    <span>{a.city}</span><span class="unit">mentions per 1,000 words</span><span>{b.city}</span>
  </div>

  <ul>
    {#each THEMES as t (t)}
      <li>
        <span class="v" class:arch={a.dominantTheme === t}>{a.themes[t].toFixed(1)}</span>
        <span class="track left">
          <span class="fill" style="width:{(a.themes[t] / top) * 100}%; background:{VOICE_TICKET[a.personality]}"></span>
        </span>
        <span class="theme">{t}</span>
        <span class="track">
          <span class="fill" style="width:{(b.themes[t] / top) * 100}%; background:{VOICE_TICKET[b.personality]}"></span>
        </span>
        <span class="v right" class:arch={b.dominantTheme === t}>{b.themes[t].toFixed(1)}</span>
      </li>
    {/each}
  </ul>

  <p class="key">Bold is the theme that city over-indexes on, which isn’t always its longest bar.</p>
  </div>
</div>

<style>
  .duel { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  /* Set as the scene's heading, like every other scene's. */
  .headline {
    max-width: 30ch;
    margin: 0;
    font-family: var(--display);
    font-size: var(--scene-h2);
    letter-spacing: -0.01em;
    line-height: 1.1;
    text-wrap: balance;
  }
  .headline strong { font-weight: 700; }
  .board {
    margin-top: 28px;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
  }
  .names {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: baseline;
    gap: 12px;
    margin-bottom: 10px;
    font-family: var(--display);
    font-size: 1.35rem;
  }
  .names span:last-child { text-align: right; }
  .unit { font-family: var(--font); font-size: 0.74rem; color: var(--text-muted); }
  ul { margin: 0; padding: 0; list-style: none; }
  li {
    display: grid;
    grid-template-columns: 3em 1fr clamp(92px, 16vw, 150px) 1fr 3em;
    align-items: center;
    gap: 8px;
    padding: 5px 0;
    border-radius: 6px;
  }
  li:hover { background: rgba(25, 30, 59, 0.05); }
  .v { font-size: 0.84rem; font-variant-numeric: tabular-nums; color: var(--text-secondary); }
  .v.right { text-align: right; }
  .v.arch { font-weight: 700; color: var(--text-primary); }
  .theme { font-size: 0.86rem; text-align: center; line-height: 1.15; }
  .track { display: flex; height: 18px; }
  .track.left { justify-content: flex-end; }
  .fill { display: block; height: 100%; border-radius: 0 4px 4px 0; transition: width 0.45s ease; }
  .left .fill { border-radius: 4px 0 0 4px; }
  .key { margin-top: 14px; font-size: 0.78rem; color: var(--text-secondary); text-align: center; }

  /* Beside the globe: already on the globe's white card, so no second card,
     and sized to a column a third as wide. */
  .compact { width: 100%; padding-inline: 0; }
  .compact .headline { max-width: none; font-size: clamp(1.15rem, 1.6vw, 1.4rem); }
  .compact .board { margin-top: 16px; padding: 0; border-radius: 0; background: none; box-shadow: none; }
  .compact .names { font-size: 1.1rem; }
  .compact li { grid-template-columns: 2.4em 1fr 88px 1fr 2.4em; gap: 6px; padding: 4px 0; }
  .compact .theme { font-size: 0.8rem; }
  .compact .track { height: 14px; }
  .compact .key { text-align: left; }

  @media (prefers-reduced-motion: reduce) {
    .fill { transition: none; }
  }
</style>
