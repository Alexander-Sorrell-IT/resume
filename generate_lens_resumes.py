#!/usr/bin/env python3
"""Update Engineer .docx files with Absence Ledger, verdict-bench, and models4me,
and generate matching traditional Creative, Engineer + Creative, and per-role
.docx + .pdf resumes using the exact same Word template.

Idempotent: safe to re-run without duplicating bullets or sections.
"""

import copy
import datetime
import zoneinfo
import json
import re
import os
import shutil
import subprocess
import tempfile
import docx
from docx.oxml import OxmlElement

import build
from lens_content import CARDS, LENS_FILE_SUFFIX, ROLES, prebuilt_role_variants, role_doc_stem
from projects_catalog import BASE_PROJECT_SETS, PROJECTS, role_project_spec
from compressed_content import (
    COMPRESSED_BULLET_PREFIXES,
    COMPRESSED_DELETE_SECTIONS,
    COMPRESSED_DOC_STEMS,
    COMPRESSED_EXPERIENCE,
    COMPRESSED_PROJECTS,
)

ROOT = os.path.dirname(os.path.abspath(__file__))
ROLES_RESUMES_DIR = os.path.join(ROOT, "roles_resumes")

ENGINEER_DOCS = [
    "Alexander Sorrell Resume — Engineer",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)",
    "Alexander Sorrell Resume — Public (matrixbuilderops)",
    "Alexander Sorrell Resume — All Repos",  # local/gitignored; updated locally only
]
PRIMARY_ACCOUNT_DOCS = {
    "Alexander Sorrell Resume — Engineer",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)",
    "Alexander Sorrell Resume — All Repos",
}

ABSENCE_BULLET_HEAD = "Adversarial red-teaming & hardening of a live frontier-model RL benchmark."
ABSENCE_BULLET_TAIL = (
    " Authored and red-teamed absence-ledger (Labelbox Meridian; public demo repo), where agents "
    "must separate genuine from forged historical records when half of every write is destroyed at write "
    "time with zero stored values or hashes. After autopsying two live Claude 5.1 shortcut exploits, I "
    "hardened the environment across three generations, built a 13-test adversarial verification suite and "
    "19-gate CI harness, and shipped a deterministic CPU reference (F1 0.865 vs. 0.667 floor and 0.72–0.74 "
    "generic learners). Following my final commit (587180e), the platform logged 86 rollouts (Aug–Oct 2026) "
    "started by others across Claude Opus 5.5 (66% avg / 67% peak), Gemini 4 Argon High (61%), Grok 4.7 "
    "(34%), Kimi k3 Max (34%), and GLM 5.3 Max (0%) over held-out data that was "
    "private at the time. github.com/Alexander-Sorrell-IT/absence-ledger"
)

VERDICT_BULLET_HEAD = "Harness-vs-harness agent benchmark, graded in code."
VERDICT_BULLET_TAIL = (
    " On verdict-bench World 1 (Halvorsen Freight: 125 synthetic company files, 25 tasks, 87 binary "
    "criteria, zero LLM judge), my custom agent harness + deterministic gates scored 100% (25/25, 87/87) "
    "vs. 72% stock ungated harness and 68% stock Google Harness² (+32% paired, 95% CI +16% to +52%; "
    "gates developed on a separate dev world and frozen before the run). github.com/Alexander-Sorrell-IT/verdict-bench"
)
VERDICT_PROJ_DESC = (
    " — Harness-vs-harness benchmark: the model proposes; deterministic executed checks own the verdict. "
    "Compares a custom agent harness (with and without deterministic gates) against Google Harness² on "
    "World 1 (Halvorsen Freight: 125 synthetic company files, 25 tasks, 87 binary criteria graded in code "
    "with zero LLM judge) and Mercor APEX-Agents. Deterministic gates scored 100% (25/25, 87/87) vs. "
    "72% stock ungated harness and 68% stock Google Harness² (+32% paired, 95% CI +16% to +52%).\n"
)
TOUCHSTONE_PROJ_HEAD = "touchstone (Private Repository — Not Public)"
TOUCHSTONE_PROJ_DESC = (
    " — Independent clean-room rebuild of an NVIDIA HGX diagnostic sort flow (System Check → BBX → FCT → "
    "RIN → IST), built on my own time after leaving SMS Infocomm. Kept private (not a public repo; "
    "walkthrough available on request) and included here because its byte-for-byte verification method "
    "directly demonstrates deterministic evaluation discipline. Replayed against 10 real H100 boards: "
    "matched factory disposition 10/10 and caught two boards shipped as BBX Pass while carrying 8 row-remaps. "
    "The FPGA register check reproduces the vendor CSV byte-for-byte (regs 0x4C/0x4D/0x4E).\n"
)
TOUCHSTONE_PROJ_META = (
    "Private repo (not public) · Python 18,877 · Shell 11,185 · HTML 669 · C 350 lines · "
    "140 commits · No NVIDIA proprietary manufacturing binaries"
)

OLD_ALIGNERR_SENTENCES = (
    "Authored paid ML-environment tasks for Alignerr's ML Envs pipeline.",
    "Authored ML-environment tasks for Alignerr's ML Envs pipeline, including absence-ledger on "
    "Labelbox Meridian (86 rollouts across Claude, Gemini, Grok, Kimi, and GLM models, graded by "
    "a calibrated scorer over private held-out data).",
    "Authored and adversarially red-teamed ML-environment tasks for Alignerr's ML Envs pipeline, anchored "
    "by absence-ledger on Labelbox Meridian: ran exploit autopsies on live Claude 5.1 rollouts "
    "(1st-harmonic Fourier centroid & pairwise transition-LLR shortcuts), sealed a forgery-support range "
    "leak (0.477 cheat → 0.6667 floor) and grader interface bugs, engineered a 13-test adversarial "
    "verification suite + 19-gate local CI harness (alignerr-task-factory), and shipped v3 (587180e) "
    "before the platform logged 86 rollouts (Aug–Oct 2026) across newer Claude, Gemini, Grok, Kimi, and "
    "GLM models over private held-out data.",
    "Authored and adversarially red-teamed ML-environment tasks for Alignerr's ML Envs pipeline, anchored "
    "by absence-ledger on Labelbox Meridian: autopsied two live Claude 5.1 shortcut exploits, sealed a "
    "data-support leak and grader interface bugs, engineered a 13-test adversarial verification suite and "
    "19-gate local CI harness (alignerr-task-factory), and shipped v3 (587180e) before the platform logged "
    "86 rollouts (Aug–Oct 2026) across newer Claude, Gemini, Grok, Kimi, and GLM models over private "
    "held-out data.",
)
NEW_ALIGNERR_SENTENCE = (
    "Authored and adversarially red-teamed ML-environment tasks for Alignerr's ML Envs pipeline, anchored "
    "by absence-ledger on Labelbox Meridian: autopsied two live Claude 5.1 shortcut exploits, sealed a "
    "data-support leak and grader interface bugs, engineered a 13-test adversarial verification suite and "
    "19-gate local CI harness (alignerr-task-factory), and shipped v3 (587180e) before the platform logged "
    "86 rollouts (Aug–Oct 2026) across newer Claude, Gemini, Grok, Kimi, and GLM models over held-out "
    "data that was private at the time."
)
NEW_AI_ML_SKILLS = (
    "LLM-as-judge pipelines; golden-set design & contamination control; self-preference bias calibration; "
    "principled abstention; adversarial evaluation, exploit autopsy & red-teaming; shortcut & "
    "reward-hacking audits; difficulty-ladder design; multi-agent orchestration; deterministic QA; MCP"
)

OLD_SMS_PARA = (
    "Ran the full factory sort flow on NVIDIA HGX/DGX A100 and H100 AI-compute systems — "
    "system check, BBX, functional stress, in-system run-in — isolating GPU-vs-baseboard faults "
    "with golden-part swaps and flashing re-timer and NVSwitch firmware; trained incoming technicians. "
    "A sort line is a machine for refusing to believe hardware is good until an independent test agrees. "
    "That is the exact discipline I build into evaluation software."
)
NEW_SMS_PARA = (
    "Performed hands-on sort testing, golden-part swaps, full unit dismantling/teardowns, and unit rebuilds "
    "on NVIDIA HGX/DGX A100 and H100 AI-compute systems (system check, BBX, functional stress, in-system run-in), "
    "isolating GPU-vs-baseboard faults and flashing re-timer and NVSwitch firmware; ordered millions of dollars (USD) "
    "in replacement hardware parts weekly and trained incoming technicians. A sort line is a machine for refusing "
    "to believe hardware is good until an independent test agrees. That is the exact discipline I build into evaluation software."
)
OLD_HGX_BULLET_START = "Clean-room reconstruction of an NVIDIA HGX factory tool's output"
NEW_HGX_BULLET_START = (
    "Independent clean-room reconstruction (built on my own time after leaving SMS Infocomm) "
    "of an NVIDIA HGX factory tool's output"
)
OLD_TOUCHSTONE_DESC = (
    "Clean-room rebuild of NVIDIA's HGX sort line (System Check → BBX → FCT → RIN → IST) from my own archive logs."
)
NEW_TOUCHSTONE_DESC = (
    "Independent clean-room rebuild of an NVIDIA HGX sort flow (System Check → BBX → FCT → RIN → IST), "
    "built on my own time after leaving SMS Infocomm."
)

QR_PURPOSE_TEXT = "QR Code: Verified AI-Coding Audit Card\n109.4 billion tokens\n14,264 sessions · 1,290 hrs"
QR_KERNEL_APPEND = (
    " Scan the header QR code to open the verified Starreckon AI-coding audit card: "
    "109.4 billion tokens across 14,264 sessions and 1,290 hours."
)
QR_ENGINE_HEAD = "What the Header QR Code Opens:"
QR_ENGINE_TAIL = (
    " Scanning the QR code at the top right opens Alexander Sorrell's verified Starreckon "
    "AI-coding audit card (30.1 MASTERWORK), documenting 109.4 billion tokens across "
    "14,264 sessions and 1,290 hours tracked locally with zero network egress."
)


def clone_para_with_runs(template_p, runs_spec):
    """Deep-copy template_p's XML (keeping exact paragraph spacing/borders/indent)
    and replace its runs with runs_spec = [(text, bold), ...] or [(text, bold, size_pt), ...]."""
    new_el = copy.deepcopy(template_p._p)
    template_rPr = None
    for child in list(new_el):
        if child.tag.endswith("}r"):
            rPr = child.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}rPr")
            if rPr is not None and template_rPr is None:
                template_rPr = copy.deepcopy(rPr)
            new_el.remove(child)

    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    for spec in runs_spec:
        text, bold = spec[0], spec[1]
        size_pt = spec[2] if len(spec) > 2 else None
        r = OxmlElement("w:r")
        rPr = copy.deepcopy(template_rPr) if template_rPr is not None else OxmlElement("w:rPr")
        for tag in ("b", "bCs"):
            existing = rPr.find(f"{ns}{tag}")
            if existing is not None:
                rPr.remove(existing)
        if bold:
            rPr.append(OxmlElement("w:b"))
        if size_pt is not None:
            for tag in ("sz", "szCs"):
                ex = rPr.find(f"{ns}{tag}")
                if ex is not None:
                    rPr.remove(ex)
                el = OxmlElement(f"w:{tag}")
                el.set(f"{ns}val", str(int(size_pt * 2)))
                rPr.append(el)
        r.append(rPr)
        parts = text.split("\n")
        for idx, part in enumerate(parts):
            if idx > 0:
                r.append(OxmlElement("w:br"))
            if part:
                t = OxmlElement("w:t")
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                t.text = part
                r.append(t)
        new_el.append(r)
    return new_el


