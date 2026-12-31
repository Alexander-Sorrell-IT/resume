/* Lobby, doors and hallways. HTML cards share one camera with the 3D hall, so they really hang in it. */
import { createHall } from './hall.js';
import { makeArt } from './art.js';
import './live_files.js';

const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const root = document.documentElement, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, k) => a + (b - a) * k;
const ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
const still = matchMedia('(prefers-reduced-motion: reduce)').matches, tall = () => innerWidth < innerHeight;
const U = 100, GOLD = '#e5a62e'; // 100 css px = 1 unit of hall
const remember = v => { try { localStorage.setItem(root.dataset.viewKey || 'resume-view', v); } catch (_) {} };
// With data-hall-pages each hallway has its own address, so a copied link previews that hallway.
const HOME = new URL('./', location.href).href, pages = 'hallPages' in root.dataset;
$$('a[href],[rel=icon]').forEach(a => { a.href = a.href; }); // the address changes while walking, so links must not depend on it
const address = (id, slug) => pages ? HOME + id + '/' + (slug ? '#' + slug : '') : '#' + (slug || id);
// Flat opens at the same project
$$('[data-flat]').forEach(a => { const base = a.getAttribute('href'); a.addEventListener('click', () => { remember('flat');
  const c = place === 'hall' ? here.cards[active] : null;
  const page = place === 'hall' && (c && c.el.dataset.page || !here.up && here.el.dataset.page); // the company site names its own pages
  a.href = page ? new URL(page, HOME).href : base + (place !== 'hall' ? '' : !c || c.stop ? here.id + '/' : c.end ? '#contact' : c.slug + '/'); }); });

let hall;
try { hall = createHall($('#hall')); } catch (err) { console.warn('3D is not available, opening Flat:', err.message); location.replace($('[data-flat]').href); throw err; }
if (!still) remember('dynamic');

/* ---------- one camera for both worlds ---------- */
const world = $('#world'), space = $('#space');
let persp = 1;
function fit() { persp = innerHeight / 2 / Math.tan(hall.cam.fov * Math.PI / 360); setGate(); world.style.perspective = persp + 'px'; }
addEventListener('resize', () => { fit(); setGate(); layout(); if (place === 'hall') park(want); });
const n6 = v => Math.abs(v) < 1e-6 ? 0 : +v.toFixed(6);
function aim() { const e = hall.cam.matrixWorldInverse.elements;
  space.style.transform = `translateZ(${persp}px) matrix3d(${[e[0], -e[1], e[2], 0, e[4], -e[5], e[6], 0, e[8], -e[9], e[10], 0, e[12] * U, -e[13] * U, e[14] * U, 1].map(n6)}) translate(${innerWidth / 2}px,${innerHeight / 2}px)`; }
/* put a card at x,y,z, turned ry */
function put(el, x, y, z, ry, s, o) { el.style.visibility = o < .02 ? 'hidden' : 'visible'; if (o < .02) return; el.style.opacity = o.toFixed(3); const c = Math.cos(ry) * s, d = Math.sin(ry) * s;
  el.style.transform = `translate(-50%,-50%) matrix3d(${[c, 0, -d, 0, 0, -s, 0, 0, d, 0, c, 0, x * U, y * U, z * U, 1].map(n6)})`; }

/* ---------- lobby ---------- */
const doors = $$('.door').map((el, i) => ({ el, i, id: el.dataset.hall, color: el.dataset.color }));
const MID = (doors.length - 1) / 2, ROWS = Math.ceil(doors.length / 2);
function doorAt(i) { return tall() ? { x: i === doors.length - 1 && i % 2 === 0 ? 0 : i % 2 ? 1.98 : -1.98, y: ROWS > 2 ? 5.4 - (i >> 1) * 3.08 : 4.5 - (i >> 1) * 3.2, z: 10 } : { x: (i - MID) * 5.1, y: 2.75, z: 10 + Math.abs(i - MID) * .55 }; }
// stand far enough back that every door fits the screen
const back = wide => wide / (2 * Math.tan(hall.cam.fov * Math.PI / 360) * hall.cam.aspect);
const lobbyPose = () => tall() ? { x: 0, y: 3.9, z: 10 + back(ROWS > 2 ? Math.max(8.1, 17.4 * hall.cam.aspect) : 8.1), sway: 1, smoke: .5 } : { x: 0, y: 3.7, z: 10 + Math.max(12, back(doors.length * 5.1 + 1)) + (MID - 1.5) * 4, sway: 1, smoke: .6 };
doors.forEach(d => { const on = () => { if (place === 'lobby') hall.accent(d.color); }, off = () => { if (place === 'lobby') hall.accent(GOLD); };
  d.el.addEventListener('pointerenter', on); d.el.addEventListener('focus', on); d.el.addEventListener('pointerleave', off); d.el.addEventListener('blur', off);
  d.el.addEventListener('click', e => { e.preventDefault(); visit(d.id); }); });

