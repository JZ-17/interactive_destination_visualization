<script>
  /**
   * Who a city sounds like, four ways, as luggage tags hung from one rail. Four
   * tags on purpose: the definitions rarely agree, and seeing them disagree is
   * the honest answer. With `onpick` a tag is a button that flies on to that
   * city; without it the tags are for reading only, as in the one-city
   * journey, where comparing waits for the arrival.
   */
  import { TWIN_METHODS, THEMES, PERSONALITIES } from './data.js';

  let { city, cities = [], current = '', onpick = null } = $props();

  let byName = $derived(new Map(cities.map((c) => [c.city, c])));

  /**
   * What the two have in common on the measures with no word list: the themes
   * both talk about most (ranked by the smaller of the two rates, so a theme
   * only ranks high when BOTH mention it a lot), and likewise the selling
   * moves both lean on hardest (by the smaller of their × average).
   */
  function sharedBy(id, partner) {
    if (!partner) return [];
    if (id === 'theme') {
      return THEMES.map((t) => ({ t, v: Math.min(city.themes[t], partner.themes[t]) }))
        .filter((x) => x.v > 0)
        .sort((a, b) => b.v - a.v)
        .slice(0, 3)
        .map((x) => x.t);
    }
    if (id === 'personality') {
      return PERSONALITIES.map((p) => ({ p, v: Math.min(city.voiceRatio[p], partner.voiceRatio[p]) }))
        .filter((x) => x.v > 0)
        .sort((a, b) => b.v - a.v)
        .slice(0, 3)
        .map((x) => x.p.replace(/^The /, ''));
    }
    return [];
  }

  /**
   * Brushing past the tags sets them swinging, like luggage tags on a rail.
   * Each tag swings away from the way the pointer came in, so sweeping across
   * all four sends them all the same way, one after another. Each tag keeps
   * its own swing: which way (`dir`) and a counter that restarts the motion
   * (two identical keyframes alternate, since re-adding one would not replay).
   */
  let swings = $state([{ dir: 1, n: 0 }, { dir: 1, n: 0 }, { dir: 1, n: 0 }, { dir: 1, n: 0 }]);
  let lastX = null;
  function track(e) {
    lastX = e.clientX;
  }
  function brush(i, e) {
    const dx = lastX === null ? 0 : e.clientX - lastX;
    const dir = dx < 0 ? -1 : 1;
    swings[i] = { dir, n: swings[i].n + 1 };
  }

  let tags = $derived(
    TWIN_METHODS.map((m) => {
      const partner = city.twins[m.id].partner;
      const words = city.twins[m.id].shared.slice(0, 3);
      return { ...m, partner, shared: words.length ? words : sharedBy(m.id, byName.get(partner)) };
    })
  );
</script>

