// Opens every page in both languages at two widths. Usage: node tests/smoke.cjs [URL]   (needs Playwright)
const { chromium } = require('playwright');
const base = process.argv[2] ?? 'http://localhost:4173', shots = process.env.SHOTS;
(async () => {
  const browser = await chromium.launch(); let bad = 0; const fail = m => { bad++; console.log('FAIL', m); };
  await Promise.all(['sv', 'en'].flatMap(lang => [1280, 390].map(async width => {
    const page = await browser.newPage({ viewport: { width, height: 900 } }), where = `${lang} ${width}`;
    page.on('pageerror', e => fail(`${where} ${page.url()}: ${e.message}`));
    page.on('response', r => { if (r.status() >= 400) fail(`${r.status()} ${r.url()}`); });
    page.on('request', r => { if (!r.url().startsWith(base) && !/^(data|blob):/.test(r.url())) fail(`outside request ${r.url()}`); });
    await page.goto(base + (lang === 'sv' ? '/' : '/en/'), { waitUntil: 'networkidle' });
    if (await page.getAttribute('html', 'lang') !== lang) fail(`${where}: wrong lang`);
    for (const id of await page.$$eval('main', ms => ms.map(m => m.id))) {
      await page.evaluate(i => { location.hash = i; }, id); await page.waitForTimeout(250);
      const r = await page.evaluate(i => {
        const m = document.getElementById(i);
        return { shown: !m.hidden, one: document.querySelectorAll('main:not([hidden])').length, over: document.documentElement.scrollWidth - innerWidth,
          empty: [...m.querySelectorAll('.chart,.rows,.figs,#ulist,#umap')].filter(e => !e.innerHTML.trim()).map(e => e.id || e.className),
          nan: /NaN|undefined/.test(m.innerText), lang: document.querySelector('.lang').getAttribute('href') + '' };
      }, id);
      if (!r.shown || r.one !== 1) fail(`${where} #${id} does not show`);
      if (r.over > 1) fail(`${where} #${id} is ${r.over}px too wide`);
      if (r.empty.length) fail(`${where} #${id} empty: ${r.empty}`);
      if (r.nan) fail(`${where} #${id} shows NaN or undefined`);
      if (!r.lang.endsWith('#' + id)) fail(`${where} #${id}: the language link loses the page`);
      if (shots) await page.screenshot({ path: `${shots}/${lang}-${width}-${id}.png`, fullPage: true });
    }
    await page.close();
  })));
  await browser.close(); console.log(bad ? `${bad} failures` : 'All pages work'); process.exit(bad ? 1 : 0);
})();
