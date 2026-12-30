# Svensk energikarta / Swedish Energy Map

Vad skulle kunna sänka elpriset i södra Sverige? Sajten spelar upp verkliga timpriser från 2025 och 2026 med en sak ändrad i taget: batteriparker, kärnkraft, vindkraft, gaskraft, ledningar, slutna gränser eller nya prisregler.

What could bring down power prices in southern Sweden? The site replays real hourly prices from 2025 and 2026 with one thing changed at a time: battery parks, nuclear, wind, gas plants, power lines, closed borders or new pricing rules.

Swedish is the default language, at `/`. English is at `/en/`.

## Run it

Needs Node 20.11 or newer. There is nothing to install.

```bash
npm run build      # writes dist/
npm run preview    # http://localhost:4173, needs Python 3
npm run smoke      # opens every page in both languages, needs Playwright and a running preview
```

`dist/` is plain static files, with no server, account, cookies or tracking. The one outside request is on the Prices page: if a reader asks to see a day hour by hour, the browser fetches that day from elprisetjustnu.se. `SITE_URL` sets the address used in links for search engines.

## Where things are

| Folder | What |
|---|---|
| `content/pages.html` | All pages, in English |
| `content/lang/sv/` | Swedish texts, one file per page, keyed by the English text. `scripts.mjs` covers the charts and `data.json` the list of heavy users |
| `content/lang/site.json` | Title, description and footer in both languages |
| `site/` | Chart scripts, styles, pictures and data |
| `model/` | The price model behind the estimates, in Python |
| `scripts/build.mjs` | Builds both languages. It stops if a text has no Swedish version |
| `scripts/fetch_prices.py`, `scripts/price_data.mjs` | Download the hourly prices and production from their sources, and turn them into the averages in `site/prices.json` |
| `scripts/import_artifact.py` | Brings in new versions of the pages from the original working document |

`content/pages.html`, `content/base.css` and most of `site/` are replaced by each import while the project is being moved here, so for now please open an issue rather than editing those files. Swedish texts can be corrected directly.

In Swedish texts, `<1>…</1>` marks a link or bold text from the English original. Keep the marks around the matching words.

## How sure are the numbers?

The prices are real. What a change *would have done* to them is a model estimate, and each page says how it was tested and what is missing. They are not forecasts. The analysis was made with the help of AI, so check a figure against its source before relying on it. The price model is in [`model/`](model/), without its input data, which belongs to others.

## Data and credits

The hourly price files are not included, because their sources decide who may pass them on. `python3 scripts/fetch_prices.py` downloads them to `model/data/`, and `node scripts/price_data.mjs model/data` makes the averages again.

The licence below covers this project's own code, texts and pictures. It does not cover the data, which belongs to its sources.

| What | Source | Terms |
|---|---|---|
| Averages of hourly spot prices, `prices.json` | [elprisetjustnu.se](https://www.elprisetjustnu.se), which takes them from [ENTSO-E](https://transparency.entsoe.eu) | elprisetjustnu.se says its prices may be used for any purpose. ENTSO-E and the power exchange have terms of their own, so check before reusing them |
| Averages and daily totals of production and consumption, same file | [eSett Open Data](https://opendata.esett.com) | Open data, no licence text found |
| Industry use per municipality, municipal boundaries | [Statistics Sweden (SCB)](https://www.scb.se) | Statistics are CC0 |
| Heavy electricity users, `se4-users.json` | Company reports and permit decisions, linked one by one on the page | Facts with a source each |
| Overpass typeface | [The Overpass Project Authors](https://github.com/RedHatOfficial/Overpass) | SIL Open Font License 1.1, see `content/fonts/OFL.txt` |

Other sources are linked where they are used.

## License

[GNU Affero General Public License v3.0](LICENSE). If you run a changed version for others, you must offer them its source.
