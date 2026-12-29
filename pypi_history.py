#!/usr/bin/env python3
"""Keep every day of PyPI downloads, because pypistats.org deletes days older than about 180.

pypi_history.json holds the daily counts we have saved. "before" is the total of the first
two days (2026-06-29 and 30), already deleted by pypistats when this file was started:
with-mirrors comes from ClickHouse's public PyPI data and equals the drop from our own
Dec 26 snapshot; without-mirrors is the drop from that snapshot, equal to the Dec 5 one.

Running this adds new days and rewrites PYPI_SAVED in functions/api/telemetry.js, so
lifetime = saved days + the days pypistats still has after them.

    python3 pypi_history.py
"""

import datetime
import json
import os
import re
import time
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
HISTORY = os.path.join(ROOT, "pypi_history.json")
FUNCTION = os.path.join(ROOT, "functions", "api", "telemetry.js")
SETTLE_DAYS = 3  # the newest days can still change, so they are never frozen
SAVED_RX = re.compile(r"(// PYPI_SAVED_START\n).*?(// PYPI_SAVED_END)", re.S)


def fetch(package):
    """Return {day: [with mirrors, without mirrors]} as pypistats has it now."""
    request = urllib.request.Request(
        f"https://pypistats.org/api/packages/{package}/overall",
        headers={"User-Agent": "PackageTelemetry/2.0", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        rows = json.load(response)["data"]
    days = {}
    for row in rows:
        slot = ("with_mirrors", "without_mirrors").index(row["category"])
        days.setdefault(row["date"], [0, 0])[slot] = row["downloads"]
    return days


def update():
    """Save new days, then write the saved totals into the site's telemetry code."""
    with open(HISTORY, encoding="utf-8") as handle:
        history = json.load(handle)
    through = (datetime.datetime.now(datetime.timezone.utc).date()
               - datetime.timedelta(days=SETTLE_DAYS)).isoformat()
    saved = {}
    with open(os.path.join(ROOT, "packages.json"), encoding="utf-8") as handle:
        names = [p["name"] for p in json.load(handle)["pypi"]]
    for package in names:
        live = fetch(package)
        if package not in history["packages"]:  # new in packages.json: start its history now
            oldest = datetime.date.fromisoformat(min(live))
            if (datetime.datetime.now(datetime.timezone.utc).date() - oldest).days > 170:
                raise SystemExit(f"{package}: pypistats may already have deleted its first days; add them by hand")
            day_before = (oldest - datetime.timedelta(days=1)).isoformat()
            history["packages"][package] = {"before": [0, 0], "before_through": day_before, "days": {}}
        record = history["packages"][package]
        previous = max(record["days"], default=record.get("before_through", history["before_through"]))
        next_day = (datetime.date.fromisoformat(previous) + datetime.timedelta(days=1)).isoformat()
        if min(live) > next_day:
            raise SystemExit(f"{package}: days between {previous} and {min(live)} are gone from pypistats")
        for day, counts in live.items():
            if day <= through:
                record["days"].setdefault(day, counts)
        record["days"] = dict(sorted(record["days"].items()))
        totals = [record["before"][i] + sum(c[i] for c in record["days"].values()) for i in (0, 1)]
        saved[package] = totals
        time.sleep(1)

    with open(HISTORY, "w", encoding="utf-8") as handle:
        json.dump(history, handle, indent=1)
        handle.write("\n")
    with open(FUNCTION, encoding="utf-8") as handle:
        source = handle.read()
    block = f'const PYPI_SAVED_THROUGH = "{through}";\nconst PYPI_SAVED = {json.dumps(saved, indent=2)};\n'
    source, count = SAVED_RX.subn(lambda m: m.group(1) + block + m.group(2), source)
    if count != 1:
        raise SystemExit("expected one PYPI_SAVED block in telemetry.js")
    with open(FUNCTION, "w", encoding="utf-8") as handle:
        handle.write(source)
    print(f"[saved] PyPI days through {through}: {saved}")


if __name__ == "__main__":
    update()
