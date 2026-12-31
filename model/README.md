# The price model

A simple model of the Nordic power market and its neighbours, **15 price areas** (`SE1`–`SE4`, `NO1`–`NO4`, `FI`, `DK1`, `DK2`, `DE`, `PL`, `LT`, `NL`; `NO5` is downloaded into `X.pkl` and folded into `NO1`–`NO4` shares, and `FI-LT` uses `FI-EE` flow as a Baltic proxy), hour by hour through 2025 and 2026. It starts from the real prices and works out how much they move when one thing changes: more nuclear, more wind, wider lines, less use. The pages on the site get their estimates from here.

It is an estimate, not a forecast. The weakest part is how much Ringhals means for the lines south.

## What is here

| File | What it does |
|---|---|
| `paths.py` | Centralises `HERE`, `DATA` (`ENERGY_DATA`), and `OUT` (`ENERGY_OUT`) paths |
| `model.py` | The model itself. `run(extra=..., cap=..., dispatch=...)` returns new prices. `ringhals(gw)` gives the line capacity that comes with output at Ringhals |
| `par.json` | The fitted parameters (re-run `calibrate.py` after model changes once `model/data/` is present) |
| `calibrate.py`, `measured_slopes.py`, `check.py` | Fit the parameters to how real prices moved, and check them |
| `bt.py` | The quick fixes and most other options. `python3 bt.py 'saving\|mid'` runs one case (writes `hours.npz` in `kr/kWh`) |
| `mc.py` | All uncertain values drawn together (`mc 1000`), and cheaper or dearer gas (`gas`) |
| `backtest.py`, `fleet.py` | The six closed reactors kept running (writes `nuclear-hours.npz` in `EUR/MWh`) |
| `roadmap.py`, `roadmap_costs.py` | The plan for 1, 2, 5 and 10 years, and cost against value |
| `reg.py`, `cal.py`, `cal2.py`, `cmp2.py` | Test against real reactor stops. Run them in that order. `cmp.py` is an earlier comparison module imported by `cmp2.py` |
| `sav.py` | Weather-corrected power use in SE4 since 2017. Run it from a folder holding SMHI temperature files `t{st}-corrected-archive.csv` and `t{st}-latest-months.csv` for stations `52350` (Malmö), `64510` (Växjö), and `62040` (Halmstad) |
| `line_limits.py` | Diagnostic stdout probe of JAO Nordic Flow-Based CNEC limits for sample Dec 2026 days (does not write files) |
| `umm_download.py`, `umm_rebuild.py` | Download Nord Pool reactor outage messages and turn them into hourly availability |
| `prepare_data.py` | Turns raw downloads + `sweden-hourly-electricity-2025-2026.csv` into `data/X.pkl` |
| `fuel_prices.json` | Monthly gas (TTF) and carbon (EUA) prices, some estimated |
| `expected.json` | Snapshot of `bt.py` results for comparison (re-generate after re-calibrating `par.json` with local data) |

The wind, home battery and closed-border calculations are not here yet.

## Run it

Needs Python 3.9+ with `numpy`, `pandas` and `scipy` (no external `curl` binary needed; scripts use stdlib `urllib.request`). Input is read from `model/data/` and results go to `model/out/`. Set `ENERGY_DATA` and `ENERGY_OUT` to use other folders.

The input data is **not included**, because it belongs to others and the terms for sharing it have not been settled. Build them in this order:

| Step / File | Made by | From |
|---|---|---|
| 1. `sweden-hourly-electricity-2025-2026.csv` | `python3 ../scripts/fetch_prices.py` | elprisetjustnu.se (ENTSO-E) and eSett Open Data |
| 2. `X.pkl` | `prepare_data.py RAWDIR data/X.pkl` | Step 1 CSV + raw JSON files below |
| 3. `open-reactors-availability.pkl` | `umm_download.py`, then `umm_rebuild.py` | Nord Pool UMM outage messages |

`prepare_data.py` reads these JSON files from `RAWDIR`, one per year (`2025`, `2026`). There is no download script for them yet:

- `p_AREA_YEAR.json` for the 16 areas `SE1 SE2 SE3 SE4 DK1 DK2 DE-LU NO1 NO2 NO3 NO4 NO5 FI PL LT NL`: hourly prices from [Energy-Charts](https://api.energy-charts.info) (`price`, CC BY 4.0)
- `g_COUNTRY_YEAR.json` for `de`, `no`, `fi` and `pl`: production and use from Energy-Charts (`public_power`, CC BY 4.0)
- `x_COUNTRY_YEAR.json` for `se`, `no`, `fi` and `de`: cross-border flows from Energy-Charts (`cbpf`, CC BY 4.0)
- `dg_YEAR.json`: Danish production and exchange, dataset `GenerationProdTypeExchange` from [Energinet](https://www.energidataservice.dk)

Other sources: line limits from [JAO](https://publicationtool.jao.eu/nordic/), daily temperatures from [SMHI](https://www.smhi.se/data) (CC BY 4.0).
