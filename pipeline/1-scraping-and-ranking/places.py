"""Place-name vocabulary: what counts as a city, and what to call it.

spaCy's GPE/LOC labels cover countries, states, regions and oceans too, so the
NER output has to be filtered down to city-scale names. Everything here is the
hand-maintained half of that: it is meant to be edited as you see what a given
thread throws up.
"""

# Non-city GPE/LOC entities. spaCy will happily tag these; none is a city.
COUNTRIES = {
    "afghanistan", "albania", "algeria", "andorra", "angola", "argentina", "armenia",
    "australia", "austria", "azerbaijan", "bahamas", "bahrain", "bangladesh", "barbados",
    "belarus", "belgium", "belize", "benin", "bhutan", "bolivia", "bosnia",
    "bosnia and herzegovina", "botswana", "brazil", "brunei", "bulgaria", "burkina faso",
    "burma", "burundi", "cambodia", "cameroon", "canada", "cape verde", "chad", "chile",
    "china", "colombia", "comoros", "congo", "costa rica", "croatia", "cuba", "cyprus",
    "czechia", "czech republic", "denmark", "djibouti", "dominica",
    "dominican republic", "ecuador", "egypt", "el salvador", "england", "eritrea",
    "estonia", "eswatini", "ethiopia", "fiji", "finland", "france", "gabon", "gambia",
    "georgia", "germany", "ghana", "greece", "greenland", "grenada", "guatemala",
    "guinea", "guyana", "haiti", "honduras", "hungary", "iceland", "india", "indonesia",
    "iran", "iraq", "ireland", "israel", "italy", "ivory coast", "jamaica", "japan",
    "jordan", "kazakhstan", "kenya", "kiribati", "kosovo", "kuwait", "kyrgyzstan",
    "laos", "latvia", "lebanon", "lesotho", "liberia", "libya", "liechtenstein",
    "lithuania", "luxembourg", "madagascar", "malawi", "malaysia", "maldives", "mali",
    "malta", "mauritania", "mauritius", "mexico", "micronesia", "moldova", "monaco",
    "mongolia", "montenegro", "morocco", "mozambique", "myanmar", "namibia", "nauru",
    "nepal", "netherlands", "new zealand", "nicaragua", "niger", "nigeria",
    "north korea", "north macedonia", "northern ireland", "norway", "oman", "pakistan",
    "palau", "palestine", "panama", "papua new guinea", "paraguay", "peru",
    "philippines", "poland", "portugal", "qatar", "romania", "russia", "rwanda",
    "samoa", "san marino", "saudi arabia", "scotland", "senegal", "serbia",
    "seychelles", "sierra leone", "singapore", "slovakia", "slovenia",
    "solomon islands", "somalia", "south africa", "south korea", "south sudan",
    "spain", "sri lanka", "sudan", "suriname", "sweden", "switzerland", "syria",
    "taiwan", "tajikistan", "tanzania", "thailand", "timor-leste", "togo", "tonga",
    "trinidad", "trinidad and tobago", "tunisia", "turkey", "turkiye", "turkmenistan",
    "tuvalu", "uganda", "ukraine", "united arab emirates", "united kingdom",
    "united states", "uruguay", "uzbekistan", "vanuatu", "vatican city", "venezuela",
    "vietnam", "wales", "yemen", "zambia", "zimbabwe",
    # Common informal country names and demonyms-as-places.
    "uk", "usa", "us", "u.s.", "u.s.a.", "uae", "america", "britain", "great britain",
    "holland", "the netherlands", "the uk", "the us", "the usa", "korea", "ussr",
}

