// Splits a page into translatable segments. Inline tags become numbered marks (<1>…</1>), so links
// and markup stay out of the translations and a changed link never makes a translation stale.
const INLINE = new Set(['a', 'strong', 'b', 'em', 'i', 'small', 'span', 'sup', 'sub', 'br']);
const ATTRS = /(?<=[\s])(alt|aria-label|title)="([^"]*)"/g;
const hasLetters = s => /\p{L}/u.test(s.replace(/<[^>]*>|&(?:#x[0-9a-f]+|#\d+|\w+);/gi, ''));
const name = t => t.match(/^<\/?([a-z0-9]+)/i)?.[1].toLowerCase();

/** Calls tr(key) for every segment and returns the page with the answers put in. Text without letters goes to num. */
export function translate(html, tr, num = s => s) {
  const tokens = html.match(/<!--[\s\S]*?-->|<(script|style)\b[\s\S]*?<\/\1>|<[^>]+>|[^<]+/g) ?? [];
  let out = '', run = [];
  const flush = () => {
    let a = 0, b = run.length;
    const blank = t => !t.startsWith('<') && !t.trim();
    // Leave blanks and tags that wrap the whole run outside the segment.
    for (;;) {
      while (a < b && blank(run[a])) a++;
      while (b > a && blank(run[b - 1])) b--;
      if (b - a > 2 && run[a][0] === '<' && run[a][1] !== '/' && name(run[a]) !== 'br' && closing(a, b) === b - 1) { a++; b--; } else break;
    }
    const mid = run.slice(a, b), text = mid.join('');
    if (!hasLetters(text)) out += run.map(t => t[0] === '<' ? attrs(t) : num(t)).join('');
    else {
      const open = [], tags = {}; let n = 0;
      const key = mid.map(t => {
        if (t[0] !== '<') return t.replace(/\s+/g, ' ');
        if (name(t) === 'br') { tags['b' + ++n] = t; return `<b${n}>`; }
        if (t[1] !== '/') { tags[++n] = attrs(t); open.push(n); return `<${n}>`; }
        const k = open.pop(); tags['/' + k] = t; return `</${k}>`;
      }).join('');
      const lead = key.match(/^\s*/)[0], tail = key.match(/\s*$/)[0];
      const used = new Map();
      const got = tr(key.trim()).replace(/<(\/?b?\d+)>/g, (_, k) => {
        if (!(k in tags)) throw Error(`Unknown mark <${k}> in: ${key}`);
        used.set(k, (used.get(k) ?? 0) + 1);
        return tags[k];
      });
      for (const k of Object.keys(tags)) {
        if (used.get(k) !== 1) throw Error(`Expected mark <${k}> once (got ${used.get(k) ?? 0}) in translation of: ${key}`);
      }
      out += run.slice(0, a).map(attrs).join('') + lead + got + tail + run.slice(b).map(attrs).join('');
    }
    run = [];
  };
  const closing = (a, b) => { let d = 0; for (let i = a; i < b; i++) { if (run[i][0] !== '<' || name(run[i]) === 'br') continue; d += run[i][1] === '/' ? -1 : 1; if (!d) return i; } return -1; };
  const attrs = t => (t[0] !== '<' || t.startsWith('<!--') || /^<(script|style)\b/i.test(t)) ? t : t.replace(ATTRS, (m, k, v) => hasLetters(v) ? `${k}="${tr(v).replace(/"/g, '&quot;')}"` : m);
  for (const t of tokens) {
    if (t[0] !== '<' || INLINE.has(name(t))) run.push(t);
    else { flush(); out += attrs(t); }
  }
  flush();
  return out;
}
