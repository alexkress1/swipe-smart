# Swipe Smart

Shows calories, protein, carbs and fat for every item on today's Ohio State dining menus, ranked and filterable, using OSU Dining's own nutrition data (via Nutrislice).
Unofficial: not affiliated with or endorsed by The Ohio State University.

## How it works
- `index.html` is the whole site.
- `data.json` holds today plus the next 7 days of menus.
- `fetch_menus.py` rebuilds `data.json` from OSU's public menu feed. Items whose calories don't match their protein, carbs and fat are flagged and kept out of the rankings.
- `.github/workflows/refresh.yml` runs the script every morning and saves the new menus, so the site stays current with no upkeep.

## Hosting
GitHub Pages serves the site for free from the `main` branch (Settings → Pages → Deploy from a branch → `main` / root).
To refresh menus by hand: Actions tab → Refresh menus → Run workflow.