/* ---------- hallways ---------- */
const HOLD_Y = 2.7, STEP = 15, START = 4, HOLDAT = .8;
// a hallway can fork: each .way on its first card opens another hallway
const ways = $$('.way').map(el => ({ el, id: el.dataset.hall, color: el.dataset.color, up: el.closest('.card').dataset.in, veer: el.nextElementSibling ? -1 : 1 }));
const halls = [...doors, ...ways].map((d, i) => ({ ...d, i, name: d.el.dataset.name, fork: ways.some(w => w.up === d.id), cards: $$(`.card[data-in="${d.id}"]`).map((el, k) => ({ el, i: k, slug: el.dataset.slug, side: k % 2 ? 1 : -1, art: $('canvas', el), end: el.classList.contains('finale'), stop: el.classList.contains('end') })) }));
const allCards = halls.flatMap(h => h.cards);
allCards.forEach(c => { c.el.inert = true; });
let here = halls[0];
const last = () => here.cards.length - 1 + HOLDAT;
// glide 0: pause at each card; glide 1: pass them at an even speed
const camZ = (s, glide = 0) => { s = Math.max(0, s); const i = Math.floor(s); return START - mix(i + ease((s - i) / .62), s + .2 * clamp(s / .8), glide) * STEP; };
function setGate() { hall.gateAt(camZ(last()) - persp / U - 3); }
let inked = false; const fonts = Promise.all(['700 40px Poppins', '600 20px Poppins', '800 40px "Big Shoulders Display"', '500 20px "JetBrains Mono"'].map(f => document.fonts.load(f))).catch(() => {}).then(() => { inked = true; ink(); });
function ink() { if (inked) here.cards.forEach(c => { if (c.art && !c.paint) c.paint = makeArt(c.art, c.art.dataset.art, here.color); }); }
const track = $('#track'), title = $('#hallTitle'), map = $('#map'), dip = $('#dip');
let dots = [], active = -2;
function enterHall(h) { here = h; active = -2; root.style.setProperty('--c', h.color); $('b', title).textContent = h.name; allCards.forEach(c => { c.el.style.visibility = 'hidden'; c.el.inert = true; c.el.classList.remove('on'); });
  map.replaceChildren(...h.cards.map(c => { const b = document.createElement('button'); b.type = 'button'; b.innerHTML = `<span>${c.el.dataset.label || c.end ? c.el.dataset.label || 'Contact me or take a résumé' : c.stop ? 'End of the hall' : $('h2', c.el).textContent}</span><i></i>`; b.addEventListener('click', () => goCard(c.i)); return b; })); dots = $$('button', map); ink(); }
function setActive(i) { if (i === active) return; active = i; here.cards.forEach(c => { c.el.inert = c.i !== i; c.el.classList.toggle('on', c.i === i); }); dots.forEach((d, k) => { d.classList.toggle('on', k === i); k === i ? d.setAttribute('aria-current', 'true') : d.removeAttribute('aria-current'); });
  if (i >= 0 && place === 'hall') { const c = here.cards[i]; $('#say').textContent = c.el.dataset.label ? c.el.dataset.label : c.end ? 'Contact me or take a résumé' : c.stop ? 'End of the hall' : `${$('h2', c.el).textContent}, ${i + 1} of ${here.cards.length - 2}`; history.replaceState(null, '', address(here.id, c.stop ? '' : c.slug)); } }

