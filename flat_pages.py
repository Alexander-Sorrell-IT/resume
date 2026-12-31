"""Write the Flat site into <site>/flat/: the same work as the 3D site, as ordinary separate pages.

explore_page.py calls write() with its own data, so both versions always say the same thing.
"""
import html
import os
import re
import shutil
import urllib.parse

import markdown

import social

from compressed_content import COMPRESSED_DOC_STEMS, COMPRESSED_STATS
from lens_content import LENSES, ROLES, role_doc_stem

RESUME = os.path.dirname(os.path.abspath(__file__))
E = html.escape
GOLD = "#e5a62e"
FULL = {"engineer": "Alexander Sorrell Resume — Engineer", "creative": "Alexander Sorrell Resume — Creative",
        "combined": "Alexander Sorrell Resume — Engineer + Creative"}
REPORTS = (("red-teaming", "Red-teaming", "redteam", "Exploit autopsies, test suites and model scoreboards."),)


def reports(slug):
    """Every report: (address, title, HTML)."""
    out = []
    for _, _, folder, _ in REPORTS:
        for f in sorted(os.listdir(os.path.join(RESUME, folder))):
            with open(os.path.join(RESUME, folder, f), encoding="utf-8") as handle:
                title, text = re.match(r"# (.+?)\n(.*)", handle.read(), re.S).groups()
            title = re.sub(r"^\d+ · ", "", title)
            short = "-".join(slug(re.split(r" [&—(]", title)[0]).split("-")[:5])
            if short == "absence-ledger":
                short = "absence-ledger-autopsies"
            out.append((short, title, markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])))
    return out


