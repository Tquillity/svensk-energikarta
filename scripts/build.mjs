// Builds the static site in dist/: Swedish at /, English at /en/. Run: node scripts/build.mjs
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { translate } from './segments.mjs';
import svScripts from '../content/lang/sv/scripts.mjs';

const root = path.resolve(import.meta.dirname, '..'), at = (...p) => path.join(root, ...p);
const read = (...p) => fs.readFileSync(at(...p), 'utf8');
const URL_ = process.env.SITE_URL ?? 'https://swedish-energy-map.vercel.app';
const REPO = 'https://github.com/Tquillity/svensk-energikarta';
const problems = [], reused = {};

// Swedish texts, by English segment. When only the numbers in a text have changed, the old translation is reused with the new ones.
const memory = {}, byShape = {};
const NUM = /\d+(?:,\d{3})*(?:\.\d+)?/g;
const shape = s => s.replace(/<[^>]*>/g, m => m.replace(/\d/g, 'x')).replace(NUM, '#');
const numbers = s => s.replace(/<[^>]*>/g, '').match(NUM) ?? [];
const swedish = n => n.replace(/,(?=\d{3})/g, ' ').replace('.', ',');
for (const f of fs.readdirSync(at('content/lang/sv')).filter(f => f.endsWith('.json')))
  for (const [k, v] of Object.entries(JSON.parse(read('content/lang/sv', f)))) { memory[k] = v; byShape[shape(k)] ??= [k, v]; }
function sv(key) {
  if (key in memory) return memory[key];
  const near = byShape[shape(key)];
  if (near) {
    const old = numbers(near[0]).map(swedish), now = numbers(key).map(swedish), swap = {};
    let ok = old.every((n, i) => (swap[n] ??= now[i]) === now[i]);
    const seen = new Set();
    // Spaces in translations may be plain or non-breaking.
    const out = near[1].split(/(<[^>]*>)/).map(p => p[0] === '<' ? p : p.replace(/\d+(?:[ \u00a0\u202f]\d{3}(?!\d))*(?:,\d+)?/g, n => {
      const k = n.replace(/[\u00a0\u202f]/g, ' ');
      if (!(k in swap)) { ok = false; return n; }
      seen.add(k); return swap[k];
    })).join('');
    if (ok && Object.keys(swap).every(k => seen.has(k) || swap[k] === k)) return reused[key] = out;
  }
  problems.push(`No Swedish text for: ${key}`);
  return key;
}
const svNumber = s => s.replace(/(\d),(?=\d{3}(?!\d))/g, '$1\u00a0').replace(/(\d)\.(?=\d)/g, '$1,').replace(/(\d)%/g, '$1\u00a0%');
// Keep a number together with its unit and its thousands.
const tidy = s => s.replace(/(\d) (?=\d{3}(?!\d))/g, '$1\u00a0').replace(/(\d) (?=(%|kr|öre|MW|GW|GWh|TWh|MWh|kWh|kV)(?![\p{L}]))/gu, '$1\u00a0');

function script(name, code) {
  for (const [from, to] of svScripts[name] ?? []) {
    if (!code.includes(from)) problems.push(`${name}: not found in the code: ${from}`);
    code = code.replaceAll(from, () => to);
  }
  return code.replace(/\.toFixed\((\d)\)/g, ".toFixed($1).replace('.',',')");
}
const users = JSON.parse(read('site/se4-users.json'));
const svUsers = users.map(u => Object.fromEntries(Object.entries(u).map(([k, v]) =>
  [k, ['n', 'sector', 'src', 'note', 'year'].includes(k) && /\p{L}/u.test(v) ? tidy(sv(v)) : v])));

const dist = at('dist');
fs.rmSync(dist, { recursive: true, force: true });
fs.mkdirSync(path.join(dist, 'assets/fonts'), { recursive: true });
const put = (file, data) => { fs.mkdirSync(path.dirname(path.join(dist, file)), { recursive: true }); fs.writeFileSync(path.join(dist, file), data); };
const css = [], js = [];
for (const f of fs.readdirSync(at('site'))) {
  if (f.endsWith('.css')) css.push(f);
  else if (f.endsWith('.js')) js.push(f);
  else if (f !== 'se4-users.json') fs.copyFileSync(at('site', f), path.join(dist, 'assets', f));
}
for (const f of fs.readdirSync(at('content/fonts'))) fs.copyFileSync(at('content/fonts', f), path.join(dist, 'assets/fonts', f));
const style = [read('content/base.css'), ...css.map(f => read('site', f)), read('content/site.css')].join('\n');
put('assets/style.css', style);

