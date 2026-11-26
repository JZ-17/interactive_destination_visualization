<script>
  /**
   * The main page: one flight, from dawn at the gate to sunset at the end.
   *
   * Every ticket leaves Boston, so the gate asks for one thing, a destination.
   * The journey then unfolds in two legs:
   *
   *   destination  how it compares to the rest: its words in the sky, counted
   *                on two boards, what is left of it alone, who it sounds like,
   *                and where it sits among the fifty
   *   arrival      "you've arrived": only now is the reader offered a second
   *                city, on two stacked passes leaving from here: a round trip
   *                compares the two, a one-way flight starts a new journey
   *                with the next city, leaving from this one
   *   compare      how the two compare to each other: personality cards, what
   *                each talks about, how each sells, the words they share
   *
   * The page owns both cities; every control reports to it.
   */
  import { onMount, tick, untrack } from 'svelte';
  import { afterNavigate } from '$app/navigation';
  import { base } from '$app/paths';
  import {
    loadCities, loadCountries, loadPairRanks, wordIndex, commonWords, corpusWords, cityWords, mentionIndex,
    descriptionIndex, greatCircleKm, DESCRIBING_POOL, VOICE_TICKET, TICKET_DEFAULT, SCRAPED,
    TWIN_METHODS, IATA, THEMES, PERSONALITIES, axisById, rankCities
  } from '$lib/data.js';
  import { prefersStill } from '$lib/scroll.js';
  import { PLANE } from '$lib/ticketArt.js';
  import TicketPicker from '$lib/TicketPicker.svelte';
  import PinMap from '$lib/PinMap.svelte';
  import TripBar from '$lib/TripBar.svelte';
  import SkyFlight from '$lib/SkyFlight.svelte';
  import PairFlight from '$lib/PairFlight.svelte';
  import Interlude from '$lib/Interlude.svelte';
  import WordBoards from '$lib/WordBoards.svelte';
  import WordCloud from '$lib/WordCloud.svelte';
  import PersonalityCard from '$lib/PersonalityCard.svelte';
  import SharedWordScatter from '$lib/SharedWordScatter.svelte';
  import PairCloseness from '$lib/PairCloseness.svelte';
  import TwinTags from '$lib/TwinTags.svelte';
  import ThemeProfile from '$lib/ThemeProfile.svelte';
  import PersonalityScene from '$lib/PersonalityScene.svelte';
  import ArchetypeScene from '$lib/ArchetypeScene.svelte';
  import ThemeDuel from '$lib/ThemeDuel.svelte';
  import VoiceDumbbell from '$lib/VoiceDumbbell.svelte';
  import PairWords from '$lib/PairWords.svelte';
  import RankSection from '$lib/RankSection.svelte';
  import Stamp from '$lib/Stamp.svelte';
  import GlobeExplorer from '$lib/GlobeExplorer.svelte';

  let cities = $state([]);
  let land = $state(null);        // country polygons, for the atlas map
  let pairRanks = $state(null);   // every pair's rank on the four twin measures
  let error = $state(null);

  // --- shared selection state, one owner each ---------------------------
  let dest = $state('');
  let compare = $state('');
  /** Where the current flight left from: '' for Boston, else the city flown on from. */
  let origin = $state('');
  // The arrival's two passes: which is in front, and what each holds before boarding.
  let arriveFare = $state('round');
  let nextCompare = $state('');
  let nextDest = $state('');

  let ticketEl = $state();
  let ticketGone = $state(false);
  let activeStop = $state('');

  let sorted = $derived([...cities].sort((a, b) => a.city.localeCompare(b.city)));
  let byName = $derived(new Map(cities.map((c) => [c.city, c])));
  let solo = $derived(byName.get(dest) ?? null);
  let other = $derived(solo ? (byName.get(compare) ?? null) : null);

  // The whole trip wears the destination's colour, the second leg included.
  let ticketColor = $derived(solo ? VOICE_TICKET[solo.personality] : TICKET_DEFAULT);

  // --- built once over all fifty, not per selection ----------------------
  let index = $derived(cities.length ? wordIndex(cities, DESCRIBING_POOL) : new Map());
  let mentions = $derived(cities.length ? mentionIndex(cities) : { total: new Map(), per: new Map() });
  let corpus = $derived(cities.length ? corpusWords(index, mentions.total) : []);
  let cloudIndex = $derived(cities.length ? descriptionIndex(cities) : null);

  // --- one city ----------------------------------------------------------
  let words = $derived(solo ? commonWords(solo, index, 14) : []);
  let echoes = $derived.by(() => {
    if (!solo) return 0;
    const others = new Set();
    for (const { word } of words) {
      for (const name of index.get(word) ?? []) if (name !== solo.city) others.add(name);
    }
    return others.size;
  });
  let ranked = $derived(solo ? cityWords(solo, corpus, mentions.per.get(solo.city)) : []);

  /** Its sound-alikes with the measures that name each, for the round trip's buttons. */
  let twinButtons = $derived.by(() => {
    if (!solo) return [];
    const by = new Map();
    for (const m of TWIN_METHODS) {
      const name = solo.twins[m.id].partner;
      if (!byName.has(name)) continue;
      if (!by.has(name)) by.set(name, []);
      by.get(name).push(m.label.replace(/^Same /, ''));
    }
    return [...by].map(([name, labels]) => ({ name, labels }));
  });

  /** Its sound-alikes, offered at the arrival for anyone without a city in mind. */
  let suggestions = $derived(
    solo ? [...new Set(TWIN_METHODS.map((m) => solo.twins[m.id].partner))].filter((n) => byName.has(n)) : []
  );

  // --- two cities --------------------------------------------------------
  let km = $derived(other ? greatCircleKm(solo, other) : 0);

  const PAIR_STOPS = [
    { id: 'cards', label: 'Personality cards' },
    { id: 'themes', label: 'What they talk about' },
    { id: 'voices', label: 'How they sell it' },
    { id: 'meet', label: 'Where their words meet' }
  ];

  /** The scenes in this journey, for the strip's dots. */
  let stops = $derived([
    { id: 'atlas', label: 'The fifty' },
    { id: 'flight', label: 'Shared words' },
    { id: 'boards', label: 'Most common words' },
    { id: 'left', label: 'What is left' },
    { id: 'talk', label: 'What it talks about' },
    { id: 'arch', label: 'Its archetype' },
    { id: 'sells', label: 'How it sells' },
    { id: 'rank', label: 'Rank the 50' },
    { id: 'arrive', label: 'Arrival' },
    { id: 'twins', label: 'Who it sounds like' },
    ...(other ? PAIR_STOPS : []),
    { id: 'globe', label: 'All fifty on the globe' }
  ]);

  // --- the globe at the end ----------------------------------------------
  // Its two seats open on the reader's own cities. Picks made there are kept
  // with the trip they were made on, so a new journey reopens on its cities.
  let explore = $state({ dest: '', compare: '', slots: null });
  let exploreSlots = $derived(
    explore.dest === dest && explore.compare === compare && explore.slots
      ? explore.slots
      : [dest || null, compare || null]
  );
  const setExplore = (slots) => (explore = { dest, compare, slots });
  /** The reader's own cities wear their ticket colours in the globe's deck and seats. */
  let spots = $derived(
    new Map([solo, other].filter(Boolean).map((c) => [c.city, VOICE_TICKET[c.personality]]))
  );

  // --- the theme Rank the 50 opens on ------------------------------------
  // It opens on the destination's strongest theme. A pick is
  // remembered with the destination it was made for, so a new journey opens
  // on its own city's strongest theme without an effect to reset it.
  let rankPick = $state({ dest: '', theme: '', by: 'theme', voice: '' });
  let topTheme = $derived.by(() => {
    if (!solo) return THEMES[0];
    let best = null;
    for (const theme of THEMES) {
      const m = axisById(`theme:${theme}`);
      const rank = rankCities(cities, m).rank.get(solo.city);
      const value = m.get(solo);
      if (!best || rank < best.rank || (rank === best.rank && value > best.value)) best = { theme, rank, value };
    }
    return best.theme;
  });
  // Ranked by a theme or by a selling move. A personality ranking opens on the
  // destination's own personality, or its strongest lean if it is Understated.
  let topVoice = $derived.by(() => {
    if (!solo) return PERSONALITIES[0];
    if (solo.personality !== 'The Understated') return solo.personality;
    return [...PERSONALITIES].sort((p, q) => solo.voiceRatio[q] - solo.voiceRatio[p])[0];
  });
  let rankFresh = $derived(rankPick.dest === dest);
  let rankTheme = $derived(rankFresh && rankPick.theme ? rankPick.theme : topTheme);
  let rankBy = $derived(rankFresh ? rankPick.by : 'theme');
  let rankVoice = $derived(rankFresh && rankPick.voice ? rankPick.voice : topVoice);
  const setRank = (patch) =>
    (rankPick = { ...(rankFresh ? rankPick : { theme: '', by: 'theme', voice: '' }), dest, ...patch });

  function goTo(id, instant = false) {
    document.getElementById(`stop-${id}`)?.scrollIntoView({
      behavior: instant || prefersStill() ? 'auto' : 'smooth',
      block: 'start'
    });
  }

  /** Where to stay when the second city is put back from the ranking. */
  let keepRank = false;

  /** A new destination is a new trip, so any comparison from the last one goes. */
  function setDest(name) {
    dest = name;
    origin = '';
    if (!name || name === compare) compare = '';
  }

  /** A random destination, never the one already on the ticket. */
  function chooseForMe() {
    const pool = cities.filter((c) => c.city !== dest);
    if (pool.length) setDest(pool[Math.floor(Math.random() * pool.length)].city);
  }

  /** Set when a one-way pass from the arrival is boarded, so the page lands on its first scene. */
  let flyingOn = false;

  /** One way from the arrival: a new journey with the next city, leaving from this one. */
  function flyOn(name) {
    flyingOn = true;
    origin = dest;
    compare = '';
    dest = name;
  }

  function boardArrival() {
    if (arriveFare === 'oneway') {
      if (nextDest) flyOn(nextDest);
      return;
    }
    const target = nextCompare || compare;
    if (target === compare) goTo('cards');
    else setCompare(target);
  }

  // Each arrival starts fresh: round trip in front, nothing picked.
  $effect(() => {
    dest;
    untrack(() => {
      arriveFare = 'round';
      nextCompare = '';
      nextDest = '';
    });
  });

  function setCompare(name) {
    compare = name === dest ? '' : name;
  }

  /** A card or a dot in the ranking: compare with it, or put it back if held. */
  function pickFromRank(name) {
    if (name === dest) return;
    if (name === compare) {
      keepRank = true;
      setCompare('');
      return;
    }
    setCompare(name);
  }

  // Picking or dropping a city replaces scenes the reader may be standing in,
  // so land them on purpose instead of wherever the old scroll position falls.
  let lastDest = '';
  let lastCompare = '';
  $effect(() => {
    const d = dest;
    const c = compare;
    const wasD = lastDest;
    const wasC = lastCompare;
    lastDest = d;
    lastCompare = c;
    if (!d) {
      if (wasD) window.scrollTo(0, 0);
      return;
    }
    if (flyingOn) {
      flyingOn = false;
      tick().then(() => goTo('flight', true));
      return;
    }
    if (c === wasC) return;
    const stay = keepRank;
    keepRank = false;
    if (c) {
      // Fly to the cards for a first comparison, or when the pick was made
      // above them; someone already reading the second leg stays put.
      const cards = document.getElementById('stop-cards');
      if (!wasC || !cards || cards.getBoundingClientRect().top > 0) tick().then(() => goTo('cards', true));
    } else if (!stay) {
      tick().then(() => goTo('arrive', true));
    }
  });

  // A reload lands at the gate, which is one screen tall until a city is picked.
  afterNavigate(() => window.scrollTo(0, 0));

  onMount(async () => {
    try {
      // In parallel: the map is useless without the cities and the cities
      // have nothing to sit on without the map.
      const [loaded, geo, ranks] = await Promise.all([loadCities(), loadCountries(), loadPairRanks()]);
      cities = loaded.cities;
      land = geo;
      pairRanks = ranks;
    } catch (e) {
      error = e.message;
    }
  });

  // Which scene the strip's dots should mark. Rerun when the journey changes,
  // because a new set of scenes can arrive without any scrolling.
  $effect(() => {
    const scenes = stops;
    const read = () => {
      let current = '';
      for (const s of scenes) {
        const el = document.getElementById(`stop-${s.id}`);
        if (el && el.getBoundingClientRect().top <= window.innerHeight * 0.5) current = s.id;
      }
      activeStop = current;
    };
    tick().then(read);
    window.addEventListener('scroll', read, { passive: true });
    return () => window.removeEventListener('scroll', read);
  });

  // The strip takes over only once the ticket itself has left the screen.
  $effect(() => {
    if (!ticketEl) return;
    const seen = new IntersectionObserver(([e]) => (ticketGone = !e.isIntersecting));
    seen.observe(ticketEl);
    return () => seen.disconnect();
  });

  const ARRIVE_FARES = [
    { id: 'oneway', label: 'one-way', blurb: 'fly on to a new city and see it on its own' },
    { id: 'round', label: 'round-trip', blurb: 'compare this city with another' }
  ];

  const now = new Date();
  const time = now.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
  const date = now.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }).toUpperCase();
