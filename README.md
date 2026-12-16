# Mushroom Archive

Search every listing on vintage-mushroom.net, sold and available, with sold prices. A static site on Netlify whose data refreshes itself every day through GitHub Actions, with no server to run.

![Python](https://img.shields.io/badge/Python-scraper-blue) ![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-daily%20cron-black) ![Netlify](https://img.shields.io/badge/Netlify-hosting-00C7B7)

## How it works
1. `scrape.py` crawls the shop and **merges** changes into `data.json`, so sold items keep their history and sold price.
2. A scheduled GitHub Actions workflow runs the scraper daily and commits the new data.
3. Netlify redeploys on each commit, and `index.html` loads `data.json` and searches it entirely in the browser.

## Files

- `index.html` – the search page (loads `data.json`)
- `scrape.py` – crawls the shop and merges changes into `data.json`
- `.github/workflows/update.yml` – runs `scrape.py` daily and commits the new data

Run an update by hand from the repo's **Actions** tab → "Daily listing update" → **Run workflow**.
