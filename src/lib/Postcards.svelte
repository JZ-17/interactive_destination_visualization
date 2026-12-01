<script>
  /**
   * Three postcards of quirks, all from the site's words: the word it leans on
   * that few others use, the words no other site writes, and where it ranks
   * highest among the fifty (quirksOf in data.js). The airmail
   * edge wears the reader's ticket colour, as their boarding pass does:
   * stationery, not an encoding.
   */
  import { quirksOf } from './data.js';

  let { cities = [], city, ranked = [], ticket = 'var(--text-primary)' } = $props();

  let q = $derived(quirksOf(cities, city, ranked));

  const ord = (n) => {
    const teen = n % 100 >= 11 && n % 100 <= 13;
    return n + (teen ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] ?? 'th');
  };
</script>

<section class="quirks" style="--ticket:{ticket}">
  <h2>Postcards from {city.city}</h2>
  <p class="lede">Three things about {city.city}’s site you would not get from any other city’s.</p>

  <div class="cards">
    {#if q.signature}
      {@const s = q.signature}
      <article class="card">
        <p class="kicker">A word it leans on</p>
        <p class="big">“{s.word}”</p>
        <p class="fact">
          {s.times} {s.times === 1 ? 'time' : 'times'} on its site.
          {s.others === 0 ? 'No other site uses it.' : s.others === 1 ? 'Only one other site uses it.' : `Only ${s.others} other sites use it.`}
        </p>
      </article>
    {/if}

    <article class="card">
      <p class="kicker">Words nobody else writes</p>
      <p class="big">{Math.round(q.alone.share * 100)}%</p>
      <p class="fact">
        of its words appear on no other site: {q.alone.rank === 1 ? 'the most of the fifty' : `the ${ord(q.alone.rank)} most of the fifty`}.
      </p>
      {#if q.alone.words.length}
        <ul class="chips">{#each q.alone.words as w (w)}<li>{w}</li>{/each}</ul>
      {/if}
    </article>

    {#if q.peak}
      {@const e = q.peak}
      <article class="card">
        <p class="kicker">{e.rank === 1 ? 'Where it tops the fifty' : 'Where it ranks highest'}</p>
        <p class="big">#{e.rank} <span>of {e.n}</span></p>
        <p class="fact">
          for {e.phrase}: {e.rate.toFixed(1)} per 1,000 words, {e.ratio.toFixed(1)}× the average site.
        </p>
        {#if e.words.length}
          <ul class="chips">{#each e.words as w (w)}<li>{w}</li>{/each}</ul>
        {/if}
      </article>
    {/if}
  </div>
</section>

<style>
  .quirks { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; }
  .lede { margin-top: 8px; font-size: 1rem; line-height: 1.5; color: var(--text-secondary); }
  .cards { margin-top: 28px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(270px, 100%), 1fr)); gap: 22px; }
  .card {
    position: relative;
    padding: 26px 24px 24px;
    border-radius: 6px;
    background:
      linear-gradient(#fff, #fff) padding-box,
      repeating-linear-gradient(135deg, var(--ticket) 0 12px, #fff 12px 18px, #c9cfdc 18px 30px, #fff 30px 36px) border-box;
    border: 7px solid transparent;
    box-shadow: var(--card-shadow);
    transform: rotate(-1.2deg);
    transition: transform 0.25s ease;
  }
  .card:nth-child(2) { transform: rotate(0.9deg); }
  .card:nth-child(3) { transform: rotate(-0.4deg); }
  .card:hover { transform: rotate(0deg) translateY(-3px); }
  .kicker { font-size: 0.72rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--text-muted); }
  .big { margin-top: 10px; font-family: var(--display); font-size: clamp(2rem, 4.4vw, 2.8rem); line-height: 1.05; color: var(--text-primary); overflow-wrap: anywhere; }
  .big span { font-size: 0.45em; color: var(--text-muted); }
  .fact { margin-top: 8px; font-size: 0.95rem; line-height: 1.45; color: var(--text-secondary); }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 14px 0 0; padding: 0; list-style: none; }
  .chips li { padding: calc(3px + 0.12em) 10px calc(3px - 0.12em); border-radius: 999px; background: #f1f3f8; font-size: 0.84rem; }
  @media (prefers-reduced-motion: reduce) { .card, .card:hover { transition: none; } }
</style>