</script>

<svelte:head>
  <title>How cities sell themselves</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="anonymous" />
  <link
    rel="stylesheet"
    href="https://fonts.googleapis.com/css2?family=Manjari:wght@100;400;700&display=swap"
  />
</svelte:head>

<main class="trip" style="--ticket:{ticketColor}">
  <section class="gate" class:alone={!solo}>
    <!-- One thing is asked of the reader here and nothing is told to them
         yet. The corpus, the question and the map that grounds both wait in
         the atlas below, where the chosen city's pin can be lit among the
         other 49; and the pass keeps BOARDING TIME rather than the city's
         vibe, because the vibe is a finding and findings come after the
         flight, not before the reader has chosen anything. -->
    <h1>Where do you want to go today?</h1>

    <div class="ticket" bind:this={ticketEl}>
      <TicketPicker
        cities={sorted}
        to={solo}
        {time}
        {date}
        onpick={setDest}
      />
    </div>

    {#if error}
      <p class="error">Could not load the cities: {error}</p>
    {:else}
      <div class="gate-actions">
        <!-- The dice from the board draft: for a reader with no city in mind. -->
        <button class="board with-icon" onclick={chooseForMe} disabled={!cities.length}>
          <svg class="dice" viewBox="0 0 20 20" aria-hidden="true">
            <rect x="1.4" y="1.4" width="17.2" height="17.2" rx="4.6" />
            <circle cx="6.5" cy="6.5" r="1.75" />
            <circle cx="13.5" cy="6.5" r="1.75" />
            <circle cx="10" cy="10" r="1.75" />
            <circle cx="6.5" cy="13.5" r="1.75" />
            <circle cx="13.5" cy="13.5" r="1.75" />
          </svg>
          Choose for me
        </button>
        {#if solo}
          <button class="board" onclick={() => goTo('atlas')}>Board the flight to {solo.city}</button>
        {:else}
          <button class="board" disabled>Choose a destination to board</button>
        {/if}
      </div>
    {/if}

  </section>

  {#if solo}
    <!-- The bridge, in both senses. It introduces the corpus — this is the
         set every later claim is made over — and it carries the page off the
         ground before the sky, with the chosen city's pin filled among the
         other 49 so the reader can see what they picked out of. -->
    <section id="stop-atlas" class="atlas">
      <header class="premise">
        <h2 class="setup">
          We scanned tourist sites<span class="mark">*</span> for {cities.length || 50} cities
          around the world to answer:
        </h2>
        <p class="question">
          What does each city want to be known for?
        </p>
      </header>

      <!-- The way on, above the map rather than after it: the map is the
           thing to linger over, and a button underneath it reads as the end
           of the section instead of an offer. -->
      <button class="board onward" onclick={() => goTo('flight')}>
        <svg class="jet" viewBox="188 107 38 37" aria-hidden="true"><path d={PLANE} /></svg>
        TAKE OFF
      </button>

      <!-- The map takes whatever height the words and the button leave. -->
      <div class="map-box"><PinMap {cities} {land} selected={solo.city} /></div>

      <!-- When, which every claim downstream rests on: a tourism board can
           rewrite its front page any week, so the corpus is a reading taken
           on a date rather than a standing fact. -->
      <p class="source"><span class="mark">*</span> Scanned in {SCRAPED}.</p>
    </section>

    <div id="stop-flight"><SkyFlight city={solo} {words} {echoes} /></div>

    <div class="descent">
      <Interlude line="Now let’s count them." route="swoop" />
    </div>

    <div id="stop-boards" class="scene">
      <WordBoards city={solo} {cities} {ranked} {corpus} />
    </div>

    <Interlude line="But what lies beyond these words?" route="loop" />

    <div id="stop-left" class="scene">
      <WordCloud city={solo} {cloudIndex} ticket={ticketColor} />
    </div>

    <!-- The turn from the fingerprint to the themes: the stamp just counted the
         words no other city writes, and the next scene looks for the patterns in
         all of them, sorted into ten subjects. -->
    <Interlude line="Are there patterns in the words {solo.city} uses?" route="swoop" />

    <!-- Its words sorted into the ten themes, and where each puts it among
         the fifty. Before the personality, because what a city talks about is
         the ground its way of selling stands on. -->
    <div id="stop-talk" class="scene">
      <ThemeProfile {cities} city={solo} />
    </div>

    <!-- What the themes add up to: the one the city leans on hardest. -->
    <div id="stop-arch" class="scene">
      <ArchetypeScene {cities} city={solo} />
    </div>

    <Interlude line="What kind of salesperson is {solo.city}?" route="loop" />

    <!-- What it talks about, then how it sells it: the personality, proved
         from the site's own sentences, beside all nine selling moves. -->
    <div id="stop-sells" class="scene">
      <PersonalityScene city={solo} />
    </div>

    <Interlude line="Now find {solo.city} among the fifty." route="swoop" />

    <div id="stop-rank" class="scene">
      <RankSection
        {cities} {dest} {compare}
        by={rankBy} theme={rankTheme} voice={rankVoice}
        onby={(by) => setRank({ by })}
        ontheme={(theme) => setRank({ theme })}
        onvoice={(voice) => setRank({ voice })}
        onpick={pickFromRank}
      />
    </div>

    <!-- The end of the first leg, and the only place a second city is asked for. -->
    <section id="stop-arrive" class="arrive">
      <div class="arrive-stamp">
        <Stamp value={IATA[solo.city]} rim="ARRIVED • {solo.city.toUpperCase()} • ARRIVED • {solo.city.toUpperCase()} •" code="FROM {origin ? IATA[origin] : 'BOS'}" />
      </div>
      <h2>You’ve arrived in {solo.city}.</h2>
      <p class="arrive-lede">Where to next? Take a round trip to compare it with another city, or fly one way to a new one.</p>

      <!-- Two passes leaving from here, stacked as at a gate. The one behind
           shows its fare along its top edge; clicking it brings it to the
           front. Only the front pass can be used. -->
      <div class="tickets">
        {#each ARRIVE_FARES as fare (fare.id)}
          {@const front = arriveFare === fare.id}
          {@const held = byName.get(fare.id === 'round' ? nextCompare || compare : nextDest) ?? null}
          <div class="slot" class:front class:back={!front} style="--ticket:{VOICE_TICKET[(held ?? solo).personality]}">
            <div inert={!front}>
              <TicketPicker
                cities={sorted}
                home={solo}
                fare={fare.id}
                idPrefix="arrive-{fare.id}"
                to={held}
                vibeCity={held ?? solo}
                {time}
                {date}
                onpick={(name) => {
                  if (fare.id === 'oneway') nextDest = name;
                  else if (!name) { nextCompare = ''; setCompare(''); }
                  else nextCompare = name;
                }}
              />
            </div>
            {#if !front}
              <button class="swap" aria-label="Switch to the {fare.label} ticket: {fare.blurb}" title="Switch to {fare.label}" onclick={() => (arriveFare = fare.id)}></button>
            {/if}
          </div>
        {/each}
      </div>

      {#if arriveFare === 'round'}
        {@const target = byName.get(nextCompare || compare)}
        {#if target && target.city === compare}
          <button class="board" onclick={boardArrival}>Back to {solo.city} and {target.city}</button>
        {:else if target}
          <button class="board" onclick={boardArrival}>Board the round trip: {solo.city} and {target.city}</button>
        {:else}
          <button class="board" disabled>Choose a city to compare</button>
        {/if}
        {#if suggestions.length}
          <p class="arrive-hint">
            Not sure? It sounds most like
            {#each suggestions as name, i (name)}<button class="suggest" aria-pressed={(nextCompare || compare) === name} onclick={() => (nextCompare = name)}>{name}</button>{i < suggestions.length - 2 ? ', ' : i === suggestions.length - 2 ? ' and ' : '.'}{/each}
          </p>
        {/if}
      {:else if nextDest}
        <button class="board" onclick={boardArrival}>Board the flight to {nextDest}</button>
      {:else}
        <button class="board" disabled>Choose your next city</button>
      {/if}
    </section>

    <Interlude line="What other places does {solo.city} sound like?" route="climb" />

    <div id="stop-twins" class="scene twin-scene" class:boarding={other}>
      <div class="own-card">{#key solo.city}<PersonalityCard city={solo} />{/key}</div>
      <div class="twin-side">
        <h2>Who {solo.city} sounds like</h2>
        <!-- The four measures as luggage tags on one rail, right after landing:
             the cities a reader might fly on to or compare with next. Read-only;
             the arrival's passes above do the booking. With a comparison
             picked, this scene fades into the sky the second leg flies in. -->
        <TwinTags city={solo} {cities} />
      </div>
    </div>
  {/if}

  {#if other}
    <div id="stop-cards"><PairFlight a={solo} b={other} {km} /></div>

    <div class="descent">
      <Interlude line="What does each one talk about?" route="swoop" />
    </div>

    <div id="stop-themes" class="scene"><ThemeDuel a={solo} b={other} /></div>

    <Interlude line="And how do they sell it?" route="loop" />

    <div id="stop-voices" class="scene"><VoiceDumbbell a={solo} b={other} /></div>

    <Interlude line="Where do their words meet?" route="climb" />

    <div id="stop-meet" class="scene">
      <PairWords a={solo} b={other} {index} />
      <div class="pair-charts">
        {#if cloudIndex}<SharedWordScatter a={solo} b={other} {cloudIndex} />{/if}
        <PairCloseness a={solo} b={other} {pairRanks} />
      </div>
      <div class="pair-twins">
        <h2>Who {solo.city} sounds like instead</h2>
        <!-- Its twins as plain buttons: each one swaps the comparison over to
             that city. The measures that name it sit inside the button, and
             the city already being compared is pressed. -->
        <div class="twin-buttons">
          {#each twinButtons as t (t.name)}
            <button
              class="board twin-btn"
              aria-pressed={t.name === compare}
              disabled={t.name === compare}
              onclick={() => setCompare(t.name)}
            >
              <span class="twin-name">{t.name}</span>
              <span class="twin-by">{t.labels.join(' · ')}</span>
            </button>
          {/each}
        </div>
        <p class="twin-note">Four measures of sounding alike. Each is a closest match, not a percentage.</p>
      </div>
    </div>
  {/if}

  {#if solo}
    <Interlude line="See all fifty on the globe." route="loop" />

    <div id="stop-globe" class="scene globe-scene">
      <GlobeExplorer
        {cities}
        countries={land}
        slots={exploreSlots}
        {spots}
        start="theme:{topTheme}"
        onslots={setExplore}
      />
    </div>

    <footer class="sunset">
      <h2>What this data can and can’t tell you</h2>
      <ul>
        <li>Everything comes from the text of each city’s official tourism site, read in {SCRAPED}. A zero means the site never says it, not that the city lacks it.</li>
        <li>Theme numbers are mentions per 1,000 words, because the longest site is about 17 times the length of the shortest. Word counts on the two boards are the exception, and say so.</li>
        <li>“Big destination” and “hidden gem” are our own labels, and 10 of the 50 sit on the wrong side of the median for Wikipedia traffic. Chicago is tagged hidden on 3.6M views a year, so any gap between the two groups partly reflects how we labelled them.</li>
        <li>Each “sounds like” measure only ranks cities against each other. None of them is a percentage of similarity.</li>
      </ul>
      <p class="data-link">
        All of it is in one table, one row per city:
        <a href="{base}/city_master.csv" download>download city_master.csv</a>.
      </p>
    </footer>

    {#if ticketGone}
      <TripBar
        home={origin || 'Boston'}
        cities={sorted}
        {dest}
        {compare}
        color={ticketColor}
        {stops}
        active={activeStop}
        ondest={setDest}
        oncompare={setCompare}
        onjump={(id) => goTo(id)}
      />
    {/if}
  {/if}
</main>

<style>
  /* Dawn at the gate, sky through the flight, then one pale page down to the
     sunset footer. Both category colours keep 3:1 on the paper (4.70, 3.12). */
  :global(html:has(main.trip)),
  :global(body:has(main.trip)) { background: #f3f6fb; }

  /* One scroll, one section. Every section's top is a snap point, so a flick
     lands on the next one instead of stopping between two. A section taller
     than the screen (the flight, the fingerprint, the globe) still scrolls
     freely inside, and snaps again once its end is reached. */
  :global(html:has(main.trip)) { scroll-snap-type: y mandatory; }
  main.trip > :global(*) { scroll-snap-align: start; }

  main.trip {
    --display: 'Manjari', system-ui, sans-serif;
    /* One typeface for the whole page: headings and body alike. */
    --font: 'Manjari', system-ui, -apple-system, 'Segoe UI', sans-serif;
    --text-muted: #5d6378;
    /* One set of measures for every scene, read by the components through the
       cascade: the same width, the same heading size, and the same white card
       wherever a chart or list sits. --surface is whatever a mark's halo must
       match; a card resets it to white. */
    --scene-w: 1040px;
    --scene-h2: clamp(1.6rem, 3.2vw, 2.4rem);
    --card-radius: 20px;
    --card-pad: clamp(18px, 2.6vw, 30px);
    --card-shadow: 0 1px 2px rgba(25, 30, 59, 0.05), 0 8px 28px rgba(25, 30, 59, 0.07);
    --surface: #f3f6fb;
    font-family: var(--font);
    /* clip, not hidden: hidden would make this a scroller and break every sticky stage. */
    overflow-x: clip;
  }
  main.trip :global(button),
  main.trip :global(select) { font-family: var(--font); }
  main.trip :global(svg text) { font-family: var(--font); }
  main.trip :global(.pass text),
  main.trip :global(.flag),
  main.trip :global(.stamp text) { font-family: var(--display); }

  /* --- the gate ------------------------------------------------------------ */
  .gate {
    min-height: 100svh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 22px;
    padding: 40px 16px 56px;
    text-align: center;
    /* Ends on exactly the sky's first stop, so the seam cannot be found. */
    background: linear-gradient(180deg in oklab, #fff1e6 0%, #fbeef0 45%, #e8ebf7 100%);
  }
  .gate.alone { min-height: calc(100svh - var(--nav-h)); }
  h1 {
    font-family: var(--display);
    font-size: clamp(2.1rem, 5.6vw, 3.6rem);
    font-weight: 400;
    letter-spacing: -0.015em;
    line-height: 1.1;
  }
  /* The project's framing, set above the headline: a quiet lead-in line, then
     the question in full ink, held to a readable measure. */
  /* Three steps down in size and weight: a small-caps lead-in, the question,
     then a short rule in the ticket's colour that hands over to the headline.
     `balance` keeps the question from leaving one word on its last line. */
  .premise {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    max-width: 640px;
  }
  .setup {
    font-size: 1rem;
    font-weight: 400;
    line-height: 1.5;
    color: var(--text-secondary);
    text-wrap: balance;
  }
  .question {
    font-family: var(--display);
    font-size: clamp(1.25rem, 2.4vw, 1.6rem);
    line-height: 1.3;
    color: var(--text-secondary);
    text-wrap: balance;
  }
  /* The scrape date qualifies the corpus rather than saying anything about a
     city, so it sits small and set back under the button. */
  .source { font-size: 0.76rem; line-height: 1.45; color: var(--text-muted); }
  .ticket { width: min(740px, 100%); }

  .board {
    padding: 14px 28px;
    border: none;
    border-radius: 999px;
    background: #fff;
    color: var(--text-primary);
    font-family: var(--display);
    font-size: 1.1rem;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08), inset 0 -2px 0 rgba(0, 0, 0, 0.14);
    transition: transform 0.12s ease, box-shadow 0.12s ease;
  }
  main.trip .board { font-family: var(--display); }
  .board:hover:not(:disabled) {
    background: #fff;
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.12), inset 0 -2px 0 rgba(0, 0, 0, 0.18);
  }
  .board:disabled { opacity: 0.6; cursor: default; }
  .board:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 3px; }
  .gate-actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; }
  .with-icon { display: inline-flex; align-items: center; gap: 10px; }
  .dice { width: 19px; height: 19px; flex: none; fill: none; stroke: currentColor; stroke-width: 1.5; }
  .dice circle { fill: currentColor; stroke: none; }
  .error { color: #8a2f2f; }

  /* --- the atlas ----------------------------------------------------------- */
  /*
   * The frame between the gate and the sky, and the only place on this page
   * that says what the corpus is.
   *
   * Flat #e8ebf7, not a gradient: the gate's wash ends on that exact colour
   * and SkyBackdrop's begins on it, so this section can sit between the two
   * without a seam at either join. (The /board draft had to ramp paper to sky
   * across this frame, and needed a dither film to keep the ramp from banding;
   * here there is nothing to ramp.) Change either neighbour and this moves
   * with it.
   */
  /* One screen, exactly: the question, the fifty and the way on are taken in
     at once. The bottom padding keeps the button and the footnote clear of
     the trip strip, which floats over the foot of the screen. */
  .atlas {
    /* The gate's last colour and the sky's first, so the three run as one. */
    background: #e8ebf7;
    height: 100svh;
    min-height: 540px;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: clamp(24px, 4.5vh, 48px) 16px 78px;
    text-align: center;
  }
  .atlas > :global(*) {
    width: min(1280px, 100%);
    margin-inline: auto;
  }
  /* Still an h2 — this is the section's heading and the document outline and
     screen readers both rely on that — but set as the same quiet lead-in the
     gate used to carry, because the three lines are one spoken sentence. */
  .atlas .premise { align-items: center; }
  .atlas h2 { font-weight: 400; }
  /* The frame is meant to be taken in at once — the fifty, the question and
     the way on — so the map is sized to whatever height the rest of the
     section leaves rather than to the page width. The plate is 2:1, so the
     width it can afford is twice that leftover height; on a tall window the
     1180px box still wins and nothing shrinks. */
  .map-box {
    flex: 1 1 0;
    min-height: 0;
    margin-top: clamp(20px, 3.5vh, 40px);
    container-type: size;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  /* As wide as the box allows, or as wide as the box's height lets the
     plate's own proportions (--aspect, set by the map) go, whichever runs
     out first. */
  .atlas :global(.atlas-map) { width: min(100cqw, calc(var(--aspect, 2) * 100cqh)); }
  /* Portrait screens: the map is width-bound, so let the section grow. */
  @media (max-aspect-ratio: 1 / 1) {
    .atlas { height: auto; min-height: 100svh; justify-content: center; }
    .map-box { flex: none; container-type: normal; }
    .atlas :global(.atlas-map) { width: 100%; }
  }
  .atlas .source { margin-top: 14px; opacity: 0.8; }
  /* Raised a little and off the text's weight, so it reads as a marker
     rather than as punctuation inside the sentence. */
  .mark { font-size: 0.85em; vertical-align: 0.28em; opacity: 0.75; }
  /* The same pill as the gate's, one step quieter: that button is the
     decision, this one only carries you on. `width: auto` because the rule
     above hands every direct child a 1180px box, which would otherwise
     stretch a pill across the whole section. */
  .onward {
    width: auto;
    display: inline-flex;
    align-items: center;
    gap: 11px;
    margin: clamp(18px, 3vh, 32px) auto 0;
    padding: 12px 26px;
    font-size: 0.95rem;
    letter-spacing: 0.06em;
  }
  /* Nose up, the way a departures board draws it — and the same jet as the
     ticket and the trip strip, so the three read as one aircraft. */
  .onward .jet {
    width: 18px;
    flex: none;
    fill: currentColor;
    transform: rotate(-45deg);
    transition: transform 0.16s ease;
  }
  .onward:hover .jet { transform: rotate(-45deg) translateX(3px); }

  /* --- the scenes ---------------------------------------------------------- */
  /* Starts on exactly the sky's last stop, coming down out of the clouds. */
  .descent { background: linear-gradient(180deg in oklab, #a6c0ef 0%, #dde6f6 55%, #f3f6fb 100%); }
  /* Every scene gets a screen of its own, like the interludes between them,
     with its content centred in it; a taller scene simply grows. */
  .scene {
    scroll-margin-top: 16px;
    min-height: 100svh;
    display: grid;
    /* minmax(0, 1fr), not auto: a chart that starts wider than a phone (it
       measures its card after first paint) must not stretch the scene. */
    grid-template-columns: minmax(0, 1fr);
    align-content: center;
    padding-block: clamp(56px, 9vh, 104px);
  }

  .twin-scene {
    display: grid;
    grid-template-columns: minmax(220px, 300px) minmax(0, 700px);
    justify-content: center;
    align-items: center;
    gap: clamp(28px, 5vw, 64px);
    padding-inline: 16px;
  }
  h2 {
    font-family: var(--display);
    font-size: var(--scene-h2);
    font-weight: 400;
    letter-spacing: -0.01em;
    line-height: 1.1;
  }
  /* The globe's scene is the one white band on the pale page, edge to edge,
     faded in and out of the page colour rather than cut. */
  .globe-scene {
    background: linear-gradient(180deg, #f3f6fb 0, #fff 180px, #fff calc(100% - 180px), #f3f6fb 100%);
  }
  .pair-charts { display: grid; grid-template-columns: minmax(0, 1fr); gap: 28px; margin-top: 56px; padding-inline: 16px; }
  .pair-twins { width: min(var(--scene-w), 100%); margin: 88px auto 0; padding-inline: 16px; }
  .twin-buttons { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 22px; }
  .twin-btn { display: inline-flex; flex-direction: column; align-items: center; gap: 2px; padding: 12px 24px; }
  .twin-name { font-size: 1.15rem; }
  .twin-by { font-family: var(--font); font-size: 0.74rem; letter-spacing: 0.02em; color: var(--text-secondary); }
  .twin-btn[aria-pressed='true'] { background: var(--ticket); color: #fff; opacity: 1; }
  .twin-btn[aria-pressed='true'] .twin-by { color: rgba(255, 255, 255, 0.85); }
  .twin-note { margin-top: 14px; font-size: 0.82rem; color: var(--text-muted); }

  /* --- the arrival ---------------------------------------------------------- */
  /* A second gate. With a comparison picked it fades into the sky's first stop,
     as the first gate does, so the next flight takes off without a seam. */
  .arrive {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 14px;
    margin-top: 110px;
    padding: 40px 16px 96px;
    text-align: center;
    scroll-margin-top: 16px;
  }
  /* With a comparison picked, the last scene before the second leg (the twins,
     after the arrival) fades into the sky's first stop, so the next flight
     takes off without a seam. */
  .twin-scene.boarding { background: linear-gradient(180deg in oklab, #f3f6fb 0%, #f3f6fb 45%, #fbeef0 75%, #e8ebf7 100%); }
  .arrive-stamp { width: clamp(130px, 18vw, 180px); margin-bottom: 6px; }
  .arrive h2 { font-size: clamp(2.1rem, 5.6vw, 3.6rem); letter-spacing: -0.015em; line-height: 1.1; }
  .arrive-lede { max-width: 46ch; font-size: 1.04rem; line-height: 1.5; color: var(--text-secondary); }
  /* The arrival's stack. The pass behind is the same size, nudged up and
     right and turned a touch, so its fare along the top edge shows above the
     front one. Its offset is a share of its own height (the pass is 297/671 as
     tall as wide), and the padding on top is that same share of the width, so
     the peek always has room. */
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
  .arrive .board { margin-top: 10px; }
  .arrive-hint { max-width: 60ch; font-size: 0.92rem; line-height: 1.9; color: var(--text-secondary); }
  .suggest {
    margin: 0 2px;
    padding: 3px 11px;
    border: 1px solid rgba(25, 30, 59, 0.16);
    border-radius: 999px;
    background: #fff;
    font-size: 0.88rem;
  }
  .suggest:hover { border-color: var(--ticket); }
  .suggest[aria-pressed='true'] { background: var(--ticket); border-color: var(--ticket); color: #fff; }
  .suggest:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 2px; }

  .sunset {
    margin-top: 80px;
    padding: 90px max(16px, calc((100% - 760px) / 2)) 130px;
    background: linear-gradient(180deg in oklab, #f3f6fb 0%, #fbeef0 40%, #ffe6d3 100%);
  }
  .sunset ul { margin: 12px 0 0; padding-left: 18px; }
  .sunset li { margin-bottom: 7px; font-size: 0.86rem; line-height: 1.5; color: var(--text-secondary); }
  .data-link { margin-top: 18px; font-size: 0.92rem; line-height: 1.5; color: var(--text-secondary); }
  .data-link a { color: var(--text-primary); font-weight: 650; text-underline-offset: 3px; }
  .data-link a:hover { color: var(--text-primary); text-decoration-thickness: 2px; }

  @media (max-width: 760px) {
    .twin-scene { grid-template-columns: 1fr; justify-items: center; }
    .own-card { width: min(280px, 80vw); }
    .twin-side { width: 100%; }
  }
  @media (prefers-reduced-motion: reduce) {
    .board, .slot { transition: none; }
  }
</style>
