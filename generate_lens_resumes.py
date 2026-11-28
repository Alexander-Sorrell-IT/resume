#!/usr/bin/env python3
"""Update Engineer .docx files with Absence Ledger and generate matching traditional
Creative and Engineer + Creative .docx + .pdf resumes using the exact same Word template.

Idempotent: safe to re-run without duplicating bullets or sections.
"""

import copy
import os
import docx
from docx.oxml import OxmlElement

import build

ROOT = os.path.dirname(os.path.abspath(__file__))

ENGINEER_DOCS = [
    "Alexander Sorrell Resume — Public",
    "Alexander Sorrell Resume — Public (Alexander-Sorrell-IT)",
    "Alexander Sorrell Resume — Public (matrixbuilderops)",
    "Alexander Sorrell Resume — All Repos",  # local/gitignored; updated locally only
]

ABSENCE_BULLET_HEAD = "World-bound RL benchmark running across frontier models."
ABSENCE_BULLET_TAIL = (
    " Author of absence-ledger, an RL environment task live on Labelbox Meridian where agents "
    "separate genuine historical ledger entries from forged ones using only the slots that survived "
    "a lossy write. Tested through Claude 5.1; the platform then logged 86 rollouts (Aug–Oct 2026) "
    "across newer Claude, Gemini, Grok, Kimi, and GLM models started by others after my final commit, "
    "scored by a calibrated grader over private held-out data."
)

OLD_ALIGNERR_SENTENCE = "Authored paid ML-environment tasks for Alignerr's ML Envs pipeline."
NEW_ALIGNERR_SENTENCE = (
    "Authored ML-environment tasks for Alignerr's ML Envs pipeline, including absence-ledger on "
    "Labelbox Meridian (86 rollouts across Claude, Gemini, Grok, Kimi, and GLM models, graded by "
    "a calibrated scorer over private held-out data)."
)


def clone_para_with_runs(template_p, runs_spec):
    """Deep-copy template_p's XML (keeping exact paragraph spacing/borders/indent)
    and replace its runs with runs_spec = [(text, bold), ...] inheriting run formatting."""
    new_el = copy.deepcopy(template_p._p)
    # Grab first run's rPr as typography template
    template_rPr = None
    for child in list(new_el):
        if child.tag.endswith("}r"):
            rPr = child.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}rPr")
            if rPr is not None and template_rPr is None:
                template_rPr = copy.deepcopy(rPr)
            new_el.remove(child)

    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    for text, bold in runs_spec:
        r = OxmlElement("w:r")
        if template_rPr is not None:
            rPr = copy.deepcopy(template_rPr)
        else:
            rPr = OxmlElement("w:rPr")
        # Remove existing bold/italic overrides then set desired bold
        for tag in ("b", "bCs"):
            existing = rPr.find(f"{ns}{tag}")
            if existing is not None:
                rPr.remove(existing)
        if bold:
            rPr.append(OxmlElement("w:b"))
        r.append(rPr)
        t = OxmlElement("w:t")
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = text
        r.append(t)
        new_el.append(r)
    return new_el


def set_cell_text_preserve(cell, new_text):
    """Replace text inside a table cell while preserving its first paragraph/run style."""
    if not cell.paragraphs:
        cell.text = new_text
        return
    p0 = cell.paragraphs[0]
    bold = bool(p0.runs and p0.runs[0].bold)
    for extra in list(cell.paragraphs)[1:]:
        extra._p.getparent().remove(extra._p)
    replaced = clone_para_with_runs(p0, [(new_text, bold)])
    p0._p.getparent().replace(p0._p, replaced)


def update_header_role(doc, new_role):
    """Replace the role line in Table 0 (header left cell) while keeping its exact run style."""
    cell = doc.tables[0].rows[0].cells[0]
    for p in cell.paragraphs:
        if "AI Principal" in p.text or "Creative Technologist" in p.text:
            for r in p.runs:
                if "AI Principal" in r.text or "Creative Technologist" in r.text:
                    r.text = new_role
                    return
            # Fallback if split across runs
            replaced = clone_para_with_runs(p, [(new_role, True)])
            p._p.getparent().replace(p._p, replaced)
            return


