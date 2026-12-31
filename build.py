#!/usr/bin/env python3
"""
build.py - Authentic & Faithful Resume Builder
Faithfully renders the exact content, structure, and text of the 3 resumes
with embedded Starreckon QR code, exact PDF/DOCX downloads, and responsive layout.
"""

import os
import urllib.parse
import shutil
import re
import html
import subprocess
import tempfile
import contact_page
import docx
import json
import sys
from lens_content import LENSES, CARDS, ROLES, prebuilt_role_variants, role_doc_stem
from projects_catalog import BASE_PROJECT_SETS, PROJECTS, ROLE_PROJECT_GROUPS, role_project_spec
from compressed_content import COMPRESSED_DOC_STEMS, COMPRESSED_STATS

NO_TALK_RX = re.compile(r"\b(?:tierva|vortex|omnicli|scan4me|oracle|basilisk|code[\s_-]*crusher|bastion[\s_-]*fold|signalcore)\b", re.I)
DOSSIER_JUNK_RX = re.compile(r"see your land|did not have|28 written up|EVERY REPOSITORY, WRITTEN FROM ITS DOSSIER", re.I)

POW_HEADS_JS = {
    "engineer": {
        "absence-ledger": "Adversarial red-teaming & hardening",
        "verdict-bench": "Harness-vs-harness agent benchmark",
        "hexbreaker": "Calibrated abstention under attack",
        "two-counters": "Two counters, two authors",
        "kernel-boundary": "The kernel certifies the boundary",
        "hgx-cleanroom": "Byte-for-byte ground truth",
        "payout-gate": "The payout function cannot receive",
        "measured-velocity": "Measured, not remembered",
    },
    "creative": {
        "absence-ledger": "Absence Ledger",
        "dramatic-speeches": "Dramatic Speeches",
        "story-universe": "Universe 01 — The City",
        "starreckon-card": "Verified AI-coding audit card",
        "doomcaller": "Interactive Character & Procedural",
    },
}
POW_HEADS_JS["combined"] = POW_HEADS_JS["engineer"]

ROOT = os.path.dirname(os.path.abspath(__file__))
RESUMES_DIR = os.path.join(ROOT, "resumes")
SITE_DIR = os.environ.get("SITE_OUT") or os.path.join(ROOT, "_site")
# Public URL this build will be served from (drives canonical / og:url / link previews).
# The github.io copy is built with SITE_URL=https://alexander-sorrell-it.github.io/resume/
SITE_URL = (os.environ.get("SITE_URL") or "https://alexander-sorrell-resume.pages.dev").rstrip("/") + "/"
SITE_HOST = SITE_URL.split("://", 1)[1].rstrip("/")
ASSETS_DIR = os.path.join(SITE_DIR, "assets")
DOWNLOADS_DIR = os.path.join(SITE_DIR, "downloads")

RESUME_CONFIGS = [
    {
        "id": "public",
        "title": "All Public Repos",
        "subtitle": "Consolidated Public Surface (Both Accounts)",
        "docx_src": "Alexander Sorrell Resume — Engineer.docx",
        "pdf_name": "Alexander Sorrell Resume — Engineer.pdf",
        "docx_name": "Alexander Sorrell Resume — Engineer.docx",
        "default": True
    },
    {
        "id": "alexander-sorrell-it",
        "title": "Alexander-Sorrell-IT",
        "subtitle": "Primary Architecture & Verification",
        "docx_src": "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT).docx",
        "pdf_name": "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT).pdf",
        "docx_name": "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT).docx",
        "default": False
    },
    {
        "id": "matrixbuilderops",
        "title": "matrixbuilderops",
        "subtitle": "Agent Fleets & Operational Machinery",
        "docx_src": "Alexander Sorrell Resume — Public (matrixbuilderops).docx",
        "pdf_name": "Alexander Sorrell Resume — Public (matrixbuilderops).pdf",
        "docx_name": "Alexander Sorrell Resume — Public (matrixbuilderops).docx",
        "default": False
    }
]

def clean(text):
    if not text:
        return ""
    return text.replace("\u00a0", " ").strip()

def is_border(line):
    s = line.strip()
    if not s:
        return True
    return set(s).issubset({"=", "-", "─", "│", " "})

def linkify(text):
    # Linkify github.com, linkedin.com, emails, and npx
    escaped = html.escape(text)
    # Linkify URLs
    escaped = re.sub(
        r"(https?://[^\s]+)",
        r'<a href="\1" target="_blank" rel="noopener">\1</a>',
        escaped
    )
    # Linkify github.com/xxx/yyy (without swallowing trailing sentence punctuation)
    escaped = re.sub(
        r'(?<!")(github\.com/[a-zA-Z0-9_\-\./]*[a-zA-Z0-9_\-/])',
        r'<a href="https://\1" target="_blank" rel="noopener">\1</a>',
        escaped
    )
    # Linkify linkedin.com/in/xxx
    escaped = re.sub(
        r'(?<!")(linkedin\.com/in/[a-zA-Z0-9_\-]+)',
        r'<a href="https://\1" target="_blank" rel="noopener">\1</a>',
        escaped
    )
    # Linkify email
    escaped = re.sub(
        r'([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)',
        r'<a href="mailto:\1">\1</a>',
        escaped
    )
    return escaped

def parse_docx_resume(file_path):
    doc = docx.Document(file_path)
    
    # Skills from Table 1
    skills = []
    if len(doc.tables) > 1:
        for row in doc.tables[1].rows:
            cat = clean(row.cells[0].text)
            details = clean(row.cells[1].text) if len(row.cells) > 1 else ""
            if cat and cat.lower() != "category":
                skills.append({"category": cat, "details": details})
                
    paras = [clean(p.text) for p in doc.paragraphs if clean(p.text)]
    return skills, paras

def _telemetry_cat_slug(cat):
    c = cat.strip().lower()
    if "pypi" in c and "direct" in c:
        return "pypi-direct"
    if "pypi" in c:
        return "pypi-with-mirrors"
    if "npm" in c:
        return "npm"
    if "all" in c and "direct" in c:
        return "all-direct"
    if "all" in c and "mirror" in c:
        return "all-with-mirrors"
    if "all ecosystem" in c:
        return "all-ecosystem"
    return ""


def render_pipe_table(pipe_lines, title=""):
    rows = []
    for l in pipe_lines:
        if "│" in l and not is_border(l):
            cells = [clean(c) for c in l.split("│")]
            rows.append(cells)
            
    if not rows:
        return ""
        
    headers = rows[0]
    data_rows = rows[1:]
    tbl_kind = ""
    if headers and headers[0] == "Type" and len(headers) >= 10:
        tbl_kind = "metrics"
    elif headers and headers[0] == "Category":
        tbl_kind = "summary"
    elif headers and headers[0] == "Type" and len(headers) == 3:
        tbl_kind = "directory"
    tbl_attr = f" data-telemetry-table='{tbl_kind}'" if tbl_kind else ""
    
    out = ["<div class='resume-table-wrapper'>"]
    if title:
        out.append(f"<h4 class='table-title'>{html.escape(title)}</h4>")
    out.append(f"<div class='table-scroll' tabindex='0'><table class='resume-data-table'{tbl_attr}>")
    out.append("<thead><tr>")
    for h in headers:
        out.append(f"<th>{html.escape(h)}</th>")
    out.append("</tr></thead><tbody>")
    
    for r in data_rows:
        is_highlight = any(kw in "".join(r).upper() for kw in ["TOTAL", "ALL ECOSYSTEM", "ALL (", "AVERAGES"])
        row_cls = " class='highlight-row'" if is_highlight else ""
        row_attr = ""
        if tbl_kind == "metrics" and len(r) >= 2:
            row_attr = f" data-telemetry-pkg='{html.escape(r[1])}'"
        elif tbl_kind == "summary" and r:
            slug = _telemetry_cat_slug(r[0])
            if slug:
                row_attr = f" data-telemetry-cat='{slug}'"
        out.append(f"<tr{row_cls}{row_attr}>")
        for idx, cell in enumerate(r):
            if idx == 0 and cell.lower() in ["pip", "npx"]:
                badge_cls = "badge-pip" if cell.lower() == "pip" else "badge-npx"
                out.append(f"<td><span class='pkg-pill {badge_cls}'>{html.escape(cell)}</span></td>")
            else:
                out.append(f"<td>{html.escape(cell)}</td>")
        out.append("</tr>")
        
    out.append("</tbody></table></div></div>")
    return "\n".join(out)

def render_projects_block_html(project_spec):
    """Render a curated SELECTED PROJECTS block matching render_resume_body() 1:1."""
    section = "<details class='resume-section' open><summary class='resume-summary'>{}</summary>"
    out = [
        "<div class='projects-section-block'>",
        section.format(html.escape(project_spec["heading"])),
        f"<p class='resume-p'>{linkify(project_spec['intro'])}</p>",
        "</details>",
    ]
    for group_title, proj_ids in project_spec["groups"]:
        out.append(section.format(html.escape(group_title)))
        for pid in proj_ids:
            proj = PROJECTS[pid]
            out.append("<div class='project-entry'>")
            out.append(
                f"<p class='proj-headline'><strong class='proj-name'>{html.escape(proj['title'])}</strong>"
                f" — <span class='proj-summary'>{linkify(proj['desc'])}</span></p>"
            )
            out.append(f"<p class='proj-metrics-line'>{linkify(proj['meta'])}</p>")
            out.append("</div>")
        out.append("</details>")
    if project_spec.get("footer"):
        out.append(f"<p class='resume-p'>{linkify(project_spec['footer'])}</p>")
    out.append("</div>")
    return "\n".join(out)


