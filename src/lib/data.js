// Loading and derivation for city_master.csv. Components never load anything;
// they take plain objects through props.
//
// Follows data/METHODOLOGY.md. Where we recompute a pipeline measure we use its
// definition, so our numbers and its `Twin (...)` columns agree.
import { csv, json } from 'd3-fetch';
import { feature } from 'topojson-client';
import { median } from 'd3-array';
import { scaleLinear, scaleLog, scaleSymlog } from 'd3-scale';
import { hsl } from 'd3-color';
import { base } from '$app/paths';
import { COORDS } from './coords.js';

// A leading-slash path breaks under a hosting sub-path. `base` is '' locally
// and the app's prefix when hosted.
const asset = (file) => `${base}/${file}`;

/** The ten theme lexicons, in the order the pipeline lists them. */
export const THEMES = [
  'Food', 'History', 'Art & Culture', 'Nature', 'Beach & Water',
  'Nightlife', 'Shopping', 'Architecture', 'Modern & Business', 'Family'
];

/**
 * The theme lexicons, verbatim from the pipeline (THEMES in
 * 3-story-analysis/story.py) as Python patterns. Each starts at a word
 * boundary; five carry an exclusion (operations, trailer, techniques,
 * designated, Canaletto). Joined in this order, case-insensitive, they
 * reproduce every `<Theme> count` in the CSV. Change only with the pipeline.
 */
const THEME_PATTERNS = {
  'Food': ['\\brestaurant', '\\bcuisine', '\\bfood', '\\bdish', '\\bchef', '\\bmarket', '\\bstreet food', '\\bculinary', '\\bgastronom', '\\bdining', '\\beat', '\\bbar\\b', '\\bcafe', '\\bcaf[eé]', '\\bbeer', '\\bwine', '\\bbrewery', '\\bmichelin', '\\btaste', '\\bflavou?r', '\\bdelicac'],
  'History': ['\\bhistor', '\\bcentur', '\\bmedieval', '\\bancient', '\\bheritage', '\\bmonument', '\\bcastle', '\\bpalace', '\\bruins', '\\bempire', '\\bdynasty', '\\bwar\\b', '\\bold town', '\\bunesco', '\\btradition', '\\bfounded', '\\bbaroque', '\\bgothic', '\\brenaissance'],
  'Art & Culture': ['\\bmuseum', '\\bgallery', '\\bart\\b', '\\bartist', '\\btheatre', '\\btheater', '\\bopera(?!tion)', '\\bconcert', '\\bmusic', '\\bfestival', '\\bexhibition', '\\bsculpture', '\\bcultural', '\\bliterature', '\\bcinema', '\\bfilm'],
  'Nature': ['\\bpark', '\\bgarden', '\\bmountain', '\\blake', '\\briver', '\\bforest', '\\bhike', '\\bhiking', '\\bnature', '\\bgreen', '\\bwildlife', '\\btrail(?!er)', '\\bisland', '\\bvalley', '\\bscenic', '\\blandscape', '\\boutdoor'],
  'Beach & Water': ['\\bbeach', '\\bcoast', '\\bsea\\b', '\\bocean', '\\bharbou?r', '\\bsail', '\\bswim', '\\bsurf', '\\bwaterfront', '\\bbay\\b', '\\bcanal(?!etto)', '\\bport\\b', '\\bcruise'],
  'Nightlife': ['\\bnightlife', '\\bclub\\b', '\\bclubbing', '\\bparty', '\\bpub\\b', '\\bcocktail', '\\bdance', '\\blate[- ]night', '\\bafter dark', '\\bdjs?\\b'],
  'Shopping': ['\\bshopping', '\\bshop\\b', '\\bboutique', '\\bmall', '\\bstore', '\\bsouvenir', '\\bbazaar', '\\bdesigner', '\\bfashion', '\\bretail'],
  'Architecture': ['\\barchitect', '\\bskyline', '\\btower', '\\bbuilding', '\\bfacade', '\\bcathedral', '\\bchurch', '\\bmosque', '\\btemple', '\\bbridge', '\\bskyscraper', '\\bdesign(?!at)'],
  'Modern & Business': ['\\bbusiness', '\\binnovation', '\\btech(?!niqu)', '\\bstartup', '\\bconference', '\\bfinancial', '\\bmodern', '\\bcontemporary', '\\beconomy', '\\bindustry', '\\bsmart city'],
  'Family': ['\\bfamily', '\\bkids', '\\bchildren', '\\bzoo', '\\baquarium', '\\btheme park', '\\bplayground', '\\bamusement']
};

/**
 * A theme's patterns as one JavaScript regex. JavaScript's `\b` ignores
 * accented letters and Python's does not, so each boundary becomes a
 * look-around on letters, marks, digits and underscore.
 */
const WORD = '[\\p{L}\\p{M}\\p{N}_]';
function themeRegex(theme) {
  const parts = THEME_PATTERNS[theme].map((p) =>
    `(?:${p.replace(/^\\b/, `(?<!${WORD})`).replace(/\\b$/, `(?!${WORD})`)})`
  );
  return new RegExp(parts.join('|'), 'giu');
}

/**
 * Where in its own description a city mentions each theme: per match, `at`
 * (0 to 1 through the text), `word` (the match widened to its whole word, since
 * a pattern can be a stem like "histor") and `context` as { pre, hit, post }.
 */
export function themeMentions(city) {
  const text = city.description ?? '';
  const len = Math.max(1, text.length);
  const tidy = (t) => t.replace(/\s+/g, ' ');
  /** About eight words either side of [start, end), cut at spaces. */
  const around = (start, end) => {
    let a = Math.max(0, start - 56);
    let b = Math.min(text.length, end + 56);
    if (a > 0) a = text.indexOf(' ', a) + 1 || a;
    if (b < text.length) b = text.lastIndexOf(' ', b) > end ? text.lastIndexOf(' ', b) : b;
    return {
      pre: `${a > 0 ? '…' : ''}${tidy(text.slice(a, start)).trimStart()}`,
      hit: text.slice(start, end),
      post: `${tidy(text.slice(end, b)).trimEnd()}${b < text.length ? '…' : ''}`
    };
  };
  const letter = /[\p{L}\p{M}]/u;
  const wordAt = (start, end) => {
    let a = start;
    let b = end;
    while (a > 0 && letter.test(text[a - 1])) a--;
    while (b < text.length && letter.test(text[b])) b++;
    return text.slice(a, b);
  };
  const out = {};
  for (const theme of THEMES) {
    out[theme] = [...text.matchAll(themeRegex(theme))].map((m) => {
      const word = wordAt(m.index, m.index + m[0].length);
      // Widen to the whole word so the tooltip bolds the word.
      const start = text.lastIndexOf(word, m.index + m[0].length - 1);
      const from = start >= 0 && start <= m.index ? start : m.index;
      return { at: m.index / len, word, context: around(from, from + word.length) };
    });
  }
  return out;
}

/**
 * Up to `n` passages from a city's description showing one personality at
 * work, each a list of `{ text, hit }` parts. Hits widen to whole words and
 * numbers ("000 years" reads "3,000 years"); overlapping passages merge.
 */
