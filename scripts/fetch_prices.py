"""Downloads hourly prices, production and consumption for the four Swedish price areas from their sources.

Usage: python3 scripts/fetch_prices.py [FOLDER] [LAST_DAY]     (defaults: model/data and 2026-12-27; starts at 2025-01-01)
Writes se1.csv to se4.csv, which scripts/price_data.mjs reads, and sweden-hourly-electricity-2025-2026.csv, which the model reads.
Prices come from elprisetjustnu.se, which takes them from ENTSO-E. Production and consumption come from eSett Open Data.
The files belong to their sources: check the terms before you pass them on.
"""
import collections, csv, datetime as dt, json, pathlib, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / 'model/data')
last = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date(2026, 12, 27)
first, day, hour, utc, tz = dt.date(2025, 1, 1), dt.timedelta(1), dt.timedelta(hours=1), dt.timezone.utc, ZoneInfo('Europe/Stockholm')
AREAS = dict(SE1='10Y1001A1001A44P', SE2='10Y1001A1001A45N', SE3='10Y1001A1001A46L', SE4='10Y1001A1001A47J')
KINDS = ['hydro', 'nuclear', 'wind', 'windOffshore', 'solar', 'thermal', 'energyStorage', 'other']


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'python'}), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            error = e
            time.sleep(2 * (i + 1))
    sys.exit(f'Could not fetch {url}: {error}')


def when(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(utc)


days = [first + i * day for i in range((last - first).days + 1)]
months = [(a, min(a + 30 * day, last + day)) for a in days[::30]]
tasks = [('price', z, f'https://www.elprisetjustnu.se/api/v1/prices/{d:%Y/%m-%d}_{z}.json') for z in AREAS for d in days]
tasks += [(k, z, f'https://api.opendata.esett.com/{k}/Aggregate?start={a - day}T00:00:00.000Z&end={b}T00:00:00.000Z&mba={c}&resolution=hour')
          for k in ('EXP16', 'EXP15') for z, c in AREAS.items() for a, b in months]
price, made, used = collections.defaultdict(list), {}, {}
with ThreadPoolExecutor(6) as pool:
    for (kind, z, _), rows in zip(tasks, pool.map(lambda t: get(t[2]), tasks)):
        for r in rows:
            if kind == 'price':
                a, b = when(r['time_start']), when(r['time_end'])
                price[z, a.replace(minute=0)].append(((b - a).total_seconds(), r['SEK_per_kWh'], r['EUR_per_kWh']))
            elif kind == 'EXP16':
                made[z, when(r['timestampUTC'])] = r
            else:
                used[z, when(r['timestampUTC'])] = -r['total']

out.mkdir(parents=True, exist_ok=True)
start = dt.datetime.combine(first, dt.time(), tz).astimezone(utc)
end = dt.datetime.combine(last + day, dt.time(), tz).astimezone(utc)
hours = [start + i * hour for i in range(int((end - start) / hour))]
names = ['hydro', 'nuclear', 'wind', 'solar', 'thermal', 'storage_and_other']
with open(out / 'sweden-hourly-electricity-2025-2026.csv', 'w', newline='') as f:
    full = csv.writer(f)
    full.writerow(['hour_start_utc', 'hour_start_swedish_time', 'price_area', 'price_sek_per_kwh', 'price_eur_per_kwh', 'hydro_mwh', 'nuclear_mwh', 'wind_onshore_mwh',
                   'wind_offshore_mwh', 'solar_mwh', 'thermal_mwh', 'storage_mwh', 'other_mwh', 'total_production_mwh', 'consumption_mwh'] + [n + '_pct' for n in names])
    small = {z: ['ore_per_kwh,hydro,nuclear,wind,solar,thermal,other,consumption'] for z in AREAS}
    for h in hours:
        for z in AREAS:
            q = price.get((z, h))
            if not q:
                sys.exit(f'No price for {z} at {h}')
            seconds = sum(x[0] for x in q)
            if seconds <= 0:
                sys.exit(f'Zero-duration price intervals for {z} at {h}')
            if abs(seconds - 3600) > 1:
                print(f'Warning: {z} at {h} covers {seconds:.0f}s (expected 3600s)', file=sys.stderr)
            sek, eur = (sum(x[0] * x[i] for x in q) / seconds for i in (1, 2))
            row = [f'{h:%Y-%m-%dT%H:%MZ}', h.astimezone(tz).isoformat(timespec='minutes'), z, round(sek, 5), round(eur, 5)]
            g = [made[z, h].get(k) or 0.0 for k in KINDS] if (z, h) in made else None
            if g is not None and (z, h) in used and used[z, h] is not None and sum(g) > 0:
                t, six = sum(g), [g[0], g[1], g[2] + g[3], g[4], g[5], g[6] + g[7]]
                full.writerow(row + [round(x, 2) for x in g] + [round(t, 2), round(used[z, h], 2)] + [round(100 * x / t, 1) for x in six])
                small[z].append(f'{sek * 100:.2f},' + ','.join(f'{x:.0f}' for x in six) + f',{used[z, h]:.0f}')
            else:
                full.writerow(row + [''] * 16)
                small[z].append(f'{sek * 100:.2f},,,,,,,')
for z, lines in small.items():
    (out / f'{z.lower()}.csv').write_text('\n'.join(lines) + '\n')
print(f'{len(hours)} hours per area in {out}')
