"""
Collect the "on the ground" columns for city_master.csv: facts about each
place that the tourism sites did not write, so the page can hold the pitch
up against them.

    python3 scripts/collect_ground.py            # fetch (cached) and merge
    python3 scripts/collect_ground.py --dry-run  # fetch and print, write nothing

Standard library only, apart from DuckDB for the place counts
(pip install duckdb). Every response is cached under .ground-cache/ (git
ignored), so a rerun only fetches what is missing; delete a file there to
refetch it. The procedure for each column is in data/METHODOLOGY.md under
"On the ground"; change the two together.

Sources, all open:
  population, airport passengers   Wikidata + English Wikipedia infoboxes
  UNESCO sites, tall buildings     Wikidata (whc.unesco.org blocks scripts)
  climate                          Open-Meteo historical archive (ERA5), 1991-2020
  elevation                        Open-Meteo elevation API (Copernicus DEM, 90 m)
  counts of places                 Overture Maps places (Parquet, read with DuckDB)
"""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MASTERS = [ROOT / 'data' / 'city_master.csv', ROOT / 'static' / 'city_master.csv',
           ROOT / 'pipeline' / '3-story-analysis' / 'city_master.csv']
CACHE = ROOT / '.ground-cache'
UA = 'city-marketing-language/0.1 (student project; nathanzhang@college.harvard.edu)'

# The English Wikipedia article behind each city, for its Wikidata item. The
# pipeline used to carry these as `Wikipedia title`; it no longer does.
WIKIPEDIA = {
    'Bangkok': 'Bangkok', 'Athens': 'Athens', 'London': 'London',
    'Istanbul': 'Istanbul', 'Dubai': 'Dubai', 'Mecca': 'Mecca',
    'Sydney': 'Sydney', 'Tokyo': 'Tokyo', 'Rome': 'Rome',
    'Barcelona': 'Barcelona', 'Paris': 'Paris', 'Los Angeles': 'Los Angeles',
    'Berlin': 'Berlin', 'Singapore': 'Singapore', 'Seoul': 'Seoul',
    'Prague': 'Prague', 'New York City': 'New York City', 'Vienna': 'Vienna',
    'Marrakech': 'Marrakesh', 'Bali': 'Bali', 'Zurich': 'Zurich',
    'Taipei': 'Taipei', 'Lisbon': 'Lisbon', 'Reykjavík': 'Reykjavík',
    'Cusco': 'Cusco', 'Bucharest': 'Bucharest', 'Chicago': 'Chicago',
    'Warsaw': 'Warsaw', 'Zagreb': 'Zagreb', 'Vilnius': 'Vilnius',
    'The Hague': 'The Hague', 'Almaty': 'Almaty', 'Helsinki': 'Helsinki',
    'Bologna': 'Bologna', 'Hamburg': 'Hamburg', 'Sao Paulo': 'São Paulo',
    'Belgrade': 'Belgrade', 'Bogota': 'Bogotá', 'Ohrid': 'Ohrid',
    'Marseille': 'Marseille', 'Ottawa': 'Ottawa', 'Malmö': 'Malmö',
    'Penang': 'Penang', 'Tasmania': 'Tasmania',
    'Mendoza': 'Mendoza, Argentina', 'Tbilisi': 'Tbilisi', 'Ghent': 'Ghent',
    'Yerevan': 'Yerevan', 'Brno': 'Brno', 'Luxembourg City': 'Luxembourg City'
}

