# How cities sell themselves

**Website: [https://jz-17.github.io/interactive_destination_visualization/](https://jz-17.github.io/interactive_destination_visualization/)**

**Video: [watch on Google Drive](https://drive.google.com/file/d/1537-IoatMcMB5p5TCSbZlch0PnZdNiAa/view?usp=sharing)** (also in [`docs/demo-video.mp4`](docs/demo-video.mp4))

Process book: [`docs/process-book.docx`](docs/process-book.docx)

An interactive data story about how 50 cities describe themselves on their
official tourism websites. Pick a destination and the page shows what its site
talks about, how it sells itself, which words only it uses, and which cities
sound like it. You can then compare it with a second city, which opens a globe
where any two of the fifty can be put side by side.

## Run it locally

You need Node.js 18.13 or newer, which is SvelteKit's own floor. Tested on
18, 20, 22 and 23; the deploy workflow builds on 22.

```bash
npm install
npm run dev
```

Then open http://localhost:5173.

To build the static site into `build/` and preview it:

```bash
npm run build
npm run preview
```

## Libraries

The site:

- SvelteKit 2 and Svelte 5, built as a static site with `@sveltejs/adapter-static`
- Vite 6
- D3 7, for scales, CSV loading and map projections
- `topojson-client` and `world-atlas`, for country outlines on the map and globe

The data pipeline (Python 3.12): spaCy with the `en_core_web_sm` model,
vaderSentiment, Beautiful Soup and certifi. Setup is in
[`pipeline/README.md`](pipeline/README.md).

The facts about each place (`scripts/collect_ground.py`): the Python standard
library plus DuckDB (`pip install duckdb`), reading Wikidata, Wikipedia,
Open-Meteo and Overture Maps.

## What's where

| Path | Contents |
| --- | --- |
| `src/routes/+page.svelte` | The main page |
| `src/lib/` | One component per file. `data.js` loads the CSVs and works out everything the charts use. |
| `src/routes/board`, `prototype-a`, `prototype-b`, `story` | Earlier drafts, still served at their own URLs but not linked from the main page |
| `static/` | Files the site serves: `city_master.csv`, `pair_ranks.csv`, the downloadable `city_descriptions.csv` and two map outlines |
| `data/` | The dataset and its documentation ([`data/README.md`](data/README.md)) |
| `pipeline/` | The Python that scraped the sites and built the dataset |
| `scripts/collect_ground.py` | Adds the 18 facts about each place (population, airports, climate, places nearby) to `city_master.csv`. Run it after the pipeline. |
| `docs/` | The final process book (`process-book.docx`), the demo video (`demo-video.mp4`), the Milestone 6 write-up, screenshots and deploy notes |

## Data

`data/city_descriptions.csv` is the clean version: one row per city with its
country, category, tourism site and the text we read from it. This is the file
the site's download link offers. `data/city_master.csv` adds every computed
column plus 18 facts about each place (154 in all), and `data/pair_ranks.csv`
ranks every city against every other.
[`data/README.md`](data/README.md) explains each file, and
[`data/COLUMNS.md`](data/COLUMNS.md) describes every column.

## Deploying

Every push to `main` builds the site and publishes it to GitHub Pages through
`.github/workflows/deploy.yml`. See [`docs/DEPLOY.md`](docs/DEPLOY.md).
