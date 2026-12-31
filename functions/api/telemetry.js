// Cloudflare Pages Function: GET /api/telemetry
// Fetches live PyPI (pypi.org + pepy.tech lifetime totals + pypistats.org daily figures) and npm (registry.npmjs.org + api.npmjs.org)
// package telemetry on demand with CORS enabled so all three resume hosts
// (pages.dev, github.io, and bastion-fold-site.workers.dev) display accurate real-time
// download counts (both with mirrors and direct excluding PyPI mirrors) on every visit.

import PACKAGES from "../../packages.json";

const PYPI_PKGS = PACKAGES.pypi.map((p) => p.name);
const NPM_PKGS = PACKAGES.npm.map((p) => p.name);
const ACCOUNT = Object.fromEntries([...PACKAGES.pypi, ...PACKAGES.npm].map((p) => [p.name, p.account]));

// On or before the first npm release (starforge-cli, 2026-08-07).
const NPM_FIRST_DAY = "2026-08-01";

// pypistats deletes days older than about 180, so summing it alone makes lifetime totals shrink.
// [with mirrors, without mirrors] through PYPI_SAVED_THROUGH. Written by pypi_history.py.
// PYPI_SAVED_START
const PYPI_SAVED_THROUGH = "2026-12-28";
const PYPI_SAVED = {
  "cli-enforcement": [
    12023,
    3178
  ],
  "cli-wikia": [
    10892,
    3264
  ],
  "cli-collective": [
    8718,
    2009
  ],
  "cli-fleet": [
    8281,
    2145
  ]
};
// PYPI_SAVED_END

const UA = "PackageTelemetry/2.0 (+https://github.com/Alexander-Sorrell-IT)";

function corsHeaders(extra = {}) {
  return {
    "content-type": "application/json; charset=utf-8",
    "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, OPTIONS",
    "access-control-allow-headers": "Content-Type",
    ...extra,
  };
}

function daysBetween(dateStr, nowDate) {
  if (!dateStr || dateStr === "N/A") return 1;
  const d1 = Date.parse(dateStr.slice(0, 10) + "T00:00:00Z");
  if (!Number.isFinite(d1)) return 1;
  const diff = Math.floor((nowDate.getTime() - d1) / 86400000);
  return Math.max(1, diff);
}

async function fetchJson(url) {
  const resp = await fetch(url, {
    headers: { "user-agent": UA, accept: "application/json" },
  });
  if (!resp.ok) throw new Error(`HTTP ${resp.status} for ${url}`);
  return resp.json();
}

// All-time downloads with mirrors: the exact count on pepy.tech's public badge, which the pages read too.
async function fetchPepyTotal(pkg) {
  const url = `https://static.pepy.tech/personalized-badge/${pkg}?period=total&units=none&left_text=downloads`;
  const resp = await fetch(url, { headers: { "user-agent": UA } });
  if (!resp.ok) throw new Error(`HTTP ${resp.status} for ${url}`);
  const count = />\s*([\d,]+)\s*<\/text>/.exec(await resp.text());
  if (!count) throw new Error(`no exact count on the pepy.tech badge for ${pkg}`);
  return Number(count[1].replace(/,/g, ""));
}