REGIONS = {
    # Continents, subcontinents and multi-country regions.
    "africa", "asia", "europe", "eu", "north america", "south america", "central america",
    "latin america", "antarctica", "oceania", "australasia", "eurasia", "scandinavia",
    "the balkans", "balkans", "baltics", "the baltics", "middle east", "the middle east",
    "southeast asia", "south east asia", "se asia", "east asia", "central asia",
    "south asia", "western europe", "eastern europe", "central europe", "northern europe",
    "southern europe", "west africa", "east africa", "north africa", "sub-saharan africa",
    "caribbean", "the caribbean", "patagonia", "andes", "the andes", "alps", "the alps",
    "himalayas", "the himalayas", "amazon", "the amazon", "sahara", "the sahara",
    "mediterranean", "the mediterranean", "pacific", "atlantic", "indian ocean",
    "schengen", "benelux", "iberia", "anatolia", "caucasus", "the caucasus", "siberia",
    "levant", "maghreb", "polynesia", "melanesia", "micronesia", "nordics", "the nordics",
    # US states and other first-level subdivisions that read like places.
    "alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut",
    "delaware", "florida", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas",
    "kentucky", "louisiana", "maine", "maryland", "massachusetts", "michigan",
    "minnesota", "mississippi", "missouri", "montana", "nebraska", "nevada",
    "new hampshire", "new jersey", "new mexico", "new york state", "north carolina",
    "north dakota", "ohio", "oklahoma", "oregon", "pennsylvania", "rhode island",
    "south carolina", "south dakota", "tennessee", "texas", "utah", "vermont",
    "virginia", "washington state", "west virginia", "wisconsin", "wyoming",
    "ontario", "quebec", "alberta", "british columbia", "nova scotia", "yukon",
    "bavaria", "tuscany", "sicily", "sardinia", "catalonia", "andalusia", "basque country",
    "provence", "normandy", "brittany", "corsica", "crete", "sulawesi", "bali", "java",
    "borneo", "sumatra", "honshu", "hokkaido", "kyushu", "okinawa", "tasmania",
    "queensland", "victoria", "new south wales", "dalmatia", "transylvania", "tyrol",
    "galicia", "asturias", "puglia", "umbria", "piedmont", "lombardy", "veneto",
    "kerala", "rajasthan", "goa", "punjab", "kashmir", "tibet", "yucatan", "oaxaca",
    "chiapas", "sinai", "zanzibar", "madeira", "azores", "canary islands", "balearics",
}

# Words spaCy sometimes tags as places that are not places at all, plus
# short tokens that are never worth ranking.
FALSE_POSITIVES = {
    "reddit", "google", "youtube", "airbnb", "uber", "wikipedia", "tripadvisor",
    "instagram", "tiktok", "op", "edit", "eu", "un", "nato", "covid", "english",
    "spanish", "french", "german", "italian", "chinese", "japanese", "thai",
    "downtown", "old town", "city centre", "city center", "the city", "town",
    "north", "south", "east", "west", "earth", "world", "the world", "home",
    # Partial matches and landmarks seen in real threads, not cities.
    "bosnia and", "the sacred valley", "sacred valley", "the inner harbor",
    "inner harbor", "tremont", "the old town", "the strip", "the south", "the north",
    "the midwest", "midwest", "the east coast", "the west coast", "east coast",
    "west coast", "the gulf", "the border", "the coast", "the island",
}

NON_CITY = COUNTRIES | REGIONS | FALSE_POSITIVES

