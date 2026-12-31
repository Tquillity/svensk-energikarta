// Card pictures: each card-*.svg is drawn in layers (g data-depth, 0 = far, 1 = near). The layers are stacked so the
// camera can pan when the mouse is over the card. Without this script the picture is simply a still image.
(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const build = async img => {
    let svg;
    try {
      const r = await fetch(img.getAttribute('src'));
      if (!r.ok) return;
      svg = new DOMParser().parseFromString(await r.text(), 'image/svg+xml').documentElement;
    } catch { return; }
    const groups = [...svg.querySelectorAll('g[data-depth]')];
    if (!groups.length) return;
    const stage = document.createElement('span');
    stage.className = 'stage';
    stage.setAttribute('aria-hidden', 'true');
    for (const g of groups) {
      const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      s.setAttribute('viewBox', '-100 0 1280 720');
      s.style.setProperty('--d', g.dataset.depth);
      s.append(document.importNode(g, true));
      stage.append(s);
    }
    img.parentNode.append(stage);
  };
  const near = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { near.unobserve(e.target); build(e.target.querySelector('img')); }
  }), { rootMargin: '300px' });
  const seen = matchMedia('(hover: none)').matches &&
    new IntersectionObserver(es => es.forEach(e => e.target.classList.toggle('pan', e.isIntersecting)), { threshold: .75 });
  document.querySelectorAll('.card img[src$=".svg"]').forEach(img => {
    const box = document.createElement('span');
    box.className = 'shot';
    img.replaceWith(box);
    box.append(img);
    near.observe(box);
    if (seen) return seen.observe(box);
    const host = box.closest('.subcard') || box.closest('.card');
    const mine = t => t.closest('.subcard, .card') === host;
    const set = on => box.classList.toggle('pan', on);
    host.addEventListener('mouseover', e => set(mine(e.target)));
    host.addEventListener('mouseleave', () => set(false));
    host.addEventListener('focusin', e => set(mine(e.target) && e.target.matches(':focus-visible')));
    host.addEventListener('focusout', () => set(false));
  });
})();