async function fetchPypiPkg(pkg, todayStr, nowDate) {
  const [metaRes, statsRes, totalRes] = await Promise.allSettled([
    fetchJson(`https://pypi.org/pypi/${pkg}/json`),
    fetchJson(`https://pypistats.org/api/packages/${pkg}/overall`),
    fetchPepyTotal(pkg),
  ]);

  let firstVer = "N/A";
  let firstDate = "N/A";
  let latestVer = "N/A";
  let latestDate = "N/A";
  let totalReleases = 0;

  if (metaRes.status === "fulfilled") {
    const meta = metaRes.value;
    const releases = meta.releases || {};
    const vDates = [];
    for (const [ver, files] of Object.entries(releases)) {
      if (Array.isArray(files) && files.length) {
        const t = files[0].upload_time_iso_8601 || files[0].upload_time;
        if (t) vDates.push([t.slice(0, 10), ver]);
      }
    }
    vDates.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
    if (vDates.length) {
      firstDate = vDates[0][0];
      firstVer = vDates[0][1];
    }
    latestVer = (meta.info && meta.info.version) || "N/A";
    const latestFiles = releases[latestVer] || [];
    if (latestFiles.length) {
      latestDate = (latestFiles[0].upload_time_iso_8601 || latestFiles[0].upload_time || "N/A").slice(0, 10);
    } else if (vDates.length) {
      latestDate = vDates[vDates.length - 1][0];
    }
    totalReleases = vDates.length;
  }

  let lifetime = 0;
  let directLifetime = 0;
  let perMonth = 0;
  let lastDay = 0;
  let todayDl = 0;
  let error = null;

  const rows = statsRes.status === "fulfilled" && Array.isArray(statsRes.value.data) ? statsRes.value.data : [];
  const oldest = rows.reduce((a, d) => (d.date < a ? d.date : a), todayStr);
  if (statsRes.status === "fulfilled" && oldest > PYPI_SAVED_THROUGH) {
    // Never publish a total with missing days: report an error so the pages keep the last good one.
    error = `days after ${PYPI_SAVED_THROUGH} are gone from pypistats; run pypi_history.py`;
  } else if (statsRes.status === "fulfilled") {
    const withMirrors = rows
      .filter((d) => d.category === "with_mirrors")
      .sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
    const withoutMirrors = rows.filter((d) => d.category === "without_mirrors");
    const active = withMirrors.length ? withMirrors : rows;

    const [, savedDirect] = PYPI_SAVED[pkg];
    const sinceSaved = (list) =>
      list.filter((d) => d.date > PYPI_SAVED_THROUGH).reduce((s, d) => s + (Number(d.downloads) || 0), 0);
    if (totalRes.status === "fulfilled") lifetime = totalRes.value;
    else error = String(totalRes.reason && totalRes.reason.message || totalRes.reason);
    directLifetime = savedDirect + sinceSaved(withoutMirrors);
    const last30 = active.slice(-30);
    perMonth = last30.reduce((s, d) => s + (Number(d.downloads) || 0), 0);
    const todayEntry = active.find((d) => d.date === todayStr);
    if (todayEntry) todayDl = Number(todayEntry.downloads) || 0;
    const past = active.filter((d) => d.date < todayStr);
    if (past.length) lastDay = Number(past[past.length - 1].downloads) || 0;
    else if (active.length) lastDay = Number(active[active.length - 1].downloads) || 0;
  } else {
    error = String(statsRes.reason && statsRes.reason.message || statsRes.reason || "pypistats fetch failed");
  }

  const fmtV = (v) => (v === "N/A" || String(v).startsWith("v") ? v : `v${v}`);
  return {
    registry: "PyPI (pip)",
    package: pkg,
    account: ACCOUNT[pkg],
    first_version: fmtV(firstVer),
    first_date: firstDate,
    current_version: fmtV(latestVer),
    current_date: latestDate,
    days_live: daysBetween(firstDate, nowDate),
    total_releases: totalReleases,
    downloads_last_day: lastDay,
    downloads_current_day: todayDl,
    downloads_per_month: perMonth,
    downloads_lifetime: lifetime,
    downloads_direct: directLifetime,
    error,
  };
}

// Daily downloads for every npm package. One bulk request per 365-day window (npm's
// bulk limit): per-package requests get rate limited (HTTP 429) and leave totals stale.
async function fetchNpmDownloads(todayStr) {
  const byPkg = Object.fromEntries(NPM_PKGS.map((p) => [p, []]));
  const end = Date.parse(todayStr + "T00:00:00Z");
  const isoDay = (ms) => new Date(ms).toISOString().slice(0, 10);
  for (let from = Date.parse(NPM_FIRST_DAY + "T00:00:00Z"); from <= end; from += 365 * 86400000) {
    const to = Math.min(from + 364 * 86400000, end);
    const data = await fetchJson(
      `https://api.npmjs.org/downloads/range/${isoDay(from)}:${isoDay(to)}/${NPM_PKGS.join(",")}`
    );
    for (const pkg of NPM_PKGS) {
      if (!data[pkg]) throw new Error(`npm bulk downloads missing ${pkg}`);
      byPkg[pkg].push(...data[pkg].downloads);
    }
  }
  return byPkg;
}