# Where each place is measured from. The same centres as src/lib/coords.js,
# except Bali, whose map pin sits mid-island in the mountains: measured from
# there, "within 10 km" would be rice terraces, so it is measured from
# Denpasar. Tasmania is already Hobart and Penang is already George Town.
GROUND = {
    'Bangkok': (13.7563, 100.5018), 'Athens': (37.9838, 23.7275),
    'London': (51.5074, -0.1278), 'Istanbul': (41.0082, 28.9784),
    'Dubai': (25.2048, 55.2708), 'Mecca': (21.3891, 39.8579),
    'Sydney': (-33.8688, 151.2093), 'Tokyo': (35.6762, 139.6503),
    'Rome': (41.9028, 12.4964), 'Barcelona': (41.3851, 2.1734),
    'Paris': (48.8566, 2.3522), 'Los Angeles': (34.0522, -118.2437),
    'Berlin': (52.5200, 13.4050), 'Singapore': (1.3521, 103.8198),
    'Seoul': (37.5665, 126.9780), 'Prague': (50.0755, 14.4378),
    'New York City': (40.7128, -74.0060), 'Vienna': (48.2082, 16.3738),
    'Marrakech': (31.6295, -7.9811), 'Bali': (-8.6705, 115.2126),
    'Zurich': (47.3769, 8.5417), 'Taipei': (25.0330, 121.5654),
    'Lisbon': (38.7223, -9.1393), 'Reykjavík': (64.1466, -21.9426),
    'Cusco': (-13.5319, -71.9675), 'Bucharest': (44.4268, 26.1025),
    'Chicago': (41.8781, -87.6298), 'Warsaw': (52.2297, 21.0122),
    'Zagreb': (45.8150, 15.9819), 'Vilnius': (54.6872, 25.2797),
    'The Hague': (52.0705, 4.3007), 'Almaty': (43.2220, 76.8512),
    'Luxembourg City': (49.6116, 6.1319), 'Helsinki': (60.1699, 24.9384),
    'Bologna': (44.4949, 11.3426), 'Hamburg': (53.5511, 9.9937),
    'Sao Paulo': (-23.5505, -46.6333), 'Belgrade': (44.7866, 20.4489),
    'Bogota': (4.7110, -74.0721), 'Ohrid': (41.1172, 20.8016),
    'Marseille': (43.2965, 5.3698), 'Ottawa': (45.4215, -75.6972),
    'Malmö': (55.6050, 13.0038), 'Penang': (5.4164, 100.3327),
    'Tasmania': (-42.8821, 147.3272), 'Mendoza': (-32.8895, -68.8458),
    'Tbilisi': (41.7151, 44.8271), 'Ghent': (51.0543, 3.7174),
    'Yerevan': (40.1792, 44.4991), 'Brno': (49.1951, 16.6068),
}

# The commercial airports that serve each place, counted together. Ghent and
# Mecca have none of their own (travellers land at Brussels and Jeddah, cities
# with their own millions), so they get no passenger figure rather than
# someone else's. Rotterdam The Hague is named for both cities and counted.
AIRPORTS = {
    'Bangkok': ['BKK', 'DMK'], 'Athens': ['ATH'],
    'London': ['LHR', 'LGW', 'STN', 'LTN', 'LCY'], 'Istanbul': ['IST', 'SAW'],
    'Dubai': ['DXB'], 'Mecca': [], 'Sydney': ['SYD'],
    'Tokyo': ['HND', 'NRT'], 'Rome': ['FCO', 'CIA'], 'Barcelona': ['BCN'],
    'Paris': ['CDG', 'ORY'], 'Los Angeles': ['LAX', 'BUR', 'LGB'],
    'Berlin': ['BER'], 'Singapore': ['SIN'], 'Seoul': ['ICN', 'GMP'],
    'Prague': ['PRG'], 'New York City': ['JFK', 'LGA', 'EWR'],
    'Vienna': ['VIE'], 'Marrakech': ['RAK'], 'Bali': ['DPS'],
    'Zurich': ['ZRH'], 'Taipei': ['TPE', 'TSA'], 'Lisbon': ['LIS'],
    'Reykjavík': ['KEF'], 'Cusco': ['CUZ'], 'Bucharest': ['OTP'],
    'Chicago': ['ORD', 'MDW'], 'Warsaw': ['WAW', 'WMI'], 'Zagreb': ['ZAG'],
    'Vilnius': ['VNO'], 'The Hague': ['RTM'], 'Almaty': ['ALA'],
    'Luxembourg City': ['LUX'], 'Helsinki': ['HEL'], 'Bologna': ['BLQ'],
    'Hamburg': ['HAM'], 'Sao Paulo': ['GRU', 'CGH'], 'Belgrade': ['BEG'],
    'Bogota': ['BOG'], 'Ohrid': ['OHD'], 'Marseille': ['MRS'],
    'Ottawa': ['YOW'], 'Malmö': ['MMX'], 'Penang': ['PEN'],
    'Tasmania': ['HBA', 'LST'], 'Mendoza': ['MDZ'], 'Tbilisi': ['TBS'],
    'Ghent': [], 'Yerevan': ['EVN'], 'Brno': ['BRQ'],
}

