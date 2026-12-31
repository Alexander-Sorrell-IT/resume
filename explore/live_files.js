/* Every résumé link on the 3D and Flat pages: the file is built in the visitor's browser with the counts it just pulled. */
const here = f => new URL(f, import.meta.url).href;
const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1); // same rule as lens.js: plain saved file
let builder;
const load = () => builder ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = here('resume_export.js'); s.onload = () => ok(window.ResumeExport); s.onerror = () => { builder = null; no(new Error('resume_export.js did not load')); }; document.head.append(s); });
const saved = url => { const a = document.createElement('a'); a.href = url; a.download = ''; a.dataset.saved = ''; document.body.append(a); a.click(); a.remove(); };

document.addEventListener('click', async e => {
  const a = e.target.closest('a[download]:not([data-saved])'), kind = a && /\.(pdf|docx)$/.exec(a.href)?.[1];
  if (!kind || ios || e.ctrlKey || e.metaKey || e.shiftKey) return;
  e.preventDefault(); if (a.ariaBusy === 'true') return;
  const url = a.href, label = a.textContent; a.ariaBusy = 'true'; a.textContent = 'Building…';
  try {
    const x = await load(), live = await x.liveNumbers();
    if (!live) console.warn('Live counts did not answer; giving the saved file, which carries its own count date.');
    if (!live || !await x.downloadLiveFile(url.replace(/\.\w+$/, ''), kind, live, here('pdf-lib.min.js'), decodeURIComponent(url.split('/').pop()))) saved(url);
  } catch (err) { console.error('Live résumé failed, giving the saved file:', err); saved(url); }
  finally { a.textContent = label; a.ariaBusy = null; }
});
