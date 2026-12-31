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

`dist/` is plain static files, with no server, account, cookies or tracking. The one outside request is on the Prices page: if a reader asks to see a day hour by hour, the browser fetches that day from elprisetjustnu.se. `SITE_URL` sets the public URL used in canonical/sitemap links, and `REPO_URL` overrides the GitHub source link in the footer (for AGPL-3.0 forks).

## Where things are

| Folder | What |
|---|---|
| `content/pages.html` | All pages, in English |
| `content/base.css`, `content/site.css`, `content/scripts.json` | Base/frame styles and ordered list of chart scripts |
| `content/lang/sv/` | Swedish texts (per-page JSONs + `nav.json`; shared strings live in the first page where they appear), `scripts.mjs` for charts, and `data.json` for heavy users |
| `content/lang/site.json` | Title, description and footer in both languages |
| `site/` | Chart scripts, styles, pictures and data |
| `model/` | The price model behind the estimates, in Python |
| `scripts/build.mjs`, `scripts/segments.mjs`, `scripts/tidy_texts.mjs` | Static site builder, `<1>…</1>` segment translator, and translation tidier. Build stops on missing translations or broken inline marks |
| `scripts/fetch_prices.py`, `scripts/price_data.mjs` | Download the hourly prices and production from their sources, and turn them into the averages in `site/prices.json` |
| `scripts/import_artifact.py` | Brings in new versions of the pages from the original working document |
| `tests/smoke.cjs`, `vercel.json` | Playwright smoke test and Vercel hosting/security headers |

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
| Averages and daily totals of production and consumption, same file | [eSett Open Data](https://opendata.esett.com) | Published under eSett Open Data Terms of Use |
| European hourly prices, production and cross-border flows (model input) | [Energy-Charts / Fraunhofer ISE](https://api.energy-charts.info) | CC BY 4.0 |
| Daily temperatures for weather correction (model input) | [SMHI](https://www.smhi.se/data) | CC BY 4.0 |
| Reactor outage schedules (`site/nuclear.js` & model input) | [Nord Pool UMM](https://umm.nordpoolgroup.com) | Nord Pool REMIT / UMM terms |
| Danish production and exchange (model input) | [Energinet Energi Data Service](https://www.energidataservice.dk) | Open data (Energinet terms) |
| Nordic flow-based line limits (diagnostic probe) | [JAO Publication Tool](https://publicationtool.jao.eu/nordic/) | JAO terms |
| Industry use per municipality, municipal boundaries | [Statistics Sweden (SCB)](https://www.scb.se) | Statistics are CC0 |
| Bidding-zone municipality splits (`se4-kommuner.json`) | [natomraden.se](https://www.natomraden.se) | Public reference |
| Heavy electricity users, `se4-users.json` | Company reports and permit decisions, linked one by one on the page | Facts with a source each |
| Overpass typeface | [The Overpass Project Authors](https://github.com/RedHatOfficial/Overpass) | SIL Open Font License 1.1, see `content/fonts/OFL.txt` (shipped at `/assets/fonts/OFL.txt`) |

Other sources are linked where they are used.

## License

Copyright (c) 2026 Mikael Sundh (Tquillity).
Licensed under the [GNU Affero General Public License v3.0](LICENSE). If you run a changed version for others, you must offer them its source (set `REPO_URL` when deploying a fork).