def dedup_resume_paras(paras):
    """
    Tidy resume content for the page. Every PROOF OF WORK bullet stays, so the page matches its PDF.

    * In SELECTED PROJECTS, strip the repeated " (Private Repository — Not Public"
      suffix from touchstone/absence-ledger entries — it's already stated once
      in the section intro line.
    """
    # Two formats for the "private — not public" annotation:
    # 1. Description paragraph: "absence-ledger (Private Repository — Not Public; ...) — ..."
    # 2. Metrics paragraph:     "Private repo (not public; alignerr-ml-tasks) · Python ..."
    PRIVATE_DESC = " (Private Repository — Not Public"
    PRIVATE_METRICS_START = "Private repo (not public; "
    PRIVATE_METRICS_END = ")"

    out = []
    in_projects = False

    for p in paras:
        # Track section headings (ALL-CAPS, short, no bullets/tables)
        is_head = p.isupper() and len(p) < 80 and ("│" not in p) and ("•" not in p)
        if is_head:
            if p.startswith("PROOF OF WORK"):
                in_projects = False
            elif p.startswith("SELECTED PROJECTS") or p.startswith("PROJECTS —"):
                in_projects = True
            elif p.startswith("SHIPPED TOOLING") or p.startswith("EDUCATION & CERTIFICATIONS"):
                in_projects = False
            out.append(p)
            continue

        # In SELECTED PROJECTS: strip repeated "private — not public" from
        # touchstone/absence-ledger entries.
        if in_projects:
            if PRIVATE_DESC in p:
                p = p.replace(PRIVATE_DESC, "")
                if p.rstrip().endswith(")"):
                    p = p.rstrip()[:-1] + ")"
            if PRIVATE_METRICS_START in p:
                # Remove "Private repo (not public; X)" from metrics line
                start = p.find(PRIVATE_METRICS_START)
                end = p.find(PRIVATE_METRICS_END, start)
                if end >= 0:
                    p = p[:start] + p[end + 1:]
                    # Clean up double separators
                    p = p.replace(" · ·", " ·").replace(" · ", " ·", 1) if p.startswith(" ·") else p

        out.append(p)

    return out


with open(os.path.join(ROOT, "explore_page.py"), encoding="utf-8") as _handle:
    DYNAMIC = os.environ.get("DYNAMIC") == "1" or "\nLIVE = True\n" in _handle.read()

# The plain address opens the 3D site, or the Flat site for people who chose it, want less motion or have no 3D.
# Any address with something after it (?role, #section, ?view=resume) stays on this full resume page.
FIRST_VISIT = """<script>(function () {
  if (location.search || location.hash) return;
  var to = 'explore/';
  try {
    if (localStorage.getItem('resume-view') === 'flat' || matchMedia('(prefers-reduced-motion: reduce)').matches ||
        !document.createElement('canvas').getContext('webgl2')) to = 'flat/';
  } catch (err) { to = 'flat/'; }
  location.replace(to);
})();</script>
        """
VIEW_BUTTONS = """<nav class="view-switch no-print" aria-label="Rest of the site"><a href="flat/">Flat site</a><a href="explore/">3D site</a><a class="call" href="contact.html">Contact</a></nav>
        """


def render_resume_body(skills, paras, telemetry_scope=None):
    """
    Renders paragraphs faithfully following the exact sequence of the document.
    """
    html_out = []
    i = 0
    n = len(paras)
    in_projects = False
    in_telemetry = False
    section_open = False
    seen_section = False
    closing_sides = {}

    # Section-level collapse. The résumé used to render as one uninterrupted
    # wall; every ALL-CAPS section is now a <details> so the page has structure
    # on first paint. The first section stays open so the content is not hidden.
    html_out.append(
        "<div class='section-toolbar no-print'>"
        "<span class='section-toolbar-label'>Sections</span>"
        "<button type='button' class='sec-toggle-btn' data-sec-action='expand'>Expand all</button>"
        "<button type='button' class='sec-toggle-btn' data-sec-action='collapse'>Collapse all</button>"
        "</div>"
    )
    
    while i < n:
        p = paras[i]
        
        # Skip pure ascii border lines
        if is_border(p):
            i += 1
            continue
            
        # Section Heading
        if p.isupper() and len(p) < 80 and not ("│" in p) and not ("•" in p):
            # Close the previous section before opening the next one, so the
            # wrapper <div>s below never end up nesting inside a stale <details>.
            if section_open:
                html_out.append("</details>")
                section_open = False

            if not in_projects and (p.startswith("SELECTED PROJECTS") or p.startswith("PROJECTS —")):
                html_out.append("<div class='projects-section-block'>")
                in_projects = True
            elif in_projects and (p.startswith("SHIPPED TOOLING") or p.startswith("EDUCATION & CERTIFICATIONS")):
                html_out.append("</div>")
                in_projects = False

            if telemetry_scope and not in_telemetry and p.startswith("SHIPPED TOOLING"):
                html_out.append(f"<div class='telemetry-section-block' data-telemetry-scope='{html.escape(telemetry_scope)}'>")
                in_telemetry = True

            closing = p == "STILL BUILDING"
            html_out.append(
                f"<details class='resume-section{' still-building' if closing else ''}'"
                f"{f' data-repo-scope={chr(34)}{telemetry_scope}{chr(34)}' if closing else ''}"
                f"{' open' if closing or not seen_section else ''}>"
                f"<summary class='resume-summary'>{html.escape(p)}</summary>"
            )
            section_open = True
            seen_section = True

            if in_telemetry and p.startswith("SHIPPED TOOLING"):
                html_out.append(
                    "<p class='telemetry-live-status no-print' data-telemetry-status>"
                    "<span class='telemetry-dot'></span>Refreshing live counts from PyPI &amp; npm…</p>"
                )
            
            # If this is Skills section, inject skills table right after
            if "TECHNICAL SKILLS" in p and skills:
                html_out.append("<div class='skills-table-wrap'><table class='skills-table'><tbody>")
                for sk in skills:
                    html_out.append(f"""
                    <tr>
                        <td class='skills-cat'>{html.escape(sk['category'])}</td>
                        <td class='skills-val'>{linkify(sk['details'])}</td>
                    </tr>
                    """)
                html_out.append("</tbody></table></div>")
            i += 1
            continue
            
        # Detect ASCII pipe table block
        if "│" in p:
            table_lines = [p]
            i += 1
            while i < n and ("│" in paras[i] or is_border(paras[i])):
                if not is_border(paras[i]):
                    table_lines.append(paras[i])
                i += 1
            html_out.append(render_pipe_table(table_lines))
            continue
            
        # Detect multi-line Project Entry (with lines, commits, Code:, etc.)
        if "\n" in p and (" — " in p or "Code:" in p or "lines" in p):
            sublines = [clean(s) for s in p.split("\n") if clean(s)]
            html_out.append("<div class='project-entry'>")
            first_line = sublines[0]
            if " — " in first_line and not first_line.startswith("•"):
                p_parts = first_line.split(" — ", 1)
                html_out.append(f"<p class='proj-headline'><strong class='proj-name'>{html.escape(p_parts[0])}</strong> — <span class='proj-summary'>{linkify(p_parts[1])}</span></p>")
            else:
                html_out.append(f"<p class='proj-headline'><strong class='proj-name'>{html.escape(first_line)}</strong></p>")
                
            for sl in sublines[1:]:
                if sl.startswith("Code:"):
                    html_out.append(f"<p class='proj-code-line'><strong>Code:</strong> {linkify(sl.replace('Code:', '').strip())}</p>")
                elif sl.startswith("Run:") or "Built on:" in sl:
                    html_out.append(f"<p class='proj-run-line'><strong>Run / Built on:</strong> {linkify(sl)}</p>")
                else:
                    html_out.append(f"<p class='proj-metrics-line'>{linkify(sl)}</p>")
                    
            html_out.append("</div>")
            i += 1
            continue

        # Bullet item
        if p.startswith("•") or p.startswith("-"):
            clean_b = re.sub(r"^[•\-\*]\s*", "", p)
            if in_telemetry and "lifetime downloads" in clean_b:
                m_dl = re.match(r"^([\d,]+ lifetime downloads(?:\s+with mirrors \([^)]+\))?)\s*(.*)", clean_b)
                if m_dl:
                    head, tail = m_dl.groups()
                    html_out.append(
                        f"<div class='resume-bullet' data-telemetry-summary='1'><span class='bullet-dot'>•</span>"
                        f"<div class='bullet-content'><strong>{html.escape(head)}</strong> {linkify(tail)}</div></div>"
                    )
                else:
                    html_out.append(
                        f"<div class='resume-bullet' data-telemetry-summary='1'><span class='bullet-dot'>•</span>"
                        f"<div class='bullet-content'>{linkify(clean_b)}</div></div>"
                    )
                i += 1
                continue
            match = re.match(r"^([^.:]{4,80}[.:])\s*(.*)", clean_b)
            if match:
                head, tail = match.groups()
                html_out.append(f"<div class='resume-bullet'><span class='bullet-dot'>•</span><div class='bullet-content'><strong>{html.escape(head)}</strong> {linkify(tail)}</div></div>")
            else:
                html_out.append(f"<div class='resume-bullet'><span class='bullet-dot'>•</span><div class='bullet-content'>{linkify(clean_b)}</div></div>")
            i += 1
            continue
            
        # Experience Header (Role — Company · Location · Dates). Keep tight so a
        # project paragraph mentioning a year is never treated as a job title.
        if (
            " — " in p
            and "\n" not in p
            and " · " in p
            and len(p) < 240
            and not p.startswith("•")
            and ("Present" in p or re.search(r"20\d{2}", p))
        ):
            html_out.append(f"<h4 class='exp-role-title'>{html.escape(p)}</h4>")
            i += 1
            continue
            
        # CLI command
        if p.startswith("curl ") or p.startswith("npx "):
            html_out.append(f"<pre class='code-block'><code>{html.escape(p)}</code></pre>")
            i += 1
            continue
            
        # Closing section: public totals, the line in the middle, public + private totals.
        # telemetry_live.js keeps the public count and both day counts current.
        side = re.match(r"(Public(?: \+ private)?): (\d+) repositories · ([\d,]+) lines of code · since (.+?) · (\d+) days \(counted (.+)\)$", p)
        if side:
            label, repos, lines, since, days, counted = side.groups()
            key = "all" if "private" in label else "public"
            closing_sides[key] = (
                f"<div class='closing-side' data-repo-side='{key}' data-repo-line='{html.escape(p)}'>"
                f"<h4>{label}</h4>"
                f"<p><b data-n='repos'>{repos}</b> repositories</p><p><b>{lines}</b> lines of code</p>"
                f"<p><b data-n='days'>{days}</b> days since {since}</p>"
                f"<small data-n='note'>Counted {counted}</small></div>")
            i += 1
            continue
        if p.startswith("Your ideas, built at the speed of thought."):
            html_out.append(
                "<div class='closing-grid'>" + closing_sides["public"]
                + "<div class='closing-middle'><p>Your ideas, built at the speed of thought.</p><p>Speed you can audit.</p>"
                "<a href='contact.html'>Contact me</a></div>" + closing_sides["all"] + "</div>")
            i += 1
            continue

        # Standard paragraph
        extra_p_attr = ""
        if in_telemetry:
            if p.startswith("# 1. PyPI Verification"):
                extra_p_attr = " data-telemetry-with-mirrors-comment='1'"
            elif "direct / without mirrors" in p or "without mirrors, the PyPI" in p:
                extra_p_attr = " data-telemetry-direct-comment='1'"
        html_out.append(f"<p class='resume-p'{extra_p_attr}>{linkify(p)}</p>")
        i += 1

    if section_open:
        html_out.append("</details>")
        section_open = False
    if in_projects:
        html_out.append("</div>")
    if in_telemetry:
        html_out.append("</div>")

    return "\n".join(html_out)