QR_PURPOSE_LINE = "Scan: audited AI-work & token card (109.4B tokens)"


def update_qr_caption(doc):
    """Add a plain-English label under the header QR code explaining what scanning it opens."""
    cell = doc.tables[0].rows[0].cells[1]
    if any(QR_PURPOSE_LINE in p.text for p in cell.paragraphs):
        return False
    for p in cell.paragraphs:
        if "VERIFIED AUDIT" in p.text:
            base_run = p.runs[0] if p.runs else None
            nl = p.add_run("\n" + QR_PURPOSE_LINE)
            nl.bold = False
            if base_run is not None:
                nl.font.name = base_run.font.name
                nl.font.size = docx.shared.Pt(5.0)
                if base_run.font.color and base_run.font.color.rgb:
                    nl.font.color.rgb = base_run.font.color.rgb
            return True
    return False


def update_engineer_docx(path):
    """Add Absence Ledger to Proof of Work and Alignerr experience line, plus QR label (idempotent)."""
    doc = docx.Document(path)
    changed = update_qr_caption(doc)

    # 1. Proof of Work bullet (insert right after 'PROOF OF WORK' heading if not present)
    has_absence_bullet = any("absence-ledger" in p.text.lower() and p.text.strip().startswith("•") for p in doc.paragraphs)
    if not has_absence_bullet:
        pow_idx = next((i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "PROOF OF WORK"), None)
        if pow_idx is not None and pow_idx + 1 < len(doc.paragraphs):
            first_bullet = doc.paragraphs[pow_idx + 1]
            new_bullet = clone_para_with_runs(
                first_bullet,
                [("• ", False), (ABSENCE_BULLET_HEAD, True), (ABSENCE_BULLET_TAIL, False)],
            )
            first_bullet._p.addprevious(new_bullet)
            changed = True

    # 2. Experience entry: expand Alignerr line
    for p in doc.paragraphs:
        if OLD_ALIGNERR_SENTENCE in p.text:
            for r in p.runs:
                if OLD_ALIGNERR_SENTENCE in r.text:
                    r.text = r.text.replace(OLD_ALIGNERR_SENTENCE, NEW_ALIGNERR_SENTENCE)
                    changed = True
                    break
            else:
                new_text = p.text.replace(OLD_ALIGNERR_SENTENCE, NEW_ALIGNERR_SENTENCE)
                replaced = clone_para_with_runs(p, [(new_text, False)])
                p._p.getparent().replace(p._p, replaced)
                changed = True

    if changed:
        doc.save(path)
    return changed


