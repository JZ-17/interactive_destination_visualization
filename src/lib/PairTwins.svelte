<script>
  /**
   * Who each of the two sounds like: both cities' four twins, one rail above
   * the other, each rail in its own city's ticket colour. The line above says
   * whether they name each other or share a twin, since that is the one thing
   * the two rails side by side can answer that one rail cannot.
   */
  import TwinTags from './TwinTags.svelte';
  import { TWIN_METHODS, VOICE_TICKET } from './data.js';

  let { a, b, cities = [] } = $props();

  const partners = (c) => TWIN_METHODS.map((m) => c.twins[m.id].partner);
  let mutual = $derived(TWIN_METHODS.filter((m) => a.twins[m.id].partner === b.city || b.twins[m.id].partner === a.city));
  let shared = $derived([...new Set(partners(a))].filter((n) => n !== b.city && partners(b).includes(n)));
  const list = (xs) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);
</script>

<section class="pt">
  <h2>Who each one sounds like</h2>
  <p class="lede">
    {#if mutual.length}
      On {mutual.length} of the four measures, one names the other as its closest match.
    {:else}
      Neither is the other’s closest match on any of the four measures.
    {/if}
    {#if shared.length}
      Both sound like {list(shared)}.
    {:else}
      They share no twin.
    {/if}
  </p>

  {#each [a, b] as c (c.city)}
    <div class="side" style="--ticket:{VOICE_TICKET[c.personality]}">
      <h3 class="card-title">{c.city}</h3>
      <TwinTags city={c} {cities} />
    </div>
  {/each}
  <p class="caveat">Four measures of “sounds like”, which rarely agree. Each ranks the other 49; none is a percentage.</p>
</section>

<style>
  .pt { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; }
  .lede { margin-top: 8px; max-width: 64ch; font-size: 1rem; line-height: 1.5; color: var(--text-secondary); }
  .side { margin-top: 28px; }
  .caveat { margin-top: 22px; font-size: 0.8rem; color: var(--text-muted); }
</style>
