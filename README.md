# Route 1 Live

Live at https://route1live.sugarbizmusic.com/ (formerly North Shore Music Calendar). The CNAME file sets that address; keep it.

A one-page calendar of upcoming live music at clubs, breweries and bars around eastern Massachusetts (Metro North, Boston, Metro South, MetroWest) and New Hampshire.

Filter by region, venue, town or tracked band, search by band name, and tap a town, venue or band to see just its shows. Tap the heart on a show to save it (saves stay in your own browser).

## Files

- `index.html`: the page. It loads `shows.json` from the same folder, so it works as a static site (for example with GitHub Pages).
- `shows.json`: the compact show list the page reads.
- `data/raw/`: venue listings as scanned, one line per show.
- `data/shows-full.json`: every show with all its fields (links, source page, scan time).
- `data/band_links.json`: Instagram or Facebook links for known bands.
- `scripts/build.py`: rebuilds both JSON files from `data/raw/`.
- `SOURCES.md`: which venues are scanned, how to read each site, and notes on tracked bands.

## Search and sharing

- `index.html` carries the title, description, canonical address, Open Graph and Twitter card tags, and schema.org data (WebSite, Organization, and MusicEvent entries for promos and the next 60 shows, added when the page loads).
- `og-image.png` is the share picture. `robots.txt`, `sitemap.xml` and `llms.txt` describe the site for search and AI crawlers; `scripts/build.py` refreshes the sitemap date on each scan.
- The admin page is marked noindex and is not listed in the sitemap or robots.txt.

## Venue, town, region and band pages

`scripts/pages.py` builds static pages from shows.json and promos.json: `regions/<slug>/`, `towns/<slug>/`, `venues/<slug>/`, `bands/<slug>/`, the directory pages `regions/`, `towns/`, `venues/`, `bands/` and `calendars/`, the calendar feeds in `cal/` (all, per region, per venue, per band), and `sitemap.xml`. `scripts/build.py` runs it at the end of every scan, so these folders are generated: don't edit them by hand, change `scripts/pages.py` or `pages.css` instead. To rebuild only the pages (for example after a promos.json change), run `python3 scripts/pages.py`.

## Updating

Every step of an update, including how to read each venue's site and how to push, is in `SOURCES.md` under "How a scheduled run works". In short: rescan into `data/raw/`, run `python3 scripts/build.py`, then pull, keep the `CNAME` file, commit and push.

Prices and times can change, so check the venue's page before you go.

## Promoted events

promos.json holds promoted events shown to everyone (gold listings with their own event page: thumbnail, details, up to 4 photos, YouTube video, social, venue and ticket buttons, Save to calendar and Share). A promo hides the regular listing for the same band on the same day. Promos added from the page's Admin menu stay in that browser until they are copied into promos.json. Scans never change promos.json.