async function fetchNpmPkg(pkg, todayStr, nowDate, downloadsPromise) {
  const [metaRes, rangeRes] = await Promise.allSettled([
    fetchJson(`https://registry.npmjs.org/${pkg}`),
    downloadsPromise,
  ]);

  let firstVer = "N/A";
  let firstDate = "N/A";
  let latestVer = "N/A";
  let latestDate = "N/A";
  let totalReleases = 0;

  if (metaRes.status === "fulfilled") {
    const meta = metaRes.value;
    const timeMap = meta.time || {};
    const versions = Object.keys(timeMap).filter((v) => v !== "created" && v !== "modified");
    if (versions.length) {
      firstVer = versions[0];
      firstDate = String(timeMap[firstVer] || timeMap.created || "N/A").slice(0, 10);
    }
    latestVer = (meta["dist-tags"] && meta["dist-tags"].latest) || "N/A";
    latestDate = String(timeMap[latestVer] || timeMap.modified || "N/A").slice(0, 10);
    totalReleases = versions.length;
  }

  let lifetime = 0;
  let perMonth = 0;
  let lastDay = 0;
  let todayDl = 0;
  let error = null;

  if (rangeRes.status === "fulfilled") {
    if (firstDate < NPM_FIRST_DAY) error = `${pkg} is older than NPM_FIRST_DAY; move that date back`;
    let dlList = rangeRes.value[pkg];
    if (firstDate !== "N/A") {
      dlList = dlList.filter((d) => d.day >= firstDate);
    }
    lifetime = dlList.reduce((s, d) => s + (Number(d.downloads) || 0), 0);
    const todayEntry = dlList.find((d) => d.day === todayStr);
    if (todayEntry) todayDl = Number(todayEntry.downloads) || 0;
    const past = dlList.filter((d) => d.day < todayStr);
    if (past.length) lastDay = Number(past[past.length - 1].downloads) || 0;
    perMonth = past.slice(-30).reduce((s, d) => s + (Number(d.downloads) || 0), 0);
  } else {
    error = String(rangeRes.reason && rangeRes.reason.message || rangeRes.reason || "npm range fetch failed");
  }

  const fmtV = (v) => (v === "N/A" || String(v).startsWith("v") ? v : `v${v}`);
  return {
    registry: "NPM (npx)",
    package: pkg,
    account: ACCOUNT[pkg],
    first_version: fmtV(firstVer),
    first_date: firstDate,
    current_version: fmtV(latestVer),
    current_date: latestDate,
    days_live: daysBetween(firstDate, nowDate),
    total_releases: totalReleases,
    downloads_last_day: lastDay,
    downloads_current_day: todayDl,
    downloads_per_month: perMonth,
    downloads_lifetime: lifetime,
    error,
  };
}

export async function onRequestOptions() {
  return new Response(null, { status: 204, headers: corsHeaders() });
}

export async function onRequestGet(context) {
  const reqUrl = new URL(context.request.url);
  const bypassCache = reqUrl.searchParams.get("fresh") === "1";
  const cache = caches.default;
  const cacheKey = new Request("https://alexander-sorrell-resume.pages.dev/api/telemetry", { method: "GET" });

  if (!bypassCache) {
    const cached = await cache.match(cacheKey);
    if (cached) return cached;
  }

  const now = new Date();
  const todayStr = now.toISOString().slice(0, 10);

  const npmDownloads = fetchNpmDownloads(todayStr);
  const [pypi, npm] = await Promise.all([
    Promise.all(PYPI_PKGS.map((p) => fetchPypiPkg(p, todayStr, now))),
    Promise.all(NPM_PKGS.map((p) => fetchNpmPkg(p, todayStr, now, npmDownloads))),
  ]);

  const errors = [...pypi, ...npm]
    .filter((r) => r.error || r.downloads_lifetime === 0)
    .map((r) => ({ package: r.package, error: r.error || "zero lifetime" }));

  const pypiWithoutMirrors = pypi.reduce((s, p) => s + (p.downloads_direct || 0), 0);
  const partial = errors.length > 0;

  const payload = {
    ok: !partial,
    partial,
    timestamp: now.toISOString(),
    date: todayStr,
    pypi,
    npm,
    pypi_without_mirrors: pypiWithoutMirrors,
    errors,
  };

  const resp = new Response(JSON.stringify(payload), {
    status: 200,
    headers: corsHeaders({
      "cache-control": partial ? "no-store" : "public, max-age=180, s-maxage=300",
    }),
  });

  if (!partial) {
    context.waitUntil(cache.put(cacheKey, resp.clone()));
  }
  return resp;
}
