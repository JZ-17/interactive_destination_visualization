<script>
  /**
   * A city's personality card, in its ticket colour. Type is sized in cqw so it
   * reads at any size. `rotation` lets a scene turn it on scroll; a click flips
   * it on its own inner axis, so the two never fight.
   */
  import Emblem from './Emblem.svelte';
  import ArchetypeEmblem from './ArchetypeEmblem.svelte';
  import { PERSONALITIES, THEMES, VOICE_TICKET, TICKET_DEFAULT } from './data.js';
  import { PLANE } from './ticketArt.js';

  /** `flipped` is bindable so a scene can turn its cards together; `color`
      overrides the personality colour to match a city's pass and dot. */
  let { city, rotation = 0, tilt = 0, canFlip = true, flipped = $bindable(false), color: colorOverride = null } = $props();

  let showPattern = $derived(Math.abs(rotation) > 90);
  // Scrolling back turns the card over itself; a flip left on would cancel that out.
  $effect(() => {
    if (!canFlip) flipped = false;
  });

  let color = $derived(colorOverride ?? VOICE_TICKET[city.personality] ?? TICKET_DEFAULT);
  /**
   * The runners-up on each half of the card, by rate against the fifty-city
   * average. They must clear that average: ranking second says nothing on its
   * own, and without the floor the card listed moves a city under-uses and, for
   * Mecca, one its site never makes at all.
   */
  let also = $derived(
    [...PERSONALITIES]
      .filter((p) => p !== city.personality && city.voiceRatio[p] > 1)
      .sort((x, y) => city.voiceRatio[y] - city.voiceRatio[x])
      .slice(0, 2)
  );
  let alsoThemes = $derived(
    THEMES.filter((t) => t !== city.dominantTheme && city.themeRatio[t] > 1)
      .sort((x, y) => city.themeRatio[y] - city.themeRatio[x])
      .slice(0, 2)
  );
  // The front pairs archetype ("talks") and personality ("sells") as equals,
  // since each label alone confused readers.
  const TALKS = {
    'Food': 'food', 'History': 'history', 'Art & Culture': 'art and culture',
    'Nature': 'nature', 'Beach & Water': 'beach and water', 'Nightlife': 'nightlife',
    'Shopping': 'shopping', 'Architecture': 'architecture',
    'Modern & Business': 'business and modern life', 'Family': 'family'
  };
  const SELLS = {
    'The Braggart': 'sells with rankings and big numbers',
    'The Name-Dropper': 'sells on awards and UNESCO status',
    'The Closer': 'sells with urgency and commands',
    'The Host': 'sells by talking straight to you',
    'The Sensualist': 'sells through the senses',
    'The Underdog': 'sells by heading off low expectations',
    'The Bargain': 'sells on price and value',
    'The Good Citizen': 'sells on sustainability',
    'The Cliche Machine': 'sells in stock travel phrases',
    'The Understated': 'leans on no one selling move'
  };
  let talks = $derived(
    city.archetype === 'The All-Rounder' ? 'a little of everything' : (TALKS[city.dominantTheme] ?? city.dominantTheme.toLowerCase())
  );
  let sentence = $derived(`Talks ${talks}, ${SELLS[city.personality] ?? ''}.`);
  const short = (n) => n.replace(/^The /, '');

  function flipFromCard(e) {
    if (!canFlip || e.target.closest('a')) return;
    flipped = !flipped;
  }
</script>

