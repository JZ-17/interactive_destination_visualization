<script>
  /**
   * One drawn emblem per archetype, in the same line style as the personality
   * emblems so the two sit side by side on a card as equals. Text always names
   * the archetype beside it: the picture is character, not the only label.
   */
  let { name = 'The Gourmand' } = $props();
</script>

<svg viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
  {#if name === 'The Gourmand'}
    <path d="M16 72 H84" />
    <path d="M22 72 C22 46 78 46 78 72" />
    <circle cx="50" cy="40" r="4" />
    <path d="M30 80 H70" />
  {:else if name === 'The Historian'}
    <path d="M22 32 L50 16 L78 32 Z" />
    <path d="M30 38 V74 M43 38 V74 M57 38 V74 M70 38 V74" />
    <path d="M20 82 H80 M24 76 H76" />
  {:else if name === 'The Aesthete'}
    <path d="M50 16 C28 16 14 32 14 50 C14 68 30 84 46 84 C56 84 56 74 51 70 C46 64 52 58 60 61 C74 66 86 58 86 44 C86 28 70 16 50 16 Z" />
    <circle cx="34" cy="40" r="5" /><circle cx="52" cy="30" r="5" /><circle cx="68" cy="40" r="5" /><circle cx="32" cy="60" r="5" />
  {:else if name === 'The Naturalist'}
    <path d="M10 80 L38 38 L52 58 L64 42 L90 80 Z" />
    <circle cx="74" cy="22" r="8" />
  {:else if name === 'The Sailor'}
    <circle cx="50" cy="18" r="7" />
    <path d="M50 25 V84 M34 38 H66" />
    <path d="M20 60 C22 78 38 86 50 86 C62 86 78 78 80 60" />
    <path d="M14 66 L20 58 L28 64 M86 66 L80 58 L72 64" />
  {:else if name === 'The Night Owl'}
    <path d="M58 16 A34 34 0 1 0 84 66 A27 27 0 1 1 58 16 Z" />
    <path d="M76 22 V34 M70 28 H82" />
  {:else if name === 'The Shopper'}
    <path d="M22 36 H78 L73 84 H27 Z" />
    <path d="M38 36 V30 C38 18 62 18 62 30 V36" />
  {:else if name === 'The Architect'}
    <circle cx="50" cy="16" r="5" />
    <path d="M47 21 L26 84 M53 21 L74 84 M34 60 H66" />
  {:else if name === 'The Executive'}
    <rect x="16" y="34" width="68" height="46" rx="5" />
    <path d="M38 34 V25 H62 V34 M16 54 H84" />
  {:else if name === 'The Family Host'}
    <path d="M16 48 L50 20 L84 48" />
    <path d="M26 41 V82 H74 V41" />
    <path d="M44 82 V62 H56 V82" />
  {:else}
    <!-- The All-Rounder: attention spread evenly, one ring of equal dots. -->
    <circle cx="50" cy="50" r="28" />
    <circle cx="50" cy="22" r="5" /><circle cx="74.2" cy="36" r="5" /><circle cx="74.2" cy="64" r="5" />
    <circle cx="50" cy="78" r="5" /><circle cx="25.8" cy="64" r="5" /><circle cx="25.8" cy="36" r="5" />
  {/if}
</svg>