# Collapse the ways people actually write a city into one canonical label, so
# "CDMX", "Mexico city" and "Ciudad de Mexico" score as a single entry.
ALIASES = {
    "nyc": "New York City", "new york": "New York City", "new york city": "New York City",
    "la": "Los Angeles", "l.a.": "Los Angeles", "sf": "San Francisco",
    "cdmx": "Mexico City", "mexico city": "Mexico City", "ciudad de mexico": "Mexico City",
    "df": "Mexico City", "ba": "Buenos Aires", "bsas": "Buenos Aires",
    "rio": "Rio de Janeiro", "rio de janeiro": "Rio de Janeiro", "sao paulo": "Sao Paulo",
    "são paulo": "Sao Paulo", "hcmc": "Ho Chi Minh City", "saigon": "Ho Chi Minh City",
    "ho chi minh": "Ho Chi Minh City", "ho chi minh city": "Ho Chi Minh City",
    "kl": "Kuala Lumpur", "hk": "Hong Kong", "hong kong": "Hong Kong",
    "bkk": "Bangkok", "chiang mai": "Chiang Mai", "kathmandu": "Kathmandu",
    "cph": "Copenhagen", "copenhagen": "Copenhagen", "kobenhavn": "Copenhagen",
    "gothenburg": "Gothenburg", "goteborg": "Gothenburg", "göteborg": "Gothenburg",
    "brussels": "Brussels", "bruxelles": "Brussels", "antwerp": "Antwerp",
    "antwerpen": "Antwerp", "the hague": "The Hague", "den haag": "The Hague",
    "cologne": "Cologne", "koln": "Cologne", "köln": "Cologne",
    "munich": "Munich", "munchen": "Munich", "münchen": "Munich",
    "vienna": "Vienna", "wien": "Vienna", "prague": "Prague", "praha": "Prague",
    "warsaw": "Warsaw", "warszawa": "Warsaw", "krakow": "Krakow", "kraków": "Krakow",
    "cracow": "Krakow", "wroclaw": "Wroclaw", "wrocław": "Wroclaw",
    "gdansk": "Gdansk", "gdańsk": "Gdansk", "lisbon": "Lisbon", "lisboa": "Lisbon",
    "porto": "Porto", "oporto": "Porto", "seville": "Seville", "sevilla": "Seville",
    "valencia": "Valencia", "granada": "Granada", "san sebastian": "San Sebastian",
    "donostia": "San Sebastian", "bilbao": "Bilbao", "florence": "Florence",
    "firenze": "Florence", "milan": "Milan", "milano": "Milan", "naples": "Naples",
    "napoli": "Naples", "turin": "Turin", "torino": "Turin", "genoa": "Genoa",
    "genova": "Genoa", "bologna": "Bologna", "palermo": "Palermo", "trieste": "Trieste",
    "athens": "Athens", "thessaloniki": "Thessaloniki", "salonica": "Thessaloniki",
    "istanbul": "Istanbul", "izmir": "Izmir", "ankara": "Ankara",
    "tbilisi": "Tbilisi", "yerevan": "Yerevan", "baku": "Baku", "batumi": "Batumi",
    "kyiv": "Kyiv", "kiev": "Kyiv", "lviv": "Lviv", "lvov": "Lviv",
    "bucharest": "Bucharest", "bucuresti": "Bucharest", "brasov": "Brasov",
    "cluj": "Cluj-Napoca", "cluj-napoca": "Cluj-Napoca", "sofia": "Sofia",
    "plovdiv": "Plovdiv", "belgrade": "Belgrade", "beograd": "Belgrade",
    "novi sad": "Novi Sad", "sarajevo": "Sarajevo", "mostar": "Mostar",
    "ljubljana": "Ljubljana", "zagreb": "Zagreb", "split": "Split",
    "dubrovnik": "Dubrovnik", "zadar": "Zadar", "rovinj": "Rovinj",
    "kotor": "Kotor", "tirana": "Tirana", "ohrid": "Ohrid", "skopje": "Skopje",
    "tallinn": "Tallinn", "riga": "Riga", "vilnius": "Vilnius", "helsinki": "Helsinki",
    "oslo": "Oslo", "bergen": "Bergen", "stockholm": "Stockholm", "reykjavik": "Reykjavik",
    "tromso": "Tromso", "tromsø": "Tromso", "edinburgh": "Edinburgh",
    "glasgow": "Glasgow", "dublin": "Dublin", "galway": "Galway", "cork": "Cork",
    "belfast": "Belfast", "liverpool": "Liverpool", "manchester": "Manchester",
    "bristol": "Bristol", "leeds": "Leeds", "cardiff": "Cardiff", "york": "York",
    "tokyo": "Tokyo", "kyoto": "Kyoto", "osaka": "Osaka", "fukuoka": "Fukuoka",
    "kanazawa": "Kanazawa", "sapporo": "Sapporo", "nagoya": "Nagoya",
    "hiroshima": "Hiroshima", "seoul": "Seoul", "busan": "Busan", "pusan": "Busan",
    "taipei": "Taipei", "tainan": "Tainan", "kaohsiung": "Kaohsiung",
    "beijing": "Beijing", "peking": "Beijing", "shanghai": "Shanghai",
    "chengdu": "Chengdu", "xian": "Xi'an", "xi'an": "Xi'an", "guangzhou": "Guangzhou",
    "hanoi": "Hanoi", "hoi an": "Hoi An", "da nang": "Da Nang", "danang": "Da Nang",
    "hue": "Hue", "phnom penh": "Phnom Penh", "siem reap": "Siem Reap",
    "luang prabang": "Luang Prabang", "vientiane": "Vientiane", "yangon": "Yangon",
    "rangoon": "Yangon", "penang": "Penang", "george town": "George Town",
    "jakarta": "Jakarta", "yogyakarta": "Yogyakarta", "jogja": "Yogyakarta",
    "manila": "Manila", "cebu": "Cebu", "colombo": "Colombo", "kandy": "Kandy",
    "mumbai": "Mumbai", "bombay": "Mumbai", "delhi": "Delhi", "new delhi": "Delhi",
    "kolkata": "Kolkata", "calcutta": "Kolkata", "bangalore": "Bangalore",
    "bengaluru": "Bangalore", "chennai": "Chennai", "madras": "Chennai",
    "udaipur": "Udaipur", "jaipur": "Jaipur", "varanasi": "Varanasi",
    "pokhara": "Pokhara", "thimphu": "Thimphu", "tashkent": "Tashkent",
    "samarkand": "Samarkand", "bukhara": "Bukhara", "almaty": "Almaty",
    "bishkek": "Bishkek", "tehran": "Tehran", "isfahan": "Isfahan", "esfahan": "Isfahan",
    "shiraz": "Shiraz", "dubai": "Dubai", "abu dhabi": "Abu Dhabi", "doha": "Doha",
    "muscat": "Muscat", "amman": "Amman", "beirut": "Beirut", "petra": "Petra",
    "jerusalem": "Jerusalem", "tel aviv": "Tel Aviv", "cairo": "Cairo",
    "alexandria": "Alexandria", "luxor": "Luxor", "marrakech": "Marrakech",
    "marrakesh": "Marrakech", "fez": "Fez", "fes": "Fez", "casablanca": "Casablanca",
    "chefchaouen": "Chefchaouen", "tangier": "Tangier", "tunis": "Tunis",
    "dakar": "Dakar", "accra": "Accra", "lagos": "Lagos", "nairobi": "Nairobi",
    "addis": "Addis Ababa", "addis ababa": "Addis Ababa", "kampala": "Kampala",
    "kigali": "Kigali", "dar es salaam": "Dar es Salaam", "stone town": "Stone Town",
    "cape town": "Cape Town", "capetown": "Cape Town", "johannesburg": "Johannesburg",
    "joburg": "Johannesburg", "durban": "Durban", "windhoek": "Windhoek",
    "toronto": "Toronto", "montreal": "Montreal", "vancouver": "Vancouver",
    "quebec city": "Quebec City", "halifax": "Halifax", "calgary": "Calgary",
    "chicago": "Chicago", "boston": "Boston", "seattle": "Seattle",
    "portland": "Portland", "austin": "Austin", "denver": "Denver",
    "new orleans": "New Orleans", "nola": "New Orleans", "savannah": "Savannah",
    "philadelphia": "Philadelphia", "philly": "Philadelphia", "pittsburgh": "Pittsburgh",
    "san diego": "San Diego", "santa fe": "Santa Fe", "guanajuato": "Guanajuato",
    "oaxaca city": "Oaxaca City", "merida": "Merida", "mérida": "Merida",
    "puebla": "Puebla", "guadalajara": "Guadalajara", "antigua": "Antigua",
    "san jose": "San Jose", "panama city": "Panama City", "havana": "Havana",
    "la habana": "Havana", "cartagena": "Cartagena", "medellin": "Medellin",
    "medellín": "Medellin", "bogota": "Bogota", "bogotá": "Bogota", "quito": "Quito",
    "cuenca": "Cuenca", "lima": "Lima", "cusco": "Cusco", "cuzco": "Cusco",
    "arequipa": "Arequipa", "la paz": "La Paz", "sucre": "Sucre",
    "valparaiso": "Valparaiso", "valparaíso": "Valparaiso", "santiago": "Santiago",
    "montevideo": "Montevideo", "asuncion": "Asuncion", "salvador": "Salvador",
    "florianopolis": "Florianopolis", "curitiba": "Curitiba", "recife": "Recife",
    "sydney": "Sydney", "melbourne": "Melbourne", "brisbane": "Brisbane",
    "perth": "Perth", "adelaide": "Adelaide", "hobart": "Hobart",
    "auckland": "Auckland", "wellington": "Wellington", "queenstown": "Queenstown",
    "christchurch": "Christchurch", "suva": "Suva", "apia": "Apia",
    "paris": "Paris", "lyon": "Lyon", "marseille": "Marseille", "bordeaux": "Bordeaux",
    "toulouse": "Toulouse", "nice": "Nice", "strasbourg": "Strasbourg",
    "lille": "Lille", "nantes": "Nantes", "amsterdam": "Amsterdam",
    "rotterdam": "Rotterdam", "utrecht": "Utrecht", "ghent": "Ghent", "gent": "Ghent",
    "bruges": "Bruges", "brugge": "Bruges", "berlin": "Berlin", "hamburg": "Hamburg",
    "leipzig": "Leipzig", "dresden": "Dresden", "frankfurt": "Frankfurt",
    "stuttgart": "Stuttgart", "dusseldorf": "Dusseldorf", "düsseldorf": "Dusseldorf",
    "nuremberg": "Nuremberg", "heidelberg": "Heidelberg", "freiburg": "Freiburg",
    "zurich": "Zurich", "zürich": "Zurich", "geneva": "Geneva", "basel": "Basel",
    "bern": "Bern", "lucerne": "Lucerne", "salzburg": "Salzburg", "graz": "Graz",
    "innsbruck": "Innsbruck", "budapest": "Budapest", "brno": "Brno",
    "bratislava": "Bratislava", "madrid": "Madrid", "barcelona": "Barcelona",
    "malaga": "Malaga", "málaga": "Malaga", "rome": "Rome", "roma": "Rome",
    "venice": "Venice", "venezia": "Venice", "verona": "Verona", "bari": "Bari",
    "catania": "Catania", "lecce": "Lecce", "matera": "Matera", "bologna ": "Bologna",
}