def set_cell_text_preserve(cell, new_text, bold_override=None):
    if not cell.paragraphs:
        cell.text = new_text
        return
    p0 = cell.paragraphs[0]
    bold = (bool(p0.runs and p0.runs[0].bold) if bold_override is None else bold_override)
    for extra in list(cell.paragraphs)[1:]:
        extra._p.getparent().remove(extra._p)
    replaced = clone_para_with_runs(p0, [(new_text, bold)])
    p0._p.getparent().replace(p0._p, replaced)


def set_tc_text_and_style(tc_el, new_text, bold, shade_fill=None, bottom_border=None):
    """Update a raw <w:tc> element's text, bold weight, optional fill shading, and bottom border."""
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    tcPr = tc_el.find(f"{ns}tcPr")
    if tcPr is not None:
        if shade_fill:
            old_shd = tcPr.find(f"{ns}shd")
            if old_shd is not None:
                tcPr.remove(old_shd)
            shd = OxmlElement("w:shd")
            shd.set(f"{ns}val", "clear")
            shd.set(f"{ns}color", "auto")
            shd.set(f"{ns}fill", shade_fill)
            tcPr.append(shd)
        if bottom_border:
            sz, color = bottom_border
            tcBorders = tcPr.find(f"{ns}tcBorders")
            if tcBorders is None:
                tcBorders = OxmlElement("w:tcBorders")
                tcPr.append(tcBorders)
            old_b = tcBorders.find(f"{ns}bottom")
            if old_b is not None:
                tcBorders.remove(old_b)
            b = OxmlElement("w:bottom")
            b.set(f"{ns}val", "single")
            b.set(f"{ns}sz", sz)
            b.set(f"{ns}color", color)
            tcBorders.append(b)
    ps = tc_el.findall(f"{ns}p")
    if not ps:
        return
    p0_el = ps[0]
    for extra in ps[1:]:
        tc_el.remove(extra)
    # Build replacement paragraph keeping p0_el's pPr & rPr
    new_p = copy.deepcopy(p0_el)
    template_rPr = None
    for child in list(new_p):
        if child.tag == f"{ns}r":
            rPr = child.find(f"{ns}rPr")
            if rPr is not None and template_rPr is None:
                template_rPr = copy.deepcopy(rPr)
            new_p.remove(child)
    r = OxmlElement("w:r")
    rPr = copy.deepcopy(template_rPr) if template_rPr is not None else OxmlElement("w:rPr")
    for tag in ("b", "bCs"):
        ex = rPr.find(f"{ns}{tag}")
        if ex is not None:
            rPr.remove(ex)
    if bold:
        rPr.append(OxmlElement("w:b"))
    r.append(rPr)
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = new_text
    r.append(t)
    new_p.append(r)
    tc_el.replace(p0_el, new_p)


def build_alignment_table_el(skills_tbl_el, rows):
    """Clone the 2-column Skills table XML into a crisp 'What the role asks for | Proof' table."""
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    tbl = copy.deepcopy(skills_tbl_el)
    existing_trs = tbl.findall(f"{ns}tr")
    row_tpl = copy.deepcopy(existing_trs[0])
    for tr in existing_trs:
        tbl.remove(tr)

    # Header row
    hdr_tr = copy.deepcopy(row_tpl)
    hdr_tcs = hdr_tr.findall(f"{ns}tc")
    set_tc_text_and_style(hdr_tcs[0], "What the role asks for", True, shade_fill="F2F4F7", bottom_border=("6", "999999"))
    set_tc_text_and_style(hdr_tcs[1], "Proof", True, shade_fill="F2F4F7", bottom_border=("6", "999999"))
    tbl.append(hdr_tr)

    # Data rows
    for req, proof, href in rows:
        tr = copy.deepcopy(row_tpl)
        tcs = tr.findall(f"{ns}tc")
        link_txt = f" ({href.replace('https://', '')})" if href and href.startswith("http") else ""
        set_tc_text_and_style(tcs[0], req, True)
        set_tc_text_and_style(tcs[1], proof + link_txt, False)
        tbl.append(tr)
    return tbl


def update_header_role(doc, new_role):
    cell = doc.tables[0].rows[0].cells[0]
    for p in cell.paragraphs:
        if any(k in p.text for k in ("AI Principal", "Creative Technologist", "Verification")):
            for r in p.runs:
                if any(k in r.text for k in ("AI Principal", "Creative Technologist", "Verification")):
                    r.text = new_role
                    return
            replaced = clone_para_with_runs(p, [(new_role, True)])
            p._p.getparent().replace(p._p, replaced)
            return


def update_qr_caption(doc):
    cell = doc.tables[0].rows[0].cells[1]
    if any(QR_PURPOSE_TEXT in p.text for p in cell.paragraphs):
        return False
    for p in cell.paragraphs:
        if "VERIFIED AUDIT" in p.text:
            base_run = p.runs[0] if p.runs else None
            # Update existing QR purpose run in-place if present
            for r in p.runs[1:]:
                if any(k in r.text for k in ("Scan:", "QR Code:", "109.4")):
                    r.text = "\n" + QR_PURPOSE_TEXT
                    r.bold = False
                    if base_run is not None:
                        r.font.name = base_run.font.name
                        r.font.size = docx.shared.Pt(4.8)
                        if base_run.font.color and base_run.font.color.rgb:
                            r.font.color.rgb = base_run.font.color.rgb
                    return True
            nl = p.add_run("\n" + QR_PURPOSE_TEXT)
            nl.bold = False
            if base_run is not None:
                nl.font.name = base_run.font.name
                nl.font.size = docx.shared.Pt(4.8)
                if base_run.font.color and base_run.font.color.rgb:
                    nl.font.color.rgb = base_run.font.color.rgb
            return True
    return False


LANGS = r"(?:Python|JavaScript|TypeScript|Shell|HTML|CSS|Solidity|Rust|C|Go|Bash|WASM)"
_TAG_AT_END = re.compile(r" " + LANGS + r"(?:, " + LANGS + r")*(\n?)$")
_META_START = re.compile(r"^" + LANGS + r"(?: \d| ·)")


def fix_duplicate_language_tag(doc):
    """Every project entry ends its description with a language tag ("... Python") and the next line
    starts with the same languages as a line-count meta line ("Python 20,796 · Shell 117 lines ..." or,
    for entries without counts, "Python · github.com/..."). Together they read "Python Python".
    The meta line already names the languages, so drop the trailing tag from the description."""
    fixed = False
    for p in doc.paragraphs:
        runs = p.runs
        for i in range(len(runs) - 1):
            a = runs[i]
            if not _TAG_AT_END.search(a.text):
                continue
            j = i + 1
            while j < len(runs) and runs[j].text == "\n":
                j += 1
            if j < len(runs) and _META_START.match(runs[j].text):
                a.text = _TAG_AT_END.sub(lambda m: m.group(1), a.text)
                fixed = True
    return fixed


def _add_keep_next(p_el):
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    pPr = p_el.find(f"{ns}pPr")
    if pPr is None:
        pPr = OxmlElement("w:pPr")
        p_el.insert(0, pPr)
    if pPr.find(f"{ns}keepNext") is None:
        pPr.append(OxmlElement("w:keepNext"))
    return p_el


def replace_projects_section(doc, project_spec):
    """Replace the entire PROJECTS / SELECTED PROJECTS block (up to SHIPPED TOOLING)
    with a curated, cleanly grouped set of projects (2-4 lines of detail each, zero broken
    dossier Code:/Run:/Built on: metadata)."""
    paras = list(doc.paragraphs)
    start_idx = next(
        (
            i for i, p in enumerate(paras)
            if p.text.strip().startswith(("PROJECTS —", "SELECTED PROJECTS"))
            and p.text.strip().isupper()
        ),
        None,
    )
    if start_idx is None:
        return False
    end_idx = next(
        (
            i for i in range(start_idx + 1, len(paras))
            if paras[i].text.strip().startswith(("SHIPPED TOOLING", "EDUCATION & CERTIFICATIONS"))
            and paras[i].text.strip().isupper()
        ),
        None,
    )
    if end_idx is None:
        return False

    section_paras = paras[start_idx:end_idx]
    p_main_hdr = copy.deepcopy(section_paras[0])
    p_intro_tpl = copy.deepcopy(section_paras[1]) if len(section_paras) > 1 else copy.deepcopy(section_paras[0])
    p_sub_hdr = next(
        (copy.deepcopy(p) for p in section_paras[2:] if p.text.strip().isupper() and len(p.text.strip()) < 80),
        copy.deepcopy(p_main_hdr),
    )
    p_proj_tpl = next(
        (copy.deepcopy(p) for p in section_paras[2:] if " — " in p.text and "\n" in p.text),
        next((copy.deepcopy(p) for p in section_paras[2:] if not p.text.strip().isupper()), copy.deepcopy(p_intro_tpl)),
    )

    new_els = [
        _add_keep_next(clone_para_with_runs(p_main_hdr, [(project_spec["heading"], True, 8.0)])),
        clone_para_with_runs(p_intro_tpl, [(project_spec["intro"], False, 7.0)]),
    ]
    for group_title, proj_ids in project_spec["groups"]:
        new_els.append(_add_keep_next(clone_para_with_runs(p_sub_hdr, [(group_title, True, 7.5)])))
        for pid in proj_ids:
            proj = PROJECTS[pid]
            new_els.append(
                clone_para_with_runs(
                    p_proj_tpl,
                    [
                        (proj["title"], True, 7.5),
                        (" — " + proj["desc"] + "\n", False, 7.5),
                        (proj["meta"], False, 6.5),
                    ],
                )
            )
    if project_spec.get("footer"):
        new_els.append(clone_para_with_runs(p_intro_tpl, [(project_spec["footer"], False, 7.0)]))

    anchor = paras[end_idx]._p
    for old_p in section_paras:
        old_p._p.getparent().remove(old_p._p)
    for el in new_els:
        anchor.addprevious(el)
    return True


BASE_DOC_PROJECT_KEYS = {
    "Alexander Sorrell Resume — Engineer": "public",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)": "alexander-sorrell-it",
    "Alexander Sorrell Resume — Public (matrixbuilderops)": "matrixbuilderops",
}

