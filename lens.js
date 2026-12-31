(function () {
  var data = JSON.parse(document.getElementById('lens-data').textContent);
  var lensBtns = Array.prototype.slice.call(document.querySelectorAll('[data-lens-btn]'));
  var roleBtns = document.querySelectorAll('[data-role-btn]');
  var clearBtn = document.getElementById('roles-clear-btn');
  var featured = document.getElementById('featured-slot');
  var why = document.getElementById('why-panel');
  var q = new URLSearchParams(location.search);
  var ALIAS = { 'public': 1, 'alexander-sorrell-it': 1, 'matrixbuilderops': 1 };

  var state = {
    lens: 'engineer',
    engTab: 'public',
    roles: [],
    pinnedCompanyRole: null,
    manualLens: false,
    filterMatchedOnly: false,
    length: 'full',
    section: 'engineer'
  };
  var currentPlan = null;
  var sampleDl = document.querySelector('.download-bar a.dl-pdf');
  var dlPrefix = (sampleDl && sampleDl.getAttribute('href').indexOf('/assets/downloads/') === 0) ? '/assets/downloads/' : 'downloads/';
  // iPhone/iPad Safari does not reliably start a download from a blob built after an await
  // (the tap's user activation is gone by then), so multi-role combos fall back to the closest
  // same-lens pre-built static file on iOS. Single role + ANY lens already has its own static file.
  var IS_IOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

  function esc(s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

  // Closest pre-built static file matching the ACTIVE lens (never drops Creative or Combined!)
  function closestStatic(activeObjs, base) {
    var pickStem = null;
    activeObjs.forEach(function (o) {
      if (!pickStem && o.lens_stems && o.lens_stems[state.lens]) pickStem = o.lens_stems[state.lens];
    });
    var urlBase = pickStem ? dlPrefix + 'roles/' + encodeURIComponent(pickStem) : dlPrefix + encodeURIComponent(base.docStem);
    var plain = pickStem || base.docStem;
    return { pdfUrl: urlBase + '.pdf', docxUrl: urlBase + '.docx', pdfFilename: plain + '.pdf', docxFilename: plain + '.docx', stem: plain };
  }

  function triggerStatic(url, filename) {
    var a = document.createElement('a');
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click();
    setTimeout(function () { document.body.removeChild(a); }, 1000);
  }

  // Length mode: Full = the complete resume; Compressed = the 1-2 page variant.
  // Compressed rewrites every download target to the same-lens compressed file.
  // Role-scoped compressed files are not generated yet, so a role view falls back
  // to its lens-level compressed file (never to a full-length one).
  var compressedStemFor = function () {
    var L = data.lenses[state.lens] || data.lenses.engineer;
    return L.compressed_stem || null;
  };

  function applyLength(plan) {
    if (state.length !== 'compressed') return plan;
    var stem = compressedStemFor();
    if (!stem) return plan;
    var enc = dlPrefix + encodeURIComponent(stem);
    plan.pdfUrl = enc + '.pdf';
    plan.docxUrl = enc + '.docx';
    plan.pdfFilename = stem + '.pdf';
    plan.docxFilename = stem + '.docx';
    plan.whyPdfLabel = 'Download ' + (data.lenses[state.lens] || data.lenses.engineer).label + ' PDF (Compressed)';
    plan.compressed = true;
    return plan;
  }

  var lengthBtns = Array.prototype.slice.call(document.querySelectorAll('[data-length-btn]'));
  function setLength(mode, rerender) {
    state.length = (mode === 'compressed') ? 'compressed' : 'full';
    lengthBtns.forEach(function (b) {
      var on = b.getAttribute('data-length-btn') === state.length;
      b.setAttribute('aria-checked', on ? 'true' : 'false');
      b.classList.toggle('active', on);
    });
    document.body.classList.toggle('length-compressed', state.length === 'compressed');
    if (rerender) render(false);
  }
  lengthBtns.forEach(function (b) {
    b.addEventListener('click', function () { setLength(b.getAttribute('data-length-btn'), true); });
  });

  function hasTelemetry(plan) {
    return !plan.compressed && !!plan.sheetEl && !!plan.sheetEl.querySelector('.telemetry-section-block');
  }

  function onDownloadClick(e, btn, kind) {
    var plan = currentPlan;
    if (!plan || IS_IOS || !window.ResumeExport) return; // plain link: static file
    // Pre-built files are rebuilt with live download numbers when the page has a complete live pull
    if (plan.mode !== 'dynamic' && !hasTelemetry(plan)) return;
    e.preventDefault();
    runDynamicExport(btn, kind, plan);
  }

  // Snapshot original download bars, header titles, summary, and Proof-of-Work bullets on every sheet
  document.querySelectorAll('.resume-sheet').forEach(function (sheet) {
    var hr = sheet.querySelector('.header-role');
    if (hr) sheet.dataset.origRole = sheet.getAttribute('data-base-role') || hr.textContent;

    var content = sheet.querySelector('.resume-sheet-content');
    if (content) {
      var headings = content.querySelectorAll(':scope > details.resume-section > summary.resume-summary');
      if (headings.length >= 2) {
        var sumP = headings[0].nextElementSibling;
        if (sumP && sumP.tagName === 'P') {
          sheet._summaryEl = sumP;
          sheet._origSummaryHtml = sumP.innerHTML;
          sheet._origSummaryText = sumP.textContent.trim();
        }
        sheet._powHeading = headings[1];
        var origBullets = [];
        var cur = headings[1].nextElementSibling;
        while (cur && cur.classList && cur.classList.contains('resume-bullet')) {
          origBullets.push(cur);
          cur = cur.nextElementSibling;
        }
        sheet._origPowBullets = origBullets;
        sheet._powAfterAnchor = cur || null;
      }
    }

    var bar = sheet.querySelector('.download-bar');
    if (bar) {
      var pdf = bar.querySelector('a.dl-pdf');
      var docx = bar.querySelector('a.dl-docx');
      var lbl = bar.querySelector('.download-label strong');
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

  function computeSummaryAppend(activeObjs) {
    if (!activeObjs.length) return '';
    if (activeObjs.length === 1) return activeObjs[0].why || '';
    var names = activeObjs.map(function (r) {
      return r.company ? (r.company + ' — ' + r.role) : r.role;
    }).join(' + ');
    return 'Combined focus across ' + names + '.';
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

  function collectMatchedProjects(activeObjs) {
    var seen = {}, list = [];
    activeObjs.forEach(function (r) {
      (r.matched_projects || []).forEach(function (p) {
        var k = p.toLowerCase();
        if (!seen[k]) { seen[k] = 1; list.push(p); }
      });
    });
    return list;
  }

  function linkifyText(s) {
    return esc(s)
      .replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>')
      .replace(/(?<!")(github\.com\/[a-zA-Z0-9_\-\.\/]*[a-zA-Z0-9_\-\/])/g, '<a href="https://$1" target="_blank" rel="noopener">$1</a>');
  }

  function sheetBaseProjectKey(sheet) {
    if (!sheet) return null;
    if (sheet.id === 'alexander-sorrell-it') return 'alexander-sorrell-it';
    if (sheet.id === 'matrixbuilderops') return 'matrixbuilderops';
    if (sheet.id === 'public' || sheet.hasAttribute('data-combined-pane')) return 'public';
    return null;
  }

  function computeRoleProjectSpec(activeObjs, baseKey) {
    if (!baseKey || !data.projects || !data.base_projects) return null;
    if (baseKey === 'matrixbuilderops') return data.base_projects.matrixbuilderops || null;
    if (!activeObjs || !activeObjs.length) return data.base_projects[baseKey] || null;

    var disallow = baseKey === 'alexander-sorrell-it' ? { groundwork: 1, touchstone: 1 } : {};
    var seen = {}, groups = [], total = 0;
    var cap = activeObjs.length === 1 ? 20 : 14;

    activeObjs.forEach(function (r) {
      (r.project_groups || []).forEach(function (g) {
        var title = g[0], ids = g[1] || [];
        var kept = [];
        ids.forEach(function (pid) {
          if (total >= cap || seen[pid] || disallow[pid] || !data.projects[pid]) return;
          seen[pid] = 1;
          kept.push(pid);
          total++;
        });
        if (kept.length) {
          var existing = groups.find(function (eg) { return eg[0] === title; });
          if (existing) existing[1] = existing[1].concat(kept);
          else groups.push([title, kept]);
        }
      });
    });

    if (!groups.length) return data.base_projects[baseKey] || null;
    var target = activeObjs.map(function (r) {
      return r.company ? (r.company + ' — ' + r.role) : r.role;
    }).join(' + ');
    var scope = baseKey === 'alexander-sorrell-it'
      ? 'on github.com/Alexander-Sorrell-IT'
      : 'out of 46 public repositories across github.com/Alexander-Sorrell-IT and github.com/matrixbuilderops';
    return {
      heading: 'SELECTED PROJECTS',
      intro: total + ' selected systems matched to ' + target + ' (' + scope + '), grouped by domain.',
      groups: groups,
      footer: baseKey === 'alexander-sorrell-it'
        ? 'Full Alexander-Sorrell-IT public portfolio is open at github.com/Alexander-Sorrell-IT.'
        : 'Full public portfolio (46 repositories, 177,801 lines, 2,767 named tests) is open at github.com/Alexander-Sorrell-IT and github.com/matrixbuilderops.'
    };
  }

  function renderProjectsInnerHtml(spec, open) {
    if (!spec || !data.projects) return '';
    var section = function (title) {
      return '<details class="resume-section"' + (open ? ' open' : '') + '><summary class="resume-summary">' + esc(title) + '</summary>';
    };
    var parts = [section(spec.heading), '<p class="resume-p">' + linkifyText(spec.intro) + '</p>', '</details>'];
    (spec.groups || []).forEach(function (g) {
      parts.push(section(g[0]));
      (g[1] || []).forEach(function (pid) {
        var p = data.projects[pid];
        if (!p) return;
        parts.push(
          '<div class="project-entry">' +
          '<p class="proj-headline"><strong class="proj-name">' + esc(p.title) + '</strong> — ' +
          '<span class="proj-summary">' + linkifyText(p.desc) + '</span></p>' +
          '<p class="proj-metrics-line">' + linkifyText(p.meta) + '</p>' +
          '</div>'
        );
      });
      parts.push('</details>');
    });
    if (spec.footer) parts.push('<p class="resume-p">' + linkifyText(spec.footer) + '</p>');
    return parts.join('\n');
  }

  // Restore a sheet back to its pristine base DOM before applying active role tailoring
  function restoreSheet(sheet) {
    var content = sheet.querySelector('.resume-sheet-content');
    if (!content) return;
    content.querySelectorAll('.role-align-inline').forEach(function (el) { el.remove(); });
    content.querySelectorAll('.resume-bullet[data-role-injected="1"]').forEach(function (el) { el.remove(); });
    content.querySelectorAll('.role-lead-badge, .role-match-badge').forEach(function (el) { el.remove(); });
    if (sheet._summaryEl && typeof sheet._origSummaryHtml === 'string') {
      sheet._summaryEl.innerHTML = sheet._origSummaryHtml;
    }
    if (sheet._powHeading && sheet._origPowBullets && sheet._origPowBullets.length) {
      var parent = sheet._powHeading.parentNode;
      var anchor = sheet._powAfterAnchor;
      sheet._origPowBullets.forEach(function (b) {
        if (anchor && anchor.parentNode === parent) parent.insertBefore(b, anchor);
        else parent.appendChild(b);
      });
    }
    var projBlock = content.querySelector('.projects-section-block');
    var baseKey = sheetBaseProjectKey(sheet);
    if (projBlock && baseKey && data.base_projects && data.base_projects[baseKey]) {
      projBlock.innerHTML = renderProjectsInnerHtml(data.base_projects[baseKey]);
    }
    content.querySelectorAll('.project-entry').forEach(function (pe) {
      pe.classList.remove('project-matched', 'project-filtered-out');
    });
  }

  // Tailor the visible sheet DOM live so it matches the downloaded PDF & DOCX 1:1
  function applySheetTailoring(targetSheet, activeObjs, featuredIds, rows) {
    var matchCount = 0;
    document.querySelectorAll('.resume-sheet').forEach(restoreSheet);
    if (!targetSheet || !activeObjs.length) return 0;

    var content = targetSheet.querySelector('.resume-sheet-content');
    if (!content || !targetSheet._powHeading) return 0;

    // 1. Append role/combo summary lead line to PROFESSIONAL SUMMARY
    var sumAdd = computeSummaryAppend(activeObjs);
    if (targetSheet._summaryEl && sumAdd && targetSheet._origSummaryText.indexOf(sumAdd) === -1) {
      targetSheet._summaryEl.innerHTML = targetSheet._origSummaryHtml + ' ' + esc(sumAdd);
    }

    // 2. Insert in-sheet ROLE ALIGNMENT & FEATURED PROOF 2-column table right before PROOF OF WORK
    if (rows && rows.length) {
      var wrap = document.createElement('div');
      wrap.className = 'role-align-inline';
      wrap.innerHTML =
        '<h3 class="resume-heading">ROLE ALIGNMENT &amp; FEATURED PROOF</h3>' +
        '<div class="skills-table-wrap"><table class="skills-table role-align-table">' +
        '<thead><tr><th>What the role asks for</th><th>Proof</th></tr></thead><tbody>' +
        rows.map(function (r) {
          var proofHtml = r[2] === '#stories'
            ? '<a href="#stories" data-open-stories="1">' + esc(r[1]) + '</a>'
            : (r[2] === '#red-team'
              ? '<a href="#red-team" data-open-redteam="1">' + esc(r[1]) + '</a>'
              : (r[2] ? '<a href="' + esc(r[2]) + '" target="_blank" rel="noopener">' + esc(r[1]) + '</a>' : esc(r[1])));
          return '<tr><td class="skills-cat">' + esc(r[0]) + '</td><td class="skills-val">' + proofHtml + '</td></tr>';
        }).join('') +
        '</tbody></table></div>';
      wrap.querySelectorAll('[data-open-stories]').forEach(function (a) {
        a.addEventListener('click', function (e) { e.preventDefault(); openStoriesTab(true); });
      });
      wrap.querySelectorAll('[data-open-redteam]').forEach(function (a) {
        a.addEventListener('click', function (e) { e.preventDefault(); openRedTeamTab(true); });
      });
      var powSection = targetSheet._powHeading.parentNode;
      powSection.parentNode.insertBefore(wrap, powSection);
      powSection.open = true;
    }

    // 3. Reorder PROOF OF WORK / SELECTED WORLDS bullets to match PDF/DOCX order (no duplicates)
    var powHeads = (data.pow_heads && data.pow_heads[state.lens]) || {};
    var origBullets = targetSheet._origPowBullets || [];
    var leadNodes = [];
    var usedIdx = {};
    featuredIds.forEach(function (cid) {
      var headPrefix = powHeads[cid];
      var foundIdx = -1;
      if (headPrefix) {
        for (var i = 0; i < origBullets.length; i++) {
          if (usedIdx[i]) continue;
          var bc = origBullets[i].querySelector('.bullet-content');
          var txt = (bc ? bc.textContent : origBullets[i].textContent).trim();
          if (txt.indexOf(headPrefix) === 0) { foundIdx = i; break; }
        }
      }
      if (foundIdx !== -1) {
        usedIdx[foundIdx] = true;
        var bNode = origBullets[foundIdx];
        var st = bNode.querySelector('.bullet-content strong');
        if (st) {
          var badge = document.createElement('span');
          badge.className = 'role-lead-badge';
          badge.textContent = 'Role Lead';
          st.insertAdjacentElement('afterend', badge);
        }
        leadNodes.push(bNode);
      } else {
        var c = data.cards[cid];
        if (c) {
          var desc = (state.lens === 'creative' && c.creative_line) ? c.creative_line : c.line;
          var href = c.href || '';
          var linkHtml = '';
          if (href === '#stories') {
            linkHtml = ' (<a href="#stories" data-open-stories="1">Stories &amp; Speeches</a>)';
          } else if (href === '#red-team') {
            linkHtml = ' (<a href="#red-team" data-open-redteam="1">Red-Teaming &amp; Audits</a>)';
          } else if (href.indexOf('http') === 0) {
            var clean = href.replace(/^https?:\/\//, '');
            linkHtml = ' (<a href="' + esc(href) + '" target="_blank" rel="noopener">' + esc(clean) + '</a>)';
          }
          var div = document.createElement('div');
          div.className = 'resume-bullet';
          div.setAttribute('data-role-injected', '1');
          div.innerHTML = '<span class="bullet-dot">•</span><div class="bullet-content"><strong>' + esc(c.title + '.') +
            '</strong><span class="role-lead-badge">Role Lead</span> ' + esc(desc) + linkHtml + '</div>';
          div.querySelectorAll('[data-open-stories]').forEach(function (a) {
            a.addEventListener('click', function (e) { e.preventDefault(); openStoriesTab(true); });
          });
          div.querySelectorAll('[data-open-redteam]').forEach(function (a) {
            a.addEventListener('click', function (e) { e.preventDefault(); openRedTeamTab(true); });
          });
          leadNodes.push(div);
        }
      }
    });
    var restNodes = [];
    for (var j = 0; j < origBullets.length; j++) {
      if (!usedIdx[j]) restNodes.push(origBullets[j]);
    }
    var parent = targetSheet._powHeading.parentNode;
    var anchor = targetSheet._powAfterAnchor;
    leadNodes.concat(restNodes).forEach(function (node) {
      if (anchor && anchor.parentNode === parent) parent.insertBefore(node, anchor);
      else parent.appendChild(node);
    });

    // 4. Replace SELECTED PROJECTS with this role's (or combo's) curated 10-14 grouped projects
    var projBlock = content.querySelector('.projects-section-block');
    var baseKey = sheetBaseProjectKey(targetSheet);
    if (projBlock && baseKey && state.lens !== 'creative') {
      var projSpec = computeRoleProjectSpec(activeObjs, baseKey);
      if (projSpec) projBlock.innerHTML = renderProjectsInnerHtml(projSpec, true);
    }

    // 5. Tag matched project entries (and optionally filter to matched projects only on screen)
    var matchedNames = collectMatchedProjects(activeObjs).map(function (s) { return s.toLowerCase(); });
    if (matchedNames.length) {
      content.querySelectorAll('.project-entry').forEach(function (pe) {
        var pn = pe.querySelector('.proj-name');
        var pname = pn ? pn.textContent.trim().toLowerCase() : '';
        var isMatch = matchedNames.some(function (m) {
          return pname === m || pname.indexOf(m + ' ') === 0 || pname.indexOf(m) === 0;
        });
        if (isMatch) {
          matchCount++;
          pe.classList.add('project-matched');
          var hl = pe.querySelector('.proj-headline');
          if (hl) {
            var mb = document.createElement('span');
            mb.className = 'role-match-badge';
            mb.textContent = 'Role Match';
            hl.appendChild(mb);
          }
        } else if (state.filterMatchedOnly) {
          pe.classList.add('project-filtered-out');
        }
      });
    }
    return matchCount;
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

    // Case 1: Single role on ANY pre-built (role x lens) set & default public scope -> exact static PDF/DOCX!
    var r0 = activeObjs[0];
    var prebuiltStem = (activeObjs.length === 1 && !base.isNonPublicTab && r0.lens_stems)
      ? r0.lens_stems[state.lens]
      : null;
    if (prebuiltStem) {
      var rBase = dlPrefix + 'roles/' + encodeURIComponent(prebuiltStem);
      var qual = state.lens !== r0.lens ? (' · ' + L.label) : '';
      return {
        mode: 'static',
        sheetEl: base.sheetEl,
        pdfUrl: rBase + '.pdf',
        docxUrl: rBase + '.docx',
        barLabel: (r0.company ? r0.company + ' — ' : '') + r0.role + qual + ' (Tailored)',
        whyPdfLabel: 'Download Role PDF',
        whyDocxLabel: 'Download Role DOCX',
        pdfFilename: prebuiltStem + '.pdf',
        docxFilename: prebuiltStem + '.docx'
      };
    }

    // Case 2: Dynamic exact match (2+ combined roles, OR Engineer sub-tab override, OR company preset + lens override)
    var headerRole = computeHeaderRole(activeObjs, state.lens);
    var rows = dedupRows(activeObjs);
    var featuredList = featuredIds.map(function (id) {
      var c = data.cards[id];
      if (!c) return null;
      var desc = (state.lens === 'creative' && c.creative_line) ? c.creative_line : c.line;
      var href = c.href || '';
      var cleanHref = href.indexOf('http') === 0 ? href.replace(/^https?:\/\//, '') : '';
      return { id: id, title: c.title, desc: desc, cleanHref: cleanHref };
    }).filter(Boolean);

    var shortNames = activeObjs.map(function (r) {
      return sanitizeFilenamePart(r.company ? (r.company + ' ' + r.role) : r.role);
    });
    var rolePart = shortNames.length <= 3
      ? shortNames.join(' + ')
      : (shortNames.slice(0, 2).join(' + ') + ' + ' + (shortNames.length - 2) + ' more');
    var qualifier = base.isNonPublicTab
      ? (' (' + sanitizeFilenamePart(base.label) + ')')
      : (' (' + sanitizeFilenamePart(L.label) + ')');
    var fileStem = 'Alexander Sorrell Resume — ' + rolePart + qualifier;

    var barName = activeObjs.length === 1
      ? ((r0.company ? r0.company + ' — ' : '') + r0.role)
      : activeObjs.map(function (r) { return r.company ? (r.company + ' — ' + r.role) : r.role; }).join(' + ');
    var barQual = base.isNonPublicTab ? (' · ' + base.label) : (' · ' + L.label);

    var near = closestStatic(activeObjs, base);
    return {
      mode: 'dynamic',
      sheetEl: base.sheetEl,
      baseDocxUrl: baseDocxUrl,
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
        summaryAppend: computeSummaryAppend(activeObjs),
        powHeads: (data.pow_heads && data.pow_heads[state.lens]) || {},
        rows: rows,
        featured: featuredList,
        projectSpec: state.lens !== 'creative' ? computeRoleProjectSpec(activeObjs, sheetBaseProjectKey(base.sheetEl)) : null,
        projectsCatalog: data.projects || null
      }
    };
  }

  async function runDynamicExport(btnEl, kind, plan) {
    var staticUrl = kind === 'pdf' ? plan.pdfUrl : plan.docxUrl;
    var staticName = (kind === 'pdf' ? plan.staticPdfFilename : plan.staticDocxFilename) ||
      (kind === 'pdf' ? plan.pdfFilename : plan.docxFilename);
    if (!window.ResumeExport) { triggerStatic(staticUrl, staticName); return; }
    var origHtml = btnEl.innerHTML;
    btnEl.setAttribute('aria-busy', 'true');
    btnEl.textContent = kind === 'pdf' ? 'Building PDF…' : 'Building DOCX…';
    try {
      var live = hasTelemetry(plan) ? await window.ResumeExport.liveNumbers() : null;
      if (plan.mode !== 'dynamic' && !live) {
        console.warn('Live counts did not answer; giving the saved file, which carries its own count date.');
        triggerStatic(staticUrl, staticName);
      } else if (plan.mode !== 'dynamic' && kind === 'pdf') {
        await window.ResumeExport.downloadLivePdf(plan.pdfUrl, plan.sheetEl, (dlPrefix.charAt(0) === '/' ? '/assets/' : 'assets/') + 'pdf-lib.min.js', plan.pdfFilename);
      } else if (kind === 'pdf') {
        await window.ResumeExport.downloadDynamicPdf(plan.sheetEl, plan.spec, plan.pdfFilename);
      } else {
        await window.ResumeExport.downloadDynamicDocx(plan.baseDocxUrl || plan.docxUrl, plan.spec || {}, plan.docxFilename, live);
      }
    } catch (err) {
      console.error('Dynamic resume export failed, using the closest same-lens pre-built file:', err);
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

  function syncFilterGuide() {
    document.querySelectorAll('[data-guide-row]').forEach(function (tr) {
      var slug = tr.getAttribute('data-guide-row');
      var on = state.roles.indexOf(slug) !== -1;
      tr.classList.toggle('guide-row-active', on);
      var btn = tr.querySelector('[data-apply-role]');
      if (btn) {
        btn.setAttribute('data-active', String(on));
        btn.textContent = on ? 'Active ✓' : 'Apply filter';
      }
    });
  }

  function cardHtml(id, lens) {
    var c = data.cards[id]; if (!c) return '';
    var text = (lens === 'creative' && c.creative_line) ? c.creative_line : c.line;
    var t = c.href
      ? (c.href === '#stories'
          ? '<a href="#stories" data-open-stories="1">' + esc(c.title) + '</a>'
          : (c.href === '#red-team'
              ? '<a href="#red-team" data-open-redteam="1">' + esc(c.title) + '</a>'
              : '<a href="' + esc(c.href) + '" target="_blank" rel="noopener">' + esc(c.title) + '</a>'))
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
    showSection('stories');
    if (shouldScroll) {
      var el = document.getElementById('section-stories');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function openRedTeamTab(shouldScroll) {
    showSection('red-team');
    if (shouldScroll) {
      var el = document.getElementById('section-red-team');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function render(syncUrl) {
    var activeSlugs = (state.pinnedCompanyRole ? [state.pinnedCompanyRole] : []).concat(state.roles);
    var activeObjs = activeSlugs.map(function (s) { return data.roles[s]; }).filter(Boolean);
    var L = data.lenses[state.lens] || data.lenses.engineer;
    if (!activeObjs.length) state.filterMatchedOnly = false;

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
    featured.querySelectorAll('[data-open-redteam]').forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); openRedTeamTab(true); });
    });

    var rows = dedupRows(activeObjs);
    currentPlan = applyLength(buildDownloadPlan(activeObjs, ids));
    var matchedProjectCount = applySheetTailoring(currentPlan.sheetEl, activeObjs, ids, rows);
    syncSheetsAndBars(activeObjs, currentPlan);
    syncFilterGuide();

    var dynamic = currentPlan.mode === 'dynamic';
    var pdfName = dynamic ? currentPlan.staticPdfFilename : currentPlan.pdfFilename;
    var docxName = dynamic ? currentPlan.staticDocxFilename : currentPlan.docxFilename;
    var actionsHtml = '<div class="why-actions no-print">' +
      '<a class="why-print-btn" id="why-dl-pdf" href="' + currentPlan.pdfUrl + '" download="' + esc(pdfName) + '">' + esc(currentPlan.whyPdfLabel) + '</a>' +
      '<a class="why-dl-ghost" id="why-dl-docx" href="' + currentPlan.docxUrl + '" download="' + esc(docxName) + '">' + esc(currentPlan.whyDocxLabel) + '</a>' +
      ((activeObjs.length || dynamic) ? '<button type="button" class="why-dl-ghost" id="why-print-btn">Print</button>' : '') +
      '</div>';
    if (dynamic && IS_IOS) {
      actionsHtml += '<p class="why-dl-note no-print">This multi-role combination downloads the closest same-lens pre-built file on iPhone: ' + esc(currentPlan.staticStem) + '.</p>';
    }

    var h = '<div class="why-header"><h2>' + (activeObjs.length ? 'Tailored Role Alignment' : 'Why this view') + '</h2>' + actionsHtml + '</div>';
    var baseInfo = activeBaseInfo();
    var scopeTail = baseInfo.isNonPublicTab ? (' (' + esc(baseInfo.label) + ')') : '';
    if (activeObjs.length === 1) {
      var r = activeObjs[0];
      h += '<p>' + esc(r.why) + '</p>';
      h += '<p class="why-role">' + (r.company ? 'Tailored for <strong>' + esc(r.company) + '</strong> — ' : 'Role focus: <strong>') + esc(r.role) + (r.company ? '' : '</strong>') +
           '. Lens: ' + esc(L.label) + scopeTail + '. Proof promoted to #1–#3: ' + ids.map(function (i) { return esc(data.cards[i].title); }).join(' → ') + '.</p>';
    } else if (activeObjs.length > 1) {
      h += '<p>Combined view across <strong>' + activeObjs.map(function (r) { return esc(r.role); }).join(' + ') + '</strong>.</p>';
      h += '<p class="why-role">Lens: ' + esc(L.label) + scopeTail + '. Proof promoted by overlap: ' + ids.map(function (i) { return esc(data.cards[i].title); }).join(' → ') + '.</p>';
    } else {
      h += '<p>' + esc(L.why) + '</p>';
      h += '<p class="why-role">Cards are ordered: ' + ids.map(function (i) { return esc(data.cards[i].title); }).join(' → ') + '.</p>';
    }

    if (activeObjs.length) {
      h += '<table class="why-table"><thead><tr><th>What the role asks for</th><th>Proof</th></tr></thead><tbody>' +
           rows.map(function (r) {
             var p = r[2] === '#stories'
               ? '<a href="#stories" data-open-stories="1">' + esc(r[1]) + '</a>'
               : (r[2] === '#red-team'
                 ? '<a href="#red-team" data-open-redteam="1">' + esc(r[1]) + '</a>'
                 : (r[2] ? '<a href="' + esc(r[2]) + '" target="_blank" rel="noopener">' + esc(r[1]) + '</a>' : esc(r[1])));
             return '<tr><td>' + esc(r[0]) + '</td><td>' + p + '</td></tr>';
           }).join('') + '</tbody></table>';

      var activeFileDisplay = (dynamic && !IS_IOS) ? currentPlan.pdfFilename : pdfName;
      h += '<div class="why-filter-bar no-print">' +
        '<span><strong>Active filter applied to résumé &amp; downloads:</strong> Summary lead + alignment table + Proof of Work #1–#3' +
        (matchedProjectCount ? (' · ' + matchedProjectCount + ' matched projects highlighted') : '') +
        ' · File: <code>' + esc(activeFileDisplay) + '</code></span>' +
        (matchedProjectCount
          ? '<button type="button" id="why-matched-only-btn" class="why-filter-toggle" aria-pressed="' + String(state.filterMatchedOnly) + '">' +
            (state.filterMatchedOnly ? 'Showing matched projects only (Show all)' : 'Show matched projects only (' + matchedProjectCount + ')') + '</button>'
          : '') +
        '</div>';
    }
    why.innerHTML = h;

    var whyPdf = document.getElementById('why-dl-pdf');
    if (whyPdf) whyPdf.addEventListener('click', function (e) { onDownloadClick(e, whyPdf, 'pdf'); });
    var whyDocx = document.getElementById('why-dl-docx');
    if (whyDocx) whyDocx.addEventListener('click', function (e) { onDownloadClick(e, whyDocx, 'docx'); });
    var pBtn = document.getElementById('why-print-btn');
    if (pBtn) pBtn.addEventListener('click', function () { window.print(); });
    var matchToggle = document.getElementById('why-matched-only-btn');
    if (matchToggle) {
      matchToggle.addEventListener('click', function () {
        state.filterMatchedOnly = !state.filterMatchedOnly;
        render(false);
      });
    }
    why.querySelectorAll('[data-open-stories]').forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); openStoriesTab(true); });
    });
    why.querySelectorAll('[data-open-redteam]').forEach(function (a) {
      a.addEventListener('click', function (e) { e.preventDefault(); openRedTeamTab(true); });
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
    } else {
      var activeEng = document.querySelector('div[data-lens="engineer"] .resume-sheet.active');
      if (activeEng && !ALIAS[activeEng.id]) { try { selectTab(state.engTab); } catch (e) {} }
    }
    render(true);
    if (focusBtn) {
      var btn = lensBtns.filter(function (b) { return b.dataset.lensBtn === targetLens; })[0];
      if (btn) btn.focus();
    }
  }

  function toggleRole(slug, replaceSingle) {
    if (replaceSingle) {
      var alreadyOnly = state.roles.length === 1 && state.roles[0] === slug && !state.pinnedCompanyRole;
      state.roles = alreadyOnly ? [] : [slug];
      state.pinnedCompanyRole = null;
      state.manualLens = false;
    } else {
      var idx = state.roles.indexOf(slug);
      if (idx === -1) state.roles.push(slug);
      else state.roles.splice(idx, 1);
    }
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
    } else {
      var activeEng = document.querySelector('div[data-lens="engineer"] .resume-sheet.active');
      if (activeEng && !ALIAS[activeEng.id]) { try { selectTab(state.engTab); } catch (e) {} }
    }
    render(true);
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
    b.addEventListener('click', function () { toggleRole(b.dataset.roleBtn, false); });
  });

  document.querySelectorAll('[data-apply-role]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      toggleRole(btn.getAttribute('data-apply-role'), true);
      if (why) why.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    });
  });

  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      state.roles = [];
      state.pinnedCompanyRole = null;
      state.manualLens = false;
      state.filterMatchedOnly = false;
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

  // Top section navigation: scroll to deep-dive sections
  var sectionBtns = Array.prototype.slice.call(document.querySelectorAll('[data-section-btn]'));

  sectionBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var targetId = btn.getAttribute('data-section-btn');
      var targetEl = document.getElementById(targetId === 'engineer' ? 'public' : 'deep-' + targetId);
      if (targetEl) {
        targetEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });

  render(false);
  if (location.hash === '#stories') {
    var el = document.getElementById('deep-stories');
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  } else if (location.hash === '#red-team') {
    var el = document.getElementById('deep-red-team');
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  } else if (location.hash === '#synthesis') {
    var el = document.getElementById('deep-synthesis');
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
})();
