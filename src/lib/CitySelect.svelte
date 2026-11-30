<script>
  /**
   * The destination name as a control: a native <select> laid invisibly over
   * the written name, so the browser's menu does the picking, keyboard and touch
   * included. It is also the only way to size a select to its current value, not
   * its widest option. `sky` is outlined for the blue frame; `paper` is a white pill.
   */
  let {
    value = '',
    cities = [],
    onpick,
    variant = 'sky',
    id = 'city',
    label = 'Change destination',
    placeholder = 'Select destination',
    /** A city this menu cannot pick, because the other one already holds it. */
    taken = '',
    /** Offer a way to empty this menu from inside it. */
    clearable = false
  } = $props();
</script>

<span class="holder {variant}" class:empty={!value}>
  <label class="sr-only" for={id}>{label}</label>
  <select {id} {value} onchange={(e) => onpick?.(e.currentTarget.value)}>
    {#if !value}
      <option value="" disabled>{placeholder}</option>
    {:else if clearable}
      <option value="">Clear this city</option>
    {/if}
    {#each cities as c (c.city)}
      <option value={c.city} disabled={c.city === taken}>{c.city}</option>
    {/each}
  </select>
  <span class="name">{value || placeholder}</span>
  <svg class="caret" viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.6 6 6.6 11 1.6Z" /></svg>
</span>

<style>
  /*
   * Centred on what you see. Across: name and caret centre together as one
   * group, since the eye reads "Seoul ▾" as the content. Down: Manjari keeps a
   * deep descender slot, so the padding is asymmetric to centre the cap band.
   * Ems and a pinned 1.2 line height keep it the same at any type size.
   */
  .holder {
    position: relative;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.3em;
    padding: 0.415em 0.62em 0;
    line-height: 1.2;
    vertical-align: baseline;
    border: 1px solid #fff;
    border-radius: 0.4em;
    cursor: pointer;
    transition: background 0.12s ease, box-shadow 0.12s ease;
  }

  /* Transparent and on top: the click target is the whole name. */
  .holder select {
    position: absolute;
    inset: 0;
    z-index: 1;
    width: 100%;
    height: 100%;
    opacity: 0;
    appearance: none;
    border: none;
    font: inherit;
    cursor: pointer;
  }
  .holder:focus-within {
    outline: 2px solid currentColor;
    outline-offset: 3px;
  }

  .name {
    display: block;
    font-weight: 700;
    white-space: nowrap;
  }
  /* Before a city is picked the placeholder is the longest string the pill
     ever shows; dropping it off bold keeps the empty state from shouting. */
  .holder.empty .name { font-weight: 400; }

  /* In flow, so it centres with the name, but nudged back up by the name's
     nudge down: the name's padding moves it too, and it has no cap band. */
  .caret {
    width: 0.4em;
    flex: none;
    margin-top: -0.385em;
    fill: currentColor;
  }

  /* For the flight strip: no pill at all, because the strip is already the
     raised white surface and a pill inside it is a box inside a box. */
  .bare {
    border-color: transparent;
    background: none;
    padding-right: 1.15em;
  }
  .bare:hover { background: rgba(74, 45, 28, 0.07); }
  .bare .caret { width: 0.52em; }

  .sky { background: rgba(255, 255, 255, 0.22); }
  .sky:hover { background: rgba(255, 255, 255, 0.4); }

  .paper {
    background: #fff;
    box-shadow:
      0 1px 6px rgba(0, 0, 0, 0.06),
      inset 0 -1.5px 0 rgba(0, 0, 0, 0.09);
  }
  .paper:hover {
    box-shadow:
      0 3px 11px rgba(0, 0, 0, 0.09),
      inset 0 -1.5px 0 rgba(0, 0, 0, 0.13);
  }

  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
  }

  @media (prefers-reduced-motion: reduce) {
    .holder { transition: none; }
  }
</style>