# One count of places per theme that has an honest physical counterpart, from
# Overture Maps' places theme (a global, openly licensed dataset built from
# OpenStreetMap, Meta, Microsoft and others, all under one category scheme).
# "In town" is a 10 km circle round the centre, "a day trip" is 50 km: every
# place gets the same area, so a count is already a density and no population
# figure is needed to compare them. Architecture has no counterpart that is
# mapped consistently and is left unpaired; History and Modern & Business are
# counted from Wikidata below.
TOWN_KM = 10
TRIP_KM = 50
OVERTURE_RELEASE = '2026-10-21.0'
PLACES = {
    'Food': (TOWN_KM, ['restaurant', 'cafe', 'coffee_shop', 'casual_eatery', 'fast_food_restaurant',
                       'food_court', 'food_truck_stand']),
    'Nightlife': (TOWN_KM, ['bar', 'dance_club', 'lounge', 'nightlife_venue', 'alcoholic_beverage_venue',
                            'comedy_club', 'music_venue']),
    'Art & Culture': (TOWN_KM, ['museum', 'art_gallery', 'theatre_venue', 'performing_arts_venue', 'cultural_center']),
    # The shops a visitor browses, not hardware, car parts or groceries.
    'Shopping': (TOWN_KM, ['fashion_and_apparel_store', 'shopping', 'shopping_mall', 'department_store',
                           'specialty_store', 'flowers_and_gifts_store', 'books_music_and_video_store',
                           'arts_crafts_and_hobby_store', 'second_hand_store', 'toys_and_games_store',
                           'sporting_goods_store', 'market', 'farmers_market']),
    'Nature': (TRIP_KM, ['national_park', 'nature_reserve', 'forest', 'mountain', 'lake', 'waterfall',
                         'hot_springs', 'recreational_trail_or_path']),
    'Beach & Water': (TRIP_KM, ['beach']),
    'Family': (TRIP_KM, ['zoo', 'aquarium', 'amusement_park', 'amusement_attraction', 'animal_attraction',
                         'science_attraction', 'planetarium']),
}

COLUMNS = {
    'Food': 'Restaurants and cafes within 10 km',
    'Nightlife': 'Bars and clubs within 10 km',
    'Art & Culture': 'Museums, galleries and theatres within 10 km',
    'Shopping': 'Shops within 10 km',
    'Modern & Business': 'Buildings 150 m+ within 10 km',
    'History': 'UNESCO World Heritage Sites within 50 km',
    'Nature': 'Parks, peaks, lakes and trails within 50 km',
    'Beach & Water': 'Beaches within 50 km',
    'Family': 'Zoos, aquariums and amusement parks within 50 km',
}

MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


# --- fetching ---------------------------------------------------------------

def fetch(url, data=None, accept='application/json', pause=0.0, tries=16):
    """GET (or POST `data`), cached on disk by a hash of the request."""
    key = hashlib.sha1((url + '\n' + (data or '')).encode()).hexdigest()
    path = CACHE / key
    if path.exists():
        return path.read_text(encoding='utf-8')
    body = data.encode() if data is not None else None
    for attempt in range(tries):
        req = urllib.request.Request(url, data=body, headers={'User-Agent': UA, 'Accept': accept})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                text = r.read().decode('utf-8')
            CACHE.mkdir(exist_ok=True)
            path.write_text(text, encoding='utf-8')
            time.sleep(pause)
            return text
        except Exception as e:  # rate limits and gateway timeouts: back off and retry
            # Open-Meteo's cap is hourly, so a 429 waits minutes, not seconds.
            wait = 300 if getattr(e, 'code', None) == 429 else 10 * (attempt + 1)
            print(f'  retry in {wait}s ({e})', file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f'gave up on {url}')


def sparql(query):
    url = 'https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': query, 'format': 'json'})
    return json.loads(fetch(url, accept='application/sparql-results+json', pause=1.0))['results']['bindings']


