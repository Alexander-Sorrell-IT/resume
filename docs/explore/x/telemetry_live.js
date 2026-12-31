/* Live download counts for every résumé page, pulled by the visitor's own browser on every visit:
 *   PyPI lifetime totals  static.pepy.tech (exact all-time badge)
 *   npm lifetime totals   api.npmjs.org (range totals)
 * Our /api/telemetry only adds release dates, per-day figures and the no-mirrors PyPI count.
 * SNAPSHOT is telemetry_snapshot.json, written in by the build; it fills any gap.
 */
(function () {
  'use strict';

  var API_URL = (location.hostname === 'alexander-sorrell-resume.pages.dev')
    ? '/api/telemetry'
    : 'https://alexander-sorrell-resume.pages.dev/api/telemetry';

  var SNAPSHOT = {"timestamp": "2026-12-31T19:27:15.765Z", "pypi": [{"registry": "PyPI (pip)", "package": "cli-enforcement", "account": "alexander-sorrell-it", "first_version": "v0.1.0", "first_date": "2026-06-29", "current_version": "v0.10.0", "current_date": "2026-10-11", "days_live": 185, "total_releases": 17, "downloads_last_day": 5, "downloads_current_day": 0, "downloads_per_month": 916, "downloads_lifetime": 12069, "downloads_direct": 3179, "error": null}, {"registry": "PyPI (pip)", "package": "cli-wikia", "account": "alexander-sorrell-it", "first_version": "v0.10.0", "first_date": "2026-06-29", "current_version": "v0.21.0", "current_date": "2026-10-11", "days_live": 185, "total_releases": 15, "downloads_last_day": 9, "downloads_current_day": 0, "downloads_per_month": 917, "downloads_lifetime": 10943, "downloads_direct": 3268, "error": null}, {"registry": "PyPI (pip)", "package": "cli-collective", "account": "alexander-sorrell-it", "first_version": "v0.1.0", "first_date": "2026-06-29", "current_version": "v0.7.0", "current_date": "2026-08-29", "days_live": 185, "total_releases": 13, "downloads_last_day": 11, "downloads_current_day": 0, "downloads_per_month": 719, "downloads_lifetime": 8761, "downloads_direct": 2009, "error": null}, {"registry": "PyPI (pip)", "package": "cli-fleet", "account": "alexander-sorrell-it", "first_version": "v0.1.0", "first_date": "2026-06-29", "current_version": "v0.9.0", "current_date": "2026-10-11", "days_live": 185, "total_releases": 12, "downloads_last_day": 10, "downloads_current_day": 0, "downloads_per_month": 749, "downloads_lifetime": 8324, "downloads_direct": 2146, "error": null}], "npm": [{"registry": "NPM (npx)", "package": "starforge-cli", "account": "alexander-sorrell-it", "first_version": "v0.1.0", "first_date": "2026-08-07", "current_version": "v0.14.0", "current_date": "2026-08-13", "days_live": 146, "total_releases": 28, "downloads_last_day": 29, "downloads_current_day": 0, "downloads_per_month": 570, "downloads_lifetime": 5676, "error": null}, {"registry": "NPM (npx)", "package": "sitemap-mcp", "account": "matrixbuilderops", "first_version": "v0.1.0", "first_date": "2026-08-13", "current_version": "v0.7.0", "current_date": "2026-08-28", "days_live": 140, "total_releases": 6, "downloads_last_day": 1, "downloads_current_day": 0, "downloads_per_month": 178, "downloads_lifetime": 1431, "error": null}, {"registry": "NPM (npx)", "package": "filelens-mcp", "account": "matrixbuilderops", "first_version": "v0.1.0", "first_date": "2026-08-13", "current_version": "v0.7.0", "current_date": "2026-08-28", "days_live": 140, "total_releases": 6, "downloads_last_day": 0, "downloads_current_day": 0, "downloads_per_month": 170, "downloads_lifetime": 1411, "error": null}, {"registry": "NPM (npx)", "package": "starreckon", "account": "alexander-sorrell-it", "first_version": "v0.14.0", "first_date": "2026-08-14", "current_version": "v0.31.0", "current_date": "2026-10-11", "days_live": 139, "total_releases": 18, "downloads_last_day": 1, "downloads_current_day": 0, "downloads_per_month": 397, "downloads_lifetime": 3878, "error": null}, {"registry": "NPM (npx)", "package": "verifier-mcp", "account": "matrixbuilderops", "first_version": "v1.0.0", "first_date": "2026-09-04", "current_version": "v1.0.0", "current_date": "2026-09-04", "days_live": 118, "total_releases": 1, "downloads_last_day": 1, "downloads_current_day": 0, "downloads_per_month": 62, "downloads_lifetime": 350, "error": null}, {"registry": "NPM (npx)", "package": "sorrell-engine-mcp", "account": "matrixbuilderops", "first_version": "v1.0.0", "first_date": "2026-09-04", "current_version": "v1.0.0", "current_date": "2026-09-04", "days_live": 118, "total_releases": 1, "downloads_last_day": 4, "downloads_current_day": 0, "downloads_per_month": 77, "downloads_lifetime": 349, "error": null}, {"registry": "NPM (npx)", "package": "package-telemetry", "account": "matrixbuilderops", "first_version": "v1.0.0", "first_date": "2026-09-06", "current_version": "v1.6.0", "current_date": "2026-10-11", "days_live": 116, "total_releases": 12, "downloads_last_day": 2, "downloads_current_day": 0, "downloads_per_month": 316, "downloads_lifetime": 2440, "error": null}], "pypi_without_mirrors": 10602};

  function fmt(n) {
    return Number(n || 0).toLocaleString('en-US');
  }

  function fmt1(n) {
    return Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  }

  function sum(arr, fn) {
    var t = 0;
    for (var i = 0; i < arr.length; i++) t += Number(fn(arr[i]) || 0);
    return t;
  }

  function avg(arr, fn) {
    return arr.length ? (sum(arr, fn) / arr.length) : 0;
  }

  function setStatus(blocks, text, state) {
    blocks.forEach(function (blk) {
      var el = blk.querySelector('[data-telemetry-status]');
      if (!el) return;
      el.classList.remove('is-live', 'is-warn');
      if (state) el.classList.add(state);
      el.innerHTML = '<span class="telemetry-dot"></span>' + text;
    });
  }

  function updateSummaryRow(tr, count, avgDays, avgLast, avgToday, avgMo, avgLife, totalLife, showRates) {
    if (!tr) return;
    var tds = tr.querySelectorAll('td');
    if (tds.length < 8) return;
    tds[1].textContent = count + ' pkgs';
    tds[2].textContent = fmt1(avgDays) + 'd';
    tds[3].textContent = showRates ? (fmt1(avgLast) + ' / day') : '—';
    tds[4].textContent = showRates ? (fmt1(avgToday) + ' / day') : '—';
    tds[5].textContent = showRates ? (fmt1(avgMo) + ' / mo') : '—';
    tds[6].textContent = fmt1(avgLife) + ' / pkg';
    tds[7].textContent = fmt(totalLife);
  }

  function applyLiveTelemetry(data, blocks) {
    var pypiMap = {}, npmMap = {};
    (data.pypi || []).forEach(function (p) { pypiMap[p.package] = p; });
    (data.npm || []).forEach(function (p) { npmMap[p.package] = p; });

    var dateStr = data.pulled;
    var timeStr = '';
    if (data.timestamp) {
      try {
        var d = new Date(data.timestamp);
        var hh = String(d.getUTCHours()).padStart(2, '0');
        var mm = String(d.getUTCMinutes()).padStart(2, '0');
        timeStr = data.timestamp.slice(0, 10) + ' ' + hh + ':' + mm + ' UTC';
      } catch (e) {
        timeStr = dateStr;
      }
    }

    blocks.forEach(function (blk) {
      var scope = blk.getAttribute('data-telemetry-scope') || 'public';
      var pypiList = (data.pypi || []).filter(function (p) {
        return (scope === 'public' || p.account === scope) && p.downloads_lifetime > 0;
      });
      var npmList = (data.npm || []).filter(function (p) {
        return (scope === 'public' || p.account === scope) && p.downloads_lifetime > 0;
      });

      // Only rewrite totals when every expected package in this scope returned valid live counts
      var expectedPypi = (data.pypi || []).filter(function (p) { return scope === 'public' || p.account === scope; }).length;
      var expectedNpm = (data.npm || []).filter(function (p) { return scope === 'public' || p.account === scope; }).length;

      // Update each succeeded package row in the Metrics table
      blk.querySelectorAll('tr[data-telemetry-pkg]').forEach(function (tr) {
        var name = tr.getAttribute('data-telemetry-pkg');
        var p = pypiMap[name] || npmMap[name];
        if (!p || !p.downloads_lifetime) return;
        var tds = tr.querySelectorAll('td');
        if (tds.length < 11) return;
        if (p.first_version && p.first_version !== 'N/A') tds[2].textContent = p.first_version;
        if (p.first_date && p.first_date !== 'N/A') tds[3].textContent = p.first_date;
        if (p.current_version && p.current_version !== 'N/A') tds[4].textContent = p.current_version;
        if (p.current_date && p.current_date !== 'N/A') tds[5].textContent = p.current_date;
        tds[6].textContent = p.days_live + 'd';
        tds[7].textContent = fmt(p.downloads_last_day);
        tds[8].textContent = fmt(p.downloads_current_day);
        tds[9].textContent = fmt(p.downloads_per_month);
        tds[10].textContent = fmt(p.downloads_lifetime);
      });

      if (pypiList.length !== expectedPypi || npmList.length !== expectedNpm) {
        return; // keep snapshot totals intact if any package in scope failed live fetch
      }

      var pypiTot = sum(pypiList, function (p) { return p.downloads_lifetime; });
      var pypiDirect = sum(pypiList, function (p) { return p.downloads_direct; }) || (pypiList.length ? (data.pypi_without_mirrors || 0) : 0);
      var npmTot = sum(npmList, function (p) { return p.downloads_lifetime; });
      var allList = pypiList.concat(npmList);
      var totWith = pypiTot + npmTot;
      var totDirect = pypiDirect + npmTot;
      var totalRel = sum(allList, function (p) { return p.total_releases; });

      // Update unified summary bullet. One account's subtotal says whose it is.
      var whose = { 'public': '', 'all': '', 'alexander-sorrell-it': "the Alexander-Sorrell-IT account's ", 'matrixbuilderops': "the matrixbuilderops account's " }[scope];
      if (whose === undefined) throw new Error('Unknown account scope: ' + scope);
      var sumEl = blk.querySelector('[data-telemetry-summary="1"] .bullet-content');
      if (sumEl) {
        if (pypiList.length) {
          sumEl.innerHTML =
            '<strong>' + fmt(totWith) + ' lifetime downloads with mirrors (' + fmt(totDirect) + ' direct excluding PyPI mirrors)</strong> ' +
            'across ' + whose + allList.length + ' published packages and ' + totalRel + ' releases on PyPI and npm ' +
            '(live registry pull, ' + dateStr + ') — PyPI: ' + fmt(pypiTot) + ' with mirrors / ' + fmt(pypiDirect) + ' direct · npm: ' + fmt(npmTot) + '.';
        } else {
          sumEl.innerHTML =
            '<strong>' + fmt(npmTot) + ' lifetime downloads</strong> ' +
            'across ' + whose + allList.length + ' published packages and ' + totalRel + ' releases on npm ' +
            '(live registry pull, ' + dateStr + ').';
        }
      }

      // Update Averages & Summary rows
      if (pypiList.length) {
        updateSummaryRow(
          blk.querySelector('tr[data-telemetry-cat="pypi-with-mirrors"]'),
          pypiList.length,
          avg(pypiList, function (p) { return p.days_live; }),
          avg(pypiList, function (p) { return p.downloads_last_day; }),
          avg(pypiList, function (p) { return p.downloads_current_day; }),
          avg(pypiList, function (p) { return p.downloads_per_month; }),
          pypiTot / pypiList.length,
          pypiTot,
          true
        );
        updateSummaryRow(
          blk.querySelector('tr[data-telemetry-cat="pypi-direct"]'),
          pypiList.length,
          avg(pypiList, function (p) { return p.days_live; }),
          0, 0, 0,
          pypiDirect / pypiList.length,
          pypiDirect,
          false
        );
      }
      if (npmList.length) {
        updateSummaryRow(
          blk.querySelector('tr[data-telemetry-cat="npm"]'),
          npmList.length,
          avg(npmList, function (p) { return p.days_live; }),
          avg(npmList, function (p) { return p.downloads_last_day; }),
          avg(npmList, function (p) { return p.downloads_current_day; }),
          avg(npmList, function (p) { return p.downloads_per_month; }),
          npmTot / npmList.length,
          npmTot,
          true
        );
      }
      if (pypiList.length) {
        updateSummaryRow(
          blk.querySelector('tr[data-telemetry-cat="all-with-mirrors"]'),
          allList.length,
          avg(allList, function (p) { return p.days_live; }),
          avg(allList, function (p) { return p.downloads_last_day; }),
          avg(allList, function (p) { return p.downloads_current_day; }),
          avg(allList, function (p) { return p.downloads_per_month; }),
          totWith / allList.length,
          totWith,
          true
        );
        updateSummaryRow(
          blk.querySelector('tr[data-telemetry-cat="all-direct"]'),
          allList.length,
          avg(allList, function (p) { return p.days_live; }),
          0, 0, 0,
          totDirect / allList.length,
          totDirect,
          false
        );
      } else {
        updateSummaryRow(
          blk.querySelector('tr[data-telemetry-cat="all-ecosystem"]'),
          allList.length,
          avg(allList, function (p) { return p.days_live; }),
          avg(allList, function (p) { return p.downloads_last_day; }),
          avg(allList, function (p) { return p.downloads_current_day; }),
          avg(allList, function (p) { return p.downloads_per_month; }),
          npmTot / allList.length,
          npmTot,
          true
        );
      }

      // Update cURL verification comments with fresh totals
      var wmEl = blk.querySelector('[data-telemetry-with-mirrors-comment="1"]');
      if (wmEl && pypiList.length) {
        wmEl.textContent = '# 1. PyPI Verification (pepy.tech, all time) — lifetime PyPI with mirrors (' + fmt(pypiTot) + ' across ' + pypiList.length + ' packages):';
      }
      var dirEl = blk.querySelector('[data-telemetry-direct-comment="1"]');
      if (dirEl && pypiList.length) {
        dirEl.textContent = '#    direct / without mirrors (pypistats keeps only the last 180 days, so this prints less), the PyPI packages total ' + fmt(pypiDirect) + ':';
      }
    });

    if (data.partial) {
      setStatus(blocks, 'Partially refreshed (' + timeStr + ') — some registries did not answer, so their saved counts are shown', 'is-warn');
    } else if (data.saved) {
      setStatus(blocks, 'Lifetime totals pulled live from PyPI &amp; npm (' + timeStr + ') · daily figures saved ' + data.saved, 'is-live');
    } else {
      setStatus(blocks, 'Live registry pull · verified from PyPI &amp; npm (' + timeStr + ')', 'is-live');
    }
  }

  function wait(ms) { return new Promise(function (done) { setTimeout(done, ms); }); }

  // One second try: registries sometimes drop or refuse a request.
  function get(url, again) {
    return fetch(url, { mode: 'cors' }).then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + url); return r; })
      .catch(function (err) { if (again) throw err; return wait(1500).then(function () { return get(url, true); }); });
  }

  // All-time downloads with mirrors, exact, as pepy.tech prints it on its public badge.
  function pullPypi(name) {
    return get('https://static.pepy.tech/personalized-badge/' + name + '?period=total&units=none&left_text=downloads')
      .then(function (r) { return r.text(); })
      .then(function (svg) {
        var n = />\s*([\d,]+)\s*<\/text>/.exec(svg);
        if (!n) throw new Error('pepy.tech badge has no exact count for ' + name);
        return Number(n[1].replace(/,/g, ''));
      });
  }

  // Every npm package's daily counts, in one request per 365 days (npm's bulk limit).
  function pullNpm(rows, today) {
    var DAY = 86400000, end = Date.parse(today), names = rows.map(function (p) { return p.package; }), calls = [];
    var since = rows.map(function (p) { return p.first_date; }).sort()[0];
    for (var from = Date.parse(since); from <= end; from += 365 * DAY) {
      calls.push(get('https://api.npmjs.org/downloads/range/' + new Date(from).toISOString().slice(0, 10) + ':' +
        new Date(Math.min(from + 364 * DAY, end)).toISOString().slice(0, 10) + '/' + names.join(','))
        .then(function (r) { return r.json(); }));
    }
    return Promise.all(calls).then(function (parts) {
      return names.map(function (name) {
        return parts.reduce(function (days, part) { return days.concat(part[name].downloads); }, []);
      });
    });
  }

  // Release dates and daily figures from our server; the saved snapshot for any package it could not answer.
  function details() {
    var late = wait(6000).then(function () { throw new Error('no answer in 6 seconds'); });
    return Promise.race([get(API_URL).then(function (r) { return r.json(); }), late]).catch(function (err) {
      console.warn('Release details unavailable, using the saved ones:', err);
      return null;
    }).then(function (api) {
      var saved = null;
      function rows(kind) {
        return SNAPSHOT[kind].map(function (old) {
          var now = api && (api[kind] || []).filter(function (p) { return p.package === old.package && !p.error && p.downloads_lifetime; })[0];
          if (!now) saved = SNAPSHOT.timestamp.slice(0, 10);
          return Object.assign({}, now || old);
        });
      }
      var data = { pypi: rows('pypi'), npm: rows('npm') };
      data.saved = saved;
      data.pypi_without_mirrors = sum(data.pypi, function (p) { return p.downloads_direct; });
      return data;
    });
  }

  function pull() {
    var now = new Date(), today = now.toISOString().slice(0, 10), pad = function (n) { return String(n).padStart(2, '0'); };
    var failed = function (what) { return function (err) { console.warn(what + ' count not pulled:', err); return null; }; };
    return Promise.all([
      details(),
      Promise.all(SNAPSHOT.pypi.map(function (p) { return pullPypi(p.package).catch(failed(p.package)); })),
      pullNpm(SNAPSHOT.npm, today).catch(failed('npm'))
    ]).then(function (got) {
      var data = got[0], pypi = got[1], npm = got[2], gaps = false;
      data.pypi.forEach(function (p, i) {
        if (pypi[i]) p.downloads_lifetime = pypi[i];
        else if (data.saved) gaps = true;
      });
      data.npm.forEach(function (p, i) {
        if (!npm) { if (data.saved) gaps = true; return; }
        var n = function (d) { return d.downloads; }, days = npm[i].filter(function (d) { return d.day >= p.first_date; });
        var past = days.filter(function (d) { return d.day < today; });
        p.downloads_lifetime = sum(days, n);
        p.downloads_per_month = sum(past.slice(-30), n);
        p.downloads_last_day = past.length ? past[past.length - 1].downloads : 0;
        p.downloads_current_day = sum(days.filter(function (d) { return d.day === today; }), n);
      });
      data.partial = gaps;
      data.timestamp = now.toISOString();
      data.date = today;
      data.pulled = now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());
      return data;
    });
  }

  // Counts anywhere on the 3D and Flat pages: one package, the total, and the day they were pulled.
  function fillCounts(data) {
    var all = data.pypi.concat(data.npm), each = function (sel, fn) { Array.prototype.forEach.call(document.querySelectorAll(sel), fn); };
    all.forEach(function (p) { each('[data-dl="' + p.package + '"]', function (el) { el.textContent = fmt(p.downloads_lifetime); }); });
    each('[data-dl-total]', function (el) { el.textContent = fmt(sum(all, function (p) { return p.downloads_lifetime; })); });
    if (!data.partial) each('[data-dl-date]', function (el) {
      el.textContent = 'pulled live from PyPI and npm, ' + new Date(data.timestamp).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
    });
  }

  function init() {
    var blocks = Array.prototype.slice.call(document.querySelectorAll('.telemetry-section-block[data-telemetry-scope]'));
    if (typeof fetch !== 'function') return;
    if (!blocks.length && !document.querySelector('[data-dl],[data-dl-total],[data-dl-date],a[download]')) return;
    // Downloads wait for this: the live numbers, or null when a registry did not answer.
    window.ResumeLive = pull().then(function (data) {
      fillCounts(data);
      applyLiveTelemetry(data, blocks);
      return data.partial ? null : data;
    }).catch(function (err) {
      console.warn('Live counts failed, keeping the saved ones:', err);
      setStatus(blocks, 'Saved registry counts shown — the live pull did not answer', 'is-warn');
      return null;
    });
  }

  // Closing section: count the public repositories straight from GitHub on every visit, by the same
  // rules as repo_count.py. If GitHub cannot answer, the saved count and its date stay on the page.
  function initRepos() {
    var rules = window.RESUME_REPO_RULES;
    var blocks = Array.prototype.slice.call(document.querySelectorAll('.still-building[data-repo-scope]'));
    if (!rules || typeof fetch !== 'function') return;
    var day = function (iso) { return new Date(iso + 'T00:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }); };
    window.resumeRepoDays = function (iso) { var d = new Date(); return Math.round((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - Date.parse(iso)) / 86400000); };
    blocks.forEach(function (blk) {
      var scope = blk.getAttribute('data-repo-scope');
      blk.querySelector('[data-repo-side="public"] [data-n="days"]').textContent = fmt(window.resumeRepoDays(rules.scopes[scope].since));
      blk.querySelector('[data-repo-side="all"] [data-n="days"]').textContent = fmt(window.resumeRepoDays(rules.all_scopes[scope].since));
    });
    function page(owner, n) {
      return fetch('https://api.github.com/users/' + owner + '/repos?per_page=100&page=' + n)
        .then(function (r) { if (!r.ok) throw new Error('GitHub HTTP ' + r.status); return r.json(); })
        .then(function (list) { return list.length < 100 ? list : page(owner, n + 1).then(function (more) { return list.concat(more); }); });
    }
    window.ResumeReposReady = Promise.all(rules.owners.map(function (o) { return page(o, 1); })).then(function (lists) {
      var mine = [].concat.apply([], lists).filter(function (r) {
        return !r.fork && rules.exclude.indexOf(r.full_name) === -1 &&
          (r.name.indexOf(rules.exclude_prefix) !== 0 || rules.keep.indexOf(r.name) !== -1);
      });
      var live = {};
      Object.keys(rules.scopes).forEach(function (scope) {
        var list = mine.filter(function (r) { return scope === 'public' || r.owner.login.toLowerCase() === scope; });
        if (!list.length) throw new Error('GitHub returned no repositories for ' + scope);
        live[scope] = list.length;
      });
      blocks.forEach(function (blk) {
        var side = blk.querySelector('[data-repo-side="public"]'), n = live[blk.getAttribute('data-repo-scope')];
        side.querySelector('[data-n="repos"]').textContent = fmt(n);
        side.querySelector('[data-n="note"]').textContent = 'Repos live, lines counted ' + day(rules.counted);
      });
      window.ResumeRepos = live; // downloads use these numbers (resume_export.js)
    }).catch(function (err) { console.warn('Live repository count failed, keeping the saved count:', err); });
  }

  function start() { init(); initRepos(); }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