# Header QR: the Starreckon token-usage card, the same on every tab.
STARRECKON_QR_HTML = """                <div class="header-right-col">
                    <a class="qr-link-box" href="https://alexander-sorrell-it.github.io/starreckon/#s=30.1&amp;g=MASTERWORK&amp;a=The_Systems_Architect&amp;v=7.0%2C6.6%2C6.1%2C5.1%2C5.3&amp;ss=14264&amp;h=1290&amp;d=75&amp;k=49&amp;tok=109.4B&amp;n=Alexander+Sorrell&amp;gh=Alexander-Sorrell-IT&amp;li=alexander-sorrell-it&amp;em=alexander.sorrell.it%40gmail.com&amp;web=github.com%2FAlexander-Sorrell-IT" target="_blank" rel="noopener" title="Scan or click to view verified Starreckon audit card">
                        <img class="resume-qr-img" src="assets/starreckon-qr.png" alt="Starreckon Proof of Work QR Code" width="115" height="115">
                    </a>
                    <div class="qr-caption">
                        <a href="https://github.com/Alexander-Sorrell-IT/starreckon" target="_blank" rel="noopener">github.com/Alexander-Sorrell-IT/starreckon</a><br>
                        <code>npx starreckon</code><br>
                        <strong class="audit-verdict">VERIFIED AUDIT · 30.1 MASTERWORK</strong><br>
                        <span class="qr-purpose">QR Code: Verified AI-Coding Audit Card<br>109.4 billion tokens<br>14,264 sessions · 1,290 hrs</span>
                    </div>
                </div>
"""

REPO_STATS = re.compile(r"([\d,]+) public repositories since [^:]+: ([\d,]+) lines, ([\d,]+) named tests")


def derive_badge(src_docx):
    """Tab badge from the resume's own 'Measured, not remembered' line.

    The badge used to be typed by hand here and drifted from the generated
    resume (39 vs 38 repos). Reading it from the .docx keeps one source.
    """
    for paragraph in docx.Document(src_docx).paragraphs:
        m = REPO_STATS.search(paragraph.text)
        if m:
            repos, loc, tests = (int(g.replace(",", "")) for g in m.groups())
            loc_k = f"{round(loc / 1000)}k" if loc >= 100_000 else f"{loc / 1000:.1f}k"
            return f"{repos} Repos · {loc_k} LOC · {tests:,} Tests"
    raise RuntimeError(f"no repository/lines/tests line found in {src_docx}")


def convert_docx_to_pdf(src_docx, outdir):
    """Convert a resume .docx to PDF with LibreOffice.

    Converts directly without font rewriting to avoid corrupting glyphs
    (Menlo → DejaVu Sans Mono substitution caused broken characters like
    Aug-0ct, unsharern, F1=1.θ, νθ.1.0 in the extracted text).
    """
    subprocess.run(
        ["libreoffice", "--headless", "--convert-to", "pdf", src_docx, "--outdir", outdir],
        check=True, capture_output=True,
    )


def _inline_md(text):
    """Escape HTML and render inline **bold**, *italic*, `code`, and owned GitHub links."""
    txt = html.escape(text)
    txt = re.sub(
        r"`(github\.com/(?:Alexander-Sorrell-IT|matrixbuilderops)/[A-Za-z0-9_.\-/]+)`",
        r'<a href="https://\1" target="_blank" rel="noopener"><code>\1</code></a>',
        txt,
    )
    txt = re.sub(r"`([^`]+)`", r"<code>\1</code>", txt)
    txt = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", txt)
    txt = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", txt)
    return txt


def _md_to_html(md_text):
    """Minimal safe markdown-to-HTML renderer for embedded story and red-team files."""
    out = []
    para = []
    in_ol = False
    in_ul = False
    in_code = False
    code_lines = []
    table_rows = []

    def close_lists():
        nonlocal in_ol, in_ul
        if in_ol:
            out.append("</ol>")
            in_ol = False
        if in_ul:
            out.append("</ul>")
            in_ul = False

    def flush_table():
        if not table_rows:
            return
        rows = list(table_rows)
        table_rows.clear()
        def split_row(r):
            return [c.strip() for c in r.strip().strip("|").split("|")]
        if len(rows) >= 2 and re.match(r"^[\|\s:\-]+$", rows[1]):
            headers = split_row(rows[0])
            body_rows = [split_row(r) for r in rows[2:]]
            th_html = "".join(f"<th>{_inline_md(h)}</th>" for h in headers)
            tr_html = "".join(
                "<tr>" + "".join(f"<td>{_inline_md(c)}</td>" for c in row) + "</tr>"
                for row in body_rows
            )
            out.append(
                f'<div class="table-scroll" tabindex="0"><table class="story-table">'
                f"<thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table></div>"
            )
        else:
            for r in rows:
                out.append(f"<p>{_inline_md(r)}</p>")

    def flush():
        flush_table()
        if para:
            out.append(f"<p>{_inline_md(' '.join(para))}</p>")
            para.clear()

    for raw in md_text.splitlines():
        line = raw.strip()
        if in_code:
            if line.startswith("```"):
                out.append('<pre class="story-code"><code>' + html.escape("\n".join(code_lines)) + "</code></pre>")
                code_lines.clear()
                in_code = False
            else:
                code_lines.append(raw)
            continue
        if line.startswith("```"):
            flush()
            close_lists()
            in_code = True
            continue
        if line.startswith("|") and line.endswith("|") and line.count("|") >= 2:
            if para:
                out.append(f"<p>{_inline_md(' '.join(para))}</p>")
                para.clear()
            close_lists()
            table_rows.append(line)
            continue
        if table_rows:
            flush_table()
        if not line:
            flush()
            close_lists()
        elif line == "---":
            flush()
            close_lists()
            out.append("<hr>")
        elif line.startswith("### "):
            flush()
            close_lists()
            out.append(f"<h4>{_inline_md(line[4:])}</h4>")
        elif line.startswith("## "):
            flush()
            close_lists()
            out.append(f"<h3>{_inline_md(line[3:])}</h3>")
        elif line.startswith("# "):
            flush()
            close_lists()
        elif line.startswith("> "):
            flush()
            close_lists()
            out.append(f"<blockquote><p>{_inline_md(line[2:])}</p></blockquote>")
        elif re.match(r"^\d+\.\s+", line):
            flush()
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            item = re.sub(r"^\d+\.\s+", "", line)
            out.append(f"<li>{_inline_md(item)}</li>")
        elif line.startswith("- "):
            flush()
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{_inline_md(line[2:])}</li>")
        else:
            close_lists()
            para.append(line)
    if in_code and code_lines:
        out.append('<pre class="story-code"><code>' + html.escape("\n".join(code_lines)) + "</code></pre>")
    flush()
    close_lists()
    return "\n".join(out)


def render_redteam_pane():
    """Render verified red-teaming work volume, exploit autopsies, suites, and scoreboards."""
    rt_dir = os.path.join(ROOT, "redteam")
    entries = [
        ("00 · Red-Teaming Work Volume & Verified Record (Summary)", "00_Red_Teaming_Work_Volume_and_Record.md"),
        ("01 · Absence Ledger — 3-Generation Exploit Autopsies & Hardening", "01_Absence_Ledger_Exploit_Autopsies_and_Evolution.md"),
        ("02 · 13-Test Adversarial Suite, Shipped-Byte Ladders & CI Gates", "02_Adversarial_Suite_Ladders_and_CI_Gates.md"),
        ("03 · Frontier Model Scoreboard & Rollout Autopsies (86 Meridian Rollouts)", "03_Frontier_Model_Scoreboard_and_Trajectories.md"),
        ("04 · Shipped Adversarial Harnesses, Benchmarks & Audit Systems (9+ Systems)", "04_Shipped_Red_Team_Harnesses_and_Systems.md"),
    ]
    kpis = """
    <div class="redteam-kpi-grid">
        <div class="redteam-kpi"><strong>86</strong><span>Live Meridian Rollouts</span><small>62 Boreal · 15 Grader · 9 RL Gym</small></div>
        <div class="redteam-kpi"><strong>62d 9h</strong><span>Lifecycle · 64 Versions</span><small>3 Hardening Gens · 2 Exploit Autopsies</small></div>
        <div class="redteam-kpi"><strong>13 + 30</strong><span>Adversarial Suite &amp; Scripts</span><small>19-Gate Local CI (61/61) · 17/17 Trusted CI</small></div>
        <div class="redteam-kpi"><strong>9+</strong><span>Shipped Red-Team Systems</span><small>3 Paid 2026 Contracts · 2,767 Named Tests</small></div>
    </div>
    """
    blocks = []
    for idx, (title, fname) in enumerate(entries):
        path = os.path.join(rt_dir, fname)
        if not os.path.exists(path):
            continue
        body = _md_to_html(open(path, encoding="utf-8").read())
        open_attr = " open" if idx == 0 else ""
        blocks.append(f'<details class="story-card"{open_attr}><summary>{html.escape(title)}</summary><div class="story-body">{body}</div></details>')
    return kpis + "\n<h3>Verified Red-Teaming &amp; Adversarial Audit Records</h3>\n" + "\n".join(blocks)