def wikitext(title):
    url = 'https://en.wikipedia.org/w/api.php?' + urllib.parse.urlencode({
        'action': 'parse', 'page': title, 'prop': 'wikitext', 'format': 'json',
        'formatversion': 2, 'redirects': 1})
    return json.loads(fetch(url, pause=0.5))['parse']['wikitext']


# --- population -------------------------------------------------------------

def population(titles):
    """Latest P1082 on the Wikidata item behind each city's Wikipedia article.

    Preferred-rank statements first (Wikidata marks the current figure that
    way), then the most recent point in time.
    """
    values = ' '.join(f'"{t}"@en' for t in titles.values())
    rows = sparql(f'''
      SELECT ?title ?pop ?t ?rank WHERE {{
        VALUES ?title {{ {values} }}
        ?article schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?title .
        ?item p:P1082 ?s . ?s ps:P1082 ?pop ; wikibase:rank ?rank .
        FILTER(?rank != wikibase:DeprecatedRank)
        OPTIONAL {{ ?s pq:P585 ?t }}
      }}''')
    best = {}
    for r in rows:
        title = r['title']['value']
        pref = r['rank']['value'].endswith('PreferredRank')
        year = int(r['t']['value'][:4]) if 't' in r else 0
        cand = (pref, year, float(r['pop']['value']))
        if title not in best or cand > best[title]:
            best[title] = cand
    out = {}
    for city, title in titles.items():
        if title not in best:
            raise RuntimeError(f'no population for {city} ({title})')
        _, year, pop = best[title]
        out[city] = (round(pop), year or '')
    return out


# --- airports ---------------------------------------------------------------

def airport_articles(codes):
    values = ' '.join(f'"{c}"' for c in codes)
    rows = sparql(f'''
      SELECT ?code ?title WHERE {{
        VALUES ?code {{ {values} }}
        ?ap wdt:P238 ?code ; wdt:P31/wdt:P279* wd:Q1248784 .
        ?article schema:about ?ap ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?title .
      }}''')
    out = {}
    for r in rows:
        out.setdefault(r['code']['value'], r['title']['value'])
    missing = set(codes) - set(out)
    if missing:
        raise RuntimeError(f'no Wikipedia article for airports {sorted(missing)}')
    return out


def infobox_passengers(title):
    """(passengers, year) from {{Infobox airport}}'s statistics block.

    The block is free text, so the header only has to mention passengers (and
    not their change or rank), the year comes from the header if it carries
    one and stat_year otherwise, and the figure may be written 1,975,479,
    1.975.479, 749 153 or "1.4 million".
    """
    text = wikitext(title)
    fields = {}
    for m in re.finditer(r'^\s*\|\s*(stat\w*?)\s*=\s*(.*)$', text, re.M):
        fields[m.group(1).lower().replace(' ', '_')] = m.group(2).strip()
    clean = lambda v: re.sub(r'<ref.*?(</ref>|/>)|\{\{[^{}]*\}\}|\[\[|\]\]', '', v)
    default_year = re.search(r'(\d{4})', fields.get('stat_year', ''))
    for k, v in sorted(fields.items()):
        m = re.fullmatch(r'stat(\d+)_header', k)
        head = clean(v).lower()
        if not m or 'passenger' not in head or re.search(r'change|rank|%', head):
            continue
        data = clean(fields.get(f'stat{m.group(1)}_data', ''))
        year = re.search(r'(\d{4})', head) or default_year
        year = int(year.group(1)) if year else None
        mil = re.search(r'(\d+(?:\.\d+)?)\s*million', data)
        if mil:
            return round(float(mil.group(1)) * 1e6), year
        num = re.search(r'\d{1,3}(?:[ ,.\u00a0]\d{3})+|\d{4,}', data)
        if num:
            return int(re.sub(r'\D', '', num.group(0))), year
    raise RuntimeError(f'no passenger figure in the infobox of {title}')


# --- climate and elevation ---------------------------------------------------

