<script>
  /**
   * The boarding pass with its TO code as a dropdown: a native <select> laid
   * invisibly over the code, reaching past it on a phone to stay easy to hit.
   * FROM is printed (Boston at the gate, or the city just left) unless
   * onpickHome is given, which turns it into a second dropdown so a pass can
   * be filled at both ends. Fields are percentages of the 671x297 artboard so
   * they stay registered at any width.
   */
  import BoardingPass from './BoardingPass.svelte';
  import { IATA } from './data.js';

  let {
    cities = [],
    /** Where this pass leaves from; Boston when not given. */
    home = null,
    /** Given, FROM becomes a dropdown too and the pass starts empty at both ends. */
    onpickHome = null,
    /** null at the gate, or 'oneway' / 'round' at the arrival. */
    fare = null,
    /** Keeps the dropdowns' ids unique when more than one pass is on the page. */
    idPrefix = 'ticket',
    to = null,
    /** The city whose personality the ticket is wearing, if any. */
    vibeCity = null,
    time = '',
    date = '',
    onpick = () => {}
  } = $props();

  /* One box, twice: over the TO code, and mirrored over FROM when that is a
     dropdown too. Both sit on the 671x297 artboard the pass is drawn on. */
  const Y = 99;
  const W = 110;
  const H = 42;
  const TO_X = 255;
  const FROM_X = 33;
</script>

{#snippet field(id, label, x, value, taken, pick)}
  <!-- Outlined until it holds a city, so the one thing to do is obvious. -->
  <div
    class="field"
    class:next={!value}
    style="left:{(x / 671) * 100}%; top:{(Y / 297) * 100}%; width:{(W / 671) * 100}%; height:{(H / 297) * 100}%"
  >
    <label class="sr-only" for={id}>{label}</label>
    <select
      {id}
      {value}
      disabled={!cities.length}
      onchange={(e) => pick(e.currentTarget.value)}
    >
      {#if value}
        <option value="">Clear this city</option>
      {:else}
        <option value="" disabled>Choose a city</option>
      {/if}
      {#each cities as c (c.city)}
        <option value={c.city} disabled={c.city === taken}>{c.city}</option>
      {/each}
    </select>
    <svg class="caret" viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.6 6 6.6 11 1.6Z" /></svg>
  </div>
{/snippet}

<div class="wrap">
  <BoardingPass
    question={fare === 'round' ? 'ROUND TRIP' : fare === 'oneway' ? 'ONE WAY' : undefined}
    roundTrip={fare === 'round'}
    code={to ? IATA[to.city] : '———'}
    city={to ? to.city : 'Choose a city'}
    country={to ? to.country : ''}
    fromCode={home ? IATA[home.city] : onpickHome ? '———' : 'BOS'}
    fromCity={home ? home.city : onpickHome ? 'Choose a city' : 'Boston'}
    fromCountry={home ? home.country : onpickHome ? '' : 'United States'}
    vibeOf={vibeCity?.city ?? ''}
    vibe={vibeCity?.personality ?? ''}
    {time}
    {date}
  />

  {#if onpickHome}
    {@render field(`${idPrefix}-from`, 'Flying from', FROM_X, home?.city ?? '', to?.city, onpickHome)}
  {/if}
  {@render field(
    `${idPrefix}-to`,
    fare === 'round' ? 'Round trip to' : 'Flying to',
    TO_X,
    to?.city ?? '',
    home?.city,
    onpick
  )}
</div>

<style>
  .wrap { position: relative; }

  .field {
    position: absolute;
    border-radius: 7px;
    background: rgba(255, 255, 255, 0.11);
    transition: background-color 0.12s ease;
  }
  .field:hover { background: rgba(255, 255, 255, 0.2); }
  .field.next { box-shadow: inset 0 0 0 1.5px #fff; }
  .field:focus-within { outline: 2px solid #fff; outline-offset: 2px; }

  select {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    opacity: 0;
    appearance: none;
    border: none;
    padding: 0;
    font-size: 16px; /* below this, iOS zooms the page on focus */
    cursor: pointer;
  }

  .caret {
    position: absolute;
    top: 50%;
    right: 7%;
    width: 9%;
    min-width: 6px;
    transform: translateY(-50%);
    fill: #fff;
    pointer-events: none;
  }

  @media (max-width: 560px) {
    select { inset: -12px; width: calc(100% + 24px); height: calc(100% + 24px); }
  }
  @media (prefers-reduced-motion: reduce) {
    .field { transition: none; }
  }
</style>