TELEMETRY_SNAPSHOT_PATH = os.path.join(ROOT, "telemetry_snapshot.json")

with open(os.path.join(ROOT, "packages.json"), encoding="utf-8") as _handle:
    _PACKAGES = json.load(_handle)
_ALL_PACKAGES = _PACKAGES["pypi"] + _PACKAGES["npm"]
PACKAGE_ACCOUNTS = {p["name"]: p["account"] for p in _ALL_PACKAGES}
PACKAGE_DESCRIPTIONS = {p["name"]: p["does"] for p in _ALL_PACKAGES}
REPO_SNAPSHOT_PATH = os.path.join(ROOT, "repo_snapshot.json")
CLOSING_HEAD = "STILL BUILDING"


def load_telemetry_snapshot():
    if not os.path.exists(TELEMETRY_SNAPSHOT_PATH):
        raise RuntimeError(f"Missing live telemetry snapshot: {TELEMETRY_SNAPSHOT_PATH}")
    with open(TELEMETRY_SNAPSHOT_PATH, encoding="utf-8") as f:
        return json.load(f)


def _format_telemetry_tables(pypi_rows, npm_rows, pypi_direct):
    """Build exact 148-char aligned monospace tables (Metrics, Averages & Summary, Program Directory)."""
    W = 148
    eq = "=" * W
    dash = "─" * W

    def pkg_line(prefix, p):
        name = p["package"]
        # Fit 18-char names like sorrell-engine-mcp cleanly without overflowing column width
        name_col = f" {name:<17}" if len(name) <= 17 else f" {name:<18}"
        sep = " │" if len(name) <= 17 else "│"
        return (
            f"{prefix:<6} │{name_col}{sep} {p['first_version']:<10} │ {p['first_date']:<11} │ "
            f"{p['current_version']:<10} │ {p['current_date']:<11} │ {str(p['days_live']) + 'd':>10} │ "
            f"{p['downloads_last_day']:>10,} │ {p['downloads_current_day']:>8,} │ "
            f"{p['downloads_per_month']:>12,} │ {p['downloads_lifetime']:>13,}"
        )

    lines = [
        eq,
        "ALEXANDER SORRELL — PACKAGE METRICS & TELEMETRY".center(W),
        eq,
        "Type   │ Package           │ First Rel. │ First Date  │ Current    │ Updated     │  Days Live │   Last Day │    Today │   DL / Month │   Lifetime DL",
        dash,
    ]
    for p in pypi_rows:
        lines.append(pkg_line("pip", p))
    if pypi_rows and npm_rows:
        lines.append(dash)
    for p in npm_rows:
        lines.append(pkg_line("npx", p))
    lines.append(eq)

    def avg_row(cat, items, total_override=None, show_rates=True):
        n = len(items)
        avg_days = sum(i["days_live"] for i in items) / n if n else 0.0
        tot_life = total_override if total_override is not None else sum(i["downloads_lifetime"] for i in items)
        avg_life = tot_life / n if n else 0.0
        if show_rates:
            avg_ld = f"{(sum(i['downloads_last_day'] for i in items) / n):.1f} / day"
            avg_td = f"{(sum(i['downloads_current_day'] for i in items) / n):.1f} / day"
            avg_mo = f"{(sum(i['downloads_per_month'] for i in items) / n):.1f} / mo"
        else:
            avg_ld = "—"
            avg_td = "—"
            avg_mo = "—"
        return (
            f"{cat:<22} │ {str(n) + ' pkgs':>8} │ {avg_days:>11.1f}d │ {avg_ld:>12} │ {avg_td:>10} │ "
            f"{avg_mo:>14} │ {f'{avg_life:,.1f} / pkg':>18} │ {tot_life:>16,}"
        )

    all_rows = pypi_rows + npm_rows
    lines.extend([
        "AVERAGES & SUMMARY".center(W),
        eq,
        f"{'Category':<22} │ {'Packages':>8} │ {'Avg Days':>12} │ {'Avg Last Day':>12} │ {'Avg Today':>10} │ {'Avg DL / Month':>14} │ {'Avg Lifetime / Pkg':>18} │ {'Total Lifetime DL':>16}",
        dash,
    ])
    if pypi_rows:
        lines.append(avg_row("PyPI (with mirrors)", pypi_rows))
        lines.append(avg_row("PyPI (direct, no mirr)", pypi_rows, total_override=pypi_direct, show_rates=False))
    if npm_rows:
        lines.append(avg_row("NPM (npx)", npm_rows))
    lines.append(dash)
    if pypi_rows:
        tot_with = sum(i["downloads_lifetime"] for i in all_rows)
        tot_direct = pypi_direct + sum(i["downloads_lifetime"] for i in npm_rows)
        lines.append(avg_row("ALL (with mirrors)", all_rows, total_override=tot_with))
        lines.append(avg_row("ALL (direct, no mirr)", all_rows, total_override=tot_direct, show_rates=False))
    else:
        lines.append(avg_row("ALL ECOSYSTEM", all_rows))
    lines.append(eq)

    lines.extend([
        eq,
        "PROGRAM DIRECTORY & WHAT THEY DO".center(W),
        eq,
        f"{'Type':<6} │ {'Package':<19} │ What It Does / Architecture",
        dash,
    ])
    for p in pypi_rows:
        desc = PACKAGE_DESCRIPTIONS.get(p["package"], p.get("description", ""))
        lines.append(f"{'pip':<6} │ {p['package']:<19} │ {desc}")
    if pypi_rows and npm_rows:
        lines.append(dash)
    for p in npm_rows:
        desc = PACKAGE_DESCRIPTIONS.get(p["package"], p.get("description", ""))
        lines.append(f"{'npx':<6} │ {p['package']:<19} │ {desc}")
    lines.append(eq)
    return [line for i, line in enumerate(lines) if not (line == eq and i and lines[i - 1] == eq)]


ACCOUNT_NAMES = {"alexander-sorrell-it": "Alexander-Sorrell-IT", "matrixbuilderops": "matrixbuilderops"}