def render_synthesis_pane():
    """Render the How I Work synthesis dossier: six mechanisms, each with a verified anchor."""
    syn_dir = os.path.join(ROOT, "synthesis")
    entries = [
        ("00 · The Synthesis Engine — Thesis & Trade-off", "00_Synthesis_Engine_Overview.md"),
        ("01 · Domain-Agnostic Isomorphism", "01_Domain_Agnostic_Isomorphism.md"),
        ("02 · Real-Time Metacognition & Second-Order Modeling", "02_Real_Time_Metacognition.md"),
        ("03 · Emergent Retro-Synthesis", "03_Retro_Synthesis.md"),
        ("04 · Unconditioned Cross-Pollination", "04_Cross_Pollination.md"),
        ("05 · Zero Autobiographical Dependency", "05_Zero_Autobiographical_Dependency.md"),
        ("06 · High-Velocity Idea-to-Artifact Pipeline", "06_Idea_to_Artifact_Throughput.md"),
    ]
    kpis = """
    <div class="redteam-kpi-grid">
        <div class="redteam-kpi"><strong>4</strong><span>Primitives, Not Subjects</span><small>state · constraints · friction · failure modes</small></div>
        <div class="redteam-kpi"><strong>6</strong><span>Mechanisms</span><small>one method across code, math & narrative</small></div>
        <div class="redteam-kpi"><strong>2</strong><span>Domains, One Physics</span><small>absence-ledger ↔ Universe 01</small></div>
        <div class="redteam-kpi"><strong>177,801</strong><span>Lines Behind It</span><small>46 repos · 2,767 tests · 122 active days</small></div>
    </div>
    """
    blocks = []
    for idx, (title, fname) in enumerate(entries):
        path = os.path.join(syn_dir, fname)
        if not os.path.exists(path):
            continue
        body = _md_to_html(open(path, encoding="utf-8").read())
        open_attr = " open" if idx == 0 else ""
        blocks.append(f'<details class="story-card"{open_attr}><summary>{html.escape(title)}</summary><div class="story-body">{body}</div></details>')
    return kpis + "\n<h3>How I Work — mechanisms with shipped, countable proof</h3>\n" + "\n".join(blocks)


def render_stories_pane():
    """Render Universe 01: The City stories and selected speeches for reading directly on the site."""
    stories_dir = os.path.join(ROOT, "stories")
    story_entries = [
        ("Universe 01 — The City (Shared Physics & Reading Order)", "README.md"),
        ("00 · The God Story — Origin Synthesis (972 words)", "00_Origin_The_God_Story_Synthesis.md"),
        ("01 · The Gift of Death (2,438 words)", "01_The_Gift_of_Death.md"),
        ("02 · Ink (3,626 words)", "02_Ink.md"),
        ("03 · Another Path to the City (916 words)", "03_Another_Path_to_the_City.md"),
        ("04 · You've Heard of the City (2,979 words)", "04_You_Heard_of_the_City.md"),
        ("Crossover Outline — Balance Due (861 words)", "SYNTHESIS.md"),
    ]
    speech_entries = [
        ("The Lost Colony (4,614 words)", "The_Lost_Colony.md"),
        ("Fish Speech (1,219 words)", "Fish_Speech.md"),
        ("We Were Wrong — The Permafrost (641 words)", "We_Were_Wrong.md"),
        ("The 2004 Tsunami — God's Eraser (397 words)", "The_2004_Tsunami.md"),
    ]
    def render_group(entries, open_first=False):
        blocks = []
        for idx, (title, fname) in enumerate(entries):
            path = os.path.join(stories_dir, fname)
            if not os.path.exists(path):
                continue
            body = _md_to_html(open(path, encoding="utf-8").read())
            open_attr = " open" if (open_first and idx == 0) else ""
            blocks.append(f'<details class="story-card"{open_attr}><summary>{html.escape(title)}</summary><div class="story-body">{body}</div></details>')
        return "\n".join(blocks)

    return (
        "<h3>Universe 01 — The City</h3>\n"
        + render_group(story_entries, open_first=True)
        + "\n<h3>Selected Speeches</h3>\n"
        + render_group(speech_entries, open_first=False)
    )


CREATIVE_CFG = {
    "id": "creative",
    "title": "Creative Technologist & World-Builder",
    "role_line": "Creative Technologist &amp; World-Builder",
    "badge": "World Design · Evals · Written Work",
    "docx_src": "Alexander Sorrell Resume — Creative.docx",
    "pdf_name": "Alexander Sorrell Resume — Creative.pdf",
    "docx_name": "Alexander Sorrell Resume — Creative.docx",
}

COMBINED_CFG = {
    "id": "combined",
    "title": "Engineer + Creative (Combined)",
    "role_line": "AI Principal / Systems Architect &amp; Creative Technologist — Verification, Evals &amp; World Design",
    "badge": "All Public Repos + World Design &amp; Written Work",
    "docx_src": "Alexander Sorrell Resume — Engineer + Creative.docx",
    "pdf_name": "Alexander Sorrell Resume — Engineer + Creative.pdf",
    "docx_name": "Alexander Sorrell Resume — Engineer + Creative.docx",
}


def render_doc_sheet(cfg, active=True, extra_attrs=""):
    """Render any .docx resume faithfully with matching header, QR, and download bar."""
    src_docx = os.path.join(ROOT, cfg["docx_src"])
    skills, paras = parse_docx_resume(src_docx)
    t_scope = "public" if cfg["id"] == "combined" else None
    paras = dedup_resume_paras(paras)
    rendered_body = render_resume_body(skills, paras, telemetry_scope=t_scope)
    role_line = cfg.get("role_line", "AI Principal / Builder / Breaker — Verification &amp; Evaluation")
    active_cls = "active" if active else ""
    id_attr = f' id="{cfg["id"]}"' if not extra_attrs else ""
    return f"""
        <article{id_attr} class="resume-sheet {active_cls}"{extra_attrs}>
            <header class="resume-doc-header">
                <div class="header-left-col">
                    <h1 class="header-name">Alexander Sorrell</h1>
                    <p class="header-role">{role_line}</p>
                    <p class="header-contact">
                        (817) 996-6123 · <a href="mailto:alexander.sorrell.it@gmail.com">alexander.sorrell.it@gmail.com</a><br>
                        <a href="https://www.linkedin.com/in/alexander-sorrell-it/" target="_blank" rel="noopener">linkedin.com/in/alexander-sorrell-it</a> · 
                        <a href="https://github.com/Alexander-Sorrell-IT" target="_blank" rel="noopener">github.com/Alexander-Sorrell-IT</a><br>
                        Colleyville, TX (Dallas–Fort Worth) — open to remote, onsite, or relocation
                    </p>
                </div>
                
{STARRECKON_QR_HTML}            </header>

            <div class="download-bar no-print">
                <div class="download-label">
                    <span>Active Version: <strong>{cfg['title']}</strong></span>
                    <span class="download-badge">{cfg['badge']}</span>
                </div>
                <div class="download-buttons">
                    <a class="dl-btn dl-pdf" href="downloads/{cfg['pdf_name']}" download>
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
                        Download PDF
                    </a>
                    <a class="dl-btn dl-docx" href="downloads/{cfg['docx_name']}" download>
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                        Download DOCX
                    </a>
                    <button class="dl-btn dl-print" onclick="window.print()">
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>
                        Print
                    </button>
                </div>
            </div>

            <div class="resume-sheet-content">
                {rendered_body}
            </div>
        </article>
        """


def render_creative():
    """Creative lens sheet (1:1 from Creative .docx) + Stories, Synthesis and Red-Teaming tabs."""
    stories_html = render_stories_pane()
    redteam_html = render_redteam_pane()
    sheet_html = render_doc_sheet(CREATIVE_CFG, active=True, extra_attrs=' data-creative-pane="resume"')
    return f"""
        <div data-lens="creative" hidden>
        <nav class="tabs-header-nav no-print" aria-label="Creative view">
            <div class="tabs-label">Creative View:</div>
            <div class="tabs-buttons-row">
                <button class="resume-tab-btn active" data-creative-tab="resume">
                    <span class="btn-name">Creative Résumé</span>
                    <span class="btn-stat">World Design · Systems · Interactive</span>
                </button>
                <button class="resume-tab-btn" data-creative-tab="stories">
                    <span class="btn-name">Stories &amp; Speeches</span>
                    <span class="btn-stat">Universe 01 + 4 Speeches</span>
                </button>
                <button class="resume-tab-btn resume-tab-accent" data-creative-tab="synthesis">
                    <span class="btn-name">How I Work — Synthesis</span>
                    <span class="btn-stat">6 Mechanisms · Verified Anchors</span>
                </button>
                <button class="resume-tab-btn resume-tab-accent" data-creative-tab="redteam">
                    <span class="btn-name">Red-Teaming & Audits</span>
                    <span class="btn-stat">86 Rollouts · 13 Tests · 9+ Systems</span>
                </button>
            </div>
        </nav>
        <section class="resume-sheets-container">
            {sheet_html}
            <article class="resume-sheet" data-creative-pane="stories">
                <header class="resume-doc-header"><div class="header-left-col">
                    <h1 class="header-name">Stories &amp; Speeches</h1>
                    <p class="header-role">Universe 01 — The City &amp; selected dramatic speeches</p>
                    <p class="header-contact">Read directly on the site — expand any piece below.</p>
                </div></header>
                <div class="resume-sheet-content">
                    {stories_html}
                </div>
            </article>
            <article class="resume-sheet" data-creative-pane="synthesis">
                <header class="resume-doc-header"><div class="header-left-col">
                    <h1 class="header-name">How I Work — Synthesis</h1>
                    <p class="header-role">One method applied across code, mathematics, and narrative</p>
                    <p class="header-contact">Read directly on the site — expand any mechanism below. Every claim is anchored to shipped, countable work.</p>
                </div></header>
                <div class="resume-sheet-content">
                    {render_synthesis_pane()}
                </div>
            </article>
            <article class="resume-sheet" data-creative-pane="redteam">
                <header class="resume-doc-header"><div class="header-left-col">
                    <h1 class="header-name">Red-Teaming & Audits</h1>
                    <p class="header-role">Absence Ledger (Labelbox Meridian) & 9+ Shipped Adversarial Systems</p>
                    <p class="header-contact">Read directly on the site — expand any verified audit record below.</p>
                </div></header>
                <div class="resume-sheet-content">
                    {redteam_html}
                </div>
            </article>
        </section>
        </div>
"""