def build_creative_docx(template_path, out_path):
    """Generate traditional-format Alexander Sorrell Resume — Creative.docx."""
    doc = docx.Document(template_path)
    body = doc.element.body

    # Snapshot template paragraphs BEFORE stripping body
    p_heading = copy.deepcopy(doc.paragraphs[0])   # PROFESSIONAL SUMMARY
    p_normal = copy.deepcopy(doc.paragraphs[1])    # normal body paragraph
    p_bullet = copy.deepcopy(doc.paragraphs[3])    # PROOF OF WORK bullet
    p_exp_hdr = copy.deepcopy(doc.paragraphs[11])  # Role — Company · Dates
    skills_tbl_el = copy.deepcopy(doc.tables[1]._tbl)

    update_header_role(doc, "Creative Technologist & World-Builder")

    # Remove everything after header table (body[0]), preserving sectPr at end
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
        append_el(clone_para_with_runs(p_heading, [(text, True)]))

    def add_para(text):
        append_el(clone_para_with_runs(p_normal, [(text, False)]))

    def add_bullet(head, tail):
        append_el(clone_para_with_runs(p_bullet, [("• ", False), (head, True), (" " + tail, False)]))

    def add_exp(role_bold, rest):
        append_el(clone_para_with_runs(p_exp_hdr, [(role_bold, True), (rest, False)]))

    add_heading("PROFESSIONAL SUMMARY")
    add_para(
        "I design the whole system first, then build every piece to fit it. I design worlds with rules "
        "that agents and people reason inside — from Absence Ledger (an RL environment live on Labelbox "
        "Meridian) to Bastion Fold and Universe 01: The City, a four-story fiction universe with shared physics."
    )

    add_heading("SELECTED WORLDS & PROOF OF WORK")
    add_bullet(
        "Absence Ledger (Labelbox Meridian).",
        "An agent-eval world with rules that agents must reason inside: they separate genuine historical "
        "entries from forged ones using only the slot masks that survive a lossy write, scored by the "
        "environment itself. Tested through Claude 5.1; the platform then logged 86 rollouts (Aug–Oct 2026) "
        "across newer Claude, Gemini, Grok, Kimi, and GLM models started by others after my final commit."
    )
    add_bullet(
        "Bastion Fold.",
        "A living model of the whole Earth, explored across past, present, and probable futures. "
        "Framed as interactive experience and product design (status: pre-launch, waitlist open)."
    )
    add_bullet(
        "Universe 01 — The City.",
        "A shared fiction universe with written rules across four connected stories (The Gift of Death, "
        "Ink, Another Path to the City, You've Heard of the City) covering afterlife rules, per-user curses, "
        "a book that traps its reader, and a living city run on contracts, plus a crossover outline tying "
        "all four threads together."
    )
    add_bullet(
        "starreckon audit card.",
        "109.4B tokens of agent usage tracked by a local audit instrument I built — proof of working volume "
        "and of building my own instruments (github.com/Alexander-Sorrell-IT/starreckon)."
    )

    add_heading("CREATIVE & TECHNICAL SKILLS")
    # Repopulate the 4-row cloned skills table cleanly
    append_el(skills_tbl_el)
    creative_skills = [
        ("World & Environment Design",
         "Rule-bound agent environments (Absence Ledger on Labelbox Meridian), shared-physics fiction universes "
         "(Universe 01: The City), interactive world modeling (Bastion Fold)"),
        ("Evaluation & Interactive Systems",
         "Deterministic grading harnesses, multi-agent orchestration, adversarial red-teaming, "
         "OS-enforced local tooling, MCP servers"),
        ("Written & Dramatic Work",
         "Original connected fiction (The Gift of Death, Ink, Another Path to the City, You've Heard of the City), "
         "dramatic speeches (Fish Speech, We Were Wrong, The 2004 Tsunami, The Lost Colony)"),
        ("Shipped Languages",
         "Python, JavaScript, TypeScript, Shell, HTML, Solidity, Rust"),
    ]
    tbl = doc.tables[1]
    for row, (cat, val) in zip(tbl.rows, creative_skills):
        set_cell_text_preserve(row.cells[0], cat)
        set_cell_text_preserve(row.cells[1], val)

    add_heading("PROFESSIONAL EXPERIENCE")
    add_exp("Founder & Principal Systems Designer", " — SignalCore Inc (DE) & Bastion Fold LLC (NM) · Remote · 2025 – Present")
    add_para(
        "End-to-end systems design across AI evaluation worlds, interactive tooling, and verification "
        "infrastructure. Shipped 38 public repositories and 11 packages across both GitHub accounts "
        "(170,650 lines, 3,342 named tests); won the T3 ADK Bounty Challenge Launch Edition with On the Record."
    )
    add_exp("Frontier-Model Evaluation & Environment Authoring", " — Handshake AI (Project Vox), Mercor (Les Artistes) & Alignerr · Remote · 2026 contracts")
    add_para(
        "Authored frontier-model evaluation environments, adversarial prompts, and reference reasoning tasks — "
        "including absence-ledger on Labelbox Meridian, a rule-bound RL environment where the scoring emerges "
        "directly from the surviving state of the world (86 rollouts across Claude, Gemini, Grok, Kimi, and GLM)."
    )
    add_exp("Server Repair Technician L1 → L2", " — OnTrack Staffing, then SMS Infocomm · Jan 2024 – Apr 2025")
    add_para(
        "Hardware bring-up and fault isolation on NVIDIA HGX/DGX A100 and H100 AI-compute systems. "
        "A factory production line is a designed system with strict invariants, and I diagnosed where reality "
        "diverged from the specification."
    )
    add_exp("Junior Claims Evaluator", " — Claimplus · Apr 2021 – Jan 2024")
    add_para(
        "Structured property-insurance claims evaluation workflows and deterministic policy checks."
    )

    add_heading("WRITTEN WORK (READABLE ON SITE)")
    add_bullet(
        "Universe 01 — The City (4 connected stories).",
        "01 The Gift of Death (2,446 words) · 02 Ink (3,631 words) · 03 Another Path to the City (925 words) · "
        "04 You've Heard of the City (2,989 words) — readable directly in the Stories & Speeches tab on the site."
    )
    add_bullet(
        "Selected dramatic speeches.",
        "Fish Speech (1,225 words) · We Were Wrong — The Permafrost (651 words) · "
        "The 2004 Tsunami — God's Eraser (408 words) · The Lost Colony (4,621 words) — readable directly on the site."
    )

    doc.save(out_path)


