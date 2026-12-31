// Files Swedish texts by page and drops those no page uses any more. Usage: node scripts/tidy_texts.mjs [extra.json]
import fs from 'node:fs';
import { translate } from './segments.mjs';
const dir = new URL('../content/lang/sv/', import.meta.url), keep = ['data.json'];
const all = {};
for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.json') && !keep.includes(f)).sort()) Object.assign(all, JSON.parse(fs.readFileSync(new URL(f, dir))));
if (process.argv[2]) Object.assign(all, JSON.parse(fs.readFileSync(process.argv[2])));
const seen = new Set(), missing = [];
const html = fs.readFileSync(new URL('../content/pages.html', import.meta.url), 'utf8');
for (const part of html.split(/(?=<main id=)/)) {
  const id = part.match(/^<main id="([\w-]+)"/)?.[1] ?? 'nav', out = {};
  translate(part, k => { if (!seen.has(k)) { seen.add(k); if (k in all) out[k] = all[k]; else missing.push(k); } return k; });
  fs.writeFileSync(new URL(`${id}.json`, dir), JSON.stringify(out, null, 1) + '\n');
}
for (const f of fs.readdirSync(dir).filter(f => f.endsWith(".json") && !keep.includes(f) && !html.includes(`<main id="${f.slice(0, -5)}"`) && f !== "nav.json")) fs.unlinkSync(new URL(f, dir));
console.log(`${seen.size} texts, ${missing.length} without their own translation, ${Object.keys(all).filter(k => !seen.has(k)).length} dropped`);
missing.forEach(k => console.log('  ' + k));
