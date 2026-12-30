# The price model

A simple model of the Nordic power market and its neighbours, 16 price areas, hour by hour through 2025 and 2026. It starts from the real prices and works out how much they move when one thing changes: more nuclear, more wind, wider lines, less use. The pages on the site get their estimates from here.

It is an estimate, not a forecast. The weakest part is how much Ringhals means for the lines south.

## What is here

| File | What it does |
|---|---|
| `model.py` | The model itself. `run(extra=..., cap=..., dispatch=...)` returns new prices. `ringhals(gw)` gives the line capacity that comes with output at Ringhals |
| `par.json` | The fitted parameters |
| `calibrate.py`, `measured_slopes.py`, `check.py` | Fit the parameters to how real prices moved, and check them |
| `bt.py` | The quick fixes and most other options. `python3 bt.py 'saving\|mid'` runs one case |
| `mc.py` | All uncertain values drawn together (`mc 1000`), and cheaper or dearer gas (`gas`) |
| `backtest.py`, `fleet.py` | The six closed reactors kept running |
| `roadmap.py`, `roadmap_costs.py` | The plan for 1, 2, 5 and 10 years, and cost against value |
| `reg.py`, `cal.py`, `cal2.py`, `cmp2.py` | Test against real reactor stops. Run them in that order. `cmp.py` is an earlier comparison that `cmp2.py` builds on |
| `sav.py` | Weather-corrected power use in SE4 since 2017. Run it from an empty folder holding the SMHI temperature files |
| `line_limits.py`, `umm_download.py` | Download line limits and reactor outage messages |
| `umm_rebuild.py`, `prepare_data.py` | Turn the raw downloads into the model's input |
| `fuel_prices.json` | Monthly gas and carbon prices, some of them estimated |
| `expected.json` | The results of `bt.py` that the site uses, to compare with |

The wind, home battery and closed-border calculations are not here yet.

## Run it

Needs Python 3 with numpy, pandas and scipy. Input is read from `model/data/` and results go to `model/out/`. Set `ENERGY_DATA` and `ENERGY_OUT` to use other folders.

The input data is **not included**, because it belongs to others and the terms for sharing it have not been settled. The model needs these files:

| File | Made by | From |
|---|---|---|
| `X.pkl` | `prepare_data.py RAWDIR data/X.pkl` | See below |
| `open-reactors-availability.pkl` | `umm_download.py`, then `umm_rebuild.py` | Nord Pool outage messages |
| `sweden-hourly-electricity-2025-2026.csv` | No script here yet | elprisetjustnu.se and eSett Open Data. The site's `se1.csv` to `se4.csv` hold the same hours in fewer columns |

`prepare_data.py` reads these JSON files from `RAWDIR`, one per year. There is no download script for them yet:

- `p_AREA_YEAR.json`: hourly prices per area, from the `price` service of [Energy-Charts](https://api.energy-charts.info)
- `g_COUNTRY_YEAR.json` for `de`, `no`, `fi` and `pl`: production and use, from its `public_power` service
- `x_COUNTRY_YEAR.json` for `se`, `no`, `fi` and `de`: cross-border flows, from its `cbpf` service
- `dg_YEAR.json`: Danish production and use, dataset `GenerationProdTypeExchange` from [Energinet](https://www.energidataservice.dk)

Other sources: line limits from [JAO](https://publicationtool.jao.eu/nordic/), temperatures from [SMHI](https://www.smhi.se/data).
