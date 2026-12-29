/* Live per-visit PyPI & npm telemetry updater for all three resume hosts.
 * Queries https://alexander-sorrell-resume.pages.dev/api/telemetry (CORS enabled,
 * live PyPI + pypistats + npm fetch) on every page visit and updates the unified
 * npm often rate limits Cloudflare's shared servers (HTTP 429); when it does, the
 * visitor's browser asks npm directly. Updates the unified
 * bottom SHIPPED TOOLING & VERIFIED DOWNLOADS section in place — showing BOTH
 * total downloads with mirrors and direct downloads excluding PyPI mirrors.
 */
(function () {
  'use strict';

  var API_URL = (location.hostname === 'alexander-sorrell-resume.pages.dev')
    ? '/api/telemetry'
    : 'https://alexander-sorrell-resume.pages.dev/api/telemetry';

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

    var dateStr = data.date || (data.timestamp ? data.timestamp.slice(0, 10) : '');
    var timeStr = '';
    if (data.timestamp) {
      try {
        var d = new Date(data.timestamp);
        var hh = String(d.getUTCHours()).padStart(2, '0');
        var mm = String(d.getUTCMinutes()).padStart(2, '0');
        timeStr = dateStr + ' ' + hh + ':' + mm + ' UTC';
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

      // Update unified summary bullet
      var sumEl = blk.querySelector('[data-telemetry-summary="1"] .bullet-content');
      if (sumEl) {
        if (pypiList.length) {
          sumEl.innerHTML =
            '<strong>' + fmt(totWith) + ' lifetime downloads with mirrors (' + fmt(totDirect) + ' direct excluding PyPI mirrors)</strong> ' +
            'across ' + allList.length + ' published packages and ' + totalRel + ' releases on PyPI and npm ' +
            '(live registry pull, ' + dateStr + ') — PyPI: ' + fmt(pypiTot) + ' with mirrors / ' + fmt(pypiDirect) + ' direct · npm: ' + fmt(npmTot) + '.';
        } else {
          sumEl.innerHTML =
            '<strong>' + fmt(npmTot) + ' lifetime downloads</strong> ' +
            'across ' + allList.length + ' published packages and ' + totalRel + ' releases on npm ' +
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
        wmEl.textContent = '# 1. PyPI Verification (pypistats API, last 180 days only) — lifetime PyPI with mirrors (' + fmt(pypiTot) + ' across ' + pypiList.length + ' packages):';
      }
      var dirEl = blk.querySelector('[data-telemetry-direct-comment="1"]');
      if (dirEl && pypiList.length) {
        dirEl.textContent = '#    direct / without mirrors, the PyPI packages total ' + fmt(pypiDirect) + ':';
      }
    });

    if (data.partial) {
      setStatus(blocks, 'Partially refreshed (' + timeStr + ') — some upstream registry endpoints were temporarily unavailable', 'is-warn');
    } else {
      setStatus(blocks, 'Live registry pull · verified from PyPI &amp; npm (' + timeStr + ')', 'is-live');
    }
  }

  // Fill in npm counts the server could not get, straight from npm (one bulk request, CORS open).
  function completeNpm(data) {
    var npm = data.npm || [];
    if (!npm.some(function (p) { return p.error; })) return Promise.resolve(data);
    var since = npm.map(function (p) { return p.first_date; }).sort()[0];
    if (!/^\d{4}-\d\d-\d\d$/.test(since)) return Promise.resolve(data);
    // npm allows 365 days per bulk request
    var DAY = 86400000, end = Date.parse(data.date), names = npm.map(function (p) { return p.package; }), calls = [];
    for (var from = Date.parse(since); from <= end; from += 365 * DAY) {
      calls.push(fetch('https://api.npmjs.org/downloads/range/' + new Date(from).toISOString().slice(0, 10) + ':' +
        new Date(Math.min(from + 364 * DAY, end)).toISOString().slice(0, 10) + '/' + names.join(','))
        .then(function (r) { if (!r.ok) throw new Error('npm HTTP ' + r.status); return r.json(); }));
    }
    return Promise.all(calls).then(function (parts) {
      npm.forEach(function (p) {
        var days = [];
        parts.forEach(function (part) { days = days.concat(part[p.package].downloads); });
        days = days.filter(function (d) { return d.day >= p.first_date; });
        var past = days.filter(function (d) { return d.day < data.date; });
        var today = days.filter(function (d) { return d.day === data.date; });
        var n = function (d) { return d.downloads; };
        p.downloads_lifetime = sum(days, n);
        p.downloads_per_month = sum(past.slice(-30), n);
        p.downloads_last_day = past.length ? past[past.length - 1].downloads : 0;
        p.downloads_current_day = sum(today, n);
        p.error = null;
      });
      data.partial = data.pypi.concat(npm).some(function (p) { return p.error || !p.downloads_lifetime; });
      data.ok = !data.partial;
      return data;
    }).catch(function (err) {
      console.warn('Direct npm refresh failed, keeping the snapshot for npm:', err);
      return data;
    });
  }

  function init() {
    var blocks = Array.prototype.slice.call(document.querySelectorAll('.telemetry-section-block[data-telemetry-scope]'));
    if (!blocks.length || typeof fetch !== 'function') return;

    fetch(API_URL, { mode: 'cors' })
      .then(function (resp) {
        if (!resp.ok) throw new Error('HTTP ' + resp.status);
        return resp.json();
      })
      .then(function (data) {
        if (!data || (!data.pypi && !data.npm)) throw new Error('Invalid telemetry payload');
        return completeNpm(data);
      })
      .then(function (data) {
        applyLiveTelemetry(data, blocks);
        if (!data.partial) window.ResumeTelemetry = data; // downloads use these numbers (lens.js)
      })
      .catch(function () {
        setStatus(blocks, 'Verified registry snapshot shown — live refresh unavailable in this environment', 'is-warn');
      });
  }

  // Closing section: count the public repositories straight from GitHub on every visit, by the same
  // rules as repo_count.py. If GitHub cannot answer, the saved count and its date stay on the page.
  function initRepos() {
    var rules = window.RESUME_REPO_RULES;
    var blocks = Array.prototype.slice.call(document.querySelectorAll('.still-building[data-repo-scope]'));
    if (!rules || !blocks.length || typeof fetch !== 'function') return;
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
    Promise.all(rules.owners.map(function (o) { return page(o, 1); })).then(function (lists) {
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