{#snippet face(t)}
  <span class="how">{t.label}</span>
  <span class="who">{t.partner}</span>
  <!-- What they share, as chips: the words for the two word measures, the
       themes and the selling moves both lean on for the other two. -->
  {#if t.shared.length}
    <span class="why">{#each t.shared as w (w)}<span>{w}</span>{/each}</span>
  {/if}
{/snippet}

<div class="rail">
  <ul class:live={!!onpick} onpointermove={track} onpointerleave={() => (lastX = null)}>
    {#each tags as t, i (t.id)}
      <li
        style="--swing:{[-2.5, 1.8, -1.4, 2.6][i]}deg; --dir:{swings[i].dir}"
        class:swish-a={swings[i].n % 2 === 1}
        class:swish-b={swings[i].n > 0 && swings[i].n % 2 === 0}
        onpointerenter={(e) => brush(i, e)}
      >
        {#if onpick}
          <button class="tag" aria-pressed={current === t.partner} onclick={() => onpick(t.partner)}>{@render face(t)}</button>
        {:else}
          <div class="tag" class:on={current === t.partner}>{@render face(t)}</div>
        {/if}
      </li>
    {/each}
  </ul>
</div>

<style>
  /* The dashed rail the four tags hang from. */
  .rail { border-top: 2px dashed var(--ticket); margin-top: 10px; transition: border-color 0.4s ease; }
  ul {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(160px, 100%), 1fr));
    gap: 8px 12px;
    margin: 0;
    padding: 0;
    list-style: none;
  }
  li {
    position: relative;
    padding-top: 34px;
    transform: rotate(var(--swing));
    transform-origin: 50% 0;
    transition: transform 0.25s ease;
    /* A soft lift instead of an outline; the clip-path would cut a box-shadow. */
    filter: drop-shadow(0 4px 10px rgba(25, 30, 59, 0.08));
  }
  /* A damped swing from where it hangs: out away from the pointer, back past
     rest, and settling. --dir is which way it was brushed. */
  @keyframes swish-a {
    0% { transform: rotate(var(--swing)); }
    18% { transform: rotate(calc(var(--swing) - var(--dir) * 13deg)); }
    40% { transform: rotate(calc(var(--swing) + var(--dir) * 8deg)); }
    60% { transform: rotate(calc(var(--swing) - var(--dir) * 4deg)); }
    80% { transform: rotate(calc(var(--swing) + var(--dir) * 1.5deg)); }
    100% { transform: rotate(var(--swing)); }
  }
  @keyframes swish-b {
    0% { transform: rotate(var(--swing)); }
    18% { transform: rotate(calc(var(--swing) - var(--dir) * 13deg)); }
    40% { transform: rotate(calc(var(--swing) + var(--dir) * 8deg)); }
    60% { transform: rotate(calc(var(--swing) - var(--dir) * 4deg)); }
    80% { transform: rotate(calc(var(--swing) + var(--dir) * 1.5deg)); }
    100% { transform: rotate(var(--swing)); }
  }
  li.swish-a { animation: swish-a 1.4s cubic-bezier(0.3, 0.6, 0.4, 1); }
  li.swish-b { animation: swish-b 1.4s cubic-bezier(0.3, 0.6, 0.4, 1); }
  /* The string. */
  li::before {
    content: '';
    position: absolute;
    left: 50%;
    top: 0;
    height: 44px;
    border-left: 1.5px solid var(--ticket);
  }
  .tag {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 3px;
    width: 100%;
    height: 100%;
    min-height: 138px;
    padding: 30px 12px 14px;
    border: none;
    border-radius: 14px 14px 10px 10px;
    clip-path: polygon(16% 0, 84% 0, 100% 13%, 100% 100%, 0 100%, 0 13%);
    background: #fff;
    text-align: center;
  }
  /* The eyelet. */
  .tag::before {
    content: '';
    position: absolute;
    top: 7px;
    width: 11px;
    height: 11px;
    border-radius: 50%;
    border: 2px solid var(--ticket);
    background: #f3f6fb;
  }
  .live .tag:hover { background: #fff; }
  /* The city already being compared with, if it is one of the four. */
  .tag[aria-pressed='true'], .tag.on { background: var(--ticket); color: #fff; border-color: var(--ticket); }
  .tag[aria-pressed='true'] .how, .tag[aria-pressed='true'] .why,
  .tag.on .how, .tag.on .why { color: #fff; }
  .tag:focus-visible { outline: 2px solid var(--text-primary); outline-offset: -4px; }
  .how { font-size: 0.76rem; color: var(--text-muted); }
  .who { font-family: var(--display); font-size: 1.55rem; line-height: 1.1; }
  .why { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px; margin-top: 2px; }
  .why span { font-size: 0.76rem; padding: calc(1px + 0.14em) 7px calc(1px - 0.14em); border-radius: 6px; background: #eef2f8; color: var(--text-secondary); }
  .tag[aria-pressed='true'] .why span, .tag.on .why span { background: rgba(255, 255, 255, 0.2); color: #fff; }

  @media (prefers-reduced-motion: reduce) {
    li { transition: none; }
    li.swish-a, li.swish-b { animation: none; }
  }
</style>