def climate(lat, lon):
    """1991-2020 monthly means of the daily high and low, in °C."""
    url = 'https://archive-api.open-meteo.com/v1/archive?' + urllib.parse.urlencode({
        'latitude': lat, 'longitude': lon, 'start_date': '1991-01-01', 'end_date': '2020-12-31',
        'daily': 'temperature_2m_max,temperature_2m_min', 'timezone': 'auto'})
    d = json.loads(fetch(url, pause=2.0))['daily']
    hi, lo = defaultdict(list), defaultdict(list)
    for day, h, l in zip(d['time'], d['temperature_2m_max'], d['temperature_2m_min']):
        m = int(day[5:7]) - 1
        if h is not None: hi[m].append(h)
        if l is not None: lo[m].append(l)
    mean = lambda xs: round(sum(xs) / len(xs), 1)
    return [mean(hi[m]) for m in range(12)], [mean(lo[m]) for m in range(12)]


def elevation(lat, lon):
    url = f'https://api.open-meteo.com/v1/elevation?latitude={lat}&longitude={lon}'
    return round(json.loads(fetch(url, pause=0.5))['elevation'][0])


# --- Overture Maps places ------------------------------------------------------

_duck = None
_duck_lock = threading.Lock()


def place_counts(lat, lon):
    """Per theme, Overture places of its categories within its radius.

    Read straight from Overture's public Parquet files with DuckDB (pip
    install duckdb): the files are sorted spatially, so a box round one city
    touches a few row groups, not the planet. Places marked closed are left
    out. The box is cut down to a circle by great-circle distance.
    """
    global _duck
    key = f'overture\n{OVERTURE_RELEASE}\n{lat},{lon}\n{json.dumps(PLACES, sort_keys=True)}'
    path = CACHE / hashlib.sha1(key.encode()).hexdigest()
    if not path.exists():
        import duckdb  # only this step needs it
        with _duck_lock:
            if _duck is None:
                _duck = duckdb.connect()
                _duck.sql("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2'; SET enable_progress_bar=false;")
        cats = sorted({c for _, cs in PLACES.values() for c in cs})
        dlat = TRIP_KM / 111.32
        dlon = TRIP_KM / (111.32 * math.cos(math.radians(lat)))
        rows = _duck.cursor().sql(f"""
          WITH p AS (
            SELECT basic_category AS cat,
                   2 * 6371 * asin(sqrt(
                     pow(sin(radians(bbox.ymin - {lat}) / 2), 2) +
                     cos(radians({lat})) * cos(radians(bbox.ymin)) * pow(sin(radians(bbox.xmin - {lon}) / 2), 2)
                   )) AS km
            FROM read_parquet('s3://overturemaps-us-west-2/release/{OVERTURE_RELEASE}/theme=places/type=place/*',
                              hive_partitioning = 1)
            WHERE bbox.xmin BETWEEN {lon - dlon} AND {lon + dlon}
              AND bbox.ymin BETWEEN {lat - dlat} AND {lat + dlat}
              AND basic_category IN ({', '.join(f"'{c}'" for c in cats)})
              AND coalesce(operating_status, 'open') NOT LIKE '%closed%'
          )
          SELECT cat, count(*) FILTER (km <= {TOWN_KM}), count(*) FILTER (km <= {TRIP_KM}) FROM p GROUP BY cat
        """).fetchall()
        CACHE.mkdir(exist_ok=True)
        path.write_text(json.dumps({c: [town, trip] for c, town, trip in rows}), encoding='utf-8')
    got = json.loads(path.read_text(encoding='utf-8'))
    return {theme: sum(got.get(c, [0, 0])[0 if km == TOWN_KM else 1] for c in cs)
            for theme, (km, cs) in PLACES.items()}


# --- Wikidata counts round a point ---------------------------------------------

def unesco_sites(lat, lon, km=TRIP_KM):
    """World Heritage Sites with any part within `km`.

    A serial site has one item per component, each carrying the site's ID with
    a suffix (91-002a), and an extension carries one too (99bis, 1133ter-017),
    so every ID is folded back to its leading number, the inscription.
    """
    rows = sparql(f'''
      SELECT DISTINCT ?id WHERE {{
        SERVICE wikibase:around {{
          ?item wdt:P625 ?loc .
          bd:serviceParam wikibase:center "Point({lon} {lat})"^^geo:wktLiteral ;
                          wikibase:radius "{km}" .
        }}
        ?item wdt:P757 ?id .
      }}''')
    return len({re.match(r'\d+', r['id']['value'].strip()).group(0) for r in rows})


