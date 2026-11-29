<script>
  /**
   * The last stop, after the globe: go round again. The arrival's two stacked
   * passes return, but free at both ends: the round trip here is the one
   * place the reader picks BOTH cities, so a cross comparison need not
   * include the city they happen to be standing in. One way is in front,
   * because starting over is the plainer of the two.
   */
  import { untrack } from 'svelte';
  import TicketPicker from './TicketPicker.svelte';
  import { VOICE_TICKET } from './data.js';

  let {
    cities = [],
    /** The city the reader has just finished. */
    here = null,
    /** The city it is already being compared with, if any: only for the wording. */
    comparing = '',
    time = '',
    date = '',
    onsolo = () => {},
    onpair = () => {}
  } = $props();

  const FARES = [
    { id: 'oneway', label: 'one-way', blurb: 'start over with one new city' },
    { id: 'round', label: 'round-trip', blurb: 'compare any two of the fifty' }
  ];

  let fare = $state('oneway');
  let soloName = $state('');
  let fromName = $state('');
  let toName = $state('');

  // A new journey empties the passes, and the round trip reopens on the city
  // the reader is in: one end filled, one to choose, both still changeable.
  $effect(() => {
    const start = here?.city ?? '';
    untrack(() => {
      fare = 'oneway';
      soloName = '';
      fromName = start;
      toName = '';
    });
  });

  let byName = $derived(new Map(cities.map((c) => [c.city, c])));
  let next = $derived(byName.get(soloName) ?? null);
  let a = $derived(byName.get(fromName) ?? null);
  let b = $derived(byName.get(toName) ?? null);

  /** The city whose ticket colour a pass is wearing: whoever it holds, else this one. */
  const vibe = (held) => held ?? here;
</script>

<section class="again">
  <h2>Fly it again?</h2>
  <p class="lede">
    One way takes a new city through the whole journey from the start. A round
    trip puts any two of the fifty side by side, and on this pass neither of
    them has to be {here?.city ?? 'this one'}.
  </p>

  <!-- Clicking the pass behind brings it to the front; only the front one works. -->
  <div class="tickets">
    {#each FARES as f (f.id)}
      {@const front = fare === f.id}
      {@const held = f.id === 'round' ? (b ?? a) : next}
      <div class="slot" class:front class:back={!front} style="--ticket:{VOICE_TICKET[vibe(held).personality]}">
        <div inert={!front}>
          <TicketPicker
            {cities}
            fare={f.id}
            idPrefix="again-{f.id}"
            home={f.id === 'round' ? a : here}
            onpickHome={f.id === 'round' ? (name) => (fromName = name) : null}
            to={f.id === 'round' ? b : next}
            vibeCity={vibe(held)}
            {time}
            {date}
            onpick={(name) => {
              if (f.id === 'round') toName = name;
              else soloName = name;
            }}
          />
        </div>
        {#if !front}
          <button
            class="swap"
            aria-label="Switch to the {f.label} ticket: {f.blurb}"
            title="Switch to {f.label}"
            onclick={() => (fare = f.id)}
          ></button>
        {/if}
      </div>
    {/each}
  </div>

  {#if fare === 'round'}
    {#if a && b}
      <!-- Re-picking the pair already on screen is a trip back to it, not a new one. -->
      {@const again = a.city === here?.city && b.city === comparing}
      <button class="board" onclick={() => onpair(a.city, b.city)}>
        {again ? 'Back to comparing' : 'Board a round trip: compare'}
        {a.city} and {b.city}
      </button>
    {:else}
      <button class="board" disabled>{a || b ? 'Choose the other city' : 'Choose two cities to compare'}</button>
    {/if}
  {:else if next}
    <button class="board" onclick={() => onsolo(next.city)}>Board a one way: see {next.city} on its own</button>
  {:else}
    <button class="board" disabled>Choose your next city</button>
  {/if}
</section>

<style>
  /* The arrival's shape: a screen of its own, centred, passes in the middle. */
  .again {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 14px;
    min-height: 100svh;
    padding: 40px 16px 96px;
    text-align: center;
    scroll-margin-top: 16px;
  }
  h2 {
    font-family: var(--display);
    font-size: clamp(2.1rem, 5.6vw, 3.6rem);
    font-weight: 400;
    letter-spacing: -0.015em;
    line-height: 1.1;
  }
  .lede { max-width: 50ch; font-size: 1.04rem; line-height: 1.5; color: var(--text-secondary); }

  /* The pass behind is nudged up, right and turned so its fare shows above the
     front one. Top padding is the same share of the width (the pass is 297/671
     as tall as wide), so the peek always has room. */
  .tickets {
    position: relative;
    width: min(640px, 100%);
    margin-top: 4px;
    padding-top: 9%;
  }
  .slot { transition: transform 0.5s cubic-bezier(0.2, 0.75, 0.25, 1), filter 0.5s ease; }
  .slot.front { position: relative; z-index: 2; }
  .slot.back {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 1;
    transform: translate(3.5%, -19%) rotate(1.8deg);
    filter: saturate(0.8) brightness(0.97);
  }
  /* Reaching for the pass behind lifts it a little further into view. */
  .slot.back:has(.swap:hover),
  .slot.back:has(.swap:focus-visible) {
    transform: translate(3.5%, -23%) rotate(2.4deg);
    filter: none;
  }
  .swap {
    position: absolute;
    inset: 0;
    z-index: 3;
    padding: 0;
    border: none;
    border-radius: 16px;
    background: transparent;
    cursor: pointer;
  }
  .swap:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 3px; }

  .board {
    margin-top: 10px;
    padding: calc(14px + 0.14em) 28px calc(14px - 0.14em);
    border: none;
    border-radius: 999px;
    background: #fff;
    color: var(--text-primary);
    font-family: var(--display);
    font-size: 1.1rem;
    box-shadow: var(--btn-shade);
    transition: transform 0.12s ease, box-shadow 0.12s ease;
  }
  .board:hover:not(:disabled) {
    background: #fff;
    transform: translateY(-1px);
    box-shadow: var(--btn-shade-hover);
  }
  .board:disabled { opacity: 0.6; cursor: default; }
  .board:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 3px; }

  @media (prefers-reduced-motion: reduce) {
    .board, .slot { transition: none; }
  }
</style>
