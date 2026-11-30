// Loading and derivation for city_master.csv. Components never load anything
// themselves — they take plain objects through props.
//
// Everything here follows data/METHODOLOGY.md. Where we recompute something the
// pipeline already computed (theme-profile and personality-profile distance),
// we use the same definition so our numbers and its `Twin (...)` columns agree.
import { csv, json } from 'd3-fetch';
import { feature } from 'topojson-client';
import { median } from 'd3-array';
import { scaleLinear, scaleLog, scaleSymlog } from 'd3-scale';
import { base } from '$app/paths';
import { COORDS } from './coords.js';

// Static files sit next to the app, not at the domain root. A leading-slash
// path only works when the site is served from "/", so it breaks the moment
// the build is hosted under a sub-path. `base` is '' locally and the app's
// own prefix when hosted.
const asset = (file) => `${base}/${file}`;

/** The ten theme lexicons, in the order the pipeline lists them. */
export const THEMES = [
  'Food', 'History', 'Art & Culture', 'Nature', 'Beach & Water',
  'Nightlife', 'Shopping', 'Architecture', 'Modern & Business', 'Family'
];

/**
 * The ten theme lexicons, verbatim from the pipeline (THEMES in
 * 3-story-analysis/story.py, also listed in vocabulary.csv), written as Python
 * patterns. Every one starts at a word boundary, so "eat" no longer matches
 * inside "great"; five carry an exclusion (operations, trailer, techniques,
 * designated, Canaletto). Joined in this order and matched case-insensitive,
 * they reproduce every `<Theme> count` in the CSV. Change a pattern here only
 * together with the pipeline.
 */
export const THEME_PATTERNS = {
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
 * Where in its own description a city mentions each theme.
 *
 * For every theme, one entry per match: `at` is the match's position in the
 * text from 0 (first character) to 1 (last), `word` the whole word the match
 * sits in, and `context` the words around it split as `{ pre, hit, post }` so
 * a tooltip can set the matched word apart. A pattern is a
 * stem ("histor") or can land mid-word ("eat" in "great"), so `word` widens
 * the match to its word: the reader sees "history", and sees "great" counted
 * as food if that is what the lexicon did. Positions are relative to the
 * city's own description, so a long site and a short one both run 0 to 1.
 */
/**
 * A theme's patterns as one JavaScript regex.
 *
 * Python's `\b` knows accented letters and JavaScript's does not, so a
 * boundary at either end of a pattern becomes an explicit look-around on
 * letters, marks, digits and underscore. Without it "é" would count as a word
 * edge here and the two languages would disagree on words like "caféeat".
 */
const WORD = '[\\p{L}\\p{M}\\p{N}_]';
export function themeRegex(theme) {
  const parts = THEME_PATTERNS[theme].map((p) =>
    `(?:${p.replace(/^\\b/, `(?<!${WORD})`).replace(/\\b$/, `(?!${WORD})`)})`
  );
  return new RegExp(parts.join('|'), 'giu');
}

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
      // Widen to the whole word here too, so the bold in the tooltip is the word.
      const start = text.lastIndexOf(word, m.index + m[0].length - 1);
      const from = start >= 0 && start <= m.index ? start : m.index;
      return { at: m.index / len, word, context: around(from, from + word.length) };
    });
  }
  return out;
}

/**
 * Up to `n` passages from a city's description showing one personality at
 * work. Each distinct matched phrase is found again in the text and widened to
 * whole words and numbers ("000 years" reads "3,000 years"), then given about
 * ten words either side. Passages that overlap are merged into one, so two
 * phrases from the same sentence are quoted once with both set bold. Each
 * passage is a list of `{ text, hit }` parts.
 */