def replace_bottom_telemetry_section(doc, snapshot, scope_key):
    """Merge old SHIPPED TOOLING & PUBLIC ADOPTION + Verified Package Telemetry appendix into
    EDUCATION & CERTIFICATIONS followed by ONE unified bottom section:
    SHIPPED TOOLING & VERIFIED DOWNLOADS (reporting both with-mirrors and direct totals once)."""
    paras = list(doc.paragraphs)
    start_idx = next(
        (
            i for i, p in enumerate(paras)
            if p.text.strip().startswith(("SHIPPED TOOLING", "EDUCATION & CERTIFICATIONS"))
            and p.text.strip().isupper()
        ),
        None,
    )
    if start_idx is None:
        return False

    p_heading_tpl = copy.deepcopy(doc.paragraphs[0])
    p_normal_tpl = copy.deepcopy(doc.paragraphs[1])
    p_bullet_tpl = copy.deepcopy(doc.paragraphs[3])
    p_mono_tpl = next((copy.deepcopy(p) for p in paras[start_idx:] if "│" in p.text), copy.deepcopy(p_normal_tpl))
    p_small_tpl = next(
        (copy.deepcopy(p) for p in paras[start_idx:] if p.text.strip().startswith("Anyone can query")),
        copy.deepcopy(p_normal_tpl),
    )
    p_code_tpl = next(
        (copy.deepcopy(p) for p in paras[start_idx:] if p.text.strip().startswith("curl ")),
        copy.deepcopy(p_mono_tpl),
    )
    p_break_tpl = next(
        (copy.deepcopy(p._p) for p in paras[start_idx:] if p._p.xpath(".//w:br[@w:type='page']")),
        None,
    )
    if p_break_tpl is None:
        p_break_tpl = OxmlElement("w:p")
        r = OxmlElement("w:r")
        br = OxmlElement("w:br")
        br.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type", "page")
        r.append(br)
        p_break_tpl.append(r)

    body = doc.element.body
    sectPr = body.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr")
    for old_p in paras[start_idx:]:
        old_p._p.getparent().remove(old_p._p)

    def append_el(el):
        if sectPr is not None:
            sectPr.addprevious(el)
        else:
            body.append(el)

    pypi_all = snapshot.get("pypi", [])
    npm_all = snapshot.get("npm", [])
    # One account's subtotal must say whose it is, or it reads like an old grand total
    whose = "" if scope_key == "public" else f"the {ACCOUNT_NAMES[scope_key]} account's "
    if scope_key == "public":
        pypi_rows, npm_rows = list(pypi_all), list(npm_all)
    else:
        pypi_rows = [p for p in pypi_all if PACKAGE_ACCOUNTS.get(p["package"]) == scope_key]
        npm_rows = [p for p in npm_all if PACKAGE_ACCOUNTS.get(p["package"]) == scope_key]

    pypi_tot = sum(p["downloads_lifetime"] for p in pypi_rows)
    pypi_direct = snapshot.get("pypi_without_mirrors", 0) if pypi_rows else 0
    npm_tot = sum(p["downloads_lifetime"] for p in npm_rows)
    tot_with = pypi_tot + npm_tot
    tot_direct = pypi_direct + npm_tot
    n_pkgs = len(pypi_rows) + len(npm_rows)
    n_rel = sum(p["total_releases"] for p in pypi_rows + npm_rows)
    pulled = datetime.datetime.fromisoformat(snapshot["timestamp"].replace("Z", "+00:00"))
    date_str = pulled.astimezone(zoneinfo.ZoneInfo("America/Chicago")).date().isoformat()

    # 1. EDUCATION & CERTIFICATIONS right after SELECTED PROJECTS
    append_el(_add_keep_next(clone_para_with_runs(p_heading_tpl, [("EDUCATION & CERTIFICATIONS", True, 8.0)])))
    append_el(clone_para_with_runs(
        p_normal_tpl,
        [("B.S., Integrative Studies — University of North Texas · 2019 · CompTIA Security+ · Network+ · A+", False, 7.5)],
    ))

    # 2. Clean page break before the unified bottom telemetry & verification section
    append_el(p_break_tpl)

    # 3. ONE unified bottom section: SHIPPED TOOLING & VERIFIED DOWNLOADS
    append_el(_add_keep_next(clone_para_with_runs(p_heading_tpl, [("SHIPPED TOOLING & VERIFIED DOWNLOADS", True, 8.0)])))
    if pypi_rows:
        append_el(clone_para_with_runs(
            p_bullet_tpl,
            [
                ("• ", False, 7.5),
                (f"{tot_with:,} lifetime downloads with mirrors ({tot_direct:,} direct excluding PyPI mirrors)", True, 7.5),
                (
                    f" across {whose}{n_pkgs} published packages and {n_rel} releases on PyPI and npm "
                    f"(live registry pull, {date_str}) — PyPI: {pypi_tot:,} with mirrors / {pypi_direct:,} direct · npm: {npm_tot:,}.",
                    False, 7.5,
                ),
            ],
        ))
        append_el(clone_para_with_runs(
            p_bullet_tpl,
            [
                ("• ", False, 7.5),
                ("Methodology & source:", True, 7.5),
                (
                    " Gross PyPI figures include registry mirrors and CI runs; both gross (with mirrors) and direct "
                    "(excluding PyPI mirrors) totals are reported as directional proof of real-world usage, not audited "
                    "human seats. Live registry pull via package_telemetry.py.",
                    False, 7.5,
                ),
            ],
        ))
    else:
        append_el(clone_para_with_runs(
            p_bullet_tpl,
            [
                ("• ", False, 7.5),
                (f"{npm_tot:,} lifetime downloads", True, 7.5),
                (f" across {whose}{n_pkgs} published packages and {n_rel} releases on npm (live registry pull, {date_str}).", False, 7.5),
            ],
        ))
        append_el(clone_para_with_runs(
            p_bullet_tpl,
            [
                ("• ", False, 7.5),
                ("Methodology & source:", True, 7.5),
                (
                    " Gross npm figures include registry mirrors and CI runs; volunteered as directional proof of "
                    "real-world usage, not audited human seats. Live registry pull via package_telemetry.py.",
                    False, 7.5,
                ),
            ],
        ))

    # 4. Monospace Live Telemetry Tables (Metrics, Averages & Summary, Program Directory)
    for line in _format_telemetry_tables(pypi_rows, npm_rows, pypi_direct):
        append_el(clone_para_with_runs(p_mono_tpl, [(line, False, 5.5)]))

    # 5. QR Code Target Engine & Reproducible Verification
    append_el(_add_keep_next(clone_para_with_runs(
        p_heading_tpl,
        [("QR CODE TARGET ENGINE & REPRODUCIBLE VERIFICATION (NPX STARRECKON PROVE)", True, 8.0)],
    )))
    append_el(clone_para_with_runs(
        p_small_tpl,
        [("Routing Destination: github.com/Alexander-Sorrell-IT/starreckon · Package: npx starreckon", True, 7.0)],
    ))
    append_el(clone_para_with_runs(p_bullet_tpl, [("• ", False, 7.5), (QR_ENGINE_HEAD, True, 7.5), (QR_ENGINE_TAIL, False, 7.5)]))
    append_el(clone_para_with_runs(
        p_bullet_tpl,
        [
            ("• ", False, 7.5),
            ("Reproducible Sandbox Execution:", True, 7.5),
            (
                " npx starreckon prove prints the exact confinement command without running it, so you read the proof "
                "before you trust it. The command runs the scan under Apple sandbox-exec (Linux: unshare -rn) with a "
                "profile that denies network egress: (version 1) (allow default) (deny network*) (deny network-outbound) (deny network-inbound).",
                False, 7.5,
            ),
        ],
    ))
    append_el(clone_para_with_runs(
        p_bullet_tpl,
        [
            ("• ", False, 7.5),
            ("Kernel-Enforced Boundary:", True, 7.5),
            (
                " The kernel refuses the socket (EPERM), so network egress is blocked below the application, not by an "
                "application-level boolean. A timeout is deliberately not counted as blocked.",
                False, 7.5,
            ),
        ],
    ))
    append_el(clone_para_with_runs(
        p_bullet_tpl,
        [
            ("• ", False, 7.5),
            ("The Central Engineering Thesis:", True, 7.5),
            (" The model proposes; deterministic executed checks own the verdict.", False, 7.5),
        ],
    ))

    # 6. Public Independent Verification Endpoints (cURL)
    append_el(_add_keep_next(clone_para_with_runs(
        p_heading_tpl,
        [("PUBLIC INDEPENDENT VERIFICATION ENDPOINTS (ZERO INSTALL REQUIRED)", True, 8.0)],
    )))
    append_el(clone_para_with_runs(
        p_small_tpl,
        [("Anyone can query public package registries directly via cURL to independently verify these live install metrics:", False, 7.0)],
    ))
    if pypi_rows:
        append_el(clone_para_with_runs(
            p_code_tpl,
            [(f"# 1. PyPI Verification (pepy.tech, all time) — lifetime PyPI with mirrors ({pypi_tot:,} across {len(pypi_rows)} packages):", False, 6.0)],
        ))
        append_el(clone_para_with_runs(
            p_code_tpl,
            [("curl -s https://pepy.tech/api/v2/projects/cli-enforcement | jq .total_downloads", False, 6.0)],
        ))
        append_el(clone_para_with_runs(
            p_code_tpl,
            [(f"#    direct / without mirrors (pypistats keeps only the last 180 days, so this prints less), the PyPI packages total {pypi_direct:,}:", False, 6.0)],
        ))
        append_el(clone_para_with_runs(
            p_code_tpl,
            [("curl -s https://pypistats.org/api/packages/cli-enforcement/overall | jq '[.data[]|select(.category==\"without_mirrors\").downloads]|add'", False, 6.0)],
        ))
        npm_num = "2"
    else:
        npm_num = "1"

    append_el(clone_para_with_runs(
        p_code_tpl,
        [(f"# {npm_num}. npm Verification (via npm Registry API)", False, 6.0)],
    ))
    if scope_key == "matrixbuilderops":
        append_el(clone_para_with_runs(
            p_code_tpl,
            [("curl -s https://api.npmjs.org/downloads/point/last-month/package-telemetry | jq .downloads", False, 6.0)],
        ))
        append_el(clone_para_with_runs(
            p_code_tpl,
            [("curl -s https://api.npmjs.org/downloads/range/2020-01-01:2030-12-31/sitemap-mcp | jq '[.downloads[].downloads]|add'", False, 6.0)],
        ))
    else:
        append_el(clone_para_with_runs(
            p_code_tpl,
            [("curl -s https://api.npmjs.org/downloads/point/last-month/starreckon | jq .downloads", False, 6.0)],
        ))
        append_el(clone_para_with_runs(
            p_code_tpl,
            [("curl -s https://api.npmjs.org/downloads/range/2020-01-01:2030-12-31/starforge-cli | jq '[.downloads[].downloads]|add'", False, 6.0)],
        ))

    # 7. Closing section: totals only, never a private repo's name. The page and the live downloads refresh it.
    with open(REPO_SNAPSHOT_PATH, encoding="utf-8") as handle:
        repo_data = json.load(handle)
    counted = datetime.date.fromisoformat(repo_data["counted"])
    append_el(_add_keep_next(clone_para_with_runs(p_heading_tpl, [(CLOSING_HEAD, True, 8.0)])))
    for label, work in (("Public", repo_data["scopes"][scope_key]), ("Public + private", repo_data["all_scopes"][scope_key])):
        since = datetime.date.fromisoformat(work["since"])
        append_el(_add_keep_next(clone_para_with_runs(
            p_small_tpl,
            [(f"{label}: ", True, 7.0),
             (f"{work['repos']} repositories · {work['lines']:,} lines of code · since {since:%b %-d, %Y} · "
              f"{(counted - since).days} days (counted {counted:%b %-d, %Y})", False, 7.0)],
        )))
    append_el(clone_para_with_runs(
        p_small_tpl,
        [("Your ideas, built at the speed of thought. Speed you can audit.", True, 8.5),
         (" · alexander.sorrell.it@gmail.com", False, 7.0)],
    ))
    return True