def write(site, x):
    """Build every page. x is explore_page's namespace (doors, hallways, projects, stories, numbers)."""
    out = os.path.join(site, "flat")
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(os.path.join(RESUME, "flat"), out)
    doors, halls, slug = x["DOORS"], x["HALLS"], x["slugify"]
    nav_items = [(d[0], d[1]) for d in doors] + [("reports", "Reports"), ("resume", "Resume")]
    pages = []

    def page(path, title, desc, body, color=GOLD, current="", three_d="", closing="", card=""):
        up = "../" if path else ""
        root = up + "../"

        def links():
            return "".join(f'<a href="{up}{i}/"{" aria-current=page" if i == current else ""}>{n}</a>' for i, n in nav_items)
        text = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta name="theme-color" content="#06070a">
{social.tags(title, desc, card or current or "home")}
<link rel="canonical" href="https://alexander-sorrell-resume.pages.dev/flat/{path + "/" if path else ""}">
<link rel="icon" type="image/svg+xml" href="{root}assets/favicon.svg"><link rel="stylesheet" href="{up}site.css"></head>
<body style="--c:{color}"><a class="skip" href="#main">Skip to content</a>
<header class="bar"><a class="me" href="{up or "./"}">Alexander Sorrell</a><nav aria-label="Pages">{links()}</nav>
<a class="call" href="{root}contact.html">Contact</a><div class="view" role="group" aria-label="View"><span aria-current="true">Flat</span><a href="{root}explore/{three_d}" data-3d>3D</a></div>
<details><summary>Menu</summary><nav aria-label="Menu">{links()}</nav></details></header>
<main id="main">{body.replace("@UP@", up).replace("@ROOT@", root)}</main>
<footer><span>Alexander Sorrell</span><a href="https://github.com/Alexander-Sorrell-IT">GitHub</a><a href="https://www.linkedin.com/in/alexander-sorrell-it/">LinkedIn</a><a href="{root}contact.html">Contact me</a></footer>
<div class="telemetry-section-block" data-telemetry-scope="all" hidden></div>{closing}
<script src="{root}explore/x/telemetry_live.js" defer></script><script type="module" src="{up}site.js"></script></body></html>'''
        bad = sorted({m.group(0) for m in x["NO_TALK_RX"].finditer(text)})
        if bad:
            raise SystemExit(f"blocked name on flat/{path}: {bad}")
        if path in pages:
            raise SystemExit(f"two flat pages want the address {path}")
        pages.append(path)
        os.makedirs(os.path.join(out, path), exist_ok=True)
        with open(os.path.join(out, path, "index.html"), "w", encoding="utf-8") as handle:
            handle.write(text)

    def number(num):
        return f'<b data-dl="{num[3:]}">{x["DOWNLOADS"][num[3:]]:,}</b>' if num.startswith("dl:") else f"<b>{E(num)}</b>"

    def rows(items):
        return '<ul class="links">' + "".join(f'<li><a href="@UP@{p}/"><b>{E(n)}</b><span>{E(d)}</span><i>{E(r)}</i></a></li>' for p, n, d, r in items) + "</ul>"

    def step(prev, after):
        def one(item, label):
            return f'<a href="@UP@{item[0]}/"><span>{label}</span>{E(item[1])}</a>' if item else ""
        return f'<nav class="step" aria-label="Next and previous">{one(prev, "Previous")}{one(after, "Next")}</nav>'

    def sentences(name):
        return [s + "." for s in re.split(r"(?<=[a-z0-9)%])\.\s+(?=[A-Z])", x["PROJECTS"][name]["desc"].rstrip("."))]

    # home
    repos = x["REPOS"]
    page("", "Alexander Sorrell", "AI models propose. My code decides. Evals, red-teaming, verification, agent tools and stories.",
         '<h1>Alexander Sorrell</h1><p class="lead">AI models propose. My code decides.</p><div class="doors">'
         + "".join(f'<a href="{i}/" style="--c:{c}"><b>{n}</b><span>{d}</span></a>' for i, n, d, c in doors) + "</div>"
         + "<h2>Also here</h2>" + rows([("resume", "Resume", "Every version, as PDF or Word.", ""),
                                        ("reports", "Reports", "How the red-teaming was done.", "")])
         + '<section class="closing still-building" data-repo-scope="public" id="contact">' + x["side"]("public", "Public", repos["scopes"]["public"])
         + '<div class="mid"><h2>Your ideas, built at the speed of thought.</h2><p>Speed you can audit.</p><a class="btn" href="../contact.html">Contact me</a></div>'
         + x["side"]("all", "Public + private", repos["all_scopes"]["public"]) + "</section>",
         closing=f'<script>window.RESUME_REPO_RULES={x["json"].dumps(repos)}</script>')

    # sections and their projects
    for k, (hall, name, desc, color) in enumerate(doors):
        after = doors[(k + 1) % len(doors)]
        if hall in ("imagine-it", "connect-it"):
            continue
        listed = halls[hall]
        extra = x["MORE"].get(hall, [])
        order = [(slug(r[0]), r[0]) for r in listed] + [(slug(n), n) for n in extra]
        body = f'<h1>{name}</h1><p class="lead">{desc}</p><div class="work">' + "".join(
            f'<a href="@UP@{slug(n)}/"><canvas data-art="{art}" aria-hidden="true"></canvas><div><h2>{E(n)}</h2><p>{E(line)}</p></div>'
            f'<div class="num">{number(num)}{E(what)}</div></a>' for n, art, line, num, what in listed) + "</div>"
        if extra:
            body += "<h2>More in this section</h2>" + rows([(slug(n), n, sentences(n)[0], "") for n in extra])
        if hall == "build-it":
            body += f'<h2>All {len(x["DOWNLOADS"])} published packages</h2><p class="lead">{x["COUNTED"]}</p><ul class="pk">' + "".join(
                f'<li><span>{n}</span><b data-dl="{n}">{v:,}</b></li>' for n, v in sorted(x["DOWNLOADS"].items(), key=lambda i: -i[1])) + "</ul>"
        page(hall, f"{name} · Alexander Sorrell", desc, body + step(None, after), color, hall, "#" + hall)
        for i, (path, n) in enumerate(order):
            row = next((r for r in listed if r[0] == n), None)
            text = sentences(n)
            meta = [m for m in x["PROJECTS"][n]["meta"].split(" · ") if "github.com" not in m]
            head = f'<a class="up" href="@UP@{hall}/">{name}</a><h1 class="long">{E(n)}</h1><p class="lead">{E(row[2] if row else text[0])}</p>'
            head += (f'<div class="num">{number(row[3])}{E(row[4])}</div>' if row else "") + f'<div class="act">{x["link"](n, "btn")}</div>'
            body = f'<div class="top"><div>{head}</div><div class="shot"><canvas data-art="{row[1]}" aria-hidden="true"></canvas></div></div>' if row else head
            body += '<div class="body">' + "".join(f"<p>{E(t)}</p>" for t in (text if row else text[1:]))
            body += '<ul class="meta">' + "".join(f"<li>{E(m)}</li>" for m in meta) + "</ul></div>"
            page(path, f"{n} · Alexander Sorrell", row[2] if row else text[0], body + step(order[i - 1] if i else (hall, name), order[i + 1] if i + 1 < len(order) else after),
                 color, hall, "#" + (path if row else hall))

    # stories and speeches
    hall, name, desc, color = doors[3]
    tales = [(slug(n), n, line, f, art) for f, n, art, line in x["STORIES"]]
    talks = []
    for f in x["SPEECHES"]:
        title = x["story"](f)[0]
        talks.append((slug(title), title, f))
    page(hall, f"{name} · Alexander Sorrell", desc, f'<h1>{name}</h1><p class="lead">{desc}</p><div class="work">' + "".join(
        f'<a href="@UP@{p}/"><canvas data-art="{art}" aria-hidden="true"></canvas><div><h2>{E(n)}</h2><p>{E(line)}</p></div><p class="about">{E(x["ABOUT"][f])}</p></a>'
        for p, n, line, f, art in tales) + "</div><h2>Speeches</h2>" + rows([(p, n, x["ABOUT"][f], "") for p, n, f in talks])
        + "<h2>Also in this universe</h2>" + rows([("balance-due", "Balance Due", x["ABOUT"]["SYNTHESIS.md"], "")])
        + step(None, doors[4]), color, hall, "#" + hall)
    reading = [(p, n, f) for p, n, _, f, _ in tales] + talks + [("balance-due", "Balance Due", "SYNTHESIS.md")]
    in_3d = {t[0] for t in tales}
    for i, (path, n, f) in enumerate(reading):
        page(path, f"{n} · Alexander Sorrell", x["ABOUT"][f],
             f'<a class="up" href="@UP@{hall}/">{name}</a><h1 class="long">{E(n)}</h1><p class="lead">{E(x["ABOUT"][f])}</p><article class="read">{x["story"](f)[2]}</article>'
             + step(reading[i - 1] if i else (hall, name), reading[i + 1] if i + 1 < len(reading) else doors[4]), color, hall, "#" + (path if path in in_3d else hall))

    # synthesis: how I work
    hall, name, desc, color = doors[4]
    ways = x["METHODS"]
    page(hall, f"{name} · Alexander Sorrell", ways[0][2], f'<h1>{name}</h1><p class="lead">{desc}. {E(ways[0][3])}</p><div class="doors two">' + "".join(
        f'<a href="@UP@{p}/" style="--c:{c}"><b>{n}</b><span>{d}</span></a>' for p, n, d, c in x["PATHS"]) + '</div><h2>How I do it</h2><div class="work">' + "".join(
        f'<a href="@UP@{p}/"><canvas data-art="{art}" aria-hidden="true"></canvas><div><h2>{E(n)}</h2><p>{E(line)}</p></div><p class="about">{E(about)}</p></a>'
        for p, n, line, about, art, _ in ways) + "</div>" + step(None, doors[0]), color, hall, "#" + hall)
    for i, (path, n, line, about, art, text) in enumerate(ways):
        page(path, f"{n} · Alexander Sorrell", about, f'<div class="top"><div><a class="up" href="@UP@{hall}/">{name}</a><h1 class="long">{E(n)}</h1><p class="lead">{E(about)}</p></div>'
             f'<div class="shot"><canvas data-art="{art}" aria-hidden="true"></canvas></div></div><article class="read">{text}</article>'
             + step(ways[i - 1] if i else (hall, name), ways[i + 1] if i + 1 < len(ways) else doors[0]), color, hall, "#" + path)

    for (path, n, d, c), other in zip(x["PATHS"], x["PATHS"][::-1]):
        body = "".join(
            f'<div class="stop"><canvas data-art="{art}" aria-hidden="true"></canvas><div>{f'<p class="tag">{x["tag_of"](sid)}</p>' if x["tag_of"](sid) else ""}<h2>{E(title)}</h2><p>{E(line)}</p><p class="about">{E(about)}</p><div class="act">'
            + "".join(f'<a class="btn{" ghost" if i else ""}" href="@UP@{"imagine-it" if b[1] == "speeches" else b[1]}/">{E(b[0])}</a>' for i, b in enumerate((go, twin)) if b) + "</div></div></div>"
            for sid, title, art, line, about, go, twin in x["STEPS"][path])
        page(path, f"{n} · {name} · Alexander Sorrell", d, f'<a class="up" href="@UP@{hall}/">{name}</a><h1>{n}</h1><p class="lead">{d}.</p><div class="work">{body}</div>'
             + step((hall, name), other), c, hall, "#" + path, card=path)

    made, (path, name, _, c) = x["PIECE_PAGES"], x["PATHS"][1]
    for i, (p, title, about, text) in enumerate(made):
        text = re.sub(r'<a href="open:([\w-]+)">', r'<a href="@UP@\1/">', text)
        page(p, f"{title} · Alexander Sorrell", about, f'<a class="up" href="@UP@{path}/">{name}</a><h1 class="long">{E(title)}</h1><p class="lead">{E(about)}</p><article class="read">{text}</article>'
             + step(made[i - 1] if i else (path, name), made[i + 1] if i + 1 < len(made) else (path, name)), c, hall, "#" + path, card=path)

    # reports
    written = reports(slug)
    body = '<h1>Reports</h1><p class="lead">The long version, for people who want to check the work.</p>'
    for _, label, _, about in REPORTS:
        body += f"<h2>{label}</h2><p>{about}</p>" + rows([(short, title, "", "") for short, title, _ in written])
    page("reports", "Reports · Alexander Sorrell", "Red-teaming reports.", body, GOLD, "reports")
    for i, (path, title, text) in enumerate(written):
        page(path, f"{title} · Alexander Sorrell", f"{title}. A red-teaming report by Alexander Sorrell.", f'<a class="up" href="@UP@reports/">Reports</a><h1 class="long">{E(title)}</h1><article class="read">{text}</article>'
             + step(written[i - 1] if i else ("reports", "Reports"), written[i + 1] if i + 1 < len(written) else None), GOLD, "reports")

    # resume downloads
    def files(stem, folder=""):
        if not os.path.exists(os.path.join(site, "downloads", folder, stem + ".docx")):  # PDFs are made after this step
            raise SystemExit(f"resume file missing: {stem}.docx")
        base = "@ROOT@downloads/" + folder + urllib.parse.quote(stem)
        return f'<a href="{base}.pdf" download>PDF</a><a href="{base}.docx" download>Word</a>'
    versions = "".join(f'<tr><td>{E(LENSES[k]["label"])}</td><td>{files(FULL[k])}</td><td>{files(COMPRESSED_DOC_STEMS[k])}<small>{COMPRESSED_STATS[k].split(" · ")[0].lower()}</small></td></tr>' for k in FULL)
    jobs = "".join(f'<tr><td>{E(r["role"])}</td><td>{files(role_doc_stem(s, r["lens"]), "roles/")}</td><td><a href="@ROOT@?roles={s}">Read it here</a></td></tr>'
                   for s, r in ROLES.items() if not r["company"])
    page("resume", "Resume · Alexander Sorrell", "Every version of Alexander Sorrell's resume, as PDF or Word.",
         '<h1>Resume</h1><p class="lead">Pick a version. Each comes as a PDF or a Word file.</p>'
         f'<h2>By kind of work</h2><table class="files"><thead><tr><th>Version</th><th>Full</th><th>Short</th></tr></thead><tbody>{versions}</tbody></table>'
         f'<h2>By job</h2><table class="files"><thead><tr><th>Job</th><th>Download</th><th>On screen</th></tr></thead><tbody>{jobs}</tbody></table>'
         '<div class="act"><a class="btn" href="@ROOT@?view=resume">Read the full resume on screen</a></div>', GOLD, "resume",
         closing=f'<script>window.RESUME_REPO_RULES={x["json"].dumps(repos)}</script>')
    print(f"[build] {len(pages)} flat pages")
