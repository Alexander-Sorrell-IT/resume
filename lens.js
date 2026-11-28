(function () {
  var data = JSON.parse(document.getElementById('lens-data').textContent);
  var lensBtns = Array.prototype.slice.call(document.querySelectorAll('[data-lens-btn]'));
  var roleBtns = document.querySelectorAll('[data-role-btn]');
  var clearBtn = document.getElementById('roles-clear-btn');
  var featured = document.getElementById('featured-slot');
  var why = document.getElementById('why-panel');
  var q = new URLSearchParams(location.search);
  var ALIAS = { 'public': 1, 'alexander-sorrell-it': 1, 'matrixbuilderops': 1 };

  var state = { lens: 'engineer', engTab: 'public', roles: [], pinnedCompanyRole: null, manualLens: false };
  var currentPlan = null;
  var sampleDl = document.querySelector('.download-bar a.dl-pdf');
  var dlPrefix = (sampleDl && sampleDl.getAttribute('href').indexOf('/assets/downloads/') === 0) ? '/assets/downloads/' : 'downloads/';
  // iPhone/iPad Safari does not reliably start a download from a blob built after an await
  // (the tap's user activation is gone by then), so there the "built in the browser" combos fall back
  // to the closest pre-built static file. Desktop browsers still build the exact combination.
  var IS_IOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

  function fileNameFromUrl(u) {
    var last = String(u).split('/').pop().split('?')[0].split('#')[0];
    try { return decodeURIComponent(last); } catch (e) { return last; }
  }

  // Static file closest to a selection: the role file of the first selected role on the active lens,
  // else the first selected role's own file, else the active lens/tab base file.
  function closestStatic(activeObjs, base) {
    var pick = null;
    activeObjs.forEach(function (o) { if (!pick && o.doc_stem && o.lens === state.lens) pick = o; });
    if (!pick) pick = activeObjs.filter(function (o) { return o.doc_stem; })[0] || null;
    var stem = pick ? dlPrefix + 'roles/' + encodeURIComponent(pick.doc_stem) : dlPrefix + encodeURIComponent(base.docStem);
    var plain = pick ? pick.doc_stem : base.docStem;
    return { pdfUrl: stem + '.pdf', docxUrl: stem + '.docx', pdfFilename: plain + '.pdf', docxFilename: plain + '.docx', stem: plain };
  }

  function triggerStatic(url, filename) {
    var a = document.createElement('a');
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click();
    setTimeout(function () { document.body.removeChild(a); }, 1000);
  }

  // One click handler for every download control (why-box and résumé card).
  function onDownloadClick(e, btn, kind) {
    var plan = currentPlan;
    if (!plan || plan.mode !== 'dynamic' || IS_IOS || !window.ResumeExport) return; // plain link: static file
    e.preventDefault();
    runDynamicExport(btn, kind, plan);
  }


  // Snapshot original download bars & header role titles so clearing roles restores base views
  document.querySelectorAll('.resume-sheet').forEach(function (sheet) {
    var hr = sheet.querySelector('.header-role');
    if (hr) sheet.dataset.origRole = sheet.getAttribute('data-base-role') || hr.textContent;
    var bar = sheet.querySelector('.download-bar');
    if (bar) {
      var pdf = bar.querySelector('a.dl-pdf');
      var docx = bar.querySelector('a.dl-docx');
      var lbl = bar.querySelector('.download-label strong');
      // base file of this sheet, from lens-data (the build may already have pointed the visible
      // sheet's links at a role file for no-JS visitors, so the markup is not the source of truth)
      var baseStem = null;
      if (sheet.id && data.eng_tabs && data.eng_tabs[sheet.id]) baseStem = data.eng_tabs[sheet.id].doc_stem;
      else if (sheet.hasAttribute('data-creative-pane')) baseStem = data.lenses.creative.doc_stem;
      else if (sheet.hasAttribute('data-combined-pane')) baseStem = data.lenses.combined.doc_stem;
      if (pdf) bar.dataset.origPdf = baseStem ? dlPrefix + encodeURIComponent(baseStem) + '.pdf' : pdf.getAttribute('href');
      if (docx) bar.dataset.origDocx = baseStem ? dlPrefix + encodeURIComponent(baseStem) + '.docx' : docx.getAttribute('href');
      if (lbl) bar.dataset.origTitle = bar.getAttribute('data-base-title') || lbl.textContent;

      [pdf, docx].forEach(function (btn, idx) {
        if (!btn) return;
        var kind = idx === 0 ? 'pdf' : 'docx';
        btn.addEventListener('click', function (e) {
          if (currentPlan && currentPlan.sheetEl === sheet) onDownloadClick(e, btn, kind);
        });
      });
    }
  });

  function esc(s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

  function sanitizeFilenamePart(s) {
    return String(s || '')
      .replace(/\//g, ' & ')
      .replace(/[\\:*?"<>|,]/g, '')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function lensRoleSuffix(lens) {
    if (lens === 'creative') return 'World Design & Interactive Systems';
    if (lens === 'combined') return 'Verification, Evals & World Design';
    return 'Verification, Evaluation & Systems';
  }

  function computeHeaderRole(activeObjs, lens) {
    if (!activeObjs.length) return null;
    if (activeObjs.length === 1) {
      var r = activeObjs[0];
      if (r.company) {
        var extra = lens !== r.lens ? (' (' + data.lenses[lens].label + ')') : '';
        return r.role + ' — Tailored for ' + r.company + extra;
      }
      return r.role + ' — ' + lensRoleSuffix(lens);
    }
    var joined = activeObjs.map(function (r) {
      return r.company ? (r.company + ' — ' + r.role) : r.role;
    }).join(' + ');
    return joined + ' — ' + lensRoleSuffix(lens);
  }

  function activeBaseInfo() {
    if (state.lens === 'creative') {
      return {
        label: data.lenses.creative.label,
        docStem: data.lenses.creative.doc_stem,
        sheetEl: document.querySelector('[data-creative-pane="resume"]'),
        isNonPublicTab: false
      };
    }
    if (state.lens === 'combined') {
      return {
        label: data.lenses.combined.label,
        docStem: data.lenses.combined.doc_stem,
        sheetEl: document.querySelector('[data-combined-pane="resume"]'),
        isNonPublicTab: false
      };
    }
    var tabs = data.eng_tabs || {};
    var t = tabs[state.engTab] || tabs['public'] || { label: 'All Public Repos', doc_stem: data.lenses.engineer.doc_stem };
    var sheetEl = document.getElementById(state.engTab) || document.getElementById('public');
    return {
      label: t.label,
      docStem: t.doc_stem,
      sheetEl: sheetEl,
      isNonPublicTab: state.engTab !== 'public'
    };
  }

  function dedupRows(activeObjs) {
    var seen = {}, rows = [];
    activeObjs.forEach(function (r) {
      r.map.forEach(function (row) {
        var key = row[0] + '|' + row[1];
        if (!seen[key]) { seen[key] = 1; rows.push(row); }
      });
    });
    return rows;
  }

  function buildDownloadPlan(activeObjs, featuredIds) {
    var base = activeBaseInfo();
    var L = data.lenses[state.lens] || data.lenses.engineer;
    var basePdfUrl = dlPrefix + encodeURIComponent(base.docStem + '.pdf');
    var baseDocxUrl = dlPrefix + encodeURIComponent(base.docStem + '.docx');

    // Case 0: No roles selected -> exact pre-built base PDF/DOCX for active lens & sub-tab
    if (!activeObjs.length) {
      var viewName = (state.lens === 'engineer' && base.isNonPublicTab) ? base.label : L.label;
      return {
        mode: 'static',
        sheetEl: base.sheetEl,
        pdfUrl: basePdfUrl,
        docxUrl: baseDocxUrl,
        barLabel: null,
        whyPdfLabel: 'Download ' + viewName + ' PDF',
        whyDocxLabel: 'Download DOCX',
        pdfFilename: base.docStem + '.pdf',
        docxFilename: base.docStem + '.docx'
      };
    }

    // Case 1: Single role on its canonical lens & default public scope -> exact pre-built role PDF/DOCX
    if (
      activeObjs.length === 1 &&
      activeObjs[0].doc_stem &&
      state.lens === activeObjs[0].lens &&
      !base.isNonPublicTab
    ) {
      var r0 = activeObjs[0];
      var rBase = dlPrefix + 'roles/' + encodeURIComponent(r0.doc_stem);
      return {
        mode: 'static',
        sheetEl: base.sheetEl,
        pdfUrl: rBase + '.pdf',
        docxUrl: rBase + '.docx',
        barLabel: (r0.company ? r0.company + ' — ' : '') + r0.role + ' (Tailored)',
        whyPdfLabel: 'Download Role PDF',
        whyDocxLabel: 'Download Role DOCX',
        pdfFilename: r0.doc_stem + '.pdf',
        docxFilename: r0.doc_stem + '.docx'
      };
    }

    // Case 2: Dynamic exact match (2+ combined roles, OR 1 role + overridden lens, OR 1 role + sub-tab)
    var headerRole = computeHeaderRole(activeObjs, state.lens);
    var rows = dedupRows(activeObjs);
    var featuredList = featuredIds.map(function (id) {
      var c = data.cards[id];
      if (!c) return null;
      var desc = (state.lens === 'creative' && c.creative_line) ? c.creative_line : c.line;
      var href = c.href || '';
      var cleanHref = href.indexOf('http') === 0 ? href.replace(/^https?:\/\//, '') : '';
      return { title: c.title, desc: desc, cleanHref: cleanHref };
    }).filter(Boolean);

    var scopeNote = base.isNonPublicTab ? (' · Scope: ' + base.label) : '';
    var summaryText;
    if (activeObjs.length === 1) {
      summaryText = activeObjs[0].why + ' (Lens: ' + L.label + scopeNote + '.)';
    } else {
      var roleNames = activeObjs.map(function (r) {
        return r.company ? (r.company + ' — ' + r.role) : r.role;
      }).join(' + ');
      summaryText = 'Combined view across ' + roleNames + '. Lens: ' + L.label + scopeNote + '.';
    }

    // Clean human-readable filename reflecting the exact selection
    var shortNames = activeObjs.map(function (r) {
      return sanitizeFilenamePart(r.company ? (r.company + ' ' + r.role) : r.role);
    });
    var rolePart = shortNames.length <= 3
      ? shortNames.join(' + ')
      : (shortNames.slice(0, 2).join(' + ') + ' + ' + (shortNames.length - 2) + ' more');
    var qualifier = base.isNonPublicTab
      ? (' (' + sanitizeFilenamePart(base.label) + ')')
      : (activeObjs.length === 1 && state.lens !== activeObjs[0].lens
          ? (' (' + sanitizeFilenamePart(L.label) + ')')
          : (' (' + sanitizeFilenamePart(L.label) + ')'));
    var fileStem = 'Alexander Sorrell Resume — ' + rolePart + qualifier;

    var barName = activeObjs.length === 1
      ? ((activeObjs[0].company ? activeObjs[0].company + ' — ' : '') + activeObjs[0].role)
      : activeObjs.map(function (r) { return r.company ? (r.company + ' — ' + r.role) : r.role; }).join(' + ');
    var barQual = base.isNonPublicTab ? (' · ' + base.label) : (' · ' + L.label);

    var near = closestStatic(activeObjs, base);
    return {
      mode: 'dynamic',
      sheetEl: base.sheetEl,
      baseDocxUrl: baseDocxUrl,
      // anchors keep a real static href (no-JS, long-press, iOS): the closest pre-built tailored file
      pdfUrl: near.pdfUrl,
      docxUrl: near.docxUrl,
      staticPdfFilename: near.pdfFilename,
      staticDocxFilename: near.docxFilename,
      staticStem: near.stem,
      barLabel: barName + barQual + ' (Tailored)',
      whyPdfLabel: activeObjs.length > 1 ? 'Download Combined PDF' : 'Download Role PDF',
      whyDocxLabel: activeObjs.length > 1 ? 'Download Combined DOCX' : 'Download Role DOCX',
      pdfFilename: fileStem + '.pdf',
      docxFilename: fileStem + '.docx',
      spec: {
        hasRoles: true,
        headerRole: headerRole,
        summaryText: summaryText,
        rows: rows,
        featured: featuredList
      }
    };
  }

  async function runDynamicExport(btnEl, kind, plan) {
    var staticUrl = kind === 'pdf' ? plan.pdfUrl : plan.docxUrl;
    var staticName = kind === 'pdf' ? plan.staticPdfFilename : plan.staticDocxFilename;
    if (!window.ResumeExport) { triggerStatic(staticUrl, staticName); return; }
    var origHtml = btnEl.innerHTML;
    btnEl.setAttribute('aria-busy', 'true');
    btnEl.textContent = kind === 'pdf' ? 'Building PDF…' : 'Building DOCX…';
    try {
      if (kind === 'pdf') {
        await window.ResumeExport.downloadDynamicPdf(plan.sheetEl, plan.spec, plan.pdfFilename);
      } else {
        await window.ResumeExport.downloadDynamicDocx(plan.baseDocxUrl, plan.spec, plan.docxFilename);
      }
    } catch (err) {
      console.error('Dynamic resume export failed, using the closest pre-built file:', err);
      triggerStatic(staticUrl, staticName);
    } finally {
      btnEl.innerHTML = origHtml;
      btnEl.removeAttribute('aria-busy');
    }
  }

  function syncSheetsAndBars(activeObjs, plan) {
    var dynamicHeaderRole = computeHeaderRole(activeObjs, state.lens);
    document.querySelectorAll('.resume-sheet').forEach(function (sheet) {
      var isTarget = sheet === plan.sheetEl;
      var hr = sheet.querySelector('.header-role');
      if (hr && sheet.dataset.origRole) {
        hr.textContent = (isTarget && dynamicHeaderRole) ? dynamicHeaderRole : sheet.dataset.origRole;
      }
      var bar = sheet.querySelector('.download-bar');
      if (!bar) return;
      var pdf = bar.querySelector('a.dl-pdf');
      var docx = bar.querySelector('a.dl-docx');
      var lbl = bar.querySelector('.download-label strong');
      if (isTarget) {
        var pdfName = plan.mode === 'dynamic' ? plan.staticPdfFilename : plan.pdfFilename;
        var docxName = plan.mode === 'dynamic' ? plan.staticDocxFilename : plan.docxFilename;
        if (pdf) { pdf.setAttribute('href', plan.pdfUrl); pdf.setAttribute('download', pdfName); pdf.removeAttribute('title'); }
        if (docx) { docx.setAttribute('href', plan.docxUrl); docx.setAttribute('download', docxName); docx.removeAttribute('title'); }
        if (plan.mode === 'dynamic' && !IS_IOS) {
          if (pdf) pdf.setAttribute('title', 'Builds ' + plan.pdfFilename);
          if (docx) docx.setAttribute('title', 'Builds ' + plan.docxFilename);
        }
        if (lbl) { if (plan.barLabel) lbl.textContent = plan.barLabel; else if (bar.dataset.origTitle) lbl.textContent = bar.dataset.origTitle; }
      } else {
        if (pdf && bar.dataset.origPdf) { pdf.setAttribute('href', bar.dataset.origPdf); pdf.setAttribute('download', ''); pdf.removeAttribute('title'); }
        if (docx && bar.dataset.origDocx) { docx.setAttribute('href', bar.dataset.origDocx); docx.setAttribute('download', ''); docx.removeAttribute('title'); }
        if (lbl && bar.dataset.origTitle) lbl.textContent = bar.dataset.origTitle;
      }
    });
  }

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

    currentPlan = buildDownloadPlan(activeObjs, ids);
    syncSheetsAndBars(activeObjs, currentPlan);

    var actionsHtml = '';
    var dynamic = currentPlan.mode === 'dynamic';
    var pdfName = dynamic ? currentPlan.staticPdfFilename : currentPlan.pdfFilename;
    var docxName = dynamic ? currentPlan.staticDocxFilename : currentPlan.docxFilename;
    actionsHtml = '<div class="why-actions no-print">' +
      '<a class="why-print-btn" id="why-dl-pdf" href="' + currentPlan.pdfUrl + '" download="' + esc(pdfName) + '">' + esc(currentPlan.whyPdfLabel) + '</a>' +
      '<a class="why-dl-ghost" id="why-dl-docx" href="' + currentPlan.docxUrl + '" download="' + esc(docxName) + '">' + esc(currentPlan.whyDocxLabel) + '</a>' +
      ((activeObjs.length || dynamic) ? '<button type="button" class="why-dl-ghost" id="why-print-btn">Print</button>' : '') +
      '</div>';
    if (dynamic && IS_IOS) {
      actionsHtml += '<p class="why-dl-note no-print">This combination downloads the closest pre-built file on iPhone: ' + esc(currentPlan.staticStem) + '.</p>';
    }

    var h = '<div class="why-header"><h2>' + (activeObjs.length ? 'Tailored Role Alignment' : 'Why this view') + '</h2>' + actionsHtml + '</div>';
    var baseInfo = activeBaseInfo();
    var scopeTail = baseInfo.isNonPublicTab ? (' (' + esc(baseInfo.label) + ')') : '';
    if (activeObjs.length === 1) {
      var r = activeObjs[0];
      h += '<p>' + esc(r.why) + '</p>';
      h += '<p class="why-role">' + (r.company ? 'Tailored for <strong>' + esc(r.company) + '</strong> — ' : 'Role focus: <strong>') + esc(r.role) + (r.company ? '' : '</strong>') +
           '. Lens: ' + esc(L.label) + scopeTail + '. Cards: ' + ids.map(function (i) { return esc(data.cards[i].title); }).join(' → ') + '.</p>';
    } else if (activeObjs.length > 1) {
      h += '<p>Combined view across <strong>' + activeObjs.map(function (r) { return esc(r.role); }).join(' + ') + '</strong>.</p>';
      h += '<p class="why-role">Lens: ' + esc(L.label) + scopeTail + '. Cards ranked by overlap across selected roles: ' + ids.map(function (i) { return esc(data.cards[i].title); }).join(' → ') + '.</p>';
    } else {
      h += '<p>' + esc(L.why) + '</p>';
      h += '<p class="why-role">Cards are ordered: ' + ids.map(function (i) { return esc(data.cards[i].title); }).join(' → ') + '.</p>';
    }

    if (activeObjs.length) {
      var rows = dedupRows(activeObjs);
      h += '<table class="why-table"><thead><tr><th>What the role asks for</th><th>Proof</th></tr></thead><tbody>' +
           rows.map(function (r) {
             var p = r[2] === '#stories'
               ? '<a href="#stories" data-open-stories="1">' + esc(r[1]) + '</a>'
               : (r[2] ? '<a href="' + esc(r[2]) + '" target="_blank" rel="noopener">' + esc(r[1]) + '</a>' : esc(r[1]));
             return '<tr><td>' + esc(r[0]) + '</td><td>' + p + '</td></tr>';
           }).join('') + '</tbody></table>';
    }
    why.innerHTML = h;

    var whyPdf = document.getElementById('why-dl-pdf');
    if (whyPdf) whyPdf.addEventListener('click', function (e) { onDownloadClick(e, whyPdf, 'pdf'); });
    var whyDocx = document.getElementById('why-dl-docx');
    if (whyDocx) whyDocx.addEventListener('click', function (e) { onDownloadClick(e, whyDocx, 'docx'); });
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

  window.addEventListener('resume:engtab', function (e) {
    if (e && e.detail && ALIAS[e.detail]) {
      state.engTab = e.detail;
      render(false);
    }
  });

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

  // Detect active Engineer sub-tab initialized from hash (by inline tab script)
  var activeEngSheet = document.querySelector('div[data-lens="engineer"] .resume-sheet.active');
  if (activeEngSheet && ALIAS[activeEngSheet.id]) state.engTab = activeEngSheet.id;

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
      state.engTab = l;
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