def update_engineer_docx(path, include_primary_projects=True, scrub_no_talk=True, project_set_key=None, telemetry_snapshot=None):
    """Ensure Absence Ledger, QR label, SMS/Touchstone clarifications, no-talk scrubbing (on public docs),
    curated SELECTED PROJECTS section, and verdict-bench Proof of Work bullet are present."""
    doc = docx.Document(path)
    changed = update_qr_caption(doc)
    if fix_duplicate_language_tag(doc):
        changed = True

    if scrub_no_talk:
        # Remove Tierva project entry and any empty PRODUCTS, APPS & SITES heading
        for p in list(doc.paragraphs):
            tl = p.text.strip().lower()
            if tl.startswith("tierva —") or "github.com/alexander-sorrell-it/tierva" in tl:
                p._p.getparent().remove(p._p)
                changed = True
        paras_now = list(doc.paragraphs)
        for idx, p in enumerate(paras_now):
            if p.text.strip() == "PRODUCTS, APPS & SITES":
                nxt = next((q for q in paras_now[idx + 1:] if q.text.strip()), None)
                if nxt is None or (nxt.text.strip().isupper() and len(nxt.text.strip()) < 80):
                    p._p.getparent().remove(p._p)
                    changed = True
                break
        # Scrub generic 'no oracle' phrase on pythia so no-talk regex stays 100% clean
        for p in doc.paragraphs:
            if "(no oracle, you re-derive it)" in p.text:
                for r in p.runs:
                    if "(no oracle, you re-derive it)" in r.text:
                        r.text = r.text.replace("(no oracle, you re-derive it)", "(no external feed, you re-derive it)")
                        changed = True
        # Remove personal business entity names (Bastion Fold, SignalCore) from public resumes
        for p in doc.paragraphs:
            tl = p.text.lower()
            if "signalcore" in tl or "bastion fold" in tl:
                if p.text.startswith("Founder & Principal"):
                    replaced = clone_para_with_runs(
                        p,
                        [
                            ("Principal AI Systems Architect & Independent Researcher", True),
                            (" — Independent · Remote · 2025 – Present", False),
                        ],
                    )
                    p._p.getparent().replace(p._p, replaced)
                    changed = True
                else:
                    cleaned = re.sub(r"\s*SignalCore Inc[^.]*\.\s*", " ", p.text)
                    cleaned = re.sub(r"\s*Bastion Fold LLC[^.]*\.\s*", " ", cleaned)
                    cleaned = re.sub(r"  +", " ", cleaned).strip()
                    replaced = clone_para_with_runs(p, [(cleaned, False)])
                    p._p.getparent().replace(p._p, replaced)
                    changed = True

        # Scrub OmniCLI from existing verdict-bench bullet & project entry in-place
        for p in doc.paragraphs:
            if "omnicli" in p.text.lower() and p.text.strip().startswith("•") and "verdict-bench" in p.text.lower():
                replaced = clone_para_with_runs(p, [("• ", False), (VERDICT_BULLET_HEAD, True), (VERDICT_BULLET_TAIL, False)])
                p._p.getparent().replace(p._p, replaced)
                changed = True
            elif "omnicli" in p.text.lower() and p.text.strip().startswith("verdict-bench —"):
                replaced = clone_para_with_runs(
                    p,
                    [
                        ("verdict-bench", True, 7.5),
                        (VERDICT_PROJ_DESC, False, 7.5),
                        ("Python · github.com/Alexander-Sorrell-IT/verdict-bench", False, 6.5),
                    ],
                )
                p._p.getparent().replace(p._p, replaced)
                changed = True

    # 1. Absence Ledger bullet in PROOF OF WORK (insert or upgrade in-place)
    expected_absence_text = ("• " + ABSENCE_BULLET_HEAD + ABSENCE_BULLET_TAIL).strip()
    existing_absence = next(
        (p for p in doc.paragraphs if "absence-ledger" in p.text.lower() and p.text.strip().startswith("•")),
        None,
    )
    if existing_absence is not None:
        if existing_absence.text.strip() != expected_absence_text:
            replaced = clone_para_with_runs(
                existing_absence, [("• ", False), (ABSENCE_BULLET_HEAD, True), (ABSENCE_BULLET_TAIL, False)]
            )
            existing_absence._p.getparent().replace(existing_absence._p, replaced)
            changed = True
    else:
        pow_idx = next((i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "PROOF OF WORK"), None)
        if pow_idx is not None and pow_idx + 1 < len(doc.paragraphs):
            first_bullet = doc.paragraphs[pow_idx + 1]
            first_bullet._p.addprevious(clone_para_with_runs(
                first_bullet, [("• ", False), (ABSENCE_BULLET_HEAD, True), (ABSENCE_BULLET_TAIL, False)]
            ))
            changed = True

    # 1a. Keep package counts strictly in the bottom SHIPPED TOOLING section (strip 'Shipped N packages and')
    for p in doc.paragraphs:
        if re.search(r"\bShipped \d+ packages and ", p.text):
            cleaned = re.sub(r"\bShipped \d+ packages and ", "Shipped published developer tooling and ", p.text)
            replaced = clone_para_with_runs(p, [(cleaned, False)])
            p._p.getparent().replace(p._p, replaced)
            changed = True

    # 1b. Upgrade AI / ML & Eval Science Skills row with exploit autopsy, shortcut audits & difficulty-ladder design
    if len(doc.tables) > 1:
        for row in doc.tables[1].rows:
            if "AI / ML" in row.cells[0].text and "exploit autopsy" not in row.cells[1].text:
                set_cell_text_preserve(row.cells[1], NEW_AI_ML_SKILLS, bold_override=False)
                changed = True
                break

    # 2. Alignerr experience line (upgrade from any earlier wording)
    for p in doc.paragraphs:
        for old_s in OLD_ALIGNERR_SENTENCES:
            if old_s in p.text:
                replaced = clone_para_with_runs(p, [(p.text.replace(old_s, NEW_ALIGNERR_SENTENCE), False)])
                p._p.getparent().replace(p._p, replaced)
                changed = True
                break

    # 2b. Clarify header QR code purpose + 109.4 billion tokens on Page 1 (kernel bullet)
    for p in doc.paragraphs:
        if "npx starreckon prove prints the exact command." in p.text and "109.4 billion tokens" not in p.text:
            if p.runs:
                p.runs[-1].text = p.runs[-1].text + QR_KERNEL_APPEND
                changed = True
                break

    # 2c. Explain what the header QR code opens + 109.4 billion tokens in QR CODE TARGET ENGINE
    has_qr_bullet = any(QR_ENGINE_HEAD in p.text for p in doc.paragraphs)
    if not has_qr_bullet:
        qr_hdr_idx = next((i for i, p in enumerate(doc.paragraphs) if p.text.strip().startswith("QR CODE TARGET ENGINE")), None)
        if qr_hdr_idx is not None:
            first_qr_bullet = next(
                (p for p in doc.paragraphs[qr_hdr_idx + 1:qr_hdr_idx + 8] if p.text.strip().startswith("•")),
                None,
            )
            if first_qr_bullet is not None:
                first_qr_bullet._p.addprevious(clone_para_with_runs(
                    first_qr_bullet, [("• ", False), (QR_ENGINE_HEAD, True), (QR_ENGINE_TAIL, False)]
                ))
                changed = True

    # 2d. Fix SMS Infocomm experience wording (hands-on sort, swaps, dismantling, rebuilds, weekly parts ordering)
    for p in doc.paragraphs:
        if "Ran the full factory sort flow on NVIDIA HGX/DGX" in p.text:
            replaced = clone_para_with_runs(p, [(NEW_SMS_PARA, False)])
            p._p.getparent().replace(p._p, replaced)
            changed = True
            break

    # 2e. Clarify HGX clean-room / Touchstone was built independently on own time after leaving SMS Infocomm (and note private repo)
    for p in doc.paragraphs:
        if OLD_HGX_BULLET_START in p.text and "after leaving SMS Infocomm" not in p.text:
            for r in p.runs:
                if OLD_HGX_BULLET_START in r.text:
                    r.text = r.text.replace(OLD_HGX_BULLET_START, NEW_HGX_BULLET_START)
                    changed = True
                    break
        if "Byte-for-byte ground truth." in p.text and "Touchstone" not in p.text:
            for r in p.runs:
                if "Byte-for-byte ground truth." in r.text:
                    r.text = r.text.replace(
                        "Byte-for-byte ground truth.",
                        "Byte-for-byte ground truth (Touchstone — private repo, not public).",
                    )
                    changed = True
                    break
        if OLD_TOUCHSTONE_DESC in p.text:
            for r in p.runs:
                if OLD_TOUCHSTONE_DESC in r.text:
                    r.text = r.text.replace(OLD_TOUCHSTONE_DESC, NEW_TOUCHSTONE_DESC)
                    changed = True
                    break

    if include_primary_projects:
        # 3. verdict-bench bullet in PROOF OF WORK
        has_vb_bullet = any("verdict-bench" in p.text.lower() and p.text.strip().startswith("•") for p in doc.paragraphs)
        if not has_vb_bullet:
            pow_idx = next((i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "PROOF OF WORK"), None)
            if pow_idx is not None and pow_idx + 2 < len(doc.paragraphs):
                second_bullet = doc.paragraphs[pow_idx + 2]
                second_bullet._p.addprevious(clone_para_with_runs(
                    second_bullet, [("• ", False), (VERDICT_BULLET_HEAD, True), (VERDICT_BULLET_TAIL, False)]
                ))
                changed = True

        # 4. verdict-bench project entry under AI EVALUATION, VERIFICATION & RED-TEAMING
        has_vb_proj = any(p.text.strip().startswith("verdict-bench —") for p in doc.paragraphs)
        if not has_vb_proj:
            eval_idx = next((i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "AI EVALUATION, VERIFICATION & RED-TEAMING"), None)
            if eval_idx is not None and eval_idx + 1 < len(doc.paragraphs):
                first_proj = doc.paragraphs[eval_idx + 1]
                first_proj._p.addprevious(clone_para_with_runs(
                    first_proj,
                    [
                        ("verdict-bench", True, 7.5),
                        (VERDICT_PROJ_DESC, False, 7.5),
                        ("Python · github.com/Alexander-Sorrell-IT/verdict-bench", False, 6.5),
                    ],
                ))
                changed = True

        # 4b. Touchstone (private repo — not public) project entry under AI EVALUATION, VERIFICATION & RED-TEAMING
        if scrub_no_talk:
            has_ts_proj = any(p.text.strip().lower().startswith("touchstone") for p in doc.paragraphs)
            if not has_ts_proj:
                eval_idx = next((i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "AI EVALUATION, VERIFICATION & RED-TEAMING"), None)
                if eval_idx is not None and eval_idx + 2 < len(doc.paragraphs):
                    anchor_proj = doc.paragraphs[eval_idx + 2]  # right after verdict-bench
                    anchor_proj._p.addprevious(clone_para_with_runs(
                        anchor_proj,
                        [
                            (TOUCHSTONE_PROJ_HEAD, True, 7.5),
                            (TOUCHSTONE_PROJ_DESC, False, 7.5),
                            (TOUCHSTONE_PROJ_META, False, 6.5),
                        ],
                    ))
                    changed = True

        # 5. models4me project entry under AGENT INFRASTRUCTURE, GOVERNANCE & DEVELOPER TOOLING
        has_m4m = any(p.text.strip().startswith("models4me —") for p in doc.paragraphs)
        if not has_m4m:
            ag_idx = next((i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "AGENT INFRASTRUCTURE, GOVERNANCE & DEVELOPER TOOLING"), None)
            if ag_idx is not None and ag_idx + 1 < len(doc.paragraphs):
                first_proj = doc.paragraphs[ag_idx + 1]
                first_proj._p.addprevious(clone_para_with_runs(
                    first_proj,
                    [
                        ("models4me", True, 7.5),
                        (" — One CLI that lists every model opencode can reach plus every model your own API keys unlock, and talks to either set. Includes Freebuff model/level reporting.\n", False, 7.5),
                        ("Python · github.com/Alexander-Sorrell-IT/models4me", False, 6.5),
                    ],
                ))
                changed = True

    # Touchstone lives on matrixbuilderops (private repo — not public), so omit its Proof of Work bullet
    # from the Alexander-Sorrell-IT-only resume while keeping it on All Public Repos and matrixbuilderops.
    if project_set_key == "alexander-sorrell-it":
        for p in list(doc.paragraphs):
            tl = p.text.strip().lower()
            if tl.startswith("•") and ("touchstone" in tl or "nvidia hgx factory tool" in tl):
                p._p.getparent().remove(p._p)
                changed = True

    if project_set_key and project_set_key in BASE_PROJECT_SETS:
        if replace_projects_section(doc, BASE_PROJECT_SETS[project_set_key]):
            changed = True

    if project_set_key and telemetry_snapshot is not None:
        if replace_bottom_telemetry_section(doc, telemetry_snapshot, project_set_key):
            changed = True

    if changed:
        doc.save(path)
    return changed