/* A card fades in out of the dark, grows at an even rate, holds, then slides off. Nothing is visible before its turn. */
const IN = .62, OUT = .84;
/* only: draw just this card and leave the address and focus alone (used while travelling) */
function drawCards(s, rush, only) {
  const travel = only !== undefined;
  const p = hall.cam.position, D = persp / U, look = hall.cam.rotation.y, sm = tall(), calm = 1 - rush;
  here.cards.forEach(c => { if (travel && c.i !== only) { c.el.style.visibility = 'hidden'; return; }
    const k = clamp((s - c.i - .04) / (IN - .04)), out = c.end && !travel ? 0 : clamp((s - c.i - OUT) / .26);
    const o = ease(k / .5) * (1 - ease(out / .85)) * calm; if (o < .02) { c.el.style.visibility = 'hidden'; return; }
    const e = ease(k), grow = mix(.5, 1, e), dist = D / grow, off = c.side * ((1 - e) * (sm ? .9 : 3) + ease(out) * (sm ? 4 : 7));
    if (c.paint) c.paint(still ? 1 : clamp((k - .2) / .7));
    const sn = Math.sin(look), cs = Math.cos(look);
    put(c.el, p.x - sn * dist + cs * off, p.y - (sm ? .1 : .18) * grow, p.z - cs * dist - sn * off, look - c.side * ((1 - e) * .34 - out * .3), 1, o); });
  const i = Math.floor(s), u = s - i; if (!travel) setActive(u > .5 ? i : u < .1 && i > 0 ? i - 1 : -1);
  const t = trip ? (trip.card >= 0 || !trip.done ? 0 : ease(((performance.now() - trip.t0) / trip.ms - .6) / .35)) : travel && only >= 0 ? 0 : clamp(1 - s / .2);
  title.style.opacity = t; title.style.visibility = t ? 'visible' : 'hidden';
}

/* ---------- pace: the wheel picks WHERE to go, the walk there always keeps its own calm speed ---------- */
const span = () => root.scrollHeight - innerHeight, raw = () => clamp(scrollY / Math.max(1, span())) * last(), spot = i => i < 0 ? 0 : i + HOLDAT;
let want = -1, sNow = 0, vNow = 0, seen = 0, movedAt = 0, gliding = false, touching = false;
addEventListener('touchstart', () => { touching = true; }, { passive: true }); ['touchend', 'touchcancel'].forEach(t => addEventListener(t, () => { touching = false; movedAt = performance.now(); }, { passive: true }));
function park(i) { want = i; const y = spot(i) / last() * span(); lenis ? lenis.scrollTo(y, { immediate: true, force: true }) : scrollTo(0, y); seen = raw(); gliding = false; }
/* jumping past other cards is one smooth glide: this card leaves, the hall goes by, that card arrives */
let hop = null;
function goCard(i, now) {
  if (trip && !now) { if (!trip.done) return; endTrip(); }
  i = clamp(i, -1, here.cards.length - 1); const from = hop ? null : want, n = Math.abs(i - want); if (hop && hop.to === i) return; park(i);
  if (now || still) { hop = null; sNow = spot(i); vNow = 0; return; }
  if (!hop && n < 2) return;
  hop = { from, to: i, dir: i > active || from === null && camZ(spot(i)) < pose.z ? 1 : -1, z0: pose.z, z1: camZ(spot(i)), t0: performance.now(), ms: 1800 + 90 * n };
  dots.forEach((d, k) => d.classList.toggle('on', k === i));
}
const leave = (i, dir, k) => i < 0 ? drawCards(mix(0, .2, k), 0, -1) : drawCards(mix(i + HOLDAT, dir > 0 ? i + 1.1 : i + .04, k), 0, i);
const enter = (i, dir, k) => i < 0 ? drawCards(mix(.2, 0, k), 0, -1) : drawCards(dir > 0 ? mix(i + .04, i + .64, k) : mix(i + 1.1, i + HOLDAT, k), 0, i);
function drawHop(k) { const h = hop; if (h.from !== null && k < .36) leave(h.from, h.dir, k / .36); else if (k > .4) enter(h.to, h.dir, (k - .4) / .6); else drawCards(9, 0, -9); }
function walk(ms, dt) {
  const r = raw(); if (Math.abs(r - seen) > .002) { seen = r; movedAt = ms; gliding = true; }
  let goal = spot(want);
  if (gliding) { const d = r - goal; goal = r; // following the wheel
    if (ms - movedAt > 160 && !touching) { const n = here.cards.length - 1; // wheel stopped: settle on a card, a small nudge is enough to move on
      let to = want; if (d > .1) to = Math.max(want + 1, Math.round(r - HOLDAT)); else if (d < -.1) to = Math.min(want - 1, Math.round(r - HOLDAT)); park(clamp(to, -1, n)); goal = spot(want); } }
  if (still) { sNow = goal; return; }
  const gap = goal - sNow, far = Math.max(0, Math.abs(gap) - 1.3), top = .4 + far * 1.6;   // cards per second
  const v = clamp(gap * 3, -top, top); vNow += (v - vNow) * (1 - Math.exp(-dt / 160)); sNow += vNow * dt / 1000;
  if (Math.abs(goal - sNow) < .0006 && Math.abs(vNow) < .01) { sNow = goal; vNow = 0; } sNow = clamp(sNow, 0, last());
}