def render_combined():
    """Combined Engineer + Creative lens (1:1 from Combined .docx) + Stories & Red-Teaming tabs."""
    stories_html = render_stories_pane()
    redteam_html = render_redteam_pane()
    sheet_html = render_doc_sheet(COMBINED_CFG, active=True, extra_attrs=' data-combined-pane="resume"')
    return f"""
        <div data-lens="combined" hidden>
        <nav class="tabs-header-nav no-print" aria-label="Engineer and Creative view">
            <div class="tabs-label">Engineer + Creative View:</div>
            <div class="tabs-buttons-row">
                <button class="resume-tab-btn active" data-combined-tab="resume">
                    <span class="btn-name">Engineer + Creative Résumé</span>
                    <span class="btn-stat">Full Engineering Surface + World Design</span>
                </button>
                <button class="resume-tab-btn" data-combined-tab="stories">
                    <span class="btn-name">Stories &amp; Speeches</span>
                    <span class="btn-stat">Universe 01 + 4 Speeches</span>
                </button>
                <button class="resume-tab-btn resume-tab-accent" data-combined-tab="synthesis">
                    <span class="btn-name">How I Work — Synthesis</span>
                    <span class="btn-stat">6 Mechanisms · Verified Anchors</span>
                </button>
                <button class="resume-tab-btn resume-tab-accent" data-combined-tab="redteam">
                    <span class="btn-name">Red-Teaming &amp; Audits</span>
                    <span class="btn-stat">86 Rollouts · 13 Tests · 9+ Systems</span>
                </button>
            </div>
        </nav>
        <section class="resume-sheets-container">
            {sheet_html}
            <article class="resume-sheet" data-combined-pane="stories">
                <header class="resume-doc-header"><div class="header-left-col">
                    <h1 class="header-name">Stories &amp; Speeches</h1>
                    <p class="header-role">Universe 01 — The City &amp; selected dramatic speeches</p>
                    <p class="header-contact">Read directly on the site — expand any piece below.</p>
                </div></header>
                <div class="resume-sheet-content">
                    {stories_html}
                </div>
            </article>
            <article class="resume-sheet" data-combined-pane="redteam">
                <header class="resume-doc-header"><div class="header-left-col">
                    <h1 class="header-name">Red-Teaming &amp; Audits</h1>
                    <p class="header-role">Absence Ledger (Labelbox Meridian) &amp; 9+ Shipped Adversarial Systems</p>
                    <p class="header-contact">Read directly on the site — expand any verified audit record below.</p>
                </div></header>
                <div class="resume-sheet-content">
                    {redteam_html}
                </div>
            </article>
            <article class="resume-sheet" data-combined-pane="synthesis">
                <header class="resume-doc-header"><div class="header-left-col">
                    <h1 class="header-name">How I Work — Synthesis</h1>
                    <p class="header-role">One method applied across code, mathematics, and narrative</p>
                    <p class="header-contact">Read directly on the site — expand any mechanism below. Every claim is anchored to shipped, countable work.</p>
                </div></header>
                <div class="resume-sheet-content">
                    {render_synthesis_pane()}
                </div>
            </article>
        </section>
        </div>
"""


# ---------------------------------------------------------------------------
# Server-rendered download links. lens.js rewrites every download control for the selected
# lens / role, but the page must already point at the right static file before (or without)
# JavaScript: /for/<slug>/, /creative/, /combined/ and the default view all ship with their own
# PDF/DOCX links in the why-box and in the visible résumé card.
# ---------------------------------------------------------------------------
LENS_DOC_STEMS = {
    "engineer": "Alexander Sorrell Resume — Engineer",
    "creative": "Alexander Sorrell Resume — Creative",
    "combined": "Alexander Sorrell Resume — Engineer + Creative",
}
LENS_ROLE_SUFFIX = {
    "engineer": "Verification, Evaluation & Systems",
    "creative": "World Design & Interactive Systems",
    "combined": "Verification, Evals & World Design",
}


def _href(stem, ext, roles_dir=False):
    return "downloads/" + ("roles/" if roles_dir else "") + urllib.parse.quote(stem, safe="()") + ext


def ssr_why_panel(title, why, pdf_stem, label_pdf, label_docx, roles_dir, show_print, role=None):
    """Same markup lens.js renders for a static plan, so the panel looks identical before and after JS."""
    esc = html.escape
    out = (f'<div class="why-header"><h2>{esc(title)}</h2><div class="why-actions no-print">'
           f'<a class="why-print-btn" id="why-dl-pdf" href="{_href(pdf_stem, ".pdf", roles_dir)}" download="{esc(pdf_stem)}.pdf">{esc(label_pdf)}</a>'
           f'<a class="why-dl-ghost" id="why-dl-docx" href="{_href(pdf_stem, ".docx", roles_dir)}" download="{esc(pdf_stem)}.docx">{esc(label_docx)}</a>'
           + ('<button type="button" class="why-dl-ghost" id="why-print-btn">Print</button>' if show_print else "")
           + '</div></div>' + f'<p>{esc(why)}</p>')
    if role:
        who = (f'Tailored for <strong>{esc(role["company"])}</strong> — {esc(role["role"])}' if role["company"]
               else f'Role focus: <strong>{esc(role["role"])}</strong>')
        out += f'<p class="why-role">{who}.</p>'
        out += ('<table class="why-table"><thead><tr><th>What the role asks for</th><th>Proof</th></tr></thead><tbody>'
                + "".join(
                    "<tr><td>" + esc(r[0]) + "</td><td>"
                    + (f'<a href="#stories" data-open-stories="1">{esc(r[1])}</a>' if r[2] == "#stories"
                       else (f'<a href="#red-team" data-open-redteam="1">{esc(r[1])}</a>' if r[2] == "#red-team"
                             else (f'<a href="{esc(r[2])}" target="_blank" rel="noopener">{esc(r[1])}</a>' if r[2] else esc(r[1]))))
                    + "</td></tr>" for r in role["map"])
                + "</tbody></table>")
    return out


def ssr_variant_page(h, view, roles):
    """Point a per-view page (/creative/, /combined/, /for/<slug>/) at its own files and visible lens."""
    if view.startswith("role:"):
        role = roles[view[5:]]
        lens = role["lens"]
        stem, roles_dir = role_doc_stem(view[5:]), True
        header_role = (f"{role['role']} — Tailored for {role['company']}" if role["company"]
                       else f"{role['role']} — {LENS_ROLE_SUFFIX[lens]}")
        bar_title = (f"{role['company']} — " if role["company"] else "") + role["role"] + " (Tailored)"
        panel = ssr_why_panel("Tailored Role Alignment", role["why"], stem, "Download Role PDF", "Download Role DOCX",
                              True, True, role)
    else:
        lens, role = view, None
        stem, roles_dir = LENS_DOC_STEMS[lens], False
        header_role = bar_title = None
        label = LENSES[lens]["label"]
        panel = ssr_why_panel("Why this view", LENSES[lens]["why"], stem, f"Download {label} PDF", "Download DOCX",
                              False, False)

    # visible lens: the hidden attribute is the only thing that differs for no-JS visitors
    for k in ("engineer", "creative", "combined"):
        h = h.replace(f'<div data-lens="{k}" hidden>', f'<div data-lens="{k}">')
    for k in ("engineer", "creative", "combined"):
        if k != lens:
            h = h.replace(f'<div data-lens="{k}">', f'<div data-lens="{k}" hidden>', 1)

    h = re.sub(r'(<section id="why-panel" class="why-panel" aria-live="polite">)(.*?)(</section>)',
               lambda m: m.group(1) + panel + m.group(3), h, 1, flags=re.S)

    # visible résumé card of that lens: its Download PDF / DOCX links
    marker = {"engineer": '<article id="public" class="resume-sheet active"',
              "creative": 'data-creative-pane="resume"',
              "combined": 'data-combined-pane="resume"'}[lens]
    start = h.rfind("<article", 0, h.index(marker) + 8)
    end = h.index("</article>", start)
    sheet = h[start:end]
    sheet = re.sub(r'(<a class="dl-btn dl-pdf" href=")[^"]*(" download)',
                   lambda m: m.group(1) + _href(stem, ".pdf", roles_dir) + m.group(2) + f'="{html.escape(stem)}.pdf"', sheet, 1)
    sheet = re.sub(r'(<a class="dl-btn dl-docx" href=")[^"]*(" download)',
                   lambda m: m.group(1) + _href(stem, ".docx", roles_dir) + m.group(2) + f'="{html.escape(stem)}.docx"', sheet, 1)
    if header_role:
        # lens.js reads the plain-view values from data-base-* so "Clear" restores them
        base_role = re.search(r'<p class="header-role">(.*?)</p>', sheet, re.S).group(1)
        sheet = sheet.replace(f'<p class="header-role">{base_role}</p>', f'<p class="header-role">{html.escape(header_role)}</p>', 1)
        sheet = sheet.replace("<article", '<article data-base-role="%s"' % html.escape(base_role, quote=True), 1)
        base_title = re.search(r'<div class="download-label">\s*<span>Active Version: <strong>(.*?)</strong>', sheet, re.S).group(1)
        sheet = sheet.replace(f"<strong>{base_title}</strong>", f"<strong>{html.escape(bar_title)}</strong>", 1)
        sheet = sheet.replace('<div class="download-bar no-print">', '<div class="download-bar no-print" data-base-title="%s">' % html.escape(base_title, quote=True), 1)
    if role and lens != "creative":
        proj_html = render_projects_block_html(role_project_spec(view[5:], role))
        sheet, swapped = re.subn(
            r"<div class='projects-section-block'>.*?</div>(?=\s*<details class='resume-section'[^>]*>\s*<summary class='resume-summary'>(?:SHIPPED TOOLING|EDUCATION))",
            lambda _m: proj_html,
            sheet,
            count=1,
            flags=re.S,
        )
        if swapped != 1:
            raise RuntimeError(f"{view}: SELECTED PROJECTS block not found, role projects not inserted")
    return h[:start] + sheet + h[end:]


def live_script():
    """telemetry_live.js with the saved counts written in, for registries that do not answer a visitor."""
    with open(os.path.join(ROOT, "telemetry_live.js"), encoding="utf-8") as script, \
            open(os.path.join(ROOT, "telemetry_snapshot.json"), encoding="utf-8") as saved:
        text, slot = script.read(), "/*SNAPSHOT*/null"
        if text.count(slot) != 1:
            raise SystemExit("telemetry_live.js: snapshot slot missing")
        return text.replace(slot, json.dumps(json.load(saved)))


