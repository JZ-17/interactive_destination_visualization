<script>
  /**
   * Two ranked lists: this city's most-written words and all fifty's. The city's
   * bars wear its ticket colour; all fifty's are neutral, faded where the city
   * never uses the word. Pointing at a word lights it on both boards and, after
   * a short pause so a sweep of the mouse does not shake the page, scrolls the
   * other board to it. The row at that board's foot stays as a fallback.
   */
  let { city, cities = [], ranked = [], corpus = [] } = $props();

  /** Where its description's length sits among the fifty, 1 = longest. */
  let lengthRank = $derived(1 + cities.filter((c) => c.wordCount > city.wordCount).length);
  const ord = (n) => {
    const teen = n % 100 >= 11 && n % 100 <= 13;
    return n + (teen ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] ?? 'th');
  };
  let lengthPhrase = $derived(
    lengthRank === 1 ? 'the longest' : lengthRank >= cities.length ? 'the shortest' : `the ${ord(lengthRank)} longest`
  );

  let lit = $state(null);
  /** Each board's scrolling list, to tell whether a row is in view. */
  let lists = $state({});
  /** Bumped on every scroll, so the pinned rows re-check what is in view. */
  let scrolled = $state(0);

  let own = $derived(new Set(ranked.map((w) => w.word)));
  /** Every word tied at the top of the city's board, for the result line. */
  let top = $derived(ranked.length ? ranked.filter((w) => w.own === ranked[0].own) : []);
  const quote = (ws) => ws.map((w) => `“${w.word}”`);
  const list = (xs) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);
  let cityMax = $derived(Math.max(1, ...ranked.map((w) => w.own)));
  let corpusMax = $derived(corpus.length ? corpus[0].mentions : 1);
  let wcol = $derived(`${Math.max(9, ...corpus.map((w) => w.word.length)) + 1}ch`);
  /** The city's board widens its word column when it carries "only here" tags. */
  let wcolCity = $derived(
    ranked.some((w) => w.only)
      ? `${Math.max(9, ...ranked.map((w) => w.word.length + (w.only ? 9 : 0))) + 1}ch`
      : wcol
  );

  let boards = $derived([
    { id: 'city', title: `${city.city}’s most-written words`, unit: '# times', hint: `Hover a word and the other board scrolls to it.`, rows: ranked, value: (w) => w.own, max: cityMax },
    { id: 'all', title: 'All fifty’s most-written words', unit: '# times', hint: `Faded words are ones ${city.city} doesn’t use.`, rows: corpus, value: (w) => w.mentions, max: corpusMax }
  ]);

  /** The lit word's row on this board, if it is scrolled out of view. */
  function pinned(board) {
    scrolled;
    const ol = lists[board.id];
    if (!lit || !ol) return null;
    const i = board.rows.findIndex((w) => w.word === lit);
    const li = ol.children[i];
    if (!li) return null;
    const box = ol.getBoundingClientRect();
    const row = li.getBoundingClientRect();
    const inView = row.top >= box.top - 1 && row.bottom <= box.bottom + 1;
    return inView ? null : { w: board.rows[i], n: i + 1 };
  }

  function reveal(board, n) {
    const ol = lists[board.id];
    const li = ol?.children[n - 1];
    if (li) ol.scrollTo({ top: li.offsetTop - (ol.clientHeight - li.offsetHeight) / 2, behavior: 'smooth' });
  }

  /** Light a word, then bring its row into view on the board not being pointed at. */
  let follow;
  function point(from, word) {
    lit = word;
    clearTimeout(follow);
    follow = setTimeout(() => {
      if (lit !== word) return;
      const other = boards.find((b) => b.id !== from);
      const at = other.rows.findIndex((w) => w.word === word);
      if (at >= 0 && pinned(other)) reveal(other, at + 1);
    }, 180);
  }

</script>