def build_creative_docx(template_path, out_path):
    """Generate traditional-format Alexander Sorrell Resume — Creative.docx."""
    doc = docx.Document(template_path)
    body = doc.element.body

    p_heading = copy.deepcopy(doc.paragraphs[0])
    p_normal = copy.deepcopy(doc.paragraphs[1])
    p_bullet = copy.deepcopy(doc.paragraphs[3])
    p_exp_hdr = copy.deepcopy(doc.paragraphs[12])
    # locate first exp header robustly (matches before or after company-name scrubbing)
    for p in doc.paragraphs:
        if p.text.startswith(("Founder & Principal", "Principal AI Systems Architect")):
            p_exp_hdr = copy.deepcopy(p)
            break
    skills_tbl_el = copy.deepcopy(doc.tables[1]._tbl)

    update_header_role(doc, "Creative Technologist & World-Builder")
    update_qr_caption(doc)

    sectPr = body.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr")
    for child in list(body)[1:]:
        if child is not sectPr:
            body.remove(child)

    def append_el(el):
        if sectPr is not None:
            sectPr.addprevious(el)
        else:
            body.append(el)

    def add_heading(text):
        el = clone_para_with_runs(p_heading, [(text, True)])
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        pPr = el.find(f"{ns}pPr")
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            el.insert(0, pPr)
        if pPr.find(f"{ns}keepNext") is None:
            pPr.append(OxmlElement("w:keepNext"))
        append_el(el)
    def add_para(text): append_el(clone_para_with_runs(p_normal, [(text, False)]))
    def add_bullet(head, tail): append_el(clone_para_with_runs(p_bullet, [("• ", False), (head, True), (" " + tail, False)]))
    def add_exp(role_bold, rest): append_el(clone_para_with_runs(p_exp_hdr, [(role_bold, True), (rest, False)]))

    add_heading("PROFESSIONAL SUMMARY")
    add_para(
        "I design the whole system first, then build every piece to fit it. Systems-first world-builder, "
        "writer, and creative technologist creating rule-bound worlds that people and AI agents reason inside "
        "— spanning ~18,700 words of original shared-physics fiction and dramatic monologues (Universe 01: "
        "The City, The God Story, Balance Due, and four character-driven speeches), frontier RL environments "
        "(Absence Ledger on Labelbox Meridian), and interactive character and procedural world systems "
        "(doomcaller, hexbreaker Forge, agent-colosseum)."
    )

    add_heading("SELECTED WORLDS & CREATIVE PROOF OF WORK")
    add_bullet(
        "Universe 01 — The City & The God Story.",
        "(~11,800 words · github.com/Alexander-Sorrell-IT/Epics-Sagas) A shared-physics fiction universe with "
        "strict non-breaking canon rules across six works: 00 · The God Story Genesis synthesis (Macro, Micro, "
        "and Dialectic pillars), four connected stories (The Gift of Death, Ink, Another Path to the City, "
        "You've Heard of the City), and the 5-movement Balance Due crossover outline tying all four protagonists "
        "into one converging climax."
    )
    add_bullet(
        "Dramatic Speeches & Voice Monologues.",
        "(6,871 words · 4 original pieces, readable on site) Character-driven voice craft written for tension, "
        "cadence, and atmospheric world-building: The Lost Colony (4,614-word control-room suspense), Fish "
        "Speech (1,219-word undersea-colony welcome), We Were Wrong — The Permafrost (641-word failing-terminal "
        "evacuation), and The 2004 Tsunami — God's Eraser (397-word memorial address)."
    )
    add_bullet(
        "Absence Ledger (Labelbox Meridian).",
        "The Forgetting Ledger — a rule-bound RL world built from an impossible-problem seed ('the inverse of "
        "the data is the data') and adversarially red-teamed across 3 generations through live Claude 5.1 "
        "exploit autopsies (13-test suite; CPU reference F1 0.8652 vs. 0.6667 floor) before 86 Meridian "
        "rollouts across Claude Opus 5.5, Gemini 4 Argon High, Grok 4.7, Kimi k3 Max, and GLM 5.3 Max."
    )
    add_bullet(
        "Interactive Character & Procedural World Systems.",
        "Built doomcaller (a role-guarded conversational voice persona that holds live improvised phone calls "
        "without breaking character: 8 findings in 10 calls, 0 false positives), hexbreaker Forge (deterministic "
        "seed-to-case scenario synthesizer paired with a five-role adversarial Court), and agent-colosseum "
        "(multi-model simulation arena with character-rendered agents)."
    )
    add_bullet(
        "Verified AI-coding audit card (header QR code).",
        "Scan the QR code at the top right to open my verified Starreckon audit card: 109.4 billion tokens "
        "of AI-agent usage across 14,264 sessions and 1,290 hours tracked locally by a zero-dependency "
        "instrument I built — proof of creative/technical velocity and building my own tools "
        "(github.com/Alexander-Sorrell-IT/starreckon)."
    )

    add_heading("CREATIVE & TECHNICAL SKILLS")
    append_el(skills_tbl_el)
    creative_skills = [
        ("World-Building & Narrative Systems",
         "Shared-physics story bibles (Universe 01: The City), non-breaking lore invariants, "
         "multi-protagonist crossover plotting (Balance Due), origin mythology (The God Story)"),
        ("Dramatic Writing & Voice Craft",
         "Long-form suspense monologues (The Lost Colony), persona/character voice design "
         "(Fish Speech, doomcaller role guards), evacuation & memorial prose"),
        ("Rule-Bound Agent Worlds & Evals",
         "RL environment design (Absence Ledger on Labelbox Meridian), deterministic scenario "
         "synthesis (hexbreaker Forge), code-graded harnesses (verdict-bench)"),
        ("Interactive & Multi-Agent Tooling",
         "Multi-model simulation platforms (agent-colosseum), conversational voice agents "
         "(doomcaller), agent orchestration (CLI-Fleet, models4me), custom MCP servers"),
        ("Shipped Languages & Archives",
         "Python, JS/TS, Shell, HTML, Solidity, Rust · Epics-Sagas, Cantos-Anthems (46 repos)"),
    ]
    tbl = doc.tables[1]
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    while len(tbl.rows) < len(creative_skills):
        tbl._tbl.append(copy.deepcopy(tbl.rows[-1]._tr))
    for row, (cat, val) in zip(tbl.rows, creative_skills):
        trPr = row._tr.find(f"{ns}trPr")
        if trPr is None:
            trPr = OxmlElement("w:trPr")
            row._tr.insert(0, trPr)
        if trPr.find(f"{ns}cantSplit") is None:
            trPr.append(OxmlElement("w:cantSplit"))
        set_cell_text_preserve(row.cells[0], cat)
        set_cell_text_preserve(row.cells[1], val)

    add_heading("UNIVERSE 01: THE CITY — ORIGINAL FICTION & WORLD BIBLE")
    add_bullet(
        "Shared Physics & World Bible (non-breaking canon).",
        "Gods are a non-omniscient species (some bored, some infants; Fate went native and became the City); "
        "specials retain past-life memory while ultra-specials choose return coordinates; curses are per-user "
        "with distinct timeline outcomes; books act as consent vectors; the City calls sensitives by signal "
        "and runs strictly on contracts."
    )
    add_bullet(
        "00 · The God Story — Origin Synthesis (972 words).",
        "Three-pillar Genesis unifying Macro (The Bored God pulling realities like wet hair), Micro (The Lost "
        "Man watching his world shrink from seven continents to four to asphalt ending in gray silence as divine "
        "attention wanders), and Dialectic (Why Did You Make Me? — the creation burning back up the thread and "
        "refusing erasure)."
    )
    add_bullet(
        "01 · The Gift of Death (2,438 words).",
        "Establishes afterlife mechanics through Chip, an ultra-special janitor who hates babysitting newcomers "
        "— introducing normals, specials, ultra-specials, the New, and elastic physics."
    )
    add_bullet(
        "02 · Ink (3,626 words).",
        "Explores direct god-to-human contact via a per-user curse that turns a protagonist's hands into "
        "meaning-projectors while an infant god attempts to impose balance across timelines."
    )
    add_bullet(
        "03 · Another Path to the City (916 words).",
        "Compact psychological horror introducing the trap-book vector: an abandoned train-station book that "
        "addresses its reader directly, lies selectively, and treats reading past the warning as binding consent."
    )
    add_bullet(
        "04 · You've Heard of the City (2,979 words).",
        "Hub narrative introducing the living City fused with Fate, its signal calling sensitives across "
        "realities, and the contract-broker Guide who is amused, candid about the price, and never your friend."
    )
    add_bullet(
        "Crossover Outline — Balance Due (861 words).",
        "Five-movement architectural outline (The Call, The Anomaly, The Contract, The Balance, The Verdict) "
        "converging Chip, The Inked, The Reader, and The Guide with six strict bible locks and zero invented powers."
    )

    add_heading("DRAMATIC SPEECHES & VOICE MONOLOGUES (READABLE ON SITE)")
    add_bullet(
        "The Lost Colony (4,614 words).",
        "Long-form control-room suspense monologue built around an unlabelled radio tone returning from an "
        "outpost lost a decade earlier — sustained pacing, technical atmosphere, and escalating dread."
    )
    add_bullet(
        "Fish Speech (1,219 words).",
        "Character-driven welcome address from an aging sea captain opening his undersea colony to new arrivals "
        "— dry humor, lived-in cadence, and world-building through voice alone."
    )
    add_bullet(
        "We Were Wrong — The Permafrost (641 words).",
        "Emergency evacuation transmission delivered from a failing terminal after entombed seed vaults thaw "
        "— compressed urgency, institutional reckoning, and sparse environmental detail."
    )
    add_bullet(
        "The 2004 Tsunami — God's Eraser (397 words).",
        "Restrained memorial address reflecting on the December 26, 2004 Indian Ocean tsunami — measured rhythm, "
        "stark imagery, and tonal discipline."
    )

    add_heading("INTERACTIVE WORLDS & CREATIVE AI SYSTEMS")
    add_bullet(
        "Rule-Bound Environments & Procedural Synthesis.",
        "Absence Ledger (Labelbox Meridian RL world where lossy storage masks generate ground-truth puzzles) "
        "and hexbreaker Forge & Court (deterministic seed-to-case DFIR manifests with separate answer keys and "
        "a five-role adversarial Court · github.com/Alexander-Sorrell-IT/hexbreaker)."
    )
    add_bullet(
        "Voice Personas & Multi-Model Simulation.",
        "doomcaller (role-guarded conversational patient holding live healthcare voice calls without persona "
        "drift: 8 findings in 10 calls, 0 FP · github.com/Alexander-Sorrell-IT/doomcaller) and agent-colosseum "
        "(multi-model simulation arena with generated characters · github.com/Alexander-Sorrell-IT/agent-colosseum)."
    )
    add_bullet(
        "Public Creative & Writing Archives.",
        "Epics-Sagas (github.com/Alexander-Sorrell-IT/Epics-Sagas — Universe 01 story bible, Genesis pillars, "
        "stories, and Balance Due outline) and Cantos-Anthems (github.com/Alexander-Sorrell-IT/Cantos-Anthems)."
    )

    add_heading("EXPERIENCE & PRODUCTION BACKGROUND")
    add_exp("Independent World-Builder & Systems Designer", " — Independent · Remote · 2025 – Present")
    add_para(
        "Independent world design, original fiction and dramatic writing (~18,700 words published on site and in "
        "Epics-Sagas), interactive agent environments, and deterministic verification tooling. Shipped 46 public "
        "repositories across both GitHub accounts (177,801 lines, 2,767 named tests); won the "
        "T3 ADK Bounty Challenge Launch Edition with On the Record."
    )
    add_exp("Frontier-Model Evaluation & Environment Authoring", " — Handshake AI (Project Vox), Mercor (Les Artistes) & Alignerr · Remote · 2026 contracts")
    add_para(
        "Authored and adversarially red-teamed frontier-model evaluation worlds — anchored by absence-ledger "
        "(The Forgetting Ledger) on Labelbox Meridian, hardened across 3 generations via live Claude 5.1 "
        "exploit autopsies and a 13-test adversarial suite before 86 rollouts across Claude, Gemini, Grok, Kimi, and GLM."
    )
    add_exp("Server Repair Technician L1 → L2", " — OnTrack Staffing, then SMS Infocomm · Jan 2024 – Apr 2025")
    add_para(
        "Performed hands-on sort testing, golden-part swaps, full unit dismantling/teardowns, unit rebuilds, "
        "fault isolation, and weekly multi-million-dollar (USD) replacement hardware parts ordering on NVIDIA "
        "HGX/DGX A100 and H100 AI-compute systems; trained incoming technicians. A factory production line is a "
        "designed system with strict invariants, and I diagnosed where reality diverged from the specification."
    )
    add_exp("Junior Claims Evaluator", " — Claimplus · Apr 2021 – Jan 2024")
    add_para(
        "Structured property-insurance claims evaluation workflows and deterministic policy checks."
    )

    doc.save(out_path)