const site = JSON.parse(read('content/lang/site.json')), pages = read('content/pages.html');
const order = JSON.parse(read('content/scripts.json'));
for (const f of js) if (!order.includes(f)) problems.push(`${f} is not in content/scripts.json`);
for (const lang of ['sv', 'en']) {
  const s = site[lang], other = lang === 'sv' ? 'en' : 'sv', home = l => l === 'sv' ? '/' : '/en/';
  put(`assets/${lang}/se4-users.json`, JSON.stringify(lang === 'sv' ? svUsers : users));
  let code = '';
  for (const f of order) {
    let c = read('site', f);
    if (lang === 'sv') c = script(f, c);
    // Data files live under /assets, and the list of heavy users has one copy per language.
    if (f === 'prices.js') c = must(f, c, "get('prices.json')", "get('/assets/prices.json')");
    if (f === 'users.js') c = must(f, c, 'fetch(f)', `fetch('/assets/'+(f==='se4-users.json'?'${lang}/':'')+f)`);
    code += c + '\n';
  }
  code += "{const a=document.querySelector('.lang'),b=a.href,f=()=>a.href=b+location.hash;addEventListener('hashchange',f);f()}\n";
  put(`assets/${lang}/app.js`, code);
  const body = (lang === 'sv' ? translate(pages, k => tidy(sv(k)), svNumber) : pages).replace(/(<img[^>]*? src=")(?!https?:|\/)/g, '$1/assets/');
  const v = file => `/assets/${file}?v=${createHash('sha256').update(fs.readFileSync(path.join(dist, 'assets', file))).digest('hex').slice(0, 10)}`;
  put(lang === 'sv' ? 'index.html' : 'en/index.html', `<!DOCTYPE html>
<html lang="${lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${s.title}</title>
<meta name="description" content="${s.description}">
<link rel="canonical" href="${URL_}${home(lang)}">
<link rel="alternate" hreflang="sv" href="${URL_}/"><link rel="alternate" hreflang="en" href="${URL_}/en/"><link rel="alternate" hreflang="x-default" href="${URL_}/">
<meta property="og:title" content="${s.title}"><meta property="og:description" content="${s.description}"><meta property="og:type" content="website"><meta property="og:url" content="${URL_}${home(lang)}"><meta property="og:locale" content="${lang === 'sv' ? 'sv_SE' : 'en_GB'}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%2313242e'/%3E%3Cpath d='M18 4 8 18h7l-2 10 11-15h-7z' fill='%23bfe3ee'/%3E%3C/svg%3E">
<link rel="stylesheet" href="${v('style.css')}"></head><body>
<header class="site"><a class="name" href="#start">${s.name}</a><a class="lang" href="${home(other)}" hreflang="${other}" lang="${other}">${s.other}</a></header>
${body}
<footer class="foot">${s.foot.map(t => `<p>${t.replace('{repo}', REPO)}</p>`).join('')}</footer>
<script src="${v(lang + '/app.js')}"></script>
</body></html>
`);
}
put('404.html', `<!DOCTYPE html>
<html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sidan finns inte</title><link rel="stylesheet" href="/assets/style.css"></head><body>
<main><section class="band sea"><h1>Sidan finns inte</h1><p><a href="/">Till Svensk energikarta</a></p><p lang="en">This page does not exist. <a href="/en/">Go to the Swedish Energy Map</a></p></section></main>
</body></html>
`);
function must(f, code, from, to) {
  if (!code.includes(from)) problems.push(`${f}: not found in the code: ${from}`);
  return code.replace(from, () => to);
}
// Texts whose numbers were filled in automatically: read them through, then run scripts/tidy_texts.mjs with this file to keep them.
if (process.env.REUSED) fs.writeFileSync(process.env.REUSED, JSON.stringify(reused, null, 1));
if (problems.length) {
  console.error([...new Set(problems)].join('\n') + `\n${new Set(problems).size} problems`);
  process.exit(1);
}
console.log('Built dist/ in Swedish and English');