def build_combined_docx(engineer_public_path, out_path):
    """Generate traditional-format Alexander Sorrell Resume — Engineer + Creative.docx.
    Contains the full Engineer Public resume plus Creative World-Building & Written Work."""
    doc = docx.Document(engineer_public_path)
    update_header_role(
        doc,
        "AI Principal / Systems Architect & Creative Technologist — Verification, Evals & World Design",
    )

    # Expand Professional Summary to bridge both lenses
    for p in doc.paragraphs:
        if p.text.startswith("Models propose."):
            extra = (
                " I design the whole system first, then build every piece to fit it: from deterministic "
                "verification harnesses and RL environments to shared-physics worlds and interactive experiences."
            )
            if "I design the whole system first" not in p.text:
                replaced = clone_para_with_runs(p, [(p.text + extra, False)])
                p._p.getparent().replace(p._p, replaced)
            break

    # Insert CREATIVE WORLDS & WRITTEN WORK right before BY THE NUMBERS
    p_heading = doc.paragraphs[0]
    p_bullet = doc.paragraphs[3]
    anchor = next((p for p in doc.paragraphs if p.text.strip().startswith("BY THE NUMBERS")), None)
    if anchor is not None:
        elements = [
            clone_para_with_runs(p_heading, [("CREATIVE WORLDS & WRITTEN WORK", True)]),
            clone_para_with_runs(p_bullet, [
                ("• ", False),
                ("Bastion Fold.", True),
                (" A living model of the whole Earth, explored across past, present, and probable futures "
                 "(interactive product and world design; status: pre-launch, waitlist open).", False),
            ]),
            clone_para_with_runs(p_bullet, [
                ("• ", False),
                ("Universe 01 — The City (4 connected stories).", True),
                (" Shared fiction universe with written physics across The Gift of Death, Ink, Another Path "
                 "to the City, and You've Heard of the City, plus a crossover outline — readable on the site.", False),
            ]),
            clone_para_with_runs(p_bullet, [
                ("• ", False),
                ("Selected dramatic speeches.", True),
                (" Fish Speech, We Were Wrong (The Permafrost), The 2004 Tsunami (God's Eraser), and "
                 "The Lost Colony — readable directly in the Stories & Speeches tab on the site.", False),
            ]),
        ]
        for el in elements:
            anchor._p.addprevious(el)

    doc.save(out_path)


def main():
    updated_all = []
    for name in ENGINEER_DOCS:
        path = os.path.join(ROOT, name + ".docx")
        if not os.path.exists(path):
            continue
        changed = update_engineer_docx(path)
        print(f"[docx ] {name}: {'updated with Absence Ledger' if changed else 'already up to date'}")
        updated_all.append(name)

    public_docx = os.path.join(ROOT, "Alexander Sorrell Resume — Public.docx")
    creative_name = "Alexander Sorrell Resume — Creative"
    combined_name = "Alexander Sorrell Resume — Engineer + Creative"

    build_creative_docx(public_docx, os.path.join(ROOT, creative_name + ".docx"))
    print(f"[docx ] {creative_name}: generated")
    build_combined_docx(public_docx, os.path.join(ROOT, combined_name + ".docx"))
    print(f"[docx ] {combined_name}: generated")

    for name in updated_all + [creative_name, combined_name]:
        src = os.path.join(ROOT, name + ".docx")
        build.convert_docx_to_pdf(src, ROOT)
        print(f"[pdf  ] {name}.pdf regenerated")


if __name__ == "__main__":
    main()
