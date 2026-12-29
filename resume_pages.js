/* Shows the on-screen resume as separate pages with a menu instead of one long page of folded sections.
 * Works on whatever version is open (view, role, job link, stories, reports). Nothing is removed from the
 * document: other pages are only hidden on screen, so printing and the PDF / Word downloads stay complete. */
(function () {
  'use strict';
  var bar = document.querySelector('.lens-bar');
  if (!bar) return;
  var GROUPS = [
    [/^STILL BUILDING/, 'contact', 'Contact'],
    [/^(QR CODE|PUBLIC INDEPENDENT)/, 'check-it', 'Check it yourself'],
    [/^(SHIPPED TOOLING|ALEXANDER SORRELL|AVERAGES|PROGRAM DIRECTORY)/, 'packages', 'Package downloads'],
    [/^(PROFESSIONAL SUMMARY|PROOF OF WORK|SELECTED WORLDS|ROLE ALIGNMENT)/, 'summary', 'Summary'],
    [/SKILLS/, 'skills', 'Skills'],
    [/EXPERIENCE|^BY THE NUMBERS|^EDUCATION/, 'experience', 'Experience'],
    [/^EVALUATION HARNESSES/, 'evals', 'Evals and red-teaming'],
    [/^VERIFICATION, GUARDRAILS/, 'verification', 'Verification and security'],
    [/^AGENT INFRASTRUCTURE/, 'agent-tools', 'Agent tools']
  ];
  var slug = function (t) { return t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); };
  var sentence = function (t) { t = t.toLowerCase(); t = t.charAt(0).toUpperCase() + t.slice(1); return t.replace(/\bai\b/gi, 'AI').replace(/\bwebmcp\b/gi, 'WebMCP').replace(/\bmcp\b/gi, 'MCP').replace(/&/g, 'and'); };

  // everything from the version picker to the end of the resume goes beside the menu
  var wrap = document.createElement('div'), menu = document.createElement('nav'), body = document.createElement('div'), next = document.createElement('div');
  wrap.className = 'rp'; menu.className = 'rp-menu no-print'; body.className = 'rp-body'; next.className = 'rp-next no-print';
  menu.setAttribute('aria-label', 'Resume pages');
  bar.parentNode.insertBefore(wrap, bar);
  for (var n = bar; n && !(n.nodeType === 8 && /RESUME-BODY-END/.test(n.data));) { var after = n.nextSibling; body.appendChild(n); n = after; }
  wrap.appendChild(menu); wrap.appendChild(body); body.appendChild(next);

  var pages = [], current = new URLSearchParams(location.search).get('page') || '';

  function sheet() {
    // the version page hides the resume with CSS, so only the hidden attribute says which resume is open
    return Array.prototype.filter.call(body.querySelectorAll('.resume-sheet.active'), function (s) { return !s.closest('[hidden]'); })[0];
  }
  function read(s) {
    var out = [], byId = {}, content = s.querySelector('.resume-sheet-content');
    var add = function (id, label, el) { if (!byId[id]) { byId[id] = { id: id, label: label, els: [] }; out.push(byId[id]); } byId[id].els.push(el); return byId[id]; };
    var blocks = [];
    (function flat(box) { Array.prototype.forEach.call(box.children, function (c) { if (/projects-section-block|telemetry-section-block/.test(c.className)) flat(c); else if (!c.classList.contains('section-toolbar')) blocks.push(c); }); })(content);
    var isResume = Boolean(content.querySelector('.resume-section')), last = null, intro = null;
    blocks.forEach(function (b, i) {
      var head = b.tagName === 'DETAILS' ? b.querySelector('summary').textContent.trim() : '';
      if (b.classList.contains('still-building') && document.body.classList.contains('length-compressed')) return;
      if (!head) { last = last ? add(last.id, last.label, b) : add(isResume ? 'summary' : 'overview', isResume ? 'Summary' : 'Overview', b); return; }
      if (/^(SELECTED PROJECTS|PROJECTS)/.test(head) && blocks[i + 1] && blocks[i + 1].tagName === 'DETAILS') { intro = b; return; } // opens the first project page
      var g = isResume && GROUPS.filter(function (x) { return x[0].test(head); })[0];
      var label = g ? g[2] : isResume ? sentence(head.split(/ [—(]|[:,]/)[0]) : head.replace(/^\d+\s*·\s*/, '').split(/ [—(]/)[0];
      if (intro) { add(g ? g[1] : slug(label), label, intro); intro = null; }
      last = add(g ? g[1] : slug(label), label, b);
    });
    return out;
  }
  function link(p, text, cls) {
    var a = document.createElement('a');
    var address = function () { var u = new URL(location.href); u.searchParams.set('page', p.id); return u.pathname + u.search + u.hash; };
    a.href = address(); a.textContent = text; a.className = cls || '';
    a.addEventListener('click', function (e) {
      if (e.ctrlKey || e.metaKey || e.shiftKey) { a.href = address(); return; }
      e.preventDefault(); history.pushState(null, '', address()); current = p.id; draw(); wrap.scrollIntoView(); // read now: picking a version changes the address
    });
    return a;
  }
  function draw() {
    watch.disconnect();
    var s = sheet();
    if (s) {
      pages = read(s).concat([{ id: 'version', label: 'Change version', els: [] }]);
      var at = pages.filter(function (p) { return p.id === current; })[0] || pages[0], i = pages.indexOf(at), picking = at.id === 'version';
      wrap.setAttribute('data-page', picking ? 'version' : i === 0 ? 'first' : 'inner');
      pages.forEach(function (p) { p.els.forEach(function (e) { e.classList.toggle('rp-off', p !== at); if (e.tagName === 'DETAILS' && p === at) e.open = true; }); });
      menu.replaceChildren.apply(menu, pages.map(function (p) { var a = link(p, p.label, p.id === 'version' ? 'rp-version' : ''); if (p === at) a.setAttribute('aria-current', 'page'); return a; }));
      next.replaceChildren();
      if (!picking && i + 2 < pages.length) next.appendChild(link(pages[i + 1], 'Next: ' + pages[i + 1].label));
      if (picking) next.appendChild(link(pages[0], 'Open this version'));
    }
    watch.observe(body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'hidden'] });
  }
  var queued = false;
  var watch = new MutationObserver(function (list) {
    if (queued || !list.some(function (m) { return m.type === 'attributes' ? /resume-sheet|length-/.test(m.target.className) || m.attributeName === 'hidden' : m.target.closest('.resume-sheet-content, .resume-sheets-container'); })) return;
    queued = true; requestAnimationFrame(function () { queued = false; draw(); });
  });
  window.addEventListener('popstate', function () { current = new URLSearchParams(location.search).get('page') || ''; draw(); });
  document.addEventListener('click', function (e) {
    if (e.target.closest('[data-length-btn]')) requestAnimationFrame(draw);
    if (e.target.closest('.rp-body .resume-section > summary, .rp-body .story-card > summary')) e.preventDefault(); // pages do not fold
  });
  document.documentElement.classList.add('has-pages');
  draw();
})();