def build_combined_docx(engineer_public_path, out_path):
    """Generate traditional-format Alexander Sorrell Resume — Engineer + Creative.docx."""
    doc = docx.Document(engineer_public_path)
    update_header_role(
        doc,
        "AI Principal / Systems Architect & Creative Technologist — Verification, Evals & World Design",
    )
    update_qr_caption(doc)

    for p in doc.paragraphs:
        if p.text.startswith("Models propose."):
            extra = (
                " I design the whole system first, then build every piece to fit it: pairing deterministic "
                "verification harnesses and adversarially hardened RL environments with ~18,700 words of "
                "shared-physics fiction, dramatic monologues, and interactive world systems."
            )
            if "I design the whole system first" not in p.text:
                replaced = clone_para_with_runs(p, [(p.text + extra, False)])
                p._p.getparent().replace(p._p, replaced)
            break

    # Ensure Creative World-Building, Narrative & Voice Craft row is in the Skills table (1:1 with website)
    if len(doc.tables) > 1:
        skills_tbl = doc.tables[1]
        has_world_row = any("World" in r.cells[0].text for r in skills_tbl.rows)
        if not has_world_row:
            ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            new_tr = copy.deepcopy(skills_tbl.rows[-1]._tr)
            tcs = new_tr.findall(f"{ns}tc")
            set_tc_text_and_style(tcs[0], "World-Building, Narrative & Voice Craft", True)
            set_tc_text_and_style(
                tcs[1],
                "Shared-physics fiction & story bibles (Universe 01: The City, The God Story, Balance Due), "
                "dramatic monologues (6,871 words), rule-bound RL worlds (Absence Ledger), role-guarded voice "
                "personas (doomcaller), procedural scenarios (hexbreaker Forge), multi-model simulation (agent-colosseum)",
                False,
            )
            skills_tbl._tbl.append(new_tr)

    p_heading = doc.paragraphs[0]
    p_bullet = doc.paragraphs[3]
    # Place CREATIVE WORLDS, NARRATIVE ARCHITECTURE & WRITTEN WORK prominently right after PROOF OF WORK
    # (before Skills) so Engineer + Creative visibly displays the full Creative portfolio right on Page 1–2.
    anchor = next(
        (p for p in doc.paragraphs if p.text.strip().startswith("ARTIFICIAL INTELLIGENCE & TECHNICAL SKILLS")),
        next((p for p in doc.paragraphs if p.text.strip().startswith("BY THE NUMBERS")), None),
    )
    if anchor is not None:
        creative_hdr = clone_para_with_runs(p_heading, [("CREATIVE WORLDS, NARRATIVE ARCHITECTURE & WRITTEN WORK", True)])
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        pPr = creative_hdr.find(f"{ns}pPr")
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            creative_hdr.insert(0, pPr)
        if pPr.find(f"{ns}keepNext") is None:
            pPr.append(OxmlElement("w:keepNext"))

        elements = [
            creative_hdr,
            clone_para_with_runs(p_bullet, [
                ("• ", False),
                ("Universe 01 — The City & World Bible (~11,800 words).", True),
                (" Shared-physics fiction universe with non-breaking canon rules (gods as a non-omniscient "
                 "species, afterlife memory tiers, per-user curses, consent-by-reading books, contract-driven "
                 "living City), anchored by 00 · The God Story — Origin Synthesis (972 words across Macro, Micro, "
                 "and Dialectic pillars) and the 5-movement Balance Due crossover outline (861 words · "
                 "github.com/Alexander-Sorrell-IT/Epics-Sagas).", False),
            ]),
            clone_para_with_runs(p_bullet, [
                ("• ", False),
                ("Four Connected Stories (readable on site).", True),
                (" 01 · The Gift of Death (2,438 words — Chip the ultra-special janitor, afterlife mechanics, "
                 "elastic physics) · 02 · Ink (3,626 words — per-user curses, meaning-projecting hands, infant "
                 "god attempting balance) · 03 · Another Path to the City (916 words — abandoned train-station "
                 "trap-book vector) · 04 · You've Heard of the City (2,979 words — living City fused with Fate "
                 "and the contract-broker Guide).", False),
            ]),
            clone_para_with_runs(p_bullet, [
                ("• ", False),
                ("Dramatic Speeches & Voice Monologues (6,871 words).", True),
                (" Four original character-driven pieces readable directly in the site's Stories & Speeches tab: "
                 "The Lost Colony (4,614-word control-room radio suspense), Fish Speech (1,219-word undersea-colony "
                 "captain's welcome), We Were Wrong — The Permafrost (641-word failing-terminal evacuation), and "
                 "The 2004 Tsunami — God's Eraser (397-word memorial address).", False),
            ]),
            clone_para_with_runs(p_bullet, [
                ("• ", False),
                ("Rule-Bound RL & Procedural Worlds.", True),
                (" Absence Ledger (The Forgetting Ledger — rule-bound RL world built from an impossible-problem "
                 "seed and red-teamed across 3 adversarial generations through live Claude 5.1 exploit autopsies "
                 "before 86 Meridian rollouts across Claude, Gemini, Grok, Kimi, and GLM) paired with hexbreaker "
                 "Forge (deterministic seed-to-case scenario synthesis with separate answer keys).", False),
            ]),
            clone_para_with_runs(p_bullet, [
                ("• ", False),
                ("Interactive Character & Multi-Agent Systems.", True),
                (" doomcaller (role-guarded conversational voice persona holding live improvised phone calls: "
                 "8 findings in 10 calls, 0 false positives) and agent-colosseum (multi-model simulation platform "
                 "hosting distinct model personas with generated characters), plus public archives Epics-Sagas and Cantos-Anthems.", False),
            ]),
        ]
        for el in elements:
            anchor._p.addprevious(el)

    doc.save(out_path)


def lens_role_suffix(lens):
    if lens == "creative":
        return "World Design & Interactive Systems"
    if lens == "combined":
        return "Verification, Evals & World Design"
    return "Verification, Evaluation & Systems"