def build_all():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)
    
    # 1. Convert docx to exact 1:1 PDFs with LibreOffice (Engineer + Creative + Combined)
    for cfg in RESUME_CONFIGS + [CREATIVE_CFG, COMBINED_CFG]:
        src_docx = os.path.join(ROOT, cfg["docx_src"])
        if not os.path.exists(src_docx):
            src_docx = os.path.join("/home/phantomcore", cfg["docx_src"])
            
        # Copy original docx to downloads
        dest_docx = os.path.join(DOWNLOADS_DIR, cfg["docx_name"])
        shutil.copy2(src_docx, dest_docx)
        
        # Copy or convert to PDF
        pdf_dest = os.path.join(DOWNLOADS_DIR, cfg["pdf_name"])
        root_pdf = os.path.join(ROOT, cfg["pdf_name"])
        if os.path.exists(root_pdf):
            shutil.copy2(root_pdf, pdf_dest)
        elif not os.path.exists(pdf_dest):
            if shutil.which("libreoffice"):
                convert_docx_to_pdf(src_docx, DOWNLOADS_DIR)
            else:
                print(f"[warning] libreoffice not found; skipping PDF conversion for {src_docx}")
            
    # 2. Publish the compressed (1-2 page) variants alongside their full counterparts.
    for lens, stem in COMPRESSED_DOC_STEMS.items():
        for ext in (".docx", ".pdf"):
            src_f = os.path.join(ROOT, stem + ext)
            if not os.path.exists(src_f):
                raise FileNotFoundError(
                    f"compressed[{lens}] artifact missing: {stem}{ext}. "
                    f"Run generate_lens_resumes.py (it builds these) before build.py."
                )
            shutil.copy2(src_f, os.path.join(DOWNLOADS_DIR, stem + ext))

    # 3. Copy assets (CSS, CNAME, Headshot, QR Code, Logo)
    for f in ["style.css", "CNAME"]:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(SITE_DIR, f))
            
    headshot = os.path.join(ROOT, "alexander-sorrell-headshot.jpg")
    if os.path.exists(headshot):
        try:
            from PIL import Image, ImageOps
            img = Image.open(headshot).convert("RGB")
            card = Image.new("RGB", (1200, 630), (9, 11, 14))
            portrait = ImageOps.fit(img, (460, 550), centering=(0.5, 0.2))
            card.paste(portrait, (40, 40))
            # Accent bar
            for y in range(620, 630):
                for x in range(1200):
                    card.putpixel((x, y), (229, 166, 46))
            card.save(os.path.join(ASSETS_DIR, "og-card.jpg"), "JPEG", quality=85, optimize=True)
        except Exception as exc:
            print(f"[warning] skipping og-card.jpg generation: {exc}")
        
    shutil.copy2(os.path.join(ROOT, "assets", "starreckon-qr.png"), os.path.join(ASSETS_DIR, "starreckon-qr.png"))
    for name in ("pdf-lib.min.js", "pdf-lib.LICENSE.md"):  # loaded on click, for PDFs with live numbers
        shutil.copy2(os.path.join(ROOT, "assets", name), os.path.join(ASSETS_DIR, name))
        
    shutil.copytree(os.path.join(ROOT, "assets", "social"), os.path.join(ASSETS_DIR, "social"), dirs_exist_ok=True)
    fav = os.path.join(ROOT, "assets/favicon.svg")
    if os.path.exists(fav):
        shutil.copy2(fav, os.path.join(ASSETS_DIR, "favicon.svg"))
        shutil.copy2(fav, os.path.join(ASSETS_DIR, "logo.svg"))

    # 3. Parse and render resumes
    tab_buttons = []
    tab_panes = []
    
    base_panes = []
    for cfg in RESUME_CONFIGS:
        src_docx = os.path.join(ROOT, cfg["docx_src"])
        cfg["badge"] = derive_badge(src_docx)
        qr_html = STARRECKON_QR_HTML
        skills, paras = parse_docx_resume(src_docx)
        paras = dedup_resume_paras(paras)
        
        rendered_body = render_resume_body(skills, paras, telemetry_scope=cfg["id"])
        active_cls = "active" if cfg["default"] else ""
        
        tab_buttons.append(f"""
        <button class="resume-tab-btn {active_cls}" data-tab="{cfg['id']}">
            <span class="btn-name">{cfg['title']}</span>
            <span class="btn-stat">{cfg['badge']}</span>
        </button>
        """)
        
        tab_panes.append(f"""
        <article id="{cfg['id']}" class="resume-sheet {active_cls}">
            <!-- Resume Header Table (Matching Word Document) -->
            <header class="resume-doc-header">
                <div class="header-left-col">
                    <h1 class="header-name">Alexander Sorrell</h1>
                    <p class="header-role">AI Principal / Builder / Breaker — Verification &amp; Evaluation</p>
                    <p class="header-contact">
                        (817) 996-6123 · <a href="mailto:alexander.sorrell.it@gmail.com">alexander.sorrell.it@gmail.com</a><br>
                        <a href="https://www.linkedin.com/in/alexander-sorrell-it/" target="_blank" rel="noopener">linkedin.com/in/alexander-sorrell-it</a> · 
                        <a href="https://github.com/Alexander-Sorrell-IT" target="_blank" rel="noopener">github.com/Alexander-Sorrell-IT</a><br>
                        Colleyville, TX (Dallas–Fort Worth) — open to remote, onsite, or relocation
                    </p>
                </div>
                
{qr_html}            </header>

            <!-- Download Action Bar for This Resume -->
            <div class="download-bar no-print">
                <div class="download-label">
                    <span>Active Version: <strong>{cfg['title']}</strong></span>
                    <span class="download-badge">{cfg['badge']}</span>
                </div>
                <div class="download-buttons">
                    <a class="dl-btn dl-pdf" href="downloads/{cfg['pdf_name']}" download>
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
                        Download PDF
                    </a>
                    <a class="dl-btn dl-docx" href="downloads/{cfg['docx_name']}" download>
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                        Download DOCX
                    </a>
                    <button class="dl-btn dl-print" onclick="window.print()">
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>
                        Print
                    </button>
                </div>
            </div>

            <!-- Resume Content -->
            <div class="resume-sheet-content">
                {rendered_body}
            </div>
        </article>
        """)

    # Dedicated Red-Teaming & Audits deep-dive tab inside Engineer view (mirrors Stories & Speeches)
    redteam_eng_html = render_redteam_pane()
    tab_buttons.append("""
        <button class="resume-tab-btn resume-tab-accent" data-tab="red-team">
            <span class="btn-name">Red-Teaming &amp; Audits</span>
            <span class="btn-stat">86 Rollouts · 13 Tests · 9+ Systems</span>
        </button>
    """)
    tab_panes.append(f"""
        <article id="red-team" class="resume-sheet">
            <header class="resume-doc-header"><div class="header-left-col">
                <h1 class="header-name">Red-Teaming &amp; Audits</h1>
                <p class="header-role">Absence Ledger (Labelbox Meridian) &amp; 9+ Shipped Adversarial Systems</p>
                <p class="header-contact">Read directly on the site — expand any verified audit record below.</p>
            </div></header>
            <div class="resume-sheet-content">
                {redteam_eng_html}
            </div>
        </article>
    """)

    # How I Work — Synthesis deep-dive tab inside Engineer view
    synthesis_eng_html = render_synthesis_pane()
    stories_eng_html = render_stories_pane()
    tab_buttons.append("""
        <button class="resume-tab-btn resume-tab-accent" data-tab="synthesis">
            <span class="btn-name">How I Work — Synthesis</span>
            <span class="btn-stat">6 Mechanisms · Verified Anchors</span>
        </button>
    """)
    tab_buttons.append("""
        <button class="resume-tab-btn resume-tab-accent" data-tab="stories">
            <span class="btn-name">Stories & Speeches</span>
            <span class="btn-stat">Universe 01 + 4 Speeches</span>
        </button>
    """)
    tab_panes.append(f"""
        <article id="synthesis" class="resume-sheet">
            <header class="resume-doc-header"><div class="header-left-col">
                <h1 class="header-name">How I Work — Synthesis</h1>
                <p class="header-role">One method applied across code, mathematics, and narrative</p>
                <p class="header-contact">Read directly on the site — expand any mechanism below. Every claim is anchored to shipped, countable work.</p>
            </div></header>
            <div class="resume-sheet-content">
                {synthesis_eng_html}
            </div>
        </article>
    """)
    tab_panes.append(f"""
        <article id="stories" class="resume-sheet">
            <header class="resume-doc-header"><div class="header-left-col">
                <h1 class="header-name">Stories & Speeches</h1>
                <p class="header-role">Universe 01 — The City & selected dramatic speeches</p>
                <p class="header-contact">Read directly on the site — expand any piece below.</p>
            </div></header>
            <div class="resume-sheet-content">
                {stories_eng_html}
            </div>
        </article>
    """)

    # --- Lens / role views ---
    ci = bool(os.environ.get("CI"))
    roles = {k: v for k, v in ROLES.items() if v.get("verified") or not ci}
    roles_src_dir = os.path.join(ROOT, "roles_resumes")
    roles_dl_dir = os.path.join(DOWNLOADS_DIR, "roles")
    shutil.rmtree(roles_dl_dir, ignore_errors=True)
    os.makedirs(roles_dl_dir, exist_ok=True)
    lens_stems_by_role = {k: {} for k in roles}
    for slug, rl_lens, stem in prebuilt_role_variants(roles):
        lens_stems_by_role[slug][rl_lens] = stem
        for ext in (".docx", ".pdf"):
            src_f = os.path.join(roles_src_dir, stem + ext)
            if os.path.exists(src_f):
                shutil.copy2(src_f, os.path.join(roles_dl_dir, stem + ext))
    lens_doc_stems = LENS_DOC_STEMS
    eng_tabs_meta = {
        cfg["id"]: {
            "label": cfg["title"],
            "doc_stem": os.path.splitext(cfg["docx_name"])[0],
        }
        for cfg in RESUME_CONFIGS
    }
    lens_data = json.dumps({
        "lenses": {k: {**v, "doc_stem": lens_doc_stems[k], "compressed_stem": COMPRESSED_DOC_STEMS[k]}
                   for k, v in LENSES.items()},
        "eng_tabs": eng_tabs_meta,
        "pow_heads": POW_HEADS_JS,
        "cards": CARDS,
        "projects": PROJECTS,
        "base_projects": BASE_PROJECT_SETS,
        "roles": {
            k: {
                **{f: v[f] for f in ("lens", "company", "role", "featured", "why", "map")},
                "matched_projects": v.get("matched_projects", []),
                "project_groups": ROLE_PROJECT_GROUPS.get(k, []),
                "doc_stem": role_doc_stem(k),
                "lens_stems": lens_stems_by_role[k],
            }
            for k, v in roles.items()
        },
    }).replace("</", "<\\/")
    lens_pills = "".join(
        f'<button type="button" role="radio" aria-checked="{"true" if k == "engineer" else "false"}" '
        f'class="lens-pill" data-lens-btn="{k}">{html.escape(v["label"])}'
        f'<span>{html.escape(v["blurb"])}</span></button>'
        for k, v in LENSES.items()
    )
    role_chips = "".join(
        f'<button type="button" aria-pressed="false" class="role-chip" data-role-btn="{k}">'
        f'{html.escape(v["role"])}</button>'
        for k, v in roles.items() if not v["company"]
    )
    public_roles = [(k, v) for k, v in roles.items() if not v["company"]]
    guide_rows = []
    for slug, r in public_roles:
        stem = role_doc_stem(slug)
        feat_titles = " → ".join(html.escape(CARDS[cid]["title"]) for cid in r["featured"] if cid in CARDS)
        r_groups = ROLE_PROJECT_GROUPS.get(slug, [])
        r_proj_ids = [pid for _, g in r_groups for pid in g]
        if r["lens"] == "creative":
            proj_summary = (
                "Creative portfolio (~18,700w Universe 01 & Dramatic Speeches, Absence Ledger, doomcaller, hexbreaker Forge)"
            )
        else:
            disp = [
                ("touchstone (private — not public)" if p == "touchstone" else p)
                for p in r_proj_ids
            ]
            proj_summary = f"{len(r_proj_ids)} curated projects across {len(r_groups)} groups: " + ", ".join(html.escape(p) for p in disp)
        reqs = " · ".join(html.escape(row[0]) for row in r["map"])
        guide_rows.append(
            f'<tr data-guide-row="{slug}">'
            f'<td><strong>{html.escape(r["role"])}</strong><br>'
            f'<button type="button" class="guide-apply-btn" data-apply-role="{slug}">Apply filter</button></td>'
            f'<td><span class="guide-lens-pill">{html.escape(LENSES[r["lens"]]["label"])}</span></td>'
            f'<td><div class="guide-detail"><strong>Summary lead:</strong> {html.escape(r["why"])}</div>'
            f'<div class="guide-detail"><strong>Promoted to #1–#3:</strong> {feat_titles}</div>'
            f'<div class="guide-detail"><strong>Curated projects:</strong> {proj_summary}</div>'
            f'<div class="guide-detail"><strong>Alignment rows:</strong> {reqs}</div></td>'
            f'<td class="guide-dl-links">'
            f'<a href="{_href(stem, ".pdf", True)}" download="{html.escape(stem)}.pdf">PDF</a> · '
            f'<a href="{_href(stem, ".docx", True)}" download="{html.escape(stem)}.docx">DOCX</a></td>'
            f'</tr>'
        )
    filter_guide_html = (
        f'<details id="filter-guide" class="filter-guide-details">'
        f'<summary class="role-guide-toggle">See how each job filters ({len(public_roles)} public roles)</summary>'
        f'<div class="filter-guide-body">'
        f'<p class="filter-guide-intro">Selecting any job switches to its lens (or keeps the lens you picked), '
        f'adds the role summary lead, inserts the 2-column Role Alignment table, promotes its top 3 Proof of Work '
        f'bullets to #1–#3, curates its tailored 10–13 grouped projects, and updates Download PDF / DOCX to match 1:1.</p>'
        f'<div class="table-scroll" tabindex="0"><table class="filter-guide-table">'
        f'<thead><tr><th>Job Role</th><th>Default Lens</th><th>What This Job Filters &amp; Promotes</th><th>Files</th></tr></thead>'
        f'<tbody>{"".join(guide_rows)}</tbody></table></div>'
        f'</div></details>'
    )
    LENS_BAR = (
        f'<div class="lens-bar no-print">'
        f'<span class="lens-bar-label">View Alexander as</span>'
        f'<div role="radiogroup" aria-label="View Alexander as" class="lens-switch-row">{lens_pills}</div>'
        f'<span class="lens-bar-label">Focus by role (select one or combine multiple)</span>'
        f'<div role="group" aria-label="Focus by role" class="role-chips-row">{role_chips}'
        f'<button type="button" id="roles-clear-btn" class="role-clear" hidden>Clear</button></div>'
        f'<p class="lens-hint">Toggle one or more roles to filter and reorder the résumé live. Combining Engineer and Creative roles automatically opens the Engineer + Creative view.</p>'
        f'<span class="lens-bar-label">Length</span>'
        f'<div role="radiogroup" aria-label="Resume length" class="length-switch-row">'
        f'<button type="button" role="radio" aria-checked="true" class="length-pill" data-length-btn="full">Full'
        f'<span>complete résumé</span></button>'
        f'<button type="button" role="radio" aria-checked="false" class="length-pill" data-length-btn="compressed" title="'
        f'Compressed variants: Engineer {html.escape(COMPRESSED_STATS["engineer"])} · '
        f'Creative {html.escape(COMPRESSED_STATS["creative"])} · '
        f'Engineer + Creative {html.escape(COMPRESSED_STATS["combined"])}">Compressed'
        f'<span>1–2 pages — every download switches to the short version</span></button>'
        f'</div>'
        f'{filter_guide_html}'
        f'</div>'
        f'<section id="why-panel" class="why-panel" aria-live="polite">'
        + ssr_why_panel("Why this view", LENSES["engineer"]["why"], LENS_DOC_STEMS["engineer"], "Download Engineer PDF",
                        "Download DOCX", False, False)
        + '</section>'
    )
    FEATURED_SLOT = ""
    LENS_BAR += '<div id="featured-slot" class="featured-slot"></div>'
    CREATIVE_HTML = render_creative()
    COMBINED_HTML = render_combined()
    if ci and "[TODO" in CREATIVE_HTML + COMBINED_HTML + json.dumps(CARDS):
        sys.exit("creative lens / cards still have TODO placeholders")
    LENS_JS = (f'<script id="lens-data" type="application/json">{lens_data}</script>'
               f'<script>{open(os.path.join(ROOT, "resume_export.js"), encoding="utf-8").read()}</script>'
               f'<script>{open(os.path.join(ROOT, "lens.js"), encoding="utf-8").read()}</script>'
               f'<script>window.RESUME_REPO_RULES={open(os.path.join(ROOT, "repo_snapshot.json"), encoding="utf-8").read().strip()};</script>'
               f'<script>{live_script()}</script>')

    with open(os.path.join(ROOT, "resume_pages.js"), encoding="utf-8") as handle:
        PAGES_JS = f"<script>{handle.read()}</script>"
    VIEW_SWITCH = (FIRST_VISIT + VIEW_BUTTONS) if DYNAMIC else ""
    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0">
    <title>Alexander Sorrell — Resume</title>
    <meta name="description" content="Alexander Sorrell — AI Principal / Builder / Breaker — Verification &amp; Evaluation.">
    <meta name="theme-color" content="#090b0e">
    <link rel="canonical" href="{SITE_URL}">
    <meta property="og:title" content="Alexander Sorrell — Resume">
    <meta property="og:description" content="Models propose. A deterministic function owns the verdict. Every decision ships with a receipt a stranger can re-check.">
    <meta property="og:url" content="{SITE_URL}">
    <meta property="og:image" content="{SITE_URL}assets/og-card.jpg">
    <meta property="og:type" content="website">
    <meta name="twitter:card" content="summary_large_image">
    <link rel="icon" type="image/svg+xml" href="assets/favicon.svg">
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <a class="skip-link no-print" href="#main-content">Skip to résumé</a>

    <!-- Top Navigation Bar -->
    <header class="top-nav-bar no-print">
        <div class="site-container nav-inner">
            <a class="nav-brand" href="./">
                <img src="assets/favicon.svg" alt="Alexander Sorrell" width="24" height="24">
                <span>Alexander<strong>Sorrell</strong></span>
            </a>
            <div class="nav-domain-label">
                <span>{SITE_HOST}</span>
            </div>
            <nav class="nav-links" aria-label="Profile links">
                <a href="https://www.linkedin.com/in/alexander-sorrell-it/" target="_blank" rel="noopener">LinkedIn</a>
                <a href="https://github.com/Alexander-Sorrell-IT" target="_blank" rel="noopener">GitHub</a>
                <a href="contact.html">Contact</a>
            </nav>
        </div>
    </header>

    <main id="main-content" class="site-container main-wrapper">
        <!--RESUME-BODY-START-->
        {VIEW_SWITCH}{LENS_BAR}
        <div data-lens="engineer">
        <!-- Section navigation: deep-dives with explanations -->
        <nav class="section-nav no-print" aria-label="Deep-dive sections">
            <div class="section-nav-label">Sections</div>
            <div class="section-nav-buttons">
                <button type="button" class="section-nav-btn active" data-section-btn="engineer">
                    <span class="sec-name">Engineer</span>
                    <span class="sec-desc">Verification, evals, agent infrastructure — deterministic checks that own the verdict.</span>
                </button>
                <button type="button" class="section-nav-btn" data-section-btn="red-team">
                    <span class="sec-name">Red-Teaming & Audits</span>
                    <span class="sec-desc">Absence Ledger hardened across 3 generations; 86 live Meridian rollouts; exploit autopsies.</span>
                </button>
                <button type="button" class="section-nav-btn" data-section-btn="synthesis">
                    <span class="sec-name">How I Work — Synthesis</span>
                    <span class="sec-desc">One method across code, math & narrative: isomorphism, metacognition, retro-synthesis.</span>
                </button>
                <button type="button" class="section-nav-btn" data-section-btn="stories">
                    <span class="sec-name">Stories & Speeches</span>
                    <span class="sec-desc">Universe 01 shared-physics fiction and 4 original dramatic monologues.</span>
                </button>
            </div>
        </nav>

        <!-- Resume Tabs Selector -->
        <nav class="tabs-header-nav no-print" aria-label="Engineer résumé versions">
            <div class="tabs-label">Select Tailored Resume Version:</div>
            <div class="tabs-buttons-row">
                {''.join(tab_buttons)}
            </div>
        </nav>

        <!-- Resume Documents (One per tab) -->
        <section class="resume-sheets-container">
            {''.join(tab_panes)}
        </section>
        </div>
        {CREATIVE_HTML}
        {COMBINED_HTML}

        <!-- Deep-dive sections (linked from top section nav) -->
        <section id="deep-dives" class="deep-dives no-print">
            <article id="deep-red-team">
                <header class="resume-doc-header"><div class="header-left-col">
                    <h1 class="header-name">Red-Teaming & Audits</h1>
                    <p class="header-role">Absence Ledger (Labelbox Meridian) & 9+ Shipped Adversarial Systems</p>
                    <p class="header-contact">Read directly on the site — expand any verified audit record below.</p>
                </div></header>
                <div class="resume-sheet-content">
                    {redteam_eng_html}
                </div>
            </article>
            <article id="deep-synthesis">
                <header class="resume-doc-header"><div class="header-left-col">
                    <h1 class="header-name">How I Work — Synthesis</h1>
                    <p class="header-role">One method applied across code, mathematics, and narrative</p>
                    <p class="header-contact">Read directly on the site — expand any mechanism below. Every claim is anchored to shipped, countable work.</p>
                </div></header>
                <div class="resume-sheet-content">
                    {synthesis_eng_html}
                </div>
            </article>
            <article id="deep-stories">
                <header class="resume-doc-header"><div class="header-left-col">
                    <h1 class="header-name">Stories & Speeches</h1>
                    <p class="header-role">Universe 01 — The City & selected dramatic speeches</p>
                    <p class="header-contact">Read directly on the site — expand any piece below.</p>
                </div></header>
                <div class="resume-sheet-content">
                    {stories_eng_html}
                </div>
            </article>
        </section>

        <!-- Bottom section navigation: jump to any deep-dive section -->
        <nav class="bottom-section-nav no-print" aria-label="Jump to sections">
            <div class="bottom-section-label">Jump to</div>
            <div class="bottom-section-buttons">
                <a href="#public" class="bottom-section-btn">
                    <span class="sec-name">Engineer Resume</span>
                    <span class="sec-desc">Verification, evals, agent infrastructure</span>
                </a>
                <a href="#deep-red-team" class="bottom-section-btn">
                    <span class="sec-name">Red-Teaming & Audits</span>
                    <span class="sec-desc">Absence Ledger, exploit autopsies, adversarial systems</span>
                </a>
                <a href="#deep-synthesis" class="bottom-section-btn">
                    <span class="sec-name">How I Work — Synthesis</span>
                    <span class="sec-desc">Isomorphism, metacognition, retro-synthesis</span>
                </a>
                <a href="#deep-stories" class="bottom-section-btn">
                    <span class="sec-name">Stories & Speeches</span>
                    <span class="sec-desc">Universe 01 fiction and dramatic monologues</span>
                </a>
            </div>
        </nav>
        <!--RESUME-BODY-END-->
    </main>

    <footer class="site-footer no-print">
        <div class="site-container footer-inner">
            <p class="footer-engineer-line">Alexander Sorrell · Sovereign Local Verification &amp; Deterministic Evaluation</p>
            <p class="footer-creative-line">Alexander Sorrell · Creative Technologist &amp; World-Builder</p>
            <p><a href="https://github.com/Alexander-Sorrell-IT" target="_blank" rel="noopener">GitHub Profile</a> · <a href="https://www.linkedin.com/in/alexander-sorrell-it/" target="_blank" rel="noopener">LinkedIn</a> · <a href="https://github.com/Alexander-Sorrell-IT/starreckon" target="_blank" rel="noopener">Starreckon Audit Card</a></p>
        </div>
    </footer>

    <!--SCRIPTS-START-->
    <script>
        const tabBtns = document.querySelectorAll('div[data-lens="engineer"] .resume-tab-btn');
        const sheets = document.querySelectorAll('div[data-lens="engineer"] .resume-sheet');

        function selectTab(tabId) {{
            tabBtns.forEach(btn => {{
                if (btn.dataset.tab === tabId) {{
                    btn.classList.add('active');
                }} else {{
                    btn.classList.remove('active');
                }}
            }});

            sheets.forEach(sheet => {{
                if (sheet.id === tabId) {{
                    sheet.classList.add('active');
                }} else {{
                    sheet.classList.remove('active');
                }}
            }});

            if (history.replaceState) {{
                try {{
                    var u = new URL(location.href);
                    u.hash = tabId;
                    history.replaceState(null, '', u);
                }} catch (e) {{}}
            }}
            try {{
                window.dispatchEvent(new CustomEvent('resume:engtab', {{ detail: tabId }}));
            }} catch (e) {{}}
        }}

        tabBtns.forEach(btn => {{
            btn.addEventListener('click', () => {{
                selectTab(btn.dataset.tab);
            }});
        }});

        const initialHash = window.location.hash.replace('#', '');
        if (initialHash && document.getElementById(initialHash)) {{
            selectTab(initialHash);
        }}
    </script>
    <script>
        // Expand / collapse all résumé sections. Sections are real <details>
        // elements, so this is just toggling their open attribute.
        (function () {{
            // Only operate on sections the user can actually see. '.active' alone is not
            // enough: the tab system leaves several sheets marked active in the DOM,
            // so filter by rendered visibility (offsetParent is null when hidden).
            function sections() {{
                return Array.prototype.slice.call(
                    document.querySelectorAll('.resume-sheet.active details.resume-section')
                ).filter(function (d) {{ return d.offsetParent !== null; }});
            }}
            document.addEventListener('click', function (e) {{
                var btn = e.target.closest('[data-sec-action]');
                if (!btn) return;
                var open = btn.getAttribute('data-sec-action') === 'expand';
                sections().forEach(function (d) {{ d.open = open; }});
            }});

            // Printing must never silently drop a collapsed section.
            var openedForPrint = null;
            window.addEventListener('beforeprint', function () {{
                var s = sections().filter(function (d) {{ return !d.open; }});
                openedForPrint = s;
                s.forEach(function (d) {{ d.open = true; }});
            }});
            window.addEventListener('afterprint', function () {{
                if (!openedForPrint) return;
                openedForPrint.forEach(function (d) {{ d.open = false; }});
                openedForPrint = null;
            }});
        }})();
    </script>
    {LENS_JS}
    {PAGES_JS}
    <!--SCRIPTS-END-->
