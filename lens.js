(function () {
  var data = JSON.parse(document.getElementById('lens-data').textContent);
  var lensBtns = Array.prototype.slice.call(document.querySelectorAll('[data-lens-btn]'));
  var roleBtns = document.querySelectorAll('[data-role-btn]');
  var clearBtn = document.getElementById('roles-clear-btn');
  var featured = document.getElementById('featured-slot');
  var why = document.getElementById('why-panel');
  var q = new URLSearchParams(location.search);
  var ALIAS = { 'public': 1, 'alexander-sorrell-it': 1, 'matrixbuilderops': 1 };

  var state = { lens: 'engineer', roles: [], pinnedCompanyRole: null, manualLens: false };
  var sampleDl = document.querySelector('.download-bar a.dl-pdf');
  var dlPrefix = (sampleDl && sampleDl.getAttribute('href').indexOf('/assets/downloads/') === 0) ? '/assets/downloads/' : 'downloads/';

  // Snapshot original download bar targets so clearing roles restores base files
  document.querySelectorAll('.download-bar').forEach(function (bar) {
    var pdf = bar.querySelector('a.dl-pdf');
    var docx = bar.querySelector('a.dl-docx');
    var lbl = bar.querySelector('.download-label strong');
    if (pdf) bar.dataset.origPdf = pdf.getAttribute('href');
    if (docx) bar.dataset.origDocx = docx.getAttribute('href');
    if (lbl) bar.dataset.origTitle = lbl.textContent;
  });

  function updateDownloadBars(activeObjs) {
    var single = activeObjs.length === 1 ? activeObjs[0] : null;
    document.querySelectorAll('.download-bar').forEach(function (bar) {
      var pdf = bar.querySelector('a.dl-pdf');
      var docx = bar.querySelector('a.dl-docx');
      var lbl = bar.querySelector('.download-label strong');
      var inActiveLens = bar.closest('div[data-lens]') && bar.closest('div[data-lens]').dataset.lens === state.lens;
      if (single && single.doc_stem && inActiveLens) {
        var base = dlPrefix + 'roles/' + encodeURIComponent(single.doc_stem);
        if (pdf) pdf.setAttribute('href', base + '.pdf');
        if (docx) docx.setAttribute('href', base + '.docx');
        if (lbl) lbl.textContent = (single.company ? single.company + ' — ' : '') + single.role + ' (Tailored)';
      } else {
        if (pdf && bar.dataset.origPdf) pdf.setAttribute('href', bar.dataset.origPdf);
        if (docx && bar.dataset.origDocx) docx.setAttribute('href', bar.dataset.origDocx);
        if (lbl && bar.dataset.origTitle) lbl.textContent = bar.dataset.origTitle;
      }
    });
  }

  function esc(s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

  function cardHtml(id, lens) {
    var c = data.cards[id]; if (!c) return '';
    var text = (lens === 'creative' && c.creative_line) ? c.creative_line : c.line;
    var t = c.href
      ? (c.href === '#stories'
          ? '<a href="#stories" data-open-stories="1">' + esc(c.title) + '</a>'
          : '<a href="' + esc(c.href) + '" target="_blank" rel="noopener">' + esc(c.title) + '</a>')
      : esc(c.title);
    return '<div class="feat-card"><h3>' + t + '</h3><p>' + esc(text) + '</p></div>';
  }

  function mergeFeatured(roleObjs, fallbackLens) {
    if (!roleObjs.length) return data.lenses[fallbackLens].featured;
    var counts = {}, order = [];
    roleObjs.forEach(function (r) {
      r.featured.forEach(function (id) {
        if (!counts[id]) { counts[id] = 0; order.push(id); }
        counts[id]++;
      });
    });
    order.sort(function (a, b) { return counts[b] - counts[a]; });
    return order.slice(0, 3);
  }

  function openStoriesTab(shouldScroll) {
    if (state.lens !== 'combined' && state.lens !== 'creative') state.lens = 'creative';
    render(true);
    var sel = state.lens === 'combined' ? '[data-combined-tab="stories"]' : '[data-creative-tab="stories"]';
    var btn = document.querySelector(sel);
    if (btn) {
      btn.click();
      if (shouldScroll) btn.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function render(syncUrl) {
    var activeSlugs = (state.pinnedCompanyRole ? [state.pinnedCompanyRole] : []).concat(state.roles);
    var activeObjs = activeSlugs.map(function (s) { return data.roles[s]; }).filter(Boolean);
    var L = data.lenses[state.lens] || data.lenses.engineer;

    document.querySelectorAll('div[data-lens]').forEach(function (el) { el.hidden = el.dataset.lens !== state.lens; });
    document.documentElement.dataset.activeLens = state.lens;
    document.documentElement.dataset.hasRoles = activeObjs.length ? 'true' : 'false';

    lensBtns.forEach(function (b) {
      var on = b.dataset.lensBtn === state.lens;
      b.setAttribute('aria-checked', String(on));
      b.setAttribute('tabindex', on ? '0' : '-1');
    });
    roleBtns.forEach(function (b) {
      b.setAttribute('aria-pressed', String(state.roles.indexOf(b.dataset.roleBtn) !== -1));
    });
    if (clearBtn) clearBtn.hidden = !(state.roles.length || state.pinnedCompanyRole);

    var ids = mergeFeatured(activeObjs, state.lens);
    featured.innerHTML = ids.map(function (id) { return cardHtml(id, state.lens); }).join('');
    featured.querySelectorAll('[data-open-stories]').forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); openStoriesTab(true); });
    });

    updateDownloadBars(activeObjs);
    var actionsHtml = '';
    if (activeObjs.length === 1 && activeObjs[0].doc_stem) {
      var rBase = dlPrefix + 'roles/' + encodeURIComponent(activeObjs[0].doc_stem);
      actionsHtml = '<div class="why-actions no-print">' +
        '<a class="why-print-btn" href="' + rBase + '.pdf" download>Download Role PDF</a>' +
        '<a class="why-dl-ghost" href="' + rBase + '.docx" download>Download Role DOCX</a>' +
        '<button type="button" class="why-dl-ghost" id="why-print-btn">Print</button>' +
        '</div>';
    } else if (activeObjs.length > 1) {
      var lBase = dlPrefix + encodeURIComponent(L.doc_stem || 'Alexander Sorrell Resume — Engineer + Creative');
      actionsHtml = '<div class="why-actions no-print">' +
        '<button type="button" class="why-print-btn" id="why-print-btn">Print / Save Combined PDF</button>' +
        '<a class="why-dl-ghost" href="' + lBase + '.pdf" download>Download Full ' + esc(L.label) + ' PDF</a>' +
        '<a class="why-dl-ghost" href="' + lBase + '.docx" download>Download DOCX</a>' +
        '</div>';
    }
    var h = '<div class="why-header"><h2>' + (activeObjs.length ? 'Tailored Role Alignment' : 'Why this view') + '</h2>' + actionsHtml + '</div>';
    if (activeObjs.length === 1) {
      var r = activeObjs[0];
      h += '<p>' + esc(r.why) + '</p>';
      h += '<p class="why-role">' + (r.company ? 'Tailored for <strong>' + esc(r.company) + '</strong> — ' : 'Role focus: <strong>') + esc(r.role) + (r.company ? '' : '</strong>') +
           '. Lens: ' + esc(L.label) + '. Cards: ' + ids.map(function (i) { return esc(data.cards[i].title); }).join(' → ') + '.</p>';
    } else if (activeObjs.length > 1) {
      h += '<p>Combined view across <strong>' + activeObjs.map(function (r) { return esc(r.role); }).join(' + ') + '</strong>.</p>';
      h += '<p class="why-role">Lens: ' + esc(L.label) + '. Cards ranked by overlap across selected roles: ' + ids.map(function (i) { return esc(data.cards[i].title); }).join(' → ') + '.</p>';
    } else {
      h += '<p>' + esc(L.why) + '</p>';
      h += '<p class="why-role">Cards are ordered: ' + ids.map(function (i) { return esc(data.cards[i].title); }).join(' → ') + '.</p>';
    }

    if (activeObjs.length) {
      var seen = {}, rows = [];
      activeObjs.forEach(function (r) {
        r.map.forEach(function (row) {
          var key = row[0] + '|' + row[1];
          if (!seen[key]) { seen[key] = 1; rows.push(row); }
        });
      });
      h += '<table class="why-table"><thead><tr><th>What the role asks for</th><th>Proof</th></tr></thead><tbody>' +
           rows.map(function (r) {
             var p = r[2] === '#stories'
               ? '<a href="#stories" data-open-stories="1">' + esc(r[1]) + '</a>'
               : (r[2] ? '<a href="' + esc(r[2]) + '" target="_blank" rel="noopener">' + esc(r[1]) + '</a>' : esc(r[1]));
             return '<tr><td>' + esc(r[0]) + '</td><td>' + p + '</td></tr>';
           }).join('') + '</tbody></table>';
    }
    why.innerHTML = h;
    var pBtn = document.getElementById('why-print-btn');
    if (pBtn) pBtn.addEventListener('click', function () { window.print(); });
    why.querySelectorAll('[data-open-stories]').forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); openStoriesTab(true); });
    });

    if (syncUrl !== false) {
      try {
        var u = new URL(location.href);
        ['lens', 'for', 'roles'].forEach(function (k) { u.searchParams.delete(k); });
        var isDefault = !state.pinnedCompanyRole && !state.roles.length && state.lens === (document.body.dataset.initialView || 'engineer');
        if (!isDefault) {
          if (state.pinnedCompanyRole) {
            u.searchParams.set('for', state.pinnedCompanyRole);
            if (state.roles.length) u.searchParams.set('roles', state.roles.join(','));
          } else if (state.roles.length === 1) {
            u.searchParams.set('for', state.roles[0]);
          } else if (state.roles.length > 1) {
            u.searchParams.set('roles', state.roles.join(','));
          }
          u.searchParams.set('lens', state.lens);
        }
        history.replaceState(null, '', u);
      } catch (e) {}
    }
  }

  function pickLens(targetLens, focusBtn) {
    state.lens = targetLens;
    state.manualLens = true;
    if (state.lens === 'creative') {
      var cr = document.querySelector('[data-creative-tab="resume"]'); if (cr) cr.click();
    } else if (state.lens === 'combined') {
      var cb = document.querySelector('[data-combined-tab="resume"]'); if (cb) cb.click();
    }
    render(true);
    if (focusBtn) {
      var btn = lensBtns.filter(function (b) { return b.dataset.lensBtn === targetLens; })[0];
      if (btn) btn.focus();
    }
  }

  lensBtns.forEach(function (b, idx) {
    b.addEventListener('click', function () { pickLens(b.dataset.lensBtn, false); });
    b.addEventListener('keydown', function (e) {
      var next = -1;
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') next = (idx + 1) % lensBtns.length;
      else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') next = (idx - 1 + lensBtns.length) % lensBtns.length;
      else if (e.key === 'Home') next = 0;
      else if (e.key === 'End') next = lensBtns.length - 1;
      if (next !== -1) {
        e.preventDefault();
        pickLens(lensBtns[next].dataset.lensBtn, true);
      }
    });
  });

  roleBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      var slug = b.dataset.roleBtn;
      var idx = state.roles.indexOf(slug);
      if (idx === -1) state.roles.push(slug);
      else state.roles.splice(idx, 1);
      var combinedSlugs = (state.pinnedCompanyRole ? [state.pinnedCompanyRole] : []).concat(state.roles);
      if (combinedSlugs.length === 1 && !state.manualLens) {
        var r = data.roles[combinedSlugs[0]];
        if (r) state.lens = r.lens;
      } else if (combinedSlugs.length > 1) {
        var eng = 0, cre = 0, comb = 0;
        combinedSlugs.forEach(function (s) {
          var l = data.roles[s] && data.roles[s].lens;
          if (l === 'combined') comb++; else if (l === 'creative') cre++; else eng++;
        });
        if (comb > 0 || (eng > 0 && cre > 0)) state.lens = 'combined';
        else if (!state.manualLens) state.lens = cre > 0 ? 'creative' : 'engineer';
      }
      if (state.lens === 'creative') {
        var cr = document.querySelector('[data-creative-tab="resume"]'); if (cr) cr.click();
      } else if (state.lens === 'combined') {
        var cb = document.querySelector('[data-combined-tab="resume"]'); if (cb) cb.click();
      }
      render(true);
    });
  });

  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      state.roles = [];
      state.pinnedCompanyRole = null;
      state.manualLens = false;
      render(true);
    });
  }

  function wireSubTabs(tabAttr, paneAttr) {
    document.querySelectorAll('[' + tabAttr + ']').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var target = btn.getAttribute(tabAttr);
        document.querySelectorAll('[' + tabAttr + ']').forEach(function (b) {
          b.classList.toggle('active', b.getAttribute(tabAttr) === target);
        });
        document.querySelectorAll('[' + paneAttr + ']').forEach(function (p) {
          p.classList.toggle('active', p.getAttribute(paneAttr) === target);
        });
      });
    });
  }
  wireSubTabs('data-creative-tab', 'data-creative-pane');
  wireSubTabs('data-combined-tab', 'data-combined-pane');

  var start = document.body.dataset.initialView || 'engineer';
  if (q.get('for') && data.roles[q.get('for')]) {
    var f = q.get('for');
    if (data.roles[f].company) state.pinnedCompanyRole = f;
    else state.roles = [f];
  } else if (start.indexOf('role:') === 0 && data.roles[start.slice(5)]) {
    var sf = start.slice(5);
    if (data.roles[sf].company) state.pinnedCompanyRole = sf;
    else state.roles = [sf];
  }
  if (q.get('roles')) {
    q.get('roles').split(',').forEach(function (s) {
      if (data.roles[s] && state.roles.indexOf(s) === -1 && s !== state.pinnedCompanyRole) state.roles.push(s);
    });
  }
  var initSlugs = (state.pinnedCompanyRole ? [state.pinnedCompanyRole] : []).concat(state.roles);
  if (initSlugs.length === 1) {
    state.lens = data.roles[initSlugs[0]].lens;
  } else if (initSlugs.length > 1) {
    var eCnt = 0, cCnt = 0, mCnt = 0;
    initSlugs.forEach(function (s) {
      var rl = data.roles[s].lens;
      if (rl === 'combined') mCnt++; else if (rl === 'creative') cCnt++; else eCnt++;
    });
    if (mCnt > 0 || (eCnt > 0 && cCnt > 0)) state.lens = 'combined';
    else if (cCnt > 0) state.lens = 'creative';
  }

  if (q.get('lens')) {
    var l = q.get('lens');
    if (ALIAS[l]) {
      if (document.getElementById(l)) { try { selectTab(l); } catch (e) {} }
      state.lens = 'engineer';
    } else if (data.lenses[l]) {
      state.lens = l;
      state.manualLens = true;
    }
  } else if (!q.get('for') && !q.get('roles') && data.lenses[start]) {
    state.lens = start;
  }

  render(false);
  if (location.hash === '#stories') {
    openStoriesTab(false);
  }
})();
