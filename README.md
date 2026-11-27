# Mushroom Archive

Search every listing on vintage-mushroom.net, sold and available, with sold prices.

- `index.html` – the search page (loads `data.json`)
- `scrape.py` – crawls the shop and merges changes into `data.json`
- `.github/workflows/update.yml` – runs `scrape.py` daily and commits the new data

Run an update by hand from the repo's **Actions** tab → "Daily listing update" → **Run workflow**.