</body>
</html>"""

    banned = sorted({m.group(0).lower() for m in NO_TALK_RX.finditer(index_html)})
    if banned:
        sys.exit(f"REFUSING BUILD: no-talk project(s) found in generated HTML: {', '.join(banned)}")
    junk = sorted({m.group(0) for m in DOSSIER_JUNK_RX.finditer(index_html)})
    if junk:
        sys.exit(f"REFUSING BUILD: stale dossier fragment(s) found in generated HTML: {', '.join(junk)}")

    with open(os.path.join(SITE_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)
        

    # Static per-view pages with their own link preview. Relative URLs need <base>.
    def variant(path, view, title, desc, noindex):
        out = os.path.join(SITE_DIR, *path)
        os.makedirs(out, exist_ok=True)
        base = "../" * len(path)
        h = ssr_variant_page(index_html.replace(FIRST_VISIT, ""), view, roles)
        h = h.replace("<head>", f'<head>\n    <base href="{base}">', 1)
        h = h.replace("<body>", f'<body data-initial-view="{view}">', 1)
        h = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", h, 1)
        h = re.sub(r'(property="og:title" content=")[^"]*', lambda m: m.group(1) + html.escape(title, quote=True), h, 1)
        h = re.sub(r'(property="og:description" content=")[^"]*', lambda m: m.group(1) + html.escape(desc, quote=True), h, 1)
        url = SITE_URL + "/".join(path) + "/"
        h = h.replace(f'rel="canonical" href="{SITE_URL}"', f'rel="canonical" href="{url}"', 1)
        h = h.replace(f'property="og:url" content="{SITE_URL}"', f'property="og:url" content="{url}"', 1)
        if noindex:
            h = h.replace("</head>", '    <meta name="robots" content="noindex">\n</head>', 1)
        with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
            f.write(h)

    variant(["creative"], "creative", "Alexander Sorrell — Creative Technologist & World-Builder",
            "I design the whole system first, then build every piece to fit it.", False)
    variant(["combined"], "combined", "Alexander Sorrell — AI Principal & Creative Technologist",
            "Verification, deterministic evaluation, and world design in one résumé.", False)
    for slug, r in roles.items():
        variant(["for", slug], "role:" + slug, (f"Alexander Sorrell — {r['role']}, {r['company']}" if r["company"] else f"Alexander Sorrell — {r['role']}"),
                r["why"], True)
    with open(os.path.join(SITE_DIR, "_headers"), "w") as f:
        f.write("/for/*\n  X-Robots-Tag: noindex\n")
    # links to the Engineer file under its old name keep working; GitHub has no redirects, so it keeps a copy
    old, new = "Alexander Sorrell Resume — Public", LENS_DOC_STEMS["engineer"]
    with open(os.path.join(SITE_DIR, "_redirects"), "w", encoding="utf-8") as f:
        f.writelines(f"/downloads/{urllib.parse.quote(old + ext)} /downloads/{urllib.parse.quote(new + ext)} 301\n" for ext in (".pdf", ".docx"))
    if "github.io" in SITE_URL:
        for ext in (".pdf", ".docx"):
            shutil.copy2(os.path.join(DOWNLOADS_DIR, new + ext), os.path.join(DOWNLOADS_DIR, old + ext))
    contact_page.write(SITE_DIR)
    for folder in ("explore", "flat"):
        shutil.rmtree(os.path.join(SITE_DIR, folder), ignore_errors=True)
    if DYNAMIC:
        subprocess.run([sys.executable, os.path.join(ROOT, "explore_page.py"), SITE_DIR], check=True)
    with open(os.path.join(SITE_DIR, "robots.txt"), "w") as f:
        f.write("User-agent: *\nAllow: /\nDisallow: /for/\n")
    print(f"[build] Rendered authentic resumes into {SITE_DIR}")

if __name__ == "__main__":
    build_all()
