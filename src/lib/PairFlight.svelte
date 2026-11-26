<script>
  /**
   * Two cities: their cards fly in from either side of the sky, face down, and
   * turn over as you scroll. The one big moment of the two-city journey.
   */
  import { onMount } from 'svelte';
  import SkyBackdrop from './SkyBackdrop.svelte';
  import PersonalityCard from './PersonalityCard.svelte';
  import { trackScroll, prefersStill, clamp01 } from './scroll.js';
  import { PLANE } from './ticketArt.js';

  let { a, b, km = 0 } = $props();

  let track = $state();
  let progress = $state(0);
  let still = $state(false);

  onMount(() => {
    still = prefersStill();
    return trackScroll(track, 'pin', (p) => (progress = p));
  });

  const ease = (t) => 1 - (1 - t) ** 3;
  let enter = $derived(still ? 1 : ease(clamp01(progress / 0.38)));
  let turn = $derived(still ? 1 : ease(clamp01((progress - 0.34) / 0.3)));
  let rotation = $derived((1 - turn) * 180);
  let settled = $derived(still || progress > 0.62);

  // Both cards turn over together from the one button; each card's own Flip
  // still turns it alone.
  let flipA = $state(false);
  let flipB = $state(false);
  let bothFlipped = $derived(flipA && flipB);
  function flipBoth() {
    const to = !bothFlipped;
    flipA = to;
    flipB = to;
  }
</script>

<section class="pair" class:still bind:this={track}>
  <div class="stage">
    <SkyBackdrop {progress} {still} />

    <p class="line">{a.city} to {b.city}</p>

    <div class="cards">
      <div class="seat" style="transform: translateX({(1 - enter) * -70}vw)">
        {#key a.city}<PersonalityCard city={a} {rotation} tilt={(1 - enter) * -14 - 2.5} canFlip={settled} bind:flipped={flipA} />{/key}
      </div>
      <div class="between" style="opacity:{enter}" aria-label="{Math.round(km).toLocaleString()} kilometres apart">
        <svg viewBox="188 107 38 37" aria-hidden="true"><path d={PLANE} /></svg>
        <span>{Math.round(km).toLocaleString()} km</span>
      </div>
      <div class="seat" style="transform: translateX({(1 - enter) * 70}vw)">
        {#key b.city}<PersonalityCard city={b} {rotation} tilt={(1 - enter) * 14 + 2.5} canFlip={settled} bind:flipped={flipB} />{/key}
      </div>
    </div>

    <!-- The same white pill as Take off, turning both cards at once. -->
    <button class="onward" class:in={settled} disabled={!settled} aria-pressed={bothFlipped} onclick={flipBoth}>
      <svg class="turn" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12a8 8 0 0 1 13.7-5.6L20 9M20 4v5h-5M20 12a8 8 0 0 1-13.7 5.6L4 15M4 20v-5h5" /></svg>
      {bothFlipped ? 'Flip back' : 'Flip for the evidence'}
    </button>
  </div>
</section>

<style>
  .pair { position: relative; height: 280vh; }
  .pair.still { height: auto; }
  .pair.still .stage { position: relative; height: auto; min-height: 100vh; gap: 28px; }
  .stage {
    position: sticky;
    top: 0;
    height: 100vh;
    overflow: hidden;
    isolation: isolate;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    padding: 34px 12px 92px;
    text-align: center;
    color: #121733;
  }
  .line { position: relative; z-index: 1; font-family: var(--display); font-size: clamp(1.45rem, 3.6vw, 2.6rem); line-height: 1.15; }
  .cards {
    flex: 1;
    min-height: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: clamp(6px, 3vw, 44px);
  }
  /* The tallest a 5:7 card can be and still leave room for the lines around it,
     capped so two cards and the gap always fit across a phone. */
  .seat { width: min(calc((100vh - 256px) * 5 / 7), 37vw); will-change: transform; }
  .between {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    font-family: var(--display);
    font-size: clamp(0.8rem, 1.5vw, 1.1rem);
    white-space: nowrap;
  }
  .between svg { width: clamp(20px, 3vw, 40px); fill: #121733; }
  /* Take off's pill: white, display type, a pressed-in lower edge. */
  .onward {
    position: relative;
    z-index: 1;
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 12px 26px;
    border: none;
    border-radius: 999px;
    background: #fff;
    color: var(--text-primary);
    font-family: var(--display);
    font-size: 0.95rem;
    letter-spacing: 0.06em;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08), inset 0 -2px 0 rgba(0, 0, 0, 0.14);
    opacity: 0;
    transition: opacity 0.5s ease, transform 0.12s ease, box-shadow 0.12s ease;
  }
  .onward.in { opacity: 1; }
  .onward:hover:not(:disabled) {
    background: #fff;
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.12), inset 0 -2px 0 rgba(0, 0, 0, 0.18);
  }
  .onward:disabled { cursor: default; }
  .onward[aria-pressed='true'] { background: #fff; color: var(--text-primary); }
  .onward:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 3px; }
  .turn { width: 18px; height: 18px; flex: none; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }

  @media (prefers-reduced-motion: reduce) {
    .onward { transition: none; }
  }
</style>