/* ---------- moving between lobby and hallways ---------- */
let place = 'lobby', trip = null, lenis = null, lastMs = 0;
function endTrip() { trip = null; dip.style.opacity = 0; if (place === 'hall' && lenis) { lenis.start(); lenis.resize(); } }
if (!still && window.Lenis) { lenis = new Lenis({ duration: .9 }); lenis.stop(); }
function layout() { track.style.height = place === 'hall' ? (here.cards.length * 110 + 100) + 'vh' : '100vh'; if (lenis) lenis.resize(); }
function show(p) { place = p; root.dataset.place = p; layout(); const inHall = p === 'hall';
  doors.forEach(d => { d.el.inert = inHall; }); map.inert = !inHall; $('#lobbyText').inert = inHall;
  $$('.nav [data-hall]').forEach(a => { const on = inHall && a.dataset.hall === (here.up || here.id); a.classList.toggle('on', on); on ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'); }); if (!inHall) { setActive(-1); root.style.removeProperty('--c'); } hall.accent(inHall ? here.color : GOLD); }
function visit(id, card = -1, push = true) {
  const h = halls.find(x => x.id === id); setMenu(false); if (!h) { lobby(false); return; }
  const picked = card < 0; if (picked && h.fork) card = 0;
  history[push ? 'pushState' : 'replaceState'](null, '', address(id, picked ? '' : h.cards[card].slug));
  if (place === 'hall' && here === h) { if (trip && !trip.done) endTrip(); goCard(card); return; }
  const from = place, atEnd = place === 'hall' && active === here.cards.length - 1, arrive = () => { enterHall(h); show('hall'); goCard(card, true); };
  if (still || (from === 'lobby' && (!picked || !root.classList.contains('ready')))) { trip = null; arrive(); lenis && lenis.start(); return; }
  lenis && lenis.stop();
  if (from === 'lobby') { arrive(); trip = { kind: 'in', t0: performance.now(), ms: 2300, door: halls.find(x => x.id === h.up) || h, done: true, card }; }
  else { const veer = h.up === here.id && active === 0 ? h.veer : 0; if (veer) here.cards[0].side = -veer; pass(1, atEnd ? 13 : 9, card, arrive, () => ({ z: START })); trip.veer = veer * 4; }
}
/* leave one room and arrive in another without losing speed: the second half starts exactly as fast as the first half ends */
function pass(dir, run, card, arrive, to) { trip = { kind: 'pass', t0: performance.now(), ms: run > 9 ? 2300 : 1900, dir, run, card, arrive, to, at: { ...pose }, leaving: hop ? null : want, done: false }; hop = null; }
function lobby(push = true) { setMenu(false); if (push) history.pushState(null, '', HOME); if (place === 'lobby') return; lenis && lenis.stop();
  const arrive = () => { show('lobby'); scrollTo(0, 0); allCards.forEach(c => { c.el.style.visibility = 'hidden'; }); }; if (still) { trip = hop = null; arrive(); } else pass(-1, 9, -1, arrive, lobbyPose); }
$$('[data-lobby]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); lobby(); }));
$$('.nav [data-hall],#menu [data-hall],.card [data-hall]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); visit(a.dataset.hall); }));
function route() { const id = decodeURIComponent(location.hash.slice(1)) || (pages ? location.href.slice(HOME.length).split(/[/?#]/)[0] : ''); if (box.open) box.close(); if (!id) return place === 'hall' && lobby(false); const h = halls.find(x => x.cards.some(c => c.slug === id)); h ? visit(h.id, h.cards.find(c => c.slug === id).i, false) : visit(id, -1, false); }
addEventListener('popstate', route);

let pose = lobbyPose();
const rush = () => ease((Math.abs(vNow) - .55) / .4);
function stand(ms, dt) {
  const inside = z => ({ x: 0, y: HOLD_Y, z, sway: .32, smoke: .35, level: true });
  if (trip) { const t = trip, k = (ms - t.t0) / t.ms;
    if (k >= .5 && t.kind === 'pass' && !t.done) { t.done = true; t.arrive(); lenis && lenis.stop(); }
    if (k >= 1) endTrip();
    else if (t.kind === 'pass') { dip.style.opacity = ease((.11 - Math.abs(k - .5)) / .1);
      if (!t.done) { const e = ease(k * 2); return { ...inside(t.at.z - t.dir * t.run * 4 * k * k), x: mix(t.at.x, t.veer || 0, e), y: mix(t.at.y, HOLD_Y, e), sway: mix(t.at.sway, .32, e) }; }
      const p = { ...inside(START), ...t.to() }, q = 2 - 2 * k; if (t.card >= 0) p.z = camZ(sNow); return { ...p, z: p.z + t.dir * t.run * q * q }; }
    else if (t.kind === 'in') { const a = lobbyPose(), d = doorAt(t.door.i), e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2, one = ease(e / .62), two = ease((e - .5) / .3);
      return { x: mix(mix(a.x, d.x, one), 0, two), y: mix(mix(a.y, Math.max(1.3, d.y), one), HOLD_Y, two), z: mix(a.z, t.card >= 0 ? camZ(sNow) : START, e), sway: 1 - e * .68, smoke: mix(a.smoke, .35, e), level: k > .8 }; } }
  if (place === 'lobby') return lobbyPose();
  if (hop) { const k = (ms - hop.t0) / hop.ms; if (k < 1) return inside(mix(hop.z0, hop.z1, k * k * k * (k * (k * 6 - 15) + 10))); sNow = spot(hop.to); vNow = 0; hop = null; }
  if (!box.open) walk(ms, dt); return inside(camZ(sNow, rush()));
}
function frame(ms) {
  requestAnimationFrame(frame); if (document.hidden) { lastMs = 0; return; } const dt = lastMs ? Math.min(ms - lastMs, 60) : 16; lastMs = ms;
  if (lenis) lenis.raf(ms); pose = stand(ms, dt); hall.frame(ms, pose, still); aim();
  const z = hall.cam.position.z; doors.forEach(d => { const p = doorAt(d.i), gap = z - p.z; put(d.el, p.x, p.y, p.z, tall() ? 0 : -(d.i - MID) * .1, 1, gap < .4 ? 0 : clamp(gap / 3.2) * (place === 'hall' && trip && trip.kind === 'pass' ? 0 : 1)); });
  if (place === 'hall') { const k = trip ? (ms - trip.t0) / trip.ms : 0;
    if (trip && !trip.done) { if (trip.leaving !== null) leave(trip.leaving, trip.dir, clamp(k / .36)); else drawCards(9, 0, -9); }
    else if (trip && trip.card >= 0) enter(trip.card, 1, clamp((k - .5) / .5)); else if (hop) drawHop((ms - hop.t0) / hop.ms); else drawCards(sNow, trip ? 0 : rush()); }
  autoTick(ms, dt);
}

/* ---------- auto walk: stops at every card long enough to read it, then moves on, hallway after hallway ---------- */
const autoBtn = $('#auto'); let auto = false, held = 0;
function setAuto(on) { auto = on; held = 0; autoBtn.setAttribute('aria-pressed', on); $('span', autoBtn).textContent = on ? 'Pause' : 'Auto walk'; autoBtn.style.setProperty('--p', 0); }
const readTime = c => c < 0 ? 900 : 3200 + $('.txt,.mid', here.cards[c].el).textContent.trim().split(/\s+/).length * 110;
function autoTick(ms, dt) {
  if (!auto || trip || hop || box.open || document.activeElement.matches('input') || root.classList.contains('menu-open')) return;
  if (place === 'lobby') { visit(halls[0].id); return; }
  if (Math.abs(sNow - spot(want)) > .15) { held = 0; return; } // still arriving
  const need = readTime(want); held += dt; autoBtn.style.setProperty('--p', clamp(held / need).toFixed(3)); if (held < need) return;
  held = 0; if (want < here.cards.length - 1) goCard(want + 1); else if (here.i < halls.length - 1) visit(halls[here.i + 1].id); else setAuto(false);
}
autoBtn.addEventListener('click', () => setAuto(!auto));
// the visitor always wins: any scroll, swipe, key or pick stops it
['wheel', 'touchmove'].forEach(t => addEventListener(t, () => { if (auto && !box.open) setAuto(false); }, { passive: true }));
addEventListener('keydown', e => { if (auto && !box.open && /^(Arrow|Page|Escape|Home|End)/.test(e.key)) setAuto(false); }, true);
addEventListener('click', e => { if (auto && e.target.closest('#map,.nav,#menu,.door,[data-lobby],.card [data-hall]')) setAuto(false); }, true);

/* ---------- details ---------- */
const box = $('#details'); let opener = null;
const read = id => { $('#detailsBody').innerHTML = $('#t-' + id).innerHTML; $('#details .in').scrollTop = 0; const f = $('.pick', box); if (f) pick(f); };
/* résumé picker: job, then which side (General only), then the file; opens on the job that fits this hallway */
function pick(f) {
  const fit = place === 'hall' && JSON.parse(f.dataset.fits)[here.id]; if (fit) f.elements.job.value = fit;
  const update = () => { const general = f.elements.job.value === 'general', on = $(`[name=${general ? 'side' : 'job'}]:checked`, f); $('[data-side]', f).hidden = !general;
    $('[data-getting]', f).textContent = `You're getting: ${on.nextElementSibling.textContent}`;
    $$('[data-ext]', f).forEach(a => { a.href = new URL(f.dataset.files, HOME).href + on.dataset.stem.split('/').map(encodeURIComponent).join('/') + a.dataset.ext; }); };
  f.addEventListener('change', update); f.addEventListener('submit', e => e.preventDefault()); update();
}
$$('[data-open]').forEach(b => b.addEventListener('click', () => { opener = b; if (b.closest('#menu')) { setMenu(false); opener = mbtn; } read(b.dataset.open); lenis && lenis.stop(); box.showModal(); }));
box.addEventListener('click', e => { const b = e.target.closest('[data-open]'); if (b) { read(b.dataset.open); $('[data-close]', box).focus(); } }); // one piece leads to another
box.addEventListener('click', e => { if (e.target === box || e.target.closest('[data-close]')) box.close(); });
box.addEventListener('close', () => { if (lenis && place === 'hall') lenis.start(); opener && opener.focus({ preventScroll: true }); });

/* ---------- menu, keys, small things ---------- */
const menu = $('#menu'), mbtn = $('#menuBtn');
function setMenu(o) { root.classList.toggle('menu-open', o); menu.inert = !o; mbtn.setAttribute('aria-expanded', o); mbtn.textContent = o ? 'Close' : 'Menu'; if (o) $('a', menu).focus(); }
mbtn.addEventListener('click', () => setMenu(!root.classList.contains('menu-open')));
addEventListener('keydown', e => { if (box.open || e.target.closest?.('input') || e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.key === 'Escape') { if (root.classList.contains('menu-open')) { setMenu(false); mbtn.focus(); } else if (place === 'hall') here.up ? visit(here.up) : lobby(); return; }
  if (place !== 'hall' || trip) return; const next = ['ArrowDown', 'ArrowRight', 'PageDown'].includes(e.key), prev = ['ArrowUp', 'ArrowLeft', 'PageUp'].includes(e.key); if (!next && !prev) return;
  e.preventDefault(); goCard(want + (next ? 1 : -1)); });
/* swipe and wheel are plain page scrolling, nothing is trapped */

fit(); enterHall(halls[0]); show('lobby'); if (location.hash) route(); requestAnimationFrame(frame); root.classList.add('ready');
window.__site = { hall, state: () => ({ place, hall: here.id, active, want, s: sNow, v: vNow, trip: !!trip, hop: !!hop, auto, z: pose.z, dip: +dip.style.opacity || 0, ...hall.info() }) };