export function voiceQuotes(city, personality, n = 3) {
  const text = city.description ?? '';
  const lower = text.toLowerCase();
  const tidy = (t) => t.replace(/\s+/g, ' ');
  const inWord = (ch) => /[\p{L}\p{N}]/u.test(ch ?? '');
  const PAD = 70;

  // Every occurrence, so a phrase the site repeats can fill a second quote.
  const hits = [];
  const seen = new Set();
  for (const term of city.voiceTerms?.[personality] ?? []) {
    for (const w of term.words) {
      const key = w.toLowerCase();
      if (!key || seen.has(key)) continue;
      seen.add(key);
      for (let from = lower.indexOf(key); from >= 0; from = lower.indexOf(key, from + key.length)) {
        let at = from;
        let end = at + w.length;
        while (at > 0 && (inWord(text[at - 1]) || (/[,.]/.test(text[at - 1]) && /\d/.test(text[at - 2] ?? '')))) at--;
        while (end < text.length && inWord(text[end])) end++;
        if (!hits.some((h) => at < h.end && end > h.at)) hits.push({ at, end });
      }
    }
  }
  hits.sort((x, y) => x.at - y.at);

  // A window round each hit, cut at spaces; overlapping windows merge.
  const windows = [];
  for (const h of hits) {
    let a = Math.max(0, h.at - PAD);
    let b = Math.min(text.length, h.end + PAD);
    if (a > 0) a = text.indexOf(' ', a) + 1 || a;
    if (b < text.length) b = text.lastIndexOf(' ', b) > h.end ? text.lastIndexOf(' ', b) : b;
    const last = windows[windows.length - 1];
    if (last && a <= last.b) {
      last.b = Math.max(last.b, b);
      last.hits.push(h);
    } else {
      windows.push({ a, b, hits: [h] });
    }
  }

  return windows.slice(0, n).map(({ a, b, hits: hs }) => {
    const parts = [];
    let pos = a;
    for (const h of hs) {
      if (h.at > pos) parts.push({ text: tidy(text.slice(pos, h.at)), hit: false });
      parts.push({ text: text.slice(h.at, h.end), hit: true });
      pos = h.end;
    }
    if (b > pos) parts.push({ text: tidy(text.slice(pos, b)), hit: false });
    if (parts[0] && !parts[0].hit) parts[0].text = parts[0].text.trimStart();
    const tail = parts[parts.length - 1];
    if (tail && !tail.hit) tail.text = tail.text.trimEnd();
    if (a > 0) parts.unshift({ text: '…', hit: false });
    if (b < text.length) parts.push({ text: '…', hit: false });
    return parts;
  });
}

/** The distinct whole words behind a theme's mentions, first-seen, case-folded. */
export function mentionWords(list) {
  const seen = new Map();
  for (const { word } of list) {
    const key = word.toLowerCase();
    if (!seen.has(key)) seen.set(key, key);
  }
  return [...seen.values()];
}

/**
 * The nine personality dimensions and the per-1k-word rate columns each is
 * built from (the pipeline's VOICE map). A dimension built from two columns
 * takes the mean of their z-scores.
 */
/**
 * Two of the pipeline's personality names read as a verdict on the city (a
 * tester took "The Braggart" as a reason not to go), so the page shows kinder
 * names for the same measures. The CSV keeps the pipeline's.
 */
const SHOWN_AS = { 'The Braggart': 'The Headliner', 'The Cliche Machine': 'The Postcard' };

const VOICE = {
  'The Headliner':       ['Rank words per 1k words', 'Numeric scale per 1k words'],
  // UNESCO sits inside Authority borrowing and Surprise inside Defensive
  // qualifiers (vocab.py), so the parent alone counts each mention once.
  'The Name-Dropper':   ['Authority borrowing per 1k words'],
  'The Closer':         ['Urgency per 1k words', 'Imperatives per 1k words'],
  'The Host':           ['Second person per 1k words'],
  'The Sensualist':     ['Sensory per 1k words', 'High sentiment noun per 1k words'],
  'The Underdog':       ['Defensive qualifiers per 1k words'],
  'The Bargain':        ['Price and value per 1k words'],
  'The Good Citizen':   ['Sustainability per 1k words', 'Inclusivity per 1k words'],
  'The Postcard': ['Cliches per 1k words']
};
export const PERSONALITIES = Object.keys(VOICE);

/** A move must reach this many times the fifty-city average to be a personality. */
export const VOICE_FLOOR = 1.5;
/**
 * The move must also reach this many uses per 1,000 words. Lower than the
 * archetype's 9 because selling words are far rarer than theme words.
 */
export const VOICE_RATE_FLOOR = 3;

/** How often a city uses a move, per 1,000 words (its columns summed). */
export function voiceRate(city, p) {
  return (city.voiceTerms[p] ?? []).reduce((s, t) => s + t.rate, 0);
}

/** Plain-English gloss for each personality, restating what VOICE measures. */
export const VOICE_BLURB = {
  'The Headliner': 'ranks itself and quotes big numbers',
  'The Name-Dropper': 'cites outside authorities and UNESCO status',
  'The Closer': 'pushes urgency and tells you to act',
  'The Host': 'talks straight to "you"',
  'The Sensualist': 'leans on the senses and warm, charged nouns',
  'The Underdog': 'pre-empts low expectations with words like "underrated" and "more than just"',
  'The Bargain': 'frames itself on price and value',
  'The Good Citizen': 'sells sustainability and who it is for',
  'The Postcard': 'reaches for the stock travel phrases',
  'The Understated': 'leans on no particular move; nothing reaches 1.5× the average'
};

/** Very short gloss, for secondary moves where the full sentence won't fit. */
export const VOICE_SHORT = {
  'The Headliner': 'rankings, big numbers',
  'The Name-Dropper': 'outside authorities, UNESCO',
  'The Closer': 'urgency, commands',
  'The Host': 'talks straight to "you"',
  'The Sensualist': 'the senses, charged nouns',
  'The Underdog': 'pre-empts low expectations',
  'The Bargain': 'price and value',
  'The Good Citizen': 'sustainability, who it is for',
  'The Postcard': 'stock travel phrases',
  'The Understated': 'no strong move'
};

/**
 * The tagged-vocabulary columns behind each personality, keyed by the rate
 * column's stem: where its matched words are listed, where they are counted,
 * and what to call them in a sentence ("1 surprise word in 123 words").
 */
const VOICE_TERMS = {
  'Rank words': { list: 'Rank words', count: 'Rank words count', label: 'ranking words' },
  'Numeric scale': { list: 'Numeric scale', count: 'Numeric scale count', label: 'big-number claims' },
  'Authority borrowing': { list: 'Authority borrowing', count: 'Authority borrowing count', label: 'borrowed authorities' },
  'UNESCO': { list: 'UNESCO', count: 'UNESCO count', label: 'UNESCO mentions' },
  'Urgency': { list: 'Urgency', count: 'Urgency count', label: 'urgency words' },
  'Imperatives': { list: 'Imperatives', count: 'Imperatives count', label: 'commands' },
  'Second person': { list: 'Second person', count: 'Second person count', label: '“you”s' },
  'Sensory': { list: 'Sensory', count: 'Sensory count', label: 'sensory words' },
  'High sentiment noun': { list: 'High sentiment nouns', count: 'High sentiment noun count', label: 'charged nouns' },
  'Defensive qualifiers': { list: 'Defensive qualifiers', count: 'Defensive qualifiers count', label: 'defensive qualifiers' },
  'Surprise': { list: 'Surprise', count: 'Surprise count', label: 'surprise words' },
  'Price and value': { list: 'Price and value', count: 'Price and value count', label: 'price words' },
  'Sustainability': { list: 'Sustainability', count: 'Sustainability count', label: 'sustainability words' },
  'Inclusivity': { list: 'Inclusivity', count: 'Inclusivity count', label: 'inclusivity words' },
  'Cliches': { list: 'Cliches used', count: 'Cliche count', label: 'stock phrases' }
};

/**
 * A colour per personality for the boarding pass, personality cards and the
 * reader's two cities. Stationery, not an encoding (CLAUDE.md). Each keeps
 * white type at 5:1 or better and sits away from the category colours.
 */
export const VOICE_TICKET = {
  'The Headliner': '#8a3a4a',
  'The Name-Dropper': '#5d4f7d',
  'The Closer': '#a8432f',
  'The Host': '#9c5670',
  'The Sensualist': '#86406f',
  'The Underdog': '#5f6b3a',
  'The Bargain': '#2f7566',
  'The Good Citizen': '#3f7350',
  'The Postcard': '#6f6478',
  'The Understated': '#7b6a60'
};
export const TICKET_DEFAULT = VOICE_TICKET['The Understated'];

/**
 * A city's ticket colour in the globe's deck, also worn by its globe marker:
 * its hue at low saturation, darkened until white type clears 5:1. Identity
 * only, no legend. The reader's own cities wear VOICE_TICKET instead.
 */
