<script>
  /**
   * The describing words two cities have in common, rarest first: a word only a
   * handful of the fifty use says more about a pair than "cultural" does.
   */
  import { sharedWords } from './data.js';

  let { a, b, index } = $props();

  let words = $derived(sharedWords(a, b, index, 14));
  // Every word is one size: elsewhere on the page size means "how many cities
  // use it", and rarer-is-bigger here read backwards to testers. Rarity is a bar.
</script>

<div class="meet">
  <h3 class="card-title">Describing words both write</h3>
  {#if words.length}
    <p class="card-hint">Rarest first. The bar shows how many of the fifty sites use the word: the shorter it is, the more these two stand apart.</p>
    <ul>
      {#each words as w (w.word)}
        <li>
          <span class="w">{w.word}</span>
          <span class="bar" aria-hidden="true"><i style="width:{(w.cities / 50) * 100}%"></i></span>
          <span class="n">{w.cities} of 50 sites</span>
        </li>
      {/each}
    </ul>
  {:else}
    <p class="none">{a.city} and {b.city} have no describing words in common.</p>
  {/if}
</div>

<style>
  .meet {
    width: min(var(--scene-w), 100%);
    margin: 0 auto;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    box-shadow: var(--card-shadow);
    text-align: left;
  }
  ul { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; margin: 14px 0 0; padding: 0; list-style: none; }
  li { display: grid; gap: 5px; padding: 10px 12px 9px; border-radius: 12px; background: #f4f6fb; }
  .w { font-family: var(--display); font-size: 1.2rem; line-height: 1.1; }
  .bar { display: block; height: 5px; border-radius: 3px; background: #e1e6ef; }
  .bar i { display: block; height: 100%; border-radius: 3px; background: var(--text-primary); }
  .n { font-size: 0.74rem; color: var(--text-muted); font-variant-numeric: tabular-nums; }
  .none { margin-top: 8px; color: var(--text-secondary); }
</style>
