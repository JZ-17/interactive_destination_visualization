<script>
  /**
   * The describing words two cities have in common, rarest first: a word only a
   * handful of the fifty use says more about a pair than "cultural" does.
   */
  import { sharedWords } from './data.js';

  let { a, b, index } = $props();

  let words = $derived(sharedWords(a, b, index, 14));
  let top = $derived(Math.max(2, ...words.map((w) => w.cities)));
  // Rarer word = bigger word, on the page's one display face.
  const sizeOf = (n) => 16 + ((top - n) / Math.max(1, top - 2)) * 26;
</script>

<div class="meet">
  <h3 class="card-title">Describing words both write</h3>
  {#if words.length}
    <p class="card-hint">Bigger word = fewer of the fifty cities use it, with how many shown in the superscript.</p>
    <ul>
      {#each words as w (w.word)}
        <li style="font-size:{sizeOf(w.cities)}px">{w.word}<span>{w.cities}</span></li>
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
  ul { display: flex; flex-wrap: wrap; justify-content: center; align-items: baseline; gap: 8px 24px; margin: 0; padding: 8px 0 4px; list-style: none; font-family: var(--display); }
  li span { margin-left: 3px; font-size: 0.5em; vertical-align: super; opacity: 0.7; }
  .none { margin-top: 8px; color: var(--text-secondary); }
</style>