<div class="scene" class:can-flip={canFlip} style="--c:{color}; transform: rotate({tilt}deg)">
  <!-- Mouse and touch only; the Flip button is the keyboard's way in. -->
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
  <div class="turn" style="transform: rotateY({rotation}deg)" onclick={flipFromCard}>
    <div class="flip" class:flipped>
      <div class="face front">
        <div class="frame">
          <header>
            <h3>{city.city}</h3>
            <p class="sub">{city.country}</p>
          </header>
          <div class="duo">
            <div class="half">
              <div class="ring"><ArchetypeEmblem name={city.archetype} /></div>
              <p class="name">{short(city.archetype)}</p>
              <p class="role">talks</p>
            </div>
            <span class="times" aria-hidden="true">×</span>
            <div class="half">
              <div class="ring"><Emblem name={city.personality} /></div>
              <p class="name">{short(city.personality)}</p>
              <p class="role">sells</p>
            </div>
          </div>
          <p class="sentence">{sentence}</p>
          <p class="foot front-foot">
            <span>{city.category === 'hidden' ? 'Hidden gem' : 'Big destination'}</span>
          </p>
        </div>
      </div>

      <div class="face back">
        {#if showPattern}
          <div class="frame pattern" aria-hidden="true">
            <svg viewBox="188 107 38 37"><path d={PLANE} /></svg>
          </div>
        {:else}
          <div class="frame detail">
            <h3 class="small">{city.city}</h3>
            <!-- "Stands out for", not "talks most about": the dominant theme is
                 the highest rate against the corpus mean, not the most mentioned. -->
            <dl>
              <dt>{city.archetype === 'The All-Rounder' ? 'Leans most on' : 'Stands out for'}</dt>
              <dd class="big">{city.dominantTheme} <small>{city.themeOverIndex.toFixed(1)}× the average</small></dd>
              {#if alsoThemes.length}
                <dd class="also"><em>also above average</em>{#each alsoThemes as t (t)}<span>{t}</span>{/each}</dd>
              {/if}
              <dt>Sells like</dt>
              <dd class="big">{city.personality}</dd>
              {#if also.length}
                <dd class="also"><em>also above average</em>{#each also as p (p)}<span>{p.replace('The ', '')}</span>{/each}</dd>
              {/if}
              <dt>Signature word</dt>
              <dd class="big">{city.signatureWord || 'none'}</dd>
            </dl>
            {#if city.siteLink}
              <a class="site" href={city.siteLink} target="_blank" rel="noreferrer">Read the tourism site</a>
            {/if}
          </div>
        {/if}
      </div>
    </div>
  </div>
  {#if canFlip}
    <button
      class="flipper"
      aria-pressed={flipped}
      aria-label="Flip {city.city}’s card"
      onclick={() => (flipped = !flipped)}
    >{flipped ? 'Flip back' : 'Flip'}</button>
  {/if}
</div>

<style>
  .scene {
    position: relative;
    width: 100%;
    aspect-ratio: 5 / 7;
    perspective: 2400px;
    filter: drop-shadow(0 18px 26px rgba(25, 30, 59, 0.28));
    font-family: var(--font);
  }
  .turn, .flip { position: absolute; inset: 0; transform-style: preserve-3d; }
  .flip { transition: transform 0.65s cubic-bezier(0.3, 0.75, 0.25, 1); }
  .flip.flipped { transform: rotateY(180deg); }
  .face {
    position: absolute;
    inset: 0;
    container-type: inline-size;
    backface-visibility: hidden;
    -webkit-backface-visibility: hidden;
    border-radius: 18px;
    background: var(--c);
    color: #fff;
    overflow: hidden;
    transition: background-color 0.4s ease;
  }
  .back { transform: rotateY(180deg); }
  .frame {
    position: absolute;
    inset: 3.2cqw;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 5cqw 5cqw 4cqw;
    border: 1.5px solid rgba(255, 255, 255, 0.75);
    border-radius: 12px;
    text-align: center;
  }
  header { width: 100%; }
  h3 {
    font-family: var(--display);
    font-size: 11.5cqw;
    font-weight: 400;
    line-height: 1.02;
    letter-spacing: -0.01em;
  }
  .sub { margin-top: 2.2cqw; font-size: 5.4cqw; opacity: 0.9; }
  .duo { flex: 1; min-height: 0; width: 100%; display: flex; align-items: center; justify-content: center; gap: 3cqw; }
  .half { display: flex; flex-direction: column; align-items: center; gap: 2cqw; width: 36cqw; }
  .ring { width: 28cqw; height: 28cqw; border-radius: 50%; border: 1.5px solid rgba(255, 255, 255, 0.7); display: grid; place-items: center; }
  .ring :global(svg) { width: 62%; height: 62%; }
  .name { font-family: var(--display); font-size: 6.4cqw; line-height: 1.1; }
  .role { font-size: 3.8cqw; letter-spacing: 0.12em; text-transform: uppercase; opacity: 0.8; }
  .times { margin-bottom: 11cqw; font-family: var(--display); font-size: 9cqw; opacity: 0.85; }
  .foot.front-foot { justify-content: center; }
  .sentence { font-size: 5.2cqw; line-height: 1.35; min-height: 2.7em; }
  .foot {
    display: flex;
    justify-content: space-between;
    gap: 3cqw;
    width: 100%;
    margin-top: 2.5cqw;
    padding-top: 2.2cqw;
    border-top: 1px solid rgba(255, 255, 255, 0.45);
    font-size: 4cqw;
  }

  .pattern { justify-content: center; }
  .pattern::before {
    content: '';
    position: absolute;
    inset: 2.5cqw;
    border-radius: 8px;
    background: repeating-linear-gradient(45deg, rgba(255,255,255,.14) 0 1.2cqw, transparent 1.2cqw 3.6cqw);
  }
  .pattern svg { position: relative; width: 40cqw; fill: #fff; }

  .detail { align-items: flex-start; text-align: left; }
  .small { font-size: 10cqw; margin-bottom: 1cqw; }
  dl { margin: 0; width: 100%; flex: 1; }
  dt { margin-top: 6cqw; font-size: 3.8cqw; letter-spacing: 0.08em; text-transform: uppercase; opacity: 0.8; }
  dd { margin: 1cqw 0 0; line-height: 1.15; }
  .big { font-family: var(--display); font-size: 8cqw; }
  .big small { font-family: var(--font, system-ui); font-size: 4.6cqw; opacity: 0.85; }
  .also { display: flex; flex-wrap: wrap; align-items: center; gap: 1.6cqw; margin-top: 2.2cqw; }
  /* Names the chips beside them, so a runner-up is not read as a second label. */
  .also em { font-style: normal; font-size: 3.4cqw; letter-spacing: 0.04em; text-transform: uppercase; opacity: 0.72; }
  /* Manjari sits high in its line box, so the pill pads more above than below. */
  .also span {
    display: inline-flex;
    align-items: center;
    border: 1px solid rgba(255, 255, 255, 0.6);
    border-radius: 999px;
    padding: calc(0.4cqw + 0.28em) 2.8cqw calc(0.4cqw - 0.02em);
    font-size: 4.2cqw;
    line-height: 1.1;
  }
  .site { font-size: 4.3cqw; color: #fff; text-underline-offset: 3px; }
  .site:hover { color: #fff; }
  .site:focus-visible { outline: 2px solid #fff; outline-offset: 2px; }

  .scene .flipper {
    position: absolute;
    left: 50%;
    bottom: -14px;
    transform: translateX(-50%);
    padding: calc(4px + 0.14em) 13px calc(4px - 0.14em);
    border-radius: 999px;
    border: none;
    background: #fff;
    color: #191e3b;
    font-size: 0.74rem;
    font-weight: 650;
    box-shadow: 0 2px 8px rgba(25, 30, 59, 0.25), inset 0 -2px 0 rgba(0, 0, 0, 0.14);
    white-space: nowrap;
  }
  .scene .flipper[aria-pressed='true'] { background: #fff; color: #191e3b; }
  .scene.can-flip .turn { cursor: pointer; }
  /* Hovering the card wakes the button, so it is clear what a click does. */
  .scene.can-flip:hover .flipper { background: #191e3b; color: #fff; }
  .scene .flipper:focus-visible { outline: 2px solid #191e3b; outline-offset: 2px; }

  @media (prefers-reduced-motion: reduce) {
    .flip { transition: none; }
  }
</style>
