// Opens every page in both languages at two widths (and dark mode), plus interactive checks and 404.
// Usage: node tests/smoke.cjs [URL]   (needs Playwright)
const { chromium } = require('playwright');
const base = process.argv[2] ?? 'http://localhost:4173', shots = process.env.SHOTS;
(async () => {
  const browser = await chromium.launch(); let bad = 0; const fail = m => { bad++; console.log('FAIL', m); };
  await Promise.all(['sv', 'en'].flatMap(lang => [1280, 390].map(async width => {
    const context = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: width === 390 && lang === 'en' ? 'dark' : 'light' });
    const page = await context.newPage(), where = `${lang} ${width}`;
    page.on('pageerror', e => fail(`${where} ${page.url()}: ${e.message}`));
    page.on('console', m => { if (m.type() === 'error') fail(`${where} console.error: ${m.text()}`); });
    page.on('response', r => { if (r.status() >= 400) fail(`${r.status()} ${r.url()}`); });
    page.on('request', r => { if (!r.url().startsWith(base) && !/^(data|blob):/.test(r.url())) fail(`outside request ${r.url()}`); });
    await page.goto(base + (lang === 'sv' ? '/' : '/en/'), { waitUntil: 'networkidle' });
    if (await page.getAttribute('html', 'lang') !== lang) fail(`${where}: wrong lang`);
    const ids = await page.$$eval('main', ms => ms.map(m => m.id));
    for (const id of ids) {
      await page.evaluate(i => { location.hash = i; }, id); await page.waitForTimeout(250);
      const r = await page.evaluate(i => {
        const m = document.getElementById(i);
        // Check element-level right-edge overflow (body { overflow-x: clip } masks documentElement.scrollWidth)
        const over = Math.max(
          document.documentElement.scrollWidth - innerWidth,
          ...[...m.querySelectorAll('.plate, .card, .rows, h1, h2')].map(el => el.getBoundingClientRect().right - innerWidth)
        );
        const brokenImgs = [...m.querySelectorAll('img')].filter(img => img.complete && img.naturalWidth === 0).map(img => img.getAttribute('src'));
        const badSvg = [...m.querySelectorAll('svg [points]')].some(el => /NaN|undefined|Infinity/.test(el.getAttribute('points') || ''));
        const activeTab = document.querySelector('.tabs:not([hidden]) a[aria-current]');
        const badAriaCurrent = activeTab ? activeTab.getAttribute('aria-current') !== 'page' : false;
        const cDayHiddenBtn = i === 'prices' && document.getElementById('cDay')?.getAttribute('role') === 'img' && !!document.querySelector('#cDay button');
        return {
          shown: !m.hidden, one: document.querySelectorAll('main:not([hidden])').length, over,
          empty: [...m.querySelectorAll('.chart,.rows,.figs,#ulist,#umap,#cities,#mixT,#longT,#dayT')].filter(e => !e.innerHTML.trim()).map(e => e.id || e.className),
          nan: /NaN|undefined|Infinity/.test(m.innerText) || badSvg,
          brokenImgs, badAriaCurrent, cDayHiddenBtn,
          lang: document.querySelector('.lang').getAttribute('href') + ''
        };
      }, id);
      if (!r.shown || r.one !== 1) fail(`${where} #${id} does not show`);
      if (r.over > 2) fail(`${where} #${id} overflows viewport by ${Math.round(r.over)}px`);
      if (r.empty.length) fail(`${where} #${id} empty: ${r.empty}`);
      if (r.nan) fail(`${where} #${id} shows NaN, Infinity, or undefined`);
      if (r.brokenImgs.length) fail(`${where} #${id} broken images: ${r.brokenImgs}`);
      if (r.badAriaCurrent) fail(`${where} #${id} aria-current is not "page"`);
      if (r.cDayHiddenBtn) fail(`${where} #prices #cDay has role="img" while containing a button`);
      if (!r.lang.endsWith('#' + id)) fail(`${where} #${id}: the language link loses the page`);
      if (shots) await page.screenshot({ path: `${shots}/${lang}-${width}-${id}.png`, fullPage: true });
    }
    // Interactive spot checks on desktop
    if (width === 1280) {
      await page.evaluate(() => { location.hash = 'nuclear'; }); await page.waitForTimeout(150);
      await page.click('#nArea button[data-z="3"]'); await page.click('#nDraw');
      await page.evaluate(() => { location.hash = 'prices'; }); await page.waitForTimeout(150);
      await page.click('#area button[data-v="se3"]'); await page.click('#year button[data-v="2025"]');
    }
    await context.close();
  })));
  // Check 404.html renders cleanly
  const p404 = await browser.newPage();
  const resp404 = await p404.goto(base + '/404.html', { waitUntil: 'networkidle' });
  if (!resp404 || resp404.status() >= 400) fail('404.html failed to load');
  await p404.close();
  await browser.close(); console.log(bad ? `${bad} failures` : 'All pages work'); process.exit(bad ? 1 : 0);
})();
