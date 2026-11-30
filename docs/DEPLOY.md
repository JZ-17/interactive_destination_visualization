# Deploying

The build is plain static files: no server and no environment variables.

## GitHub Pages

Every push to `main` runs `.github/workflows/deploy.yml`, which builds the site
and publishes it. In the repo settings, **Pages > Build and deployment > Source**
must be set to **GitHub Actions**.

The pages:

- `https://jz-17.github.io/interactive_destination_visualization/`: the main page
- `.../board/`, `.../prototype-a/`, `.../prototype-b/`, `.../story/`: earlier
  drafts, not linked from the main page

## Why it works under a sub-path

The site is served from `/interactive_destination_visualization/`, not the
domain root. So files are fetched through SvelteKit's `base` (see `asset()` in
`src/lib/data.js`), and `svelte.config.js` sets `paths.relative: true`. A path
starting with `/` would 404.

`appDir` is `app` instead of the default `_app`, because some hosts reserve
names starting with an underscore. The workflow also writes `.nojekyll` so Pages
serves every file.