def tall_buildings(lat, lon, km=TOWN_KM, metres=150):
    """Buildings (skyscrapers included) at least `metres` tall, heights unit-normalised."""
    rows = sparql(f'''
      SELECT DISTINCT ?item WHERE {{
        SERVICE wikibase:around {{
          ?item wdt:P625 ?loc .
          bd:serviceParam wikibase:center "Point({lon} {lat})"^^geo:wktLiteral ;
                          wikibase:radius "{km}" .
        }}
        ?item p:P2048/psn:P2048/wikibase:quantityAmount ?h .
        FILTER(?h >= {metres})
        ?item wdt:P31/wdt:P279* wd:Q41176 .
        FILTER NOT EXISTS {{ ?item wdt:P5817 wd:Q811683 }}  # proposed, never built
        FILTER NOT EXISTS {{ ?item wdt:P5817 wd:Q12377751 }} # under construction
      }}''')
    return len(rows)


# --- assembly ----------------------------------------------------------------

def collect(cities):
    titles = {c['City']: WIKIPEDIA[c['City']] for c in cities}
    pops = population(titles)
    codes = sorted({a for aps in AIRPORTS.values() for a in aps})
    articles = airport_articles(codes)
    pax = {code: infobox_passengers(articles[code]) for code in codes}

    def one(c):
        name = c['City']
        lat, lon = GROUND[name]
        print(f'{name} …', file=sys.stderr)
        row = {}
        pop, pop_year = pops[name]
        row['Population'] = pop
        row['Population year'] = pop_year
        aps = AIRPORTS[name]
        row['Airports'] = ' | '.join(aps)
        if aps:
            total = sum(pax[a][0] for a in aps)
            years = sorted({pax[a][1] for a in aps if pax[a][1]})
            row['Air passengers'] = total
            row['Air passengers year'] = '–'.join(map(str, [years[0], years[-1]] if len(years) > 1 else years))
            row['Air passengers per resident'] = round(total / pop, 1)
        else:
            row['Air passengers'] = row['Air passengers year'] = row['Air passengers per resident'] = ''
        row['Elevation (m)'] = elevation(lat, lon)
        hi, lo = climate(lat, lon)
        row['Average high by month (°C)'] = ' | '.join(map(str, hi))
        row['Average low by month (°C)'] = ' | '.join(map(str, lo))
        counts = place_counts(lat, lon)
        counts['History'] = unesco_sites(lat, lon)
        counts['Modern & Business'] = tall_buildings(lat, lon)
        for theme, col in COLUMNS.items():
            row[col] = counts[theme]
        return name, row

    # Two cities at a time: each source is asked for at most two things at once.
    with ThreadPoolExecutor(max_workers=2) as pool:
        out = dict(pool.map(one, cities))
    return {c['City']: out[c['City']] for c in cities}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    raw = MASTERS[0].read_text(encoding='utf-8')
    newline = '\r\n' if '\r\n' in raw else '\n'
    rows = list(csv.reader(io.StringIO(raw)))
    header, body = rows[0], rows[1:]
    cities = [dict(zip(header, r)) for r in body]
    ground = collect(cities)

    new_cols = list(next(iter(ground.values())).keys())
    if args.dry_run:
        w = csv.writer(sys.stdout)
        w.writerow(['City', *new_cols])
        for name, row in ground.items():
            w.writerow([name, *row.values()])
        return

    # Rerunnable: columns already present are replaced in place, new ones appended.
    keep = [i for i, h in enumerate(header) if h not in new_cols]
    header = [header[i] for i in keep] + new_cols
    body = [[r[i] for i in keep] + [ground[r[0]][c] for c in new_cols] for r in body]
    buf = io.StringIO()
    csv.writer(buf, lineterminator=newline).writerows([header, *body])
    for path in MASTERS:
        path.write_text(buf.getvalue(), encoding='utf-8')
    print(f'wrote {len(new_cols)} columns to {", ".join(str(p.relative_to(ROOT)) for p in MASTERS)}', file=sys.stderr)


if __name__ == '__main__':
    main()