<div class="wrap">
  <header class="scene-head">
    <h2>The words {city.city} writes most</h2>
    <p class="lede">
      {#if ranked.length && corpus.length}
        {#if top[0].own === 1}
          No describing word appears more than once.
        {:else if top.length === 1}
          Its most-written word is “{top[0].word}”, {top[0].own} times.
        {:else if top.length <= 4}
          Its most-written words are {list(quote(top))}, {top[0].own} times each.
        {:else}
          Its most-written words appear {top[0].own} times each: {list([...quote(top.slice(0, 3)), `${top.length - 3} others`])}.
        {/if}
        Across all fifty it is “{corpus[0].word}”.
      {/if}
    </p>
  </header>

  <div class="boards" onmouseleave={() => (lit = null)} role="presentation">
    {#each boards as b (b.id)}
      {@const pin = pinned(b)}
      <article class="board" class:mine={b.id === 'city'}>
        <header>
          <h3 class="card-title">{b.title}</h3>
          <p>{b.unit}</p>
        </header>
        <p class="card-hint">{b.hint}</p>
        <ol bind:this={lists[b.id]} onscroll={() => scrolled++} aria-label="{b.title}, all {b.rows.length} words">
          {#each b.rows as w, i (w.word)}
            <li>
              <button
                class="row"
                class:lit={lit === w.word}
                class:theirs={b.id === 'all' && !own.has(w.word)}
                onmouseenter={() => point(b.id, w.word)}
                onfocus={() => point(b.id, w.word)}
                onclick={() => point(b.id, w.word)}
                style="--wcol:{b.id === 'city' ? wcolCity : wcol}"
              >
                <span class="n">{i + 1}</span>
                <span class="w">{w.word}{#if w.only}<small class="only">only here</small>{/if}</span>
                <span class="bar"><span style="width:{(b.value(w) / b.max) * 100}%"></span></span>
                <span class="c">{b.value(w)}</span>
              </button>
            </li>
          {/each}
        </ol>
        <div class="pin" class:on={!!pin} aria-live="polite">
          {#if pin}
            <button class="row lit" style="--wcol:{b.id === 'city' ? wcolCity : wcol}" onclick={() => reveal(b, pin.n)}>
              <span class="n">{pin.n}</span>
              <span class="w">{pin.w.word}</span>
              <span class="bar"><span style="width:{(b.value(pin.w) / b.max) * 100}%"></span></span>
              <span class="c">{b.value(pin.w)}</span>
            </button>
          {:else if lit && !b.rows.some((w) => w.word === lit)}
            <span class="pin-hint">{b.id === 'all' && own.has(lit) ? `Only ${city.city} writes “${lit}”, so it isn’t on this board` : `${city.city} never writes “${lit}”`}</span>
          {/if}
        </div>
      </article>
    {/each}
  </div>

  <p class="foot">
    These are raw counts, so longer sites add more words. {city.city}’s runs {city.wordCount.toLocaleString('en-US')} words, which is
    {lengthPhrase} description of the 50 cities.
  </p>

</div>

<style>
  .wrap { width: min(var(--scene-w), 100%); margin-inline: auto; padding-inline: 16px; }
  h2 { font-family: var(--display); font-size: var(--scene-h2); font-weight: 400; letter-spacing: -0.01em; line-height: 1.1; text-wrap: balance; }
  .lede { margin-top: 8px; line-height: 1.5; color: var(--text-secondary); }

  .boards { margin-top: 28px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%), 1fr)); gap: 24px; }
  .board {
    padding: var(--card-pad);
    border-radius: var(--card-radius);
    background: #fff;
    color: var(--text-primary);
    box-shadow: var(--card-shadow);
  }
  header:not(.scene-head) { display: flex; align-items: baseline; justify-content: space-between; gap: 14px; }
  header:not(.scene-head) p { font-size: 0.76rem; color: var(--text-muted); text-align: right; }

  /* Twelve rows tall: each row is --row-h plus its 2px gap. Positioned so a
     row's offsetTop is measured from the list, for scrolling to it. */
  ol {
    --row-h: 30px;
    position: relative;
    max-height: calc(12 * (var(--row-h) + 2px) - 2px);
    margin: 0;
    padding: 0 4px 0 0;
    list-style: none;
    overflow-y: auto;
    scrollbar-color: #c9d0e3 transparent;
  }

  .row {
    display: grid;
    grid-template-columns: 2em var(--wcol) minmax(0, 1fr) 2.6em;
    align-items: center;
    gap: 10px;
    width: 100%;
    height: var(--row-h, 30px);
    padding: 0 8px;
    margin-bottom: 2px;
    border: none;
    border-radius: 10px;
    background: transparent;
    color: var(--text-primary);
    font-size: 0.92rem;
    text-align: left;
    font-variant-numeric: tabular-nums;
  }
  button.row:hover, .row.lit { background: rgba(25, 30, 59, 0.05); }
  .row.lit .w { font-weight: 650; }
  .row:focus-visible { outline: 2px solid var(--text-primary); outline-offset: 1px; }
  .n { color: var(--text-muted); text-align: right; font-size: 0.84rem; }
  .w { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .only { margin-left: 7px; padding: calc(1px + 0.14em) 6px calc(1px - 0.14em); border-radius: 6px; background: #eef1f7; font-size: 0.68rem; font-weight: 400; color: var(--text-secondary); }
  .bar { display: block; height: 8px; border-radius: 4px; background: #eef1f7; }
  .bar span { display: block; height: 100%; border-radius: 4px; background: #8d95aa; }
  .mine .bar span, .row.lit .bar span { background: var(--ticket); }
  .c { text-align: right; }
  /* Faded by lightness, not hue, so it reads the same to every eye. Hovering
     a faded word brings it back to full ink. */
  .row.theirs:not(.lit) .w, .row.theirs:not(.lit) .c { color: #b4b9c7; }
  .row.theirs:not(.lit) .bar span { background: #dfe3eb; }

  .pin { min-height: 32px; margin-top: 10px; }
  .pin-hint { display: block; padding: 3px 8px; font-size: 0.76rem; color: var(--text-muted); }
  .foot { margin-top: 24px; font-size: 0.82rem; line-height: 1.5; color: var(--text-secondary); }

  @media (max-width: 520px) {
    .row { grid-template-columns: 1.8em minmax(0, 10ch) minmax(0, 1fr) 2.2em; gap: 7px; }
  }
</style>
