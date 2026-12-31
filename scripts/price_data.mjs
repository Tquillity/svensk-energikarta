// Turns hourly prices and production into the averages the Prices page draws.
// Usage: node scripts/price_data.mjs FOLDER   (FOLDER holds se1.csv to se4.csv, see scripts/fetch_prices.py). Writes site/prices.json.
// The hourly files belong to their sources and stay out of the repository.
import fs from 'node:fs';
import path from 'node:path';

const H = 36e5, T0 = Date.UTC(2024, 11, 31, 23), avg = a => a.reduce((x, y) => x + y, 0) / a.length, r2 = x => +x.toFixed(2);
const lastSunday = (y, m) => { const d = new Date(Date.UTC(y, m + 1, 0, 1)); return d - d.getUTCDay() * 864e5; };
const local = i => { // Swedish local time
  const t = T0 + i * H, y = new Date(t + H).getUTCFullYear(), d = new Date(t + (t >= lastSunday(y, 2) && t < lastSunday(y, 9) ? 2 : 1) * H);
  return { y: d.getUTCFullYear(), m: d.getUTCMonth(), h: d.getUTCHours(), k: d.toISOString().slice(0, 10) };
};
const load = a => fs.readFileSync(path.join(process.argv[2], a + '.csv'), 'utf8').trim().split('\n').slice(1).map((l, i) => {
  const c = l.split(','), g = c[1] === '' ? null : c.slice(1, 7).map(Number);
  return { ...local(i), p: +c[0], g, c: g ? +c[7] : null };
});
const SEASONS = { all: () => true, winter: r => [11, 0, 1].includes(r.m), summer: r => [5, 6, 7].includes(r.m) }, night = h => h >= 22 || h < 6;
const group = R => { const d = {}; for (const r of R) (d[r.k] ??= []).push(r); return d; };
const total = R => { const g = [0, 0, 0, 0, 0, 0]; for (const r of R) r.g.forEach((v, j) => { g[j] += v; }); return g.map(Math.round); };

const out = { from: '2025-01-01', areas: {} };
let se4;
for (const a of ['se1', 'se2', 'se3', 'se4']) {
  const R = load(a), years = {};
  for (const y of [2025, 2026]) {
    const Y = R.filter(r => r.y === y), o = years[y] = {};
    for (const [s, f] of Object.entries(SEASONS)) {
      const F = Y.filter(f), made = F.filter(r => r.g), W = [...made].sort((p, q) => p.g[2] - q.g[2]), n = W.length / 4, hours = [...Array(24).keys()];
      o[s] = {
        p: hours.map(h => r2(avg(F.filter(r => r.h === h).map(r => r.p)))), // average price by hour of day
        night: r2(avg(F.filter(r => night(r.h)).map(r => r.p))), day: r2(avg(F.filter(r => !night(r.h)).map(r => r.p))),
        mix: hours.map(h => total(made.filter(r => r.h === h))), use: Math.round(made.reduce((t, r) => t + r.c, 0)), // MWh
        wind: [0, 1, 2, 3].map(i => r2(avg(W.slice(Math.round(i * n), Math.round((i + 1) * n)).map(r => r.p)))), // average price, calm hours to windy
      };
    }
    const gaps = Array.from({ length: 12 }, () => []);
    for (const [k, d] of Object.entries(group(Y))) { const p = d.map(r => r.p).sort((x, z) => x - z); gaps[+k.slice(5, 7) - 1].push(avg(p.slice(-4)) - avg(p.slice(0, 4))); }
    o.gap = gaps.map(g => r2(avg(g))); o.gapYear = r2(avg(gaps.flat()));
    o.runs = [0, 0, 0, 0]; // hours above 2 kr, by length of the spell
    let run = 0;
    for (const r of [...Y, { p: 0 }]) if (r.p > 200) run++; else if (run) { o.runs[[4, 12, 24, Infinity].findIndex(m => run <= m)] += run; run = 0; }
  }
  const days = Object.values(group(R));
  out.areas[a] = { ...years, days: days.map(d => { const g = d.every(r => r.g); return [r2(avg(d.map(r => r.p))), ...g ? [...total(d), Math.round(d.reduce((t, r) => t + r.c, 0))] : []]; }) };
  if (a === 'se4') se4 = R;
}
const D = group(se4), keys = Object.keys(D), P = k => D[k].map(r => r.p);
out.to = keys.at(-1);
out.long = keys.filter(k => k >= '2026-10-01').map(k => [k, ...[avg(P(k)), Math.min(...P(k)), Math.max(...P(k))].map(r2)]);
out.weeks = [];
for (let i = keys.findIndex(k => new Date(k + 'T12:00Z').getUTCDay() === 1); i + 7 <= keys.length; i += 7) {
  const q = keys.slice(i, i + 7), p = q.flatMap(P), ends = f => avg(q.map(k => avg(f(P(k).sort((x, y) => x - y)))));
  out.weeks.push([q[0], q[6], ...[avg(p), ends(d => d.slice(0, 4)), ends(d => d.slice(-4)), Math.max(...p)].map(r2), p.filter(v => v > 200).length]);
}
out.weeks = out.weeks.sort((x, y) => y[2] - x[2]).slice(0, 8);
fs.writeFileSync(new URL('../site/prices.json', import.meta.url), JSON.stringify(out) + '\n');