# Opening words of the existing PROOF OF WORK / SELECTED WORLDS bullet that already says what each
# featured card says, per base résumé. A role leads with those bullets (moved to the top) instead of
# repeating them as separate "Featured" bullets.
POW_HEADS = {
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
POW_HEADS["combined"] = POW_HEADS["engineer"]


def replace_para_text(p, text, bold=False):
    replaced = clone_para_with_runs(p, [(text, bold)])
    p._p.getparent().replace(p._p, replaced)
    return replaced


def build_role_docx(slug, role_dict, base_paths, out_path, target_lens=None):
    """Generate a tailored traditional-format .docx for a specific (role, lens) on top of the complete
    matching lens résumé (Engineer, Creative, or Engineer + Creative):

    * header title names the role (and lens suffix);
    * PROFESSIONAL SUMMARY keeps the existing summary and adds the role's own lead line (roles `why`);
    * ROLE ALIGNMENT & FEATURED PROOF is the requirement -> proof table from the role;
    * the role's featured items lead PROOF OF WORK: existing bullets are moved to the top in the
      role's order (no duplicate copy); items the base résumé has no bullet for are added at the top.
    """
    lens = target_lens or role_dict["lens"]
    base_path = base_paths[lens]
    doc = docx.Document(base_path)

    if role_dict.get("company"):
        extra = f" ({LENS_FILE_SUFFIX[lens]})" if lens != role_dict["lens"] else ""
        hdr_role = f"{role_dict['role']} — Tailored for {role_dict['company']}{extra}"
    else:
        hdr_role = f"{role_dict['role']} — {lens_role_suffix(lens)}"
    update_header_role(doc, hdr_role)
    update_qr_caption(doc)

    paras = list(doc.paragraphs)
    p_heading, p_summary, p_pow_heading, p_bullet = paras[0], paras[1], paras[2], paras[3]
    skills_tbl_el = doc.tables[1]._tbl

    # existing PROOF OF WORK bullets (contiguous "• " paragraphs after the heading)
    bullets = []
    for p in paras[3:]:
        if p.text.strip().startswith("•"):
            bullets.append(p)
        else:
            break
    bullet_tpl = copy.deepcopy(p_bullet._p)  # keeps spacing/indent for any bullet we have to add

    # 1. role-specific summary = existing summary + the role's lead line
    summary_text = p_summary.text.strip()
    if role_dict.get("why") and role_dict["why"] not in summary_text:
        summary_text = f"{summary_text} {role_dict['why']}"
    replace_para_text(p_summary, summary_text)

    # 2. order PROOF OF WORK: featured first (existing bullets moved, missing ones added), rest unchanged
    heads = POW_HEADS[lens]
    lead, used = [], set()
    for cid in role_dict["featured"]:
        head = heads.get(cid)
        match = next((b for b in bullets if head and b.text.strip()[1:].strip().startswith(head) and id(b) not in used), None)
        if match is not None:
            used.add(id(match))
            lead.append(match._p)
            continue
        c = CARDS.get(cid)
        if not c:
            continue
        desc = c.get("creative_line") if (lens == "creative" and c.get("creative_line")) else c["line"]
        href = c.get("href", "")
        link_txt = f" ({href.replace('https://', '')})" if href and href.startswith("http") else ""
        new_el = copy.deepcopy(bullet_tpl)
        tmp = docx.text.paragraph.Paragraph(new_el, p_bullet._parent)
        lead.append(clone_para_with_runs(tmp, [("• ", False), (f"{c['title']}.", True), (" " + desc + link_txt, False)]))
    rest = [b._p for b in bullets if id(b) not in used]
    anchor = bullets[-1]._p.getnext() if bullets else p_pow_heading._p.getnext()
    for b in bullets:
        b._p.getparent().remove(b._p)
    for el in lead + rest:
        anchor.addprevious(el)

    # 3. requirement -> proof table, right before PROOF OF WORK
    for el in (
        clone_para_with_runs(p_heading, [("ROLE ALIGNMENT & FEATURED PROOF", True)]),
        build_alignment_table_el(skills_tbl_el, role_dict["map"]),
    ):
        p_pow_heading._p.addprevious(el)

    # 4. curate SELECTED PROJECTS specifically for this role (10-13 grouped projects on Engineer / Combined)
    if lens != "creative":
        replace_projects_section(doc, role_project_spec(slug, role_dict))

    doc.save(out_path)


def batch_convert_docx_to_pdf(pairs):
    """Convert [(src_docx, out_dir), ...] to PDFs with LibreOffice.

    Converts directly without font rewriting to avoid corrupting glyphs.
    """
    if not pairs:
        return
    with tempfile.TemporaryDirectory() as tmp:
        staged = []
        for idx, (src_docx, out_dir) in enumerate(pairs):
            stem = os.path.splitext(os.path.basename(src_docx))[0]
            tmp_stem = f"doc_{idx:03d}"
            tmp_docx = os.path.join(tmp, tmp_stem + ".docx")
            shutil.copy2(src_docx, tmp_docx)
            staged.append((tmp_docx, tmp_stem, out_dir, stem))

        subprocess.run(
            ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", tmp] + [s[0] for s in staged],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _, tmp_stem, out_dir, stem in staged:
            produced = os.path.join(tmp, tmp_stem + ".pdf")
            if not os.path.exists(produced):
                raise RuntimeError(f"LibreOffice produced no PDF for {stem}")
            os.makedirs(out_dir, exist_ok=True)
            shutil.move(produced, os.path.join(out_dir, stem + ".pdf"))


def _is_head(text):
    """True when a paragraph is an ALL-CAPS section heading, matching render_resume_body's test."""
    return text.isupper() and len(text) < 80 and ("│" not in text) and ("•" not in text)


def _drop_element(el):
    """Remove an lxml element from its parent if attached."""
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)


def build_compressed_docx(lens, base_path, out_path):
    """Build the 1-2 page compressed variant of one lens resume.

    Kept verbatim from the base document (never re-typed): the professional
    summary, the top N PROOF OF WORK bullets, the skills table, the experience
    role-header lines, and the selected page-2 project entries. Everything that
    inflates the full resume past one page is removed outright rather than
    truncated, so no paragraph ends up half-built.
    """
    doc = docx.Document(base_path)

    bullet_prefixes = COMPRESSED_BULLET_PREFIXES[lens]
    keep_projects = COMPRESSED_PROJECTS[lens]
    keep_experience = COMPRESSED_EXPERIENCE[lens]
    drop_sections = COMPRESSED_DELETE_SECTIONS.get(lens, [])

    body = doc.element.body
    all_els = [p._p for p in doc.paragraphs]

    # --- locate the structural landmarks by heading text -------------------
    sum_head = pow_head = skills_head = None
    for p in doc.paragraphs:
        t = p.text.strip()
        if not _is_head(t):
            continue
        if t == "PROFESSIONAL SUMMARY":
            sum_head = p
        elif t == "PROOF OF WORK" or t.startswith("SELECTED WORLDS"):
            pow_head = p
        elif "TECHNICAL SKILLS" in t:
            skills_head = p

    if sum_head is None or pow_head is None or skills_head is None:
        raise RuntimeError(f"compressed[{lens}]: base document missing a required heading "
                           f"(summary={sum_head is not None}, pow={pow_head is not None}, skills={skills_head is not None})")

    # --- 1. trim PROOF OF WORK to the top N bullets -------------------------
    # Bullets are every "• " paragraph between the PROOF OF WORK heading and the
    # skills heading. That range is wider than one contiguous block on the
    # Combined resume, whose creative bullets sit under their own sub-heading.
    pow_idx = all_els.index(pow_head._p)
    skills_idx_all = all_els.index(skills_head._p)
    bullets = [
        p for p in doc.paragraphs
        if pow_idx < all_els.index(p._p) < skills_idx_all and p.text.strip().startswith("•")
    ]

    kept, seen_prefixes = [], set()
    for prefix in bullet_prefixes:
        for b in bullets:
            if b.text.strip()[1:].strip().startswith(prefix) and id(b) not in seen_prefixes:
                seen_prefixes.add(id(b))
                kept.append(b._p)
                break
    for b in bullets:
        if b._p not in kept:
            _drop_element(b._p)

    missing = [p for p in bullet_prefixes if p not in
               {b.text.strip()[1:].strip()[:len(p)] for b in bullets}]
    if missing:
        raise RuntimeError(f"compressed[{lens}]: could not match PROOF bullet(s): {missing}")

    # --- 2. drop every body paragraph after the skills heading --------------
    # The skills table is a table element, so it survives paragraph deletion.
    skills_idx = all_els.index(skills_head._p)
    for el in all_els[skills_idx + 1:]:
        _drop_element(el)

    # --- 3. re-add EXPERIENCE as one line per role -------------------------
    exp_paras = [p for p in docx.Document(base_path).paragraphs]
    exp_lines = []
    for p in exp_paras:
        t = p.text.strip()
        if any(t.startswith(role) for role in keep_experience):
            exp_lines.append(t)
    if not exp_lines:
        raise RuntimeError(f"compressed[{lens}]: matched no experience lines from {keep_experience}")

    exp_head_tpl = doc.paragraphs[0]          # PROFESSIONAL SUMMARY heading = heading style
    exp_txt_tpl = doc.paragraphs[1]           # summary paragraph = body text style
    for el in (
        clone_para_with_runs(docx.text.paragraph.Paragraph(exp_head_tpl._p, exp_head_tpl._parent),
                              [("EXPERIENCE", True)]),
    ):
        doc.tables[1]._tbl.addnext(el)  # after the skills table, not between it and its heading
    anchor = doc.tables[1]._tbl.getnext()
    for line in exp_lines:
        clone = docx.text.paragraph.Paragraph(copy.deepcopy(exp_txt_tpl._p), exp_txt_tpl._parent)
        el = clone_para_with_runs(clone, [(line, False)])
        anchor.addnext(el)
        anchor = el

    # --- 4. page 2: SELECTED PROOF OF WORK, top 5 projects ----------------
    src = docx.Document(base_path)
    proj_paras = []
    for p in src.paragraphs:
        raw = p.text.strip()
        if not raw or _is_head(raw) or "│" in raw:
            continue
        t = raw[1:].strip() if raw.startswith("•") else raw   # bullets count too (Creative entries are bullets)
        proj_paras.append((t, p))

    chosen = []
    for name in keep_projects:
        hit = next(((t, p) for (t, p) in proj_paras if t.startswith(name)), None)
        if hit is None:
            raise RuntimeError(f"compressed[{lens}]: project not found in base document: {name}")
        chosen.append(hit)

    if chosen:  # the Creative short version is page 1 only
        proj_head = docx.text.paragraph.Paragraph(copy.deepcopy(exp_head_tpl._p), exp_head_tpl._parent)
        body.append(clone_para_with_runs(proj_head, [("SELECTED PROOF OF WORK", True)]))

    for text, src_p in chosen:
        if text.startswith("•"):
            # Source is a bullet (Creative entries all are). Re-cast as a plain
            # paragraph so a mixed page-2 section never shows mixed indentation.
            plain = text[1:].strip()
            tpl = docx.text.paragraph.Paragraph(copy.deepcopy(exp_txt_tpl._p), exp_txt_tpl._parent)
            body.append(clone_para_with_runs(tpl, [(plain, False)]))
        else:
            body.append(copy.deepcopy(src_p._p))

    doc.save(out_path)
    return len(kept), len(chosen), len(exp_lines)


def main():
    telemetry_snapshot = load_telemetry_snapshot()
    pdf_jobs = []
    for name in ENGINEER_DOCS:
        path = os.path.join(ROOT, name + ".docx")
        if not os.path.exists(path):
            continue
        is_private = (name == "Alexander Sorrell Resume — All Repos")
        changed = update_engineer_docx(
            path,
            include_primary_projects=(name in PRIMARY_ACCOUNT_DOCS),
            scrub_no_talk=(not is_private),
            project_set_key=BASE_DOC_PROJECT_KEYS.get(name),
            telemetry_snapshot=None if is_private else telemetry_snapshot,
        )
        print(f"[docx ] {name}: {'updated' if changed else 'up to date'}")
        pdf_jobs.append((path, ROOT))

    public_docx = os.path.join(ROOT, "Alexander Sorrell Resume — Engineer.docx")
    creative_docx = os.path.join(ROOT, "Alexander Sorrell Resume — Creative.docx")
    combined_docx = os.path.join(ROOT, "Alexander Sorrell Resume — Engineer + Creative.docx")

    build_creative_docx(public_docx, creative_docx)
    print("[docx ] Alexander Sorrell Resume — Creative: generated")
    build_combined_docx(public_docx, combined_docx)
    print("[docx ] Alexander Sorrell Resume — Engineer + Creative: generated")
    pdf_jobs.append((creative_docx, ROOT))
    pdf_jobs.append((combined_docx, ROOT))

    # Generate all pre-built (role x lens) tailored resumes cleanly
    shutil.rmtree(ROLES_RESUMES_DIR, ignore_errors=True)
    os.makedirs(ROLES_RESUMES_DIR, exist_ok=True)
    base_paths = {
        "engineer": public_docx,
        "creative": creative_docx,
        "combined": combined_docx,
    }
    count = 0
    for slug, lens, stem in prebuilt_role_variants(ROLES):
        out_docx = os.path.join(ROLES_RESUMES_DIR, stem + ".docx")
        build_role_docx(slug, ROLES[slug], base_paths, out_docx, target_lens=lens)
        pdf_jobs.append((out_docx, ROLES_RESUMES_DIR))
        count += 1
    print(f"[docx ] Generated {count} tailored role×lens resumes in roles_resumes/")

    batch_convert_docx_to_pdf(pdf_jobs)
    print(f"[pdf  ] Batch-converted {len(pdf_jobs)} PDFs via LibreOffice")

    # --- compressed 1-2 page variants, one per lens ----------------------
    if os.environ.get("SKIP_COMPRESSED"):
        return
    comp_jobs = []
    for lens in ("engineer", "creative", "combined"):
        stem = COMPRESSED_DOC_STEMS[lens]
        out_docx = os.path.join(ROOT, stem + ".docx")
        n_bul, n_proj, n_exp = build_compressed_docx(lens, base_paths[lens], out_docx)
        comp_jobs.append((out_docx, ROOT))
        print(f"[docx ] compressed[{lens}]: {n_bul} proofs + {n_proj} projects + {n_exp} experience lines -> {stem}.docx")
    batch_convert_docx_to_pdf(comp_jobs)
    print(f"[pdf  ] Batch-converted {len(comp_jobs)} compressed PDFs via LibreOffice")
    for lens in ("engineer", "creative", "combined"):
        pages = pdf_pages(os.path.join(ROOT, COMPRESSED_DOC_STEMS[lens] + ".pdf"))
        target = 1 if lens == "creative" else 2
        flag = "OK " if pages <= target else "OVER"
        print(f"[check] compressed[{lens}] = {pages} page(s) (target <= {target})  {flag}")
        if pages > target:
            raise SystemExit(f"short {lens} resume runs to {pages} pages")


def pdf_pages(path):
    """Page count of a PDF, parsed straight from the page tree (no pdfinfo dependency)."""
    import re as _re

    data = open(path, "rb").read()
    counts = [int(n) for n in _re.findall(rb"/Type\s*/Pages[^>]*?/Count\s+(\d+)", data)]
    if not counts:
        counts = [int(n) for n in _re.findall(rb"/Count\s+(\d+)", data)]
    return max(counts) if counts else -1


if __name__ == "__main__":
    main()