const srgbLum = (v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
export function ticketPanel(h) {
  for (let l = 0.46; l > 0.2; l -= 0.01) {
    const c = hsl(h, 0.34, l).rgb();
    const L = 0.2126 * srgbLum(c.r) + 0.7152 * srgbLum(c.g) + 0.0722 * srgbLum(c.b);
    if (1.05 / (L + 0.05) >= 5) return c.formatHex();
  }
  return '#3d4466';
}

/**
 * The archetype's bar, matching VOICE_FLOOR: the strongest theme must reach
 * this many times the fifty-city average, or the city is The All-Rounder.
 */
export const ARCHETYPE_FLOOR = 1.5;
export const ALL_ROUNDER = 'The All-Rounder';

/** What an archetype means: the theme that city over-indexes on. */
export const ARCHETYPE_OF_THEME = {
  'Food': 'The Gourmand',
  'History': 'The Historian',
  'Art & Culture': 'The Aesthete',
  'Nature': 'The Naturalist',
  'Beach & Water': 'The Sailor',
  'Nightlife': 'The Night Owl',
  'Shopping': 'The Shopper',
  'Architecture': 'The Architect',
  'Modern & Business': 'The Executive',
  'Family': 'The Family Host'
};

/**
 * What each theme counts, in the city's own kind of words. The short form
 * labels a chart row; the long one fills its bubble. Both are drawn from
 * THEME_PATTERNS above, so a reader sees what the number is made of rather
 * than a second name for it.
 */
export const THEME_SHORT = {
  'Food': 'restaurants, cuisine, markets',
  'History': 'centuries, heritage, old town',
  'Art & Culture': 'museums, galleries, festivals',
  'Nature': 'parks, mountains, trails',
  'Beach & Water': 'beaches, coast, harbours',
  'Nightlife': 'clubs, bars, after dark',
  'Shopping': 'shops, boutiques, malls',
  'Architecture': 'towers, churches, facades',
  'Modern & Business': 'business, tech, innovation',
  'Family': 'kids, zoos, theme parks'
};

export const THEME_BLURB = {
  'Food': 'restaurants, cuisine, markets and chefs',
  'History': 'centuries, heritage, monuments and the old town',
  'Art & Culture': 'museums, galleries, theatre and festivals',
  'Nature': 'parks, mountains, rivers and trails',
  'Beach & Water': 'beaches, the coast, harbours and sailing',
  'Nightlife': 'clubs, bars, dancing and after dark',
  'Shopping': 'shops, boutiques, malls and fashion',
  'Architecture': 'architects, towers, churches and facades',
  'Modern & Business': 'business, tech, startups and finance',
  'Family': 'kids, zoos, playgrounds and theme parks'
};

/**
 * What an archetype means, in one clause: the theme its city leans on hardest
 * against the fifty-city average, and the kind of words that theme counts.
 * Built from ARCHETYPE_OF_THEME and THEME_SHORT so the personality card and
 * the theme chart never drift apart. The All-Rounder is the absence of one.
 */
export const ARCHETYPE_BLURB = {
  ...Object.fromEntries(
    Object.entries(ARCHETYPE_OF_THEME).map(([t, name]) => [
      name,
      `leans on ${t.replace('&', 'and').toLowerCase()} (${THEME_SHORT[t]}) more than the average city does`
    ])
  ),
  [ALL_ROUNDER]: 'leans on no single theme: none of the ten reaches 1.5\u00d7 the fifty-city average'
};

/**
 * The four twin definitions, which disagree on purpose (METHODOLOGY.md).
 * Two are similarities and two are distances, hence `lowerIsCloser`.
 */
export const TWIN_METHODS = [
  {
    id: 'tfidf',
    label: 'Same words',
    question: 'Which city uses the same words, weighted by how distinctive they are?',
    partnerCol: 'Sounds most like',
    scoreCol: 'Similarity to twin',
    sharedCol: 'Shared with twin',
    unit: 'cosine similarity',
    lowerIsCloser: false,
    caveat: 'Cosine on descriptive TF-IDF. The corpus maximum is 0.169, so read it as a ranking, not a percentage.'
  },
  {
    id: 'jaccard',
    label: 'Same distinctive words',
    question: 'Which city has the most of its top-50 distinctive words in common?',
    partnerCol: 'Twin (vocabulary overlap)',
    scoreCol: 'Vocabulary overlap score',
    sharedCol: 'Shared distinctive words',
    unit: 'Jaccard overlap',
    lowerIsCloser: false,
    caveat: 'Unweighted set overlap of each city’s 50 highest-TF-IDF words.'
  },
  {
    id: 'theme',
    label: 'Same themes',
    question: 'Which city talks about the same ten themes in the same proportions?',
    partnerCol: 'Twin (theme profile)',
    scoreCol: 'Theme profile distance',
    sharedCol: null,
    unit: 'sd apart',
    lowerIsCloser: true,
    caveat: 'Euclidean distance on the 10 z-scored theme rates. Lower is closer.'
  },
  {
    id: 'personality',
    label: 'Same sales pitch',
    question: 'Which city uses the same rhetorical moves to sell itself?',
    partnerCol: 'Twin (personality profile)',
    scoreCol: 'Personality profile distance',
    sharedCol: null,
    unit: 'sd apart',
    lowerIsCloser: true,
    caveat: 'Euclidean distance on the 9 z-scored personality dimensions. Lower is closer.'
  }
];

/**
 * What the globe's deck can sort by: only rates per 1,000 words. The themes,
 * the sales pitches (tagged columns summed, as the personality rule reads
 * them) and the rates inside no pitch. A pitch's own columns, and Clichés,
 * are covered by the pitch, so none is listed twice.
 */
export const RATE_OPTIONS = [
  ...THEMES.map((t) => ({
    id: `theme:${t}`,
    label: t,
    group: 'Theme',
    unit: 'mentions per 1,000 words',
    get: (c) => c.themes[t]
  })),
  ...PERSONALITIES.filter((p) => p !== 'The Understated').map((p) => ({
    id: `pitch:${p}`,
    label: p.replace(/^The /, ''),
    group: 'Sales pitch',
    unit: 'uses per 1,000 words',
    get: (c) => voiceRate(c, p)
  })),
  { id: 'superlativesPer1k', label: 'Superlatives', group: 'Other selling words', unit: 'per 1,000 words', get: (c) => c.superlativesPer1k },
  { id: 'adjectivesPer1k', label: 'Adjectives', group: 'Other selling words', unit: 'per 1,000 words', get: (c) => c.adjectivesPer1k },
  { id: 'comparisonsPer1k', label: 'Comparisons with other places', group: 'Other selling words', unit: 'per 1,000 words', get: (c) => c.comparisonsPer1k },
  { id: 'selfReferencePer1k', label: 'Names itself', group: 'Other selling words', unit: 'per 1,000 words', get: (c) => c.selfReferencePer1k }
];

/**
 * What a scatter plot may put on an axis. `Distinctiveness` (-0.76 with
 * length) and `Vocabulary richness` (-0.72) are left out; `Rare word share`
 * stands in. See CLAUDE.md.
 */
export const AXIS_OPTIONS = [
  ...THEMES.map((t) => ({
    id: `theme:${t}`,
    label: t,
    group: 'Theme emphasis',
    unit: 'mentions per 1,000 words',
    get: (c) => c.themes[t]
  })),
  {
    id: 'rareWordShare',
    label: 'Rare word share',
    group: 'Distinctiveness',
    unit: 'share of words no other city uses',
    get: (c) => c.rareWordShare
  },
  {
    id: 'themeFocus',
    label: 'Theme focus',
    group: 'Distinctiveness',
    unit: '1.0 = one-theme specialist, 0.1 = even generalist',
    get: (c) => c.themeFocus
  },
  {
    id: 'themeOverIndex',
    label: 'Theme over-index',
    group: 'Distinctiveness',
    unit: 'x above corpus average on its best theme',
    get: (c) => c.themeOverIndex
  },
  {
    id: 'superlativesPer1k',
    label: 'Superlatives',
    group: 'Sales pressure',
    unit: 'per 1,000 words',
    get: (c) => c.superlativesPer1k
  },
  {
    id: 'clichesPer1k',
    label: 'Clichés',
    group: 'Sales pressure',
    unit: 'per 1,000 words',
    get: (c) => c.clichesPer1k
  },
  {
    id: 'selfReferencePer1k',
    label: 'Self-reference',
    group: 'Sales pressure',
    unit: 'names itself, per 1,000 words',
    get: (c) => c.selfReferencePer1k
  },
  {
    id: 'personalityStrength',
    label: 'Personality strength',
    group: 'Sales pressure',
    unit: '× the fifty-city average, on its leading move',
    get: (c) => c.personalityStrength
  }
];

export const axisById = (id) => AXIS_OPTIONS.find((a) => a.id === id);

/**
 * Cities in measure order, highest first, plus each one's rank. Ties share a
 * rank so no order is invented (34 sites never mention families), and list
 * alphabetically so the CSV's order never shows.
 */
export function rankCities(cities, measure) {
  const sorted = [...cities].sort(
    (a, b) => measure.get(b) - measure.get(a) || a.city.localeCompare(b.city)
  );
  const rank = new Map();
  let current = 0;
  sorted.forEach((c, i) => {
    if (i === 0 || measure.get(c) !== measure.get(sorted[i - 1])) current = i + 1;
    rank.set(c.city, current);
  });
  return { sorted, rank };
}

/** The headline numbers for a ranking, over whichever cities are passed in. */
export function rankSummary(cities, measure) {
  if (!cities.length) return null;
  const { sorted } = rankCities(cities, measure);
  const low = measure.get(sorted[sorted.length - 1]);
  return {
    n: cities.length,
    median: median(cities, measure.get),
    leader: sorted[0],
    lowest: sorted.filter((c) => measure.get(c) === low)
  };
}

/**
 * The word pools the shared-vocabulary graph can switch between. Raw
 * extractions, so every word is one a tourism board actually wrote.
 */
export const WORD_POOLS = [
  { id: 'adjectives', label: 'Adjectives', get: (c) => c.adjectives },
  { id: 'highSentimentNouns', label: 'Charged nouns', get: (c) => c.highSentimentNouns },
  { id: 'superlatives', label: 'Superlatives', get: (c) => c.superlatives },
  { id: 'nounModifiers', label: 'Noun modifiers', get: (c) => c.nounModifiers },
  { id: 'adjectivePhrases', label: 'Adjective phrases', get: (c) => c.adjectivePhrases }
];

/**
 * Which cities use each word in a pool, keyed by the lowercased word.
 * Duplicates inside one city collapse: this counts cities, not mentions.
 */
export function wordIndex(cities, pool) {
  const index = new Map();
  for (const c of cities) {
    const seen = new Set();
    for (const raw of pool.get(c) ?? []) {
      const w = raw.trim().toLowerCase();
      if (!w || seen.has(w)) continue;
      seen.add(w);
      if (!index.has(w)) index.set(w, []);
      index.get(w).push(c.city);
    }
  }
  return index;
}

const num = (s) => {
  const v = parseFloat(s);
  return Number.isFinite(v) ? v : 0;
};
// For the on-the-ground columns, where an empty cell means "no figure" (Ghent
// has no airport) rather than zero.
const numOrNull = (s) => {
  const v = parseFloat(s);
  return Number.isFinite(v) ? v : null;
};
// Multi-value cells are joined with " | ".
const list = (s) => (s || '').split('|').map((d) => d.trim()).filter(Boolean);

/** Mean and (population) standard deviation of an array of numbers. */
function meanSd(values) {
  const mean = values.reduce((s, v) => s + v, 0) / values.length;
  const variance = values.reduce((s, v) => s + (v - mean) ** 2, 0) / values.length;
  return { mean, sd: Math.sqrt(variance) || 1 };
}

/**
 * Load and parse the master CSV, then attach the derived profiles the views
 * need. Returns { cities, themeStats, corpusThemeMean }.
 */
export async function loadCities(fetchImpl = fetch) {
  const rows = await csv(asset('city_master.csv'), { fetch: fetchImpl });

  const cities = rows.map((r) => {
    const place = COORDS[r.City];
    if (!place) throw new Error(`src/lib/coords.js has no entry for "${r.City}"`);

    const themes = {};
    THEMES.forEach((t) => (themes[t] = num(r[`theme: ${t}`])));

    const themeWords = {};
    THEMES.forEach((t) => (themeWords[t] = list(r[`${t} words`])));

    return {
      city: r.City,
      country: r.Country,
      category: r.Category, // popular | hidden; hand-assigned, see CLAUDE.md
      lat: place.lat,
      lon: place.lon,
      region: place.region,
      siteLink: r['Site link'],

      wordCount: num(r['Word count']),

      // What it talks about.
      archetype: r.Archetype,
      dominantTheme: r['Dominant theme'],
      themeOverIndex: num(r['Theme over-index']),
      themeFocus: num(r['Theme focus']),
      themes,
      themeWords,

      // How it sells.
      personality: SHOWN_AS[r.Personality] ?? r.Personality,
      personalityStrength: num(r['Personality strength']),

      // Distinctiveness. `distinctiveness` and `vocabularyRichness` are kept for
      // reference but must not go on an axis (-0.76 / -0.72 with length).
      distinctiveness: num(r.Distinctiveness),
      vocabularyRichness: num(r['Vocabulary richness']),
      rareWordShare: num(r['Rare word share']),
      signatureWord: r['Signature word'],

      // Raw word lists, for the shared-vocabulary graph.
      adjectives: list(r.Adjectives),
      adjectivePhrases: list(r['Adjective phrases']),
      superlatives: list(r.Superlatives),
      nounModifiers: list(r['Noun modifiers']),
      highSentimentNouns: list(r['High sentiment nouns']),

      fingerprintWords: list(r['Fingerprint words']),
      descriptiveFingerprint: list(r['Descriptive fingerprint']),

      clichesUsed: list(r['Cliches used']),
      clicheCount: num(r['Cliche count']),
      clichesPer1k: num(r['Cliches per 1k words']),
      superlativesPer1k: num(r['Superlatives per 1k words']),
      adjectivesPer1k: num(r['Adjectives per 1k words']),
      selfReferencePer1k: num(r['Self reference per 1k words']),
      comparisonsPer1k: num(r['Comparisons per 1k words']),

      comparisons: list(r.Comparisons),
      comparedTo: list(r['Compared to']),
      nicknameClaims: list(r['Nickname claims']),

      // The four twins, keyed by method id.
      twins: Object.fromEntries(
        TWIN_METHODS.map((m) => [
          m.id,
          {
            partner: r[m.partnerCol],
            score: num(r[m.scoreCol]),
            shared: m.sharedCol ? list(r[m.sharedCol]) : []
          }
        ])
      ),
      twinRegion: r['Twin region'],
      crossRegionTwin: r['Cross-region twin'] === 'yes',

      // Facts the site did not write, collected by scripts/collect_ground.py.
      ground: {
        population: num(r.Population),
        populationYear: r['Population year'],
        airports: list(r.Airports),
        passengers: numOrNull(r['Air passengers']),
        passengersYear: r['Air passengers year'],
        perResident: numOrNull(r['Air passengers per resident']),
        elevation: num(r['Elevation (m)']),
        high: list(r['Average high by month (°C)']).map(Number),
        low: list(r['Average low by month (°C)']).map(Number),
        counts: Object.fromEntries(GROUND_THEMES.map((g) => [g.theme, num(r[g.col])]))
      },

      description: r.Description,
      // Raw row kept so the personality z-scores below can read rate columns.
      _raw: r
    };
  });

  // --- z-scored profiles -------------------------------------------------
  // Theme rates are z-scored per dimension, or Food (corpus mean ~20/1k)
  // would swamp Family on scale alone.
  const themeStats = {};
  THEMES.forEach((t) => {
    themeStats[t] = meanSd(cities.map((c) => c.themes[t]));
  });
  const themeMean = Object.fromEntries(THEMES.map((t) => [t, themeStats[t].mean]));

  // Each personality dimension = mean of the z-scores of its source columns.
  const colStats = {};
  Object.values(VOICE).flat().forEach((col) => {
    if (!colStats[col]) colStats[col] = meanSd(cities.map((c) => num(c._raw[col])));
  });

  cities.forEach((c) => {
    // Each theme against the fifty-city average: 2 = twice as often. The
    // archetype chart and the theme comparison draw this, from zero.
    c.themeRatio = {};
    THEMES.forEach((t) => {
      c.themeRatio[t] = themeStats[t].mean ? c.themes[t] / themeStats[t].mean : 0;
    });
    // The fifty-city mean per theme: the dashed mark in the round trip's
    // comparison. One shared object.
    c.themeMean = themeMean;

    c.voice = {};
    PERSONALITIES.forEach((p) => {
      const zs = VOICE[p].map((col) => {
        const { mean, sd } = colStats[col];
        return (num(c._raw[col]) - mean) / sd;
      });
      c.voice[p] = zs.reduce((s, z) => s + z, 0) / zs.length;
    });

    // The evidence behind each dimension: per source column, the city's rate,
    // the corpus mean it is compared with, the exact count, and the words.
    c.voiceTerms = {};
    PERSONALITIES.forEach((p) => {
      c.voiceTerms[p] = VOICE[p].map((col) => {
        const stem = col.replace(/ per 1k words$/, '');
        const t = VOICE_TERMS[stem];
        return {
          stem,
          label: t.label,
          rate: num(c._raw[col]),
          avg: colStats[col].mean,
          count: num(c._raw[t.count]),
          words: list(c._raw[t.list])
        };
      });
    });

    // Each move's rate over the fifty-city average (columns summed when a move
    // has two). The personality is the highest if it reaches VOICE_FLOOR, so
    // the chart's longest bar is always the label.
    c.voiceRatio = {};
    PERSONALITIES.forEach((p) => {
      const terms = c.voiceTerms[p];
      const avg = terms.reduce((s, t) => s + t.avg, 0);
      c.voiceRatio[p] = avg ? terms.reduce((s, t) => s + t.rate, 0) / avg : 0;
    });

    delete c._raw;
  });


  // A stable hue per city, identity only (CLAUDE.md). Assigned in alphabetical
  // order so it never shifts when the deck re-sorts, stepped by the golden
  // angle so neighbours land far apart.
  [...cities]
    .sort((a, b) => a.city.localeCompare(b.city))
    .forEach((c, i) => {
      c.hue = (i * 137.508) % 360;
    });

  const corpusThemeMean = {};
  THEMES.forEach((t) => (corpusThemeMean[t] = themeStats[t].mean));

  return { cities, themeStats, corpusThemeMean };
}

/**
 * Country polygons for the globe, as GeoJSON, so each country can take a
 * basemap tint. The tints are not an encoding (CLAUDE.md).
 */
export async function loadCountries(fetchImpl = fetch) {
  const topo = await json(asset('countries-110m.json'), { fetch: fetchImpl });
  const fc = feature(topo, topo.objects.countries);
  // Antarctica's ring does not close around the pole, so the orthographic clip
  // smears it along the limb. No city is there, so it is dropped.
  fc.features = fc.features.filter((f) => f.id !== '010');
  return fc;
}

// --- pairwise measures, for any two cities the user picks ----------------

/**
 * Every ordered pair's rank on the four twin measures, from the pipeline's
 * `pair_ranks.csv`: where `other` falls among `city`'s 49 matches, 1 = the
 * closest. Each city's rank-1 row is its twin column in city_master.csv, so the
 * two never disagree. Ties share the better rank. Keyed `"city|other"`.
 */
export async function loadPairRanks(fetchImpl = fetch) {
  const rows = await csv(asset('pair_ranks.csv'), { fetch: fetchImpl });
  const byPair = new Map();
  for (const r of rows) {
    byPair.set(`${r.City}|${r.Other}`, Object.fromEntries(TWIN_METHODS.map((m) => [m.id, +r[m.label]])));
  }
  return byPair;
}

// --- on the ground -----------------------------------------------------------

/**
 * One physical counterpart per theme that has an honest one, counted in the
 * same circle round every centre (10 km "in town", 50 km "a day trip"), so a
 * count is already a density. Architecture has no counterpart that is mapped
 * consistently and is left out. Counts come from Overture Maps places and
 * Wikidata, whose coverage varies by country, so they support a rank among the fifty,
 * not an exact comparison. See data/METHODOLOGY.md, "On the ground".
 */
export const GROUND_THEMES = [
  { theme: 'Food', col: 'Restaurants and cafes within 10 km', what: 'restaurants and cafés', one: 'restaurant or café', within: 10 },
  { theme: 'History', col: 'UNESCO World Heritage Sites within 50 km', what: 'World Heritage Sites', one: 'World Heritage Site', within: 50 },
  { theme: 'Art & Culture', col: 'Museums, galleries and theatres within 10 km', what: 'museums, galleries and theatres', one: 'museum, gallery or theatre', within: 10 },
  { theme: 'Nature', col: 'Parks, peaks, lakes and trails within 50 km', what: 'parks, peaks, lakes and trails', one: 'park, peak, lake or trail', within: 50 },
  { theme: 'Beach & Water', col: 'Beaches within 50 km', what: 'beaches', one: 'beach', within: 50 },
  { theme: 'Nightlife', col: 'Bars and clubs within 10 km', what: 'bars, pubs and clubs', one: 'bar, pub or club', within: 10 },
  { theme: 'Shopping', col: 'Shops within 10 km', what: 'shops', one: 'shop', within: 10 },
  { theme: 'Modern & Business', col: 'Buildings 150 m+ within 10 km', what: 'buildings 150 m or taller', one: 'building 150 m or taller', within: 10 },
  { theme: 'Family', col: 'Zoos, aquariums and amusement parks within 50 km', what: 'zoos, aquariums and amusement parks', one: 'zoo, aquarium or amusement park', within: 50 }
];

/** Every ticket leaves from here. Boston Logan, so a distance is airport to centre. */
export const BOSTON = { city: 'Boston', country: 'United States', lat: 42.3656, lon: -71.0096 };

/**
 * Hours in the air for a great-circle distance: half an hour of taxi, climb
 * and descent, then cruise at 850 km/h. A rough figure, printed as "about",
 * since a real route is rarely the great circle and many need a connection.
 */
export const flightHours = (km) => 0.5 + km / 850;

export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const toF = (c) => (c * 9) / 5 + 32;
export const toFeet = (m) => m * 3.28084;

/**
 * Rank every city on any number, highest first, the way rankCities does:
 * ties share the better rank, so 20 cities with no beach are all "#31", and
 * `at` is the tied group's average position, for plotting. Cities without a
 * figure (null) get neither and are left off.
 */
export function rankBy(cities, get) {
  const have = cities.filter((c) => get(c) != null);
  const sorted = [...have].sort((a, b) => get(b) - get(a) || a.city.localeCompare(b.city));
  const rank = new Map();
  const at = new Map();
  let i = 0;
  while (i < sorted.length) {
    let j = i;
    while (j + 1 < sorted.length && get(sorted[j + 1]) === get(sorted[i])) j++;
    for (let k = i; k <= j; k++) {
      rank.set(sorted[k].city, i + 1);
      at.set(sorted[k].city, (i + j) / 2 + 1);
    }
    i = j + 1;
  }
  return { rank, at, n: sorted.length };
}

/**
 * What Rank the 50 sorts by: the nine counts, then four facts about the place
 * itself. Each is labelled by what is counted, never by the theme it stands
 * beside, since a zoo count says nothing about how good a city is for a
 * family. `log` spaces the axis in tenfold steps: the counts run from tens to
 * tens of thousands, and on a straight axis forty cities would pile up at
 * the left. `say` is the sentence a held city gets.
 */
const roundUS = (n) => Math.round(n).toLocaleString('en-US');
export const GROUND_MEASURES = [
  ...GROUND_THEMES.map((g) => ({
    id: `count:${g.theme}`,
    group: g.within === 10 ? 'In town (10 km)' : 'A day trip (50 km)',
    label: {
      'Food': 'Restaurants & cafés', 'History': 'World Heritage Sites', 'Art & Culture': 'Museums & theatres',
      'Nature': 'Parks, peaks & trails', 'Beach & Water': 'Beaches', 'Nightlife': 'Bars & clubs',
      'Shopping': 'Shops', 'Modern & Business': 'Towers 150 m+', 'Family': 'Zoos & theme parks'
    }[g.theme],
    unit: `${g.what} within ${g.within} km`,
    theme: g.theme,
    log: g.theme !== 'History',
    get: (c) => c.ground.counts[g.theme],
    fmt: roundUS,
    say: (c) => {
      const n = c.ground.counts[g.theme];
      return `${c.city} has ${n === 0 ? 'no' : roundUS(n)} ${n === 1 ? g.one : g.what} within ${g.within} km`;
    }
  })),
  {
    id: 'people', group: 'The place', label: 'People', unit: 'residents', log: true,
    get: (c) => c.ground.population,
    fmt: (n) => (n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : `${Math.round(n / 1e3)}k`),
    say: (c) => `${c.city} has about ${c.ground.population >= 1e6 ? `${(c.ground.population / 1e6).toFixed(1)} million` : `${roundUS(c.ground.population / 1e3)},000`} residents`
  },
  {
    id: 'busy', group: 'The place', label: 'Flyers per resident', unit: 'air passengers a year per resident',
    get: (c) => c.ground.perResident,
    fmt: (n) => (n < 10 ? n.toFixed(1) : roundUS(n)),
    say: (c) => `${c.city}’s airports see ${c.ground.perResident < 10 ? c.ground.perResident.toFixed(1) : roundUS(c.ground.perResident)} passengers a year for every resident`
  },
  {
    id: 'altitude', group: 'The place', label: 'Altitude', unit: 'metres above sea level',
    get: (c) => c.ground.elevation,
    fmt: roundUS,
    say: (c) => `${c.city} sits ${roundUS(c.ground.elevation)} m above the sea`
  },
  {
    id: 'warmth', group: 'The place', label: `${MONTHS[new Date().getMonth()]} highs`, unit: 'average high, °C, 1991–2020',
    get: (c) => c.ground.high[new Date().getMonth()],
    fmt: (n) => `${Math.round(n)}°`,
    say: (c) => `${c.city} usually reaches ${Math.round(c.ground.high[new Date().getMonth()])}°C in ${new Date().toLocaleString('en-US', { month: 'long' })}`
  }
];

/**
 * The scale a ground measure is drawn on, shared by Rank the 50's strip and its
 * bars so a dot and its bar agree. A `log` measure is spaced in tenfold steps
 * from the power of ten below its smallest value; one that reaches zero uses a
 * symmetric log, so zero still has a place at the left edge. Returns the scale
 * and its ticks.
 */
export function measureScale(measure, values, range) {
  const hi = Math.max(1e-9, ...values);
  const lo = Math.min(...values);
  if (measure.log) {
    const floor = lo > 0 ? 10 ** Math.floor(Math.log10(lo)) : 0;
    const scale = floor ? scaleLog().domain([floor, hi]).range(range) : scaleSymlog().domain([0, hi]).range(range);
    const ticks = floor ? [] : [0];
    for (let t = floor || 1; t <= hi; t *= 10) ticks.push(t);
    return { scale, ticks };
  }
  const scale = scaleLinear().domain([Math.min(0, lo), hi]).range(range).nice();
  return { scale, ticks: scale.ticks(8) };
}

/** Great-circle distance in km. */
export function greatCircleKm(a, b) {
  const R = 6371;
  const rad = (d) => (d * Math.PI) / 180;
  const dLat = rad(b.lat - a.lat);
  const dLon = rad(b.lon - a.lon);
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

/** Words both cities use distinctively (intersection of descriptive fingerprints). */
export function sharedDescriptiveWords(a, b) {
  const other = new Set(b.descriptiveFingerprint);
  return a.descriptiveFingerprint.filter((w) => other.has(w));
}

// --- the boarding-pass frame --------------------------------------------

/**
 * When the descriptions were read. Not in the CSV; stated in the UI because a
 * tourism site can rewrite itself any week. Update on a re-scrape.
 */
export const SCRAPED = 'September 2026';

/**
 * Real IATA codes for the ticket (not in the CSV); a made-up code reads as a
 * bug. Cities without an airport take the one you would land at: Mecca →
 * Jeddah, The Hague → Rotterdam The Hague, Ghent → Brussels, Tasmania → Hobart.
 */
export const IATA = {
  'Bangkok': 'BKK', 'Athens': 'ATH', 'London': 'LHR', 'Istanbul': 'IST',
  'Dubai': 'DXB', 'Mecca': 'JED', 'Sydney': 'SYD', 'Tokyo': 'HND',
  'Rome': 'FCO', 'Barcelona': 'BCN', 'Paris': 'CDG', 'Los Angeles': 'LAX',
  'Berlin': 'BER', 'Singapore': 'SIN', 'Seoul': 'ICN', 'Prague': 'PRG',
  'New York City': 'JFK', 'Vienna': 'VIE', 'Marrakech': 'RAK', 'Bali': 'DPS',
  'Zurich': 'ZRH', 'Taipei': 'TPE', 'Lisbon': 'LIS', 'Reykjavík': 'KEF',
  'Cusco': 'CUZ', 'Bucharest': 'OTP', 'Chicago': 'ORD', 'Warsaw': 'WAW',
  'Zagreb': 'ZAG', 'Vilnius': 'VNO', 'The Hague': 'RTM', 'Almaty': 'ALA',
  'Helsinki': 'HEL', 'Bologna': 'BLQ', 'Hamburg': 'HAM', 'Sao Paulo': 'GRU',
  'Belgrade': 'BEG', 'Bogota': 'BOG', 'Ohrid': 'OHD', 'Marseille': 'MRS',
  'Ottawa': 'YOW', 'Malmö': 'MMX', 'Penang': 'PEN', 'Tasmania': 'HBA',
  'Mendoza': 'MDZ', 'Tbilisi': 'TBS', 'Ghent': 'BRU', 'Yerevan': 'EVN',
  'Brno': 'BRQ', 'Luxembourg City': 'LUX'
};

/**
 * Every describing word a city wrote (adjectives, charged nouns,
 * superlatives), shaped like WORD_POOLS for `wordIndex`. Raw extractions,
 * unlike our theme and personality labels.
 */
export const DESCRIBING_POOL = {
  id: 'describing',
  label: 'Describing words',
  get: (c) => [...c.adjectives, ...c.highSentimentNouns, ...c.superlatives]
};

/**
 * A city's describing words, ranked by how many of the fifty use each. Words
 * only it uses are dropped, since the view is about overlap. `index` is
 * `wordIndex(cities, DESCRIBING_POOL)`, built once.
 */
export function commonWords(city, index, n = 14) {
  const seen = new Set();
  const out = [];
  for (const raw of DESCRIBING_POOL.get(city)) {
    const word = raw.trim().toLowerCase();
    if (!word || seen.has(word)) continue;
    seen.add(word);
    const users = index.get(word) ?? [];
    if (users.length < 2) continue;
    out.push({ word, cities: users.length });
  }
  return out
    .sort((a, b) => b.cities - a.cities || a.word.localeCompare(b.word))
    .slice(0, n);
}

/**
 * Describing words two cities both use, rarest across the fifty first: a word
 * only a few cities use says more about a pair than "cultural" does. `index`
 * comes from `wordIndex(cities, DESCRIBING_POOL)`.
 */
export function sharedWords(a, b, index, n = 14) {
  const normal = (c) => new Set(DESCRIBING_POOL.get(c).map((w) => w.trim().toLowerCase()).filter(Boolean));
  const theirs = normal(b);
  return [...normal(a)]
    .filter((w) => theirs.has(w))
    .map((word) => ({ word, cities: (index.get(word) ?? []).length }))
    .sort((x, y) => x.cities - y.cities || x.word.localeCompare(y.word))
    .slice(0, n);
}

/**
 * Words as the descriptions write them: letters, digits and both apostrophes.
 * The sites use the curly one; without it "isn’t" splits into a bare "isn".
 */
const TOKENS = /[a-z0-9\u00e0-\u00ff'\u2019]+/g;

function tokenCounts(text) {
  const counts = new Map();
  for (const t of text.match(TOKENS) ?? []) counts.set(t, (counts.get(t) ?? 0) + 1);
  return counts;
}

/** Occurrences of a multi-word entry like "most popular", which is no token. */
function phraseCount(text, phrase) {
  let n = 0;
  let i = text.indexOf(phrase);
  while (i !== -1) {
    n += 1;
    i = text.indexOf(phrase, i + phrase.length);
  }
  return n;
}

/**
 * Raw counts of each word: `total` across all fifty descriptions, `per` within
 * each city's own, keyed by city. Raw, so long sites (lengths differ ~17x)
 * contribute more; the UI says so where it shows these.
 */
export function mentionIndex(cities) {
  const total = new Map();
  const per = new Map();
  const texts = new Map();
  const phrases = new Set();

  for (const c of cities) {
    const text = (c.description ?? '').toLowerCase();
    texts.set(c.city, text);
    const counts = tokenCounts(text);
    per.set(c.city, counts);
    for (const [w, n] of counts) total.set(w, (total.get(w) ?? 0) + n);
    for (const raw of DESCRIBING_POOL.get(c)) {
      const w = raw.trim().toLowerCase();
      if (w.includes(' ')) phrases.add(w);
    }
  }

  for (const phrase of phrases) {
    for (const c of cities) {
      const n = phraseCount(texts.get(c.city) ?? '', phrase);
      if (!n) continue;
      per.get(c.city).set(phrase, n);
      total.set(phrase, (total.get(phrase) ?? 0) + n);
    }
  }

  return { total, per };
}

/**
 * Every describing word more than one city uses, ranked by times used across
 * all fifty. Each row also carries `cities`, which the sky frame sizes by.
 */
export function corpusWords(index, mentions, n = 0) {
  const out = [];
  for (const [word, users] of index) {
    if (users.length < 2) continue;
    out.push({ word, cities: users.length, mentions: mentions.get(word) ?? 0 });
  }
  out.sort(
    (a, b) => b.mentions - a.mentions || b.cities - a.cities || a.word.localeCompare(b.word)
  );
  return n > 0 ? out.slice(0, n) : out;
}

/**
 * One city's share of the corpus list, ranked by `own`: how often THIS city
 * writes the word. That scale is far smaller than the corpus count, so the
 * card showing `own` gets its own axis.
 */
export function cityWords(city, corpus, counts, index = null) {
  const mine = new Set(
    DESCRIBING_POOL.get(city).map((w) => w.trim().toLowerCase())
  );
  const rows = corpus
    .filter((w) => mine.has(w.word))
    .map((w) => ({ ...w, own: counts?.get(w.word) ?? 0 }));
  // Words no other site writes go on the board too, marked `only`, so it shows
  // the city's most-written words; the all-fifty board cannot list them.
  if (index) {
    for (const word of mine) {
      const users = index.get(word);
      if (users?.length !== 1 || users[0] !== city.city) continue;
      const own = counts?.get(word) ?? 0;
      if (own > 0) rows.push({ word, cities: 1, mentions: own, own, only: true });
    }
  }

  return rows.sort(
    (a, b) => b.own - a.own || b.mentions - a.mentions || a.word.localeCompare(b.word)
  );
}

// --- the word cloud: what is left once the shared words are gone ---------

/**
 * Function words only, kept short on purpose: words that carry a choice
 * ("best", "hidden", "must") stay in the cloud.
 */
const STOPWORDS = new Set(
  `a an the and or but if then than that this these those with without within
   from into onto to of in on at by for as is are was were be been being am
   do does did doing have has had having will would shall should can could
   may might must not no nor so such own same other another more some any
   each every all both few much very too just only now here there when where
   why how what which who whom whose it its they them their theirs you your
   yours we us our ours i me my mine he him his she her hers up down out off
   over under again further once about above below between through during
   before after while because until against among around along across behind
   beyond near also however though thus hence via per etc
   isn't aren't wasn't weren't don't doesn't didn't won't wouldn't
   can't couldn't shouldn't it's that's there's here's what's who's
   you're you'll you've we're we'll we've they're they'll they've
   i'm i've let's`
    .split(/\s+/)
    .flatMap((w) => (w.includes("'") ? [w, w.replace(/'/g, '\u2019')] : [w]))
);

/**
 * The four tagged vocabulary columns as word types a reader can filter by. A
 * word can carry several tags ("grand" is adjective and noun modifier).
 * `other` is everything untagged: place names, landmarks and plain nouns,
 * the words a city is likeliest to own outright.
 */
export const WORD_TYPES = [
  {
    id: 'adjective',
    label: 'Adjectives',
    eg: 'cultural, historic, vibrant',
    col: 'adjectives'
  },
  {
    id: 'modifier',
    // A noun doing an adjective's job, like "tourist" in "tourist attractions".
    label: 'Nouns used as adjectives',
    eg: 'tourist attractions, wine region',
    col: 'nounModifiers'
  },
  {
    id: 'noun',
    label: 'Nouns with a feeling in them',
    eg: 'charm, gem, magic, heart',
    col: 'highSentimentNouns'
  },
  {
    id: 'superlative',
    label: 'Superlatives',
    eg: 'best, largest, most famous',
    col: 'superlatives'
  },
  {
    id: 'other',
    label: 'Everything else',
    eg: 'place names, landmarks, plain nouns',
    col: null
  }
];

/**
 * Everything the cloud needs, built once over all fifty descriptions.
 *
 *   `perCity`  city -> Map(word -> times that city writes it)
 *   `docFreq`  word -> how many of the fifty descriptions contain it
 *   `typesOf`  word -> Set of WORD_TYPES ids
 *   `scores`   city -> { unique, total, share, rank, lengthRank }
 *
 * The pool drops stopwords, numbers, words under three letters and the city's
 * own name and country (a header, not a distinctive word). Tags are assigned
 * corpus-wide, so a word has the same type in every city's cloud.
 */
export function descriptionIndex(cities) {
  const typesOf = new Map();
  for (const c of cities) {
    for (const { id, col } of WORD_TYPES) {
      if (!col) continue;
      for (const raw of c[col] ?? []) {
        const w = raw.trim().toLowerCase();
        if (!w) continue;
        if (!typesOf.has(w)) typesOf.set(w, new Set());
        typesOf.get(w).add(id);
      }
    }
  }

  const perCity = new Map();
  const docFreq = new Map();

  for (const c of cities) {
    const own = new Set(`${c.city} ${c.country}`.toLowerCase().match(TOKENS) ?? []);
    const counts = new Map();
    for (const t of (c.description ?? '').toLowerCase().match(TOKENS) ?? []) {
      // "reykjavík’s" is the same header as "reykjavík", so the possessive
      // goes with the name it is built from.
      const stem = t.replace(/['’]s$/, '');
      if (t.length < 3 || STOPWORDS.has(t) || own.has(t) || own.has(stem)) continue;
      if (/^[0-9'’]+$/.test(t)) continue;
      counts.set(t, (counts.get(t) ?? 0) + 1);
    }
    perCity.set(c.city, counts);
    for (const w of counts.keys()) docFreq.set(w, (docFreq.get(w) ?? 0) + 1);
  }

  // Uniqueness: the share of a city's distinct words no other city writes. Not
  // the cosine similarity, which has no percentage reading. Same pool as the
  // cloud, so "no other cities" lights exactly these words.
  const scores = new Map();
  for (const c of cities) {
    const counts = perCity.get(c.city);
    const total = counts.size;
    let unique = 0;
    for (const w of counts.keys()) if (docFreq.get(w) === 1) unique += 1;
    scores.set(c.city, {
      unique,
      total,
      share: total ? unique / total : 0,
      rank: 0,
      lengthRank: 0
    });
  }
  [...scores.entries()]
    .sort((a, b) => b[1].share - a[1].share)
    .forEach(([, s], i) => (s.rank = i + 1));

  // Length rank, longest first. The share above climbs with length, so the
  // two numbers are only honest side by side.
  [...cities]
    .sort((a, b) => (b.wordCount ?? 0) - (a.wordCount ?? 0))
    .forEach((c, i) => (scores.get(c.city).lengthRank = i + 1));

  return { perCity, docFreq, typesOf, scores };
}

/**
 * Every word one city writes, in a fixed scattered order. Filters only light
 * and dim words, so each must stay put; order and size ramp are set once over
 * the whole field. Order is a hash of the word so big and small words mix.
 */
export function cloudField(city, idx) {
  if (!city) return [];
  const counts = idx.perCity.get(city.city) ?? new Map();
  const out = [];
  for (const [word, count] of counts) {
    const tags = idx.typesOf.get(word);
    out.push({
      word,
      count,
      others: (idx.docFreq.get(word) ?? 1) - 1,
      types: tags && tags.size ? [...tags] : ['other'],
      // Deterministic per word, so the scatter holds across filters and
      // reloads, and a word two cities share sits in the same relative place.
      seed: hash01(word)
    });
  }
  return out.sort((a, b) => a.seed - b.seed);
}

/** A stable 0..1 from a string. FNV-1a, which is small and spreads well. */
function hash01(str) {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return ((h >>> 0) % 100000) / 100000;
}

/**
 * Which words in the field are still lit. `maxOthers` keeps words at most
 * that many OTHER cities write (0 = only this city, 49 = all). `types` is the
 * set of WORD_TYPES ids to keep. Nothing is removed: this section highlights.
 */
export function litWords(field, { maxOthers = 2, types } = {}) {
  const lit = new Set();
  for (const w of field) {
    if (w.others > maxOthers) continue;
    if (types && !w.types.some((t) => types.has(t))) continue;
    lit.add(w.word);
  }
  return lit;
}

/**
 * Pitch against place, theme by theme: where a city ranks among the fifty for
 * talking about a theme, and where it ranks for how much that theme stands out
 * among the things on the ground round it. The ground side is a profile, the
 * way the talk side is: each count on a log scale, z-scored across the fifty,
 * less the city's own mean over the nine. So a big city does not win every row
 * by being big, one huge count (Tokyo's restaurants) does not flatten the rest
 * as it would in a share, and a country whose open map is thin is thin across
 * the board. Rank against rank, because the counts support nothing finer.
 * A theme the site never names, or a place with none of a thing, has no rank:
 * half the fifty can tie at zero, and that tie is not a standing.
 * `gap` > 0 means the ground ranks better than the talk (an undersell).
 */
export function pitchVsPlace(cities, city) {
  const logs = (c) => GROUND_THEMES.map((g) => Math.log1p(c.ground.counts[g.theme] ?? 0));
  const all = cities.map(logs);
  const mean = GROUND_THEMES.map((_, t) => all.reduce((s, l) => s + l[t], 0) / all.length);
  const sd = GROUND_THEMES.map((_, t) => Math.sqrt(all.reduce((s, l) => s + (l[t] - mean[t]) ** 2, 0) / all.length) || 1);
  const profile = new Map(
    cities.map((c, i) => {
      const z = all[i].map((l, t) => (l - mean[t]) / sd[t]);
      const own = z.reduce((s, v) => s + v, 0) / z.length;
      return [c.city, z.map((v) => v - own)];
    })
  );
  return GROUND_THEMES.map((g, t) => {
    const talk = axisById(`theme:${g.theme}`);
    const rate = talk.get(city);
    const count = city.ground.counts[g.theme];
    const talkRank = rate > 0 ? rankBy(cities, talk.get).rank.get(city.city) : null;
    const placeRank = count > 0 ? rankBy(cities, (c) => profile.get(c.city)?.[t]).rank.get(city.city) : null;
    const place = GROUND_MEASURES.find((m) => m.id === `count:${g.theme}`).label;
    return { ...g, place, rate, count, talkRank, placeRank, gap: (talkRank ?? 51) - (placeRank ?? 51) };
  });
}

/**
 * Three quirks for the postcards: the word the site leans on that few others
 * use, with the sentence it sits in; the words no other site writes; and the
 * fact on the ground where the city is most extreme among the fifty.
 */
export function quirksOf(cities, city, ranked = []) {
  const ws = (w) => new RegExp(`(^|[^\\p{L}])${w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}($|[^\\p{L}])`, 'iu');
  const only = ranked.filter((w) => w.only).map((w) => w.word);

  // The pipeline's signature word, or failing that its most-written word no
  // other site uses.
  const word = city.signatureWord || only[0] || '';
  let signature = null;
  if (word) {
    const re = ws(word);
    const text = city.description ?? '';
    const sentence = text.split(/(?<=[.!?])\s+/).find((s) => re.test(s)) ?? '';
    const times = (text.match(new RegExp(ws(word).source, 'giu')) ?? []).length;
    const others = cities.filter((c) => c.city !== city.city && re.test(c.description ?? '')).length;
    signature = { word, sentence: sentence.length > 220 ? `${sentence.slice(0, 217).trimEnd()}…` : sentence, times, others };
  }

  const rare = rankBy(cities, (c) => c.rareWordShare);
  const alone = { share: city.rareWordShare, rank: rare.rank.get(city.city), n: rare.n, words: only.slice(0, 5) };

  // The measure where the city sits nearest either end of the fifty.
  let extreme = null;
  for (const m of GROUND_MEASURES) {
    if (m.get(city) == null) continue;
    const { rank, n } = rankBy(cities, m.get);
    const r = rank.get(city.city);
    const top = r <= n + 1 - r;
    const score = top ? r : n + 1 - r + 0.5;
    if (!extreme || score < extreme.score) extreme = { m, rank: r, n, top, score };
  }
  return { signature, alone, extreme };
}

/**
 * Ground twins: for one city, the closest of the other 49 on things a
 * traveller can feel, none of them from the sites. Each is its own measure and
 * they are meant to disagree, like the four twins on the words.
 *
 *   place    the nine place counts as a profile: log counts, z-scored across
 *            the fifty, Euclidean. Lower is closer.
 *   weather  the twelve monthly highs and lows, mean gap in °C.
 *   size     residents, on a log scale (a city twice the size is as far away
 *            as one half the size).
 *   themes   the two counts where the city ranks highest among the fifty,
 *            each with its nearest city on a log scale. Zero counts sit out:
 *            two cities with no beach are not beach twins.
 *
 * Each twin carries both cities' values so a card can draw the pair.
 */
export function groundTwins(cities, city) {
  const others = cities.filter((c) => c.city !== city.city);
  const nearest = (dist) => {
    let best = null;
    for (const c of others) {
      const d = dist(c);
      if (d != null && Number.isFinite(d) && (!best || d < best.d)) best = { c, d };
    }
    return best;
  };

  const logs = (c) => GROUND_THEMES.map((g) => Math.log1p(c.ground.counts[g.theme] ?? 0));
  const all = cities.map(logs);
  const mean = GROUND_THEMES.map((_, t) => all.reduce((s, l) => s + l[t], 0) / all.length);
  const sd = GROUND_THEMES.map((_, t) => Math.sqrt(all.reduce((s, l) => s + (l[t] - mean[t]) ** 2, 0) / all.length) || 1);
  const z = (c) => logs(c).map((l, t) => (l - mean[t]) / sd[t]);
  const mine = z(city);
  const placeBest = nearest((c) => Math.hypot(...z(c).map((v, t) => v - mine[t])));
  const place = placeBest && {
    twin: placeBest.c,
    rows: GROUND_THEMES.map((g) => ({ theme: g.theme, label: GROUND_MEASURES.find((m) => m.id === `count:${g.theme}`).label, a: city.ground.counts[g.theme], b: placeBest.c.ground.counts[g.theme] }))
  };

  const months = (c) => (c.ground.high.length === 12 && c.ground.low.length === 12 ? [...c.ground.high, ...c.ground.low] : null);
  const myMonths = months(city);
  const weatherBest = myMonths && nearest((c) => {
    const m = months(c);
    return m ? m.reduce((s, v, i) => s + Math.abs(v - myMonths[i]), 0) / m.length : null;
  });
  const weather = weatherBest && { twin: weatherBest.c, gap: weatherBest.d };

  const sizeBest = city.ground.population
    ? nearest((c) => (c.ground.population ? Math.abs(Math.log(c.ground.population / city.ground.population)) : null))
    : null;
  const size = sizeBest && { twin: sizeBest.c, a: city.ground.population, b: sizeBest.c.ground.population };

  const themes = GROUND_THEMES
    .filter((g) => city.ground.counts[g.theme] > 0)
    .map((g) => ({ g, rank: rankBy(cities, (c) => c.ground.counts[g.theme]).rank.get(city.city) }))
    .sort((x, y) => x.rank - y.rank)
    .slice(0, 2)
    .map(({ g, rank }) => {
      const a = city.ground.counts[g.theme];
      const best = nearest((c) => (c.ground.counts[g.theme] > 0 ? Math.abs(Math.log(c.ground.counts[g.theme] / a)) : null));
      return best && { ...g, rank, twin: best.c, a, b: best.c.ground.counts[g.theme] };
    })
    .filter(Boolean);

  return { place, weather, size, themes };
}