export function voiceQuotes(city, personality, n = 3) {
  const text = city.description ?? '';
  const lower = text.toLowerCase();
  const tidy = (t) => t.replace(/\s+/g, ' ');
  const inWord = (ch) => /[\p{L}\p{N}]/u.test(ch ?? '');
  const PAD = 70;

  // Every distinct phrase, located and widened.
  const hits = [];
  const seen = new Set();
  for (const term of city.voiceTerms?.[personality] ?? []) {
    for (const w of term.words) {
      const key = w.toLowerCase();
      if (seen.has(key)) continue;
      seen.add(key);
      let at = lower.indexOf(key);
      if (at < 0) continue;
      let end = at + w.length;
      while (at > 0 && (inWord(text[at - 1]) || (/[,.]/.test(text[at - 1]) && /\d/.test(text[at - 2] ?? '')))) at--;
      while (end < text.length && inWord(text[end])) end++;
      if (!hits.some((h) => at < h.end && end > h.at)) hits.push({ at, end });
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
export const VOICE = {
  'The Braggart':       ['Rank words per 1k words', 'Numeric scale per 1k words'],
  'The Name-Dropper':   ['Authority borrowing per 1k words', 'UNESCO per 1k words'],
  'The Closer':         ['Urgency per 1k words', 'Imperatives per 1k words'],
  'The Host':           ['Second person per 1k words'],
  'The Sensualist':     ['Sensory per 1k words', 'High sentiment noun per 1k words'],
  'The Underdog':       ['Defensive qualifiers per 1k words', 'Surprise per 1k words'],
  'The Bargain':        ['Price and value per 1k words'],
  'The Good Citizen':   ['Sustainability per 1k words', 'Inclusivity per 1k words'],
  'The Cliche Machine': ['Cliches per 1k words']
};
export const PERSONALITIES = Object.keys(VOICE);

/**
 * Plain-English gloss for each personality, so the labels mean something on
 * screen. These restate what the pipeline actually measured — see the VOICE
 * map above and data/METHODOLOGY.md.
 */
export const VOICE_BLURB = {
  'The Braggart': 'ranks itself and quotes big numbers',
  'The Name-Dropper': 'cites outside authorities and UNESCO status',
  'The Closer': 'pushes urgency and tells you to act',
  'The Host': 'talks straight to "you"',
  'The Sensualist': 'leans on the senses and warm, charged nouns',
  'The Underdog': 'pre-empts low expectations — "underrated", "more than just"',
  'The Bargain': 'frames itself on price and value',
  'The Good Citizen': 'sells sustainability and who it is for',
  'The Cliche Machine': 'reaches for the stock travel phrases',
  'The Understated': 'leans on no particular move — nothing clears 0.5 sd'
};

/**
 * Very short gloss, for the secondary moves listed under each city where
 * there is no room for the full sentence.
 */
export const VOICE_SHORT = {
  'The Braggart': 'rankings, big numbers',
  'The Name-Dropper': 'outside authorities, UNESCO',
  'The Closer': 'urgency, commands',
  'The Host': 'talks straight to "you"',
  'The Sensualist': 'the senses, charged nouns',
  'The Underdog': 'pre-empts low expectations',
  'The Bargain': 'price and value',
  'The Good Citizen': 'sustainability, who it is for',
  'The Cliche Machine': 'stock travel phrases',
  'The Understated': 'no strong move'
};

/**
 * A colour for each personality, worn by the boarding pass, the personality
 * cards and the reader's own two cities on the main page. Stationery, not an
 * encoding: the personality is always printed beside it, there is no legend,
 * and the other 48 cards never use these. Every one carries the
 * ticket's white type at 5:1 or better, and none sits near the two category
 * colours. The Understated keeps the ticket's original brown.
 */
/**
 * The tagged-vocabulary columns behind each personality, keyed by the rate
 * column's stem: where its matched words are listed, where they are counted,
 * and what to call them in a sentence ("1 surprise word in 123 words").
 */
export const VOICE_TERMS = {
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

export const VOICE_TICKET = {
  'The Braggart': '#8a3a4a',
  'The Name-Dropper': '#5d4f7d',
  'The Closer': '#a8432f',
  'The Host': '#9c5670',
  'The Sensualist': '#86406f',
  'The Underdog': '#5f6b3a',
  'The Bargain': '#2f7566',
  'The Good Citizen': '#3f7350',
  'The Cliche Machine': '#6f6478',
  'The Understated': '#7b6a60'
};
export const TICKET_DEFAULT = VOICE_TICKET['The Understated'];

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
 * The four twin definitions. They disagree on purpose — see METHODOLOGY.md.
 * `lowerIsCloser` matters: two are similarities, two are distances.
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
 * What the scatter plot is allowed to put on an axis.
 *
 * `Distinctiveness` (-0.76 with description length) and `Vocabulary richness`
 * (-0.72) are deliberately absent: they largely measure how long the scrape
 * was. `Rare word share` is the robust stand-in. See CLAUDE.md.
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
    id: 'obscurity',
    label: 'Obscurity',
    group: 'How known it is',
    unit: '0 = famous, 1 = obscure',
    get: (c) => c.obscurity
  },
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
    unit: 'sd above the corpus mean',
    get: (c) => c.personalityStrength
  }
];

export const axisById = (id) => AXIS_OPTIONS.find((a) => a.id === id);

/**
 * Cities in measure order, highest first, plus each one's rank.
 *
 * Tied cities share a rank: 34 sites never mention families, and numbering
 * them 17th to 50th would invent an order the data does not have. Ties list
 * alphabetically so the order never depends on the CSV's.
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
 * The word pools the shared-vocabulary graph can switch between. Each is a
 * raw extraction from the scrape, so a word here is one a tourism board
 * actually wrote — not a lemma we invented.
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
      category: r.Category, // popular | hidden — hand-assigned, see CLAUDE.md
      lat: place.lat,
      lon: place.lon,
      region: place.region,
      siteLink: r['Site link'],

      // External popularity — the defensible version of "hidden gem".
      pageviews: num(r['Annual pageviews']),
      obscurity: num(r.Obscurity), // 0 = famous, 1 = obscure
      wikipediaTitle: r['Wikipedia title'],

      wordCount: num(r['Word count']),

      // What it talks about.
      archetype: r.Archetype,
      dominantTheme: r['Dominant theme'],
      themeOverIndex: num(r['Theme over-index']),
      themeFocus: num(r['Theme focus']),
      themes,
      themeWords,

      // How it sells.
      personality: r.Personality,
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

  // Each personality dimension = mean of the z-scores of its source columns.
  const colStats = {};
  Object.values(VOICE).flat().forEach((col) => {
    if (!colStats[col]) colStats[col] = meanSd(cities.map((c) => num(c._raw[col])));
  });

  cities.forEach((c) => {
    c.themeZ = {};
    THEMES.forEach((t) => {
      const { mean, sd } = themeStats[t];
      c.themeZ[t] = (c.themes[t] - mean) / sd;
    });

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

    delete c._raw;
  });

  // A dimension averaged from two correlated z-scores has sd < 1, so the nine
  // dimensions are NOT on a common scale yet. The pipeline z-scores them a
  // second time before measuring distance — verified against the
  // `Twin (personality profile)` column, which this reproduces 50/50 (it is
  // 39/50 without this step). `voice` stays un-rescaled because the label and
  // the 0.5 sd "The Understated" cutoff are defined on the mean-of-z value.
  const voiceStats = {};
  PERSONALITIES.forEach((p) => {
    voiceStats[p] = meanSd(cities.map((c) => c.voice[p]));
  });
  cities.forEach((c) => {
    c.voiceZ = {};
    PERSONALITIES.forEach((p) => {
      const { mean, sd } = voiceStats[p];
      c.voiceZ[p] = (c.voice[p] - mean) / sd;
    });
  });

  // A stable hue per city, for identity only — the same device the globe uses
  // for countries. Assigned off the alphabetical order so it never shifts when
  // the deck is re-sorted, and stepped by the golden angle so neighbouring
  // cities land far apart on the wheel. It carries no meaning: category is on
  // the card's border. See CLAUDE.md.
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
 * Country polygons for the globe, as GeoJSON.
 *
 * Countries rather than one landmass so each can be tinted separately. Those
 * tints are basemap separation — the way a political map gives neighbours
 * different colours — not an encoding: there is no legend for them and nothing
 * invites reading meaning into them. City category is carried by the marker
 * ring instead. See CLAUDE.md.
 */
export async function loadCountries(fetchImpl = fetch) {
  const topo = await json(asset('countries-110m.json'), { fetch: fetchImpl });
  const fc = feature(topo, topo.objects.countries);
  // Antarctica's ring does not close around the pole, so an orthographic clip
  // collapses it into a sliver smeared along the limb — it reads as a
  // rendering fault rather than a continent. No city in the corpus is there,
  // so it is dropped rather than patched.
  fc.features = fc.features.filter((f) => f.id !== '010');
  return fc;
}

// --- pairwise measures, for any two cities the user picks ----------------

/** Euclidean distance on the 10 z-scored theme rates. Lower is closer. */
export function themeProfileDistance(a, b) {
  return Math.sqrt(THEMES.reduce((s, t) => s + (a.themeZ[t] - b.themeZ[t]) ** 2, 0));
}

/** Euclidean distance on the 9 z-scored personality dimensions. Lower is closer. */
export function personalityProfileDistance(a, b) {
  return Math.sqrt(
    PERSONALITIES.reduce((s, p) => s + (a.voiceZ[p] - b.voiceZ[p]) ** 2, 0)
  );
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

/**
 * The cities closest to `city` by theme profile, nearest first.
 * Recomputes method 3 for every pair, so it extends the single `Twin (theme
 * profile)` column to a full ranking.
 */
export function nearestByTheme(city, cities, n = 5) {
  return cities
    .filter((c) => c.city !== city.city)
    .map((c) => ({ city: c, distance: themeProfileDistance(city, c) }))
    .sort((x, y) => x.distance - y.distance)
    .slice(0, n);
}

// --- the boarding-pass frame --------------------------------------------

/**
 * When the descriptions were read. Not in the CSV or data/METHODOLOGY.md, and
 * stated in the UI because a tourism site can rewrite itself any week. If the
 * corpus is ever re-scraped this is the one place to change.
 */
export const SCRAPED = 'September 2026';

/**
 * The airport each city flies into, for the ticket. Not in the CSV — these
 * are real IATA codes, added here because a made-up code reads as a bug to
 * anyone who has ever flown.
 *
 * Four cities have no airport of their own and take the one you would
 * actually land at: Mecca → Jeddah, The Hague → Rotterdam The Hague,
 * Ghent → Brussels, Tasmania → Hobart.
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
 * One pool of every describing word a city actually wrote — its adjectives,
 * its charged nouns and its superlatives together. Shaped like the entries in
 * WORD_POOLS so `wordIndex` can index it unchanged.
 *
 * These are raw extractions, so a word here is one a tourism board really
 * used. Theme and personality labels are our inferences; these are not.
 */
export const DESCRIBING_POOL = {
  id: 'describing',
  label: 'Describing words',
  get: (c) => [...c.adjectives, ...c.highSentimentNouns, ...c.superlatives]
};

/**
 * This city's describing words, ranked by how many of the fifty cities use
 * the same word — the evidence behind "cities love using the same words".
 *
 * A word only one city uses is dropped: the point of the view is overlap, and
 * a count of 1 is the absence of it. `index` comes from
 * `wordIndex(cities, DESCRIBING_POOL)`, built once rather than per selection.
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
 * Words as the descriptions write them: letters, digits and apostrophes.
 * Both apostrophes — the sites use the curly one, and leaving it out split
 * "isn’t" into a bare "isn" that then showed up in the clouds as a word.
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
 * How often each word is actually written, counted two ways:
 *
 *   `total` — across all fifty descriptions put together.
 *   `per`   — inside one city's own description, keyed by city name.
 *
 * Both are RAW counts. Across the corpus that matters a lot, because the
 * descriptions differ about seventeenfold in length and the longest sites
 * contribute more of everything; the UI says so where it shows these.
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
 * Every describing word that more than one of the fifty cities uses. 406 of
 * them, which is why the view that shows this scrolls.
 *
 * Ranked by times used: how often the word appears across all fifty
 * descriptions put together. Every row still carries `cities`, how many of
 * the fifty use the word at all, because the sky frame sizes the cloud by it.
 *
 * A word only one city uses is dropped: the subject is shared vocabulary,
 * and a count of one city is the absence of it.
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
 * One city's share of that list. Same words as the corpus list, so anything
 * here can be found over there — but each row also carries `own`, how many
 * times THIS city writes the word, which is what this list ranks by.
 *
 * Which is a different number from the corpus's, on a much smaller scale:
 * Almaty writes "cultural" a handful of times, all fifty write it 69. The
 * card that shows `own` therefore gets its own axis, and the UI says so.
 */
export function cityWords(city, corpus, counts) {
  const mine = new Set(
    DESCRIBING_POOL.get(city).map((w) => w.trim().toLowerCase())
  );
  const rows = corpus
    .filter((w) => mine.has(w.word))
    .map((w) => ({ ...w, own: counts?.get(w.word) ?? 0 }));

  return rows.sort(
    (a, b) => b.own - a.own || b.mentions - a.mentions || a.word.localeCompare(b.word)
  );
}

// --- the word cloud: what is left once the shared words are gone ---------

/**
 * Function words and the thinnest connective tissue. Deliberately short: the
 * subject of the cloud is what a tourism board chose to say, so anything that
 * carries a choice — "best", "hidden", "must" — stays in. Only words that
 * every English sentence needs regardless of its subject are removed.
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
 * The four vocabulary columns the pipeline tagged, as word types a reader can
 * filter by. A word can carry more than one tag — "grand" is both an
 * adjective and a noun modifier — so these are sets, not a single label.
 *
 * `other` is not a column: it is everything the pipeline did not tag, which
 * is most of the text. Place names, landmarks and ordinary nouns live there,
 * and they are the words a city is likeliest to own outright, so the cloud
 * would be pointless without them.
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
    // "Noun modifier" is a linguist's term for a noun doing an adjective's
    // job — the "tourist" in "tourist attractions". The examples carry it
    // better than any definition would.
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
 *   `scores`   city -> { unique, total, share, rank }
 *
 * The pool is the description itself minus stopwords, bare numbers, words
 * under three letters, and the city's own name and country — a city naming
 * itself is not a distinctive word, it is a header. Tags are assigned
 * corpus-wide, so "vibrant" is an adjective in every city's cloud and not
 * only in the ones whose row happened to list it.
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

  // Uniqueness: of the distinct words a city writes, what share does no other
  // city write at all. A share of words, not of meaning — and emphatically
  // not the cosine similarity in METHODOLOGY.md, which has no percentage
  // reading. Computed over the same pool the cloud draws, so sliding the
  // threshold to "no other cities" leaves exactly the words it counts.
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

  // How long this description runs against the other forty-nine, longest
  // first. The share above climbs with length — a longer site has more room
  // for a word nobody else reached for — so the two numbers are only honest
  // next to each other.
  [...cities]
    .sort((a, b) => (b.wordCount ?? 0) - (a.wordCount ?? 0))
    .forEach((c, i) => (scores.get(c.city).lengthRank = i + 1));

  return { perCity, docFreq, typesOf, scores };
}

/**
 * Every word one city writes, in a fixed scattered order.
 *
 * The field never changes once a city is picked: the filters below only
 * light words up and dim them down, so a word must stay exactly where it
 * was or the reader loses the one they were watching. Which means the order
 * is set here, once, and the size ramp is measured over the whole field
 * rather than over whatever currently survives.
 *
 * Order is a hash of the word, not its count. Scattering the big ones
 * through the small ones is the point — ranked by size the cloud is just a
 * list with a bad left margin, and the thing worth watching is common words
 * going out all over the field at once, like lights in a building.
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
      // Deterministic per word, so the scatter holds across filter changes
      // and across reloads — and so two cities sharing a word put it in the
      // same relative place, which makes switching destinations read as the
      // same cloud rearranging rather than a whole new one.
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
 * Which words in the field are still lit.
 *
 * `maxOthers` keeps words at most that many OTHER cities also write, so 0 is
 * "only this city" and 49 is "everything stays lit". `types` is the set of
 * WORD_TYPES ids to keep. Nothing is removed either way — see the note in
 * the view about why this one section highlights where the rest of the
 * project filters.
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