# Cities spaCy reliably mislabels, usually because the name is also an English
# word or a plausible surname ("Split", "Nice", "Bath", "Mobile"). These are
# matched by exact string even when the entity label is wrong.
HARD_CITIES = {
    "split", "nice", "bath", "mobile", "reading", "hull", "derby", "bury",
    "wells", "hue", "york", "salvador", "santiago", "victoria", "florence",
}


# Explicit Wikipedia titles for cities whose bare name resolves to the wrong
# article. Disambiguation pages are detected automatically, but these are real
# articles about something else -- "Cork" is the material, "Washington" a short
# catch-all -- so the pageview count is wrong without being obviously broken.
#
# None means "refuse to guess": the city is scored on consensus alone rather
# than being credited with some unrelated article's traffic. Use it when the
# right target genuinely depends on the thread.
WIKI_TITLES: dict[str, str | None] = {
    "Cork": "Cork (city)",
    "Mendoza": "Mendoza, Argentina",
    "Luxembourg City": "Luxembourg City",
    "Tasmania": "Tasmania",
    "Austin": "Austin, Texas",
    "Providence": "Providence, Rhode Island",
    "Savannah": "Savannah, Georgia",
    "Charleston": "Charleston, South Carolina",
    "Rochester": "Rochester, New York",
    "Buffalo": "Buffalo, New York",
    "Kansas City": "Kansas City, Missouri",
    "Oakland": "Oakland, California",
    "Tucson": "Tucson, Arizona",
    "Sedona": "Sedona, Arizona",
    "Asheville": "Asheville, North Carolina",
    "Louisville": "Louisville, Kentucky",
    "Memphis": "Memphis, Tennessee",
    "Nashville": "Nashville, Tennessee",
    "Richmond": None,      # Virginia, California, or London
    "Birmingham": None,    # England or Alabama
    "Cambridge": None,     # England or Massachusetts
    "Split": "Split, Croatia",
    "Nice": "Nice",
    "Valencia": "Valencia",
    "Naples": "Naples",
    "Santa Fe": "Santa Fe, New Mexico",
    "Portland": "Portland, Oregon",
    "Columbus": None,      # threads mean Ohio or Indiana; one comment says "Columbus IN"
    "Washington": None,    # D.C. or the state, not decidable from a bare mention
    "Victoria": None,      # BC, Australia, or the Seychelles
    "Salvador": None,      # Brazil or El Salvador's capital
    "Alexandria": None,    # Egypt or Virginia
}
