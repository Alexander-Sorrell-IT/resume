/* Flat site: draws the project pictures, keeps numbers live, and remembers the Flat / 3D choice. */
import { makeArt } from '../explore/x/art.js';
const $$ = s => [...document.querySelectorAll(s)];
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const remember = v => { try { localStorage.setItem('resume-view', v); } catch (err) { console.warn('View choice not saved:', err.message); } };
remember('flat');
$$('[data-3d]').forEach(a => a.addEventListener('click', () => remember('dynamic')));

document.fonts.ready.then(() => {
  const seen = new IntersectionObserver(list => list.forEach(e => {
    if (!e.isIntersecting) return;
    seen.unobserve(e.target);
    const paint = makeArt(e.target, e.target.dataset.art, getComputedStyle(e.target).getPropertyValue('--c').trim());
    if (still) { paint(1); return; }
    const t0 = performance.now(), step = t => { const k = Math.min(1, (t - t0) / 700); paint(Math.max(0, k)); if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }), { rootMargin: '0px 0px -8% 0px' });
  $$('canvas[data-art]').forEach(c => seen.observe(c));
});

if (document.querySelector('[data-dl]')) {
  let tries = 0;
  const poll = setInterval(() => {
    const live = window.ResumeTelemetry;
    if (!live) { if (++tries > 80) clearInterval(poll); return; }
    clearInterval(poll);
    live.pypi.concat(live.npm).forEach(p => $$(`[data-dl="${p.package}"]`).forEach(e => { e.textContent = p.downloads_lifetime.toLocaleString('en-US'); }));
  }, 250);
}
