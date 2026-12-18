"""Compressed (1-2 page) resume configuration.

A compressed resume is NOT a CSS trick over the full 5-page document. It is a
separate authored artifact built on top of the matching lens resume:

  Page 1  professional summary
          PROOF OF WORK -- top 3 bullets only
          skills table (kept whole: recruiters scan it)
          EXPERIENCE (role, org, dates only -- one line each)
  Page 2  SELECTED PROOF OF WORK -- top 5 projects, kept at full factual detail

Everything else is deleted: BY THE NUMBERS, the package-telemetry tables, the
QR verification appendix, and the remaining 20+ project entries. Those are what
turn the full resume into five pages, and none of them can be re-ordered into
one.

Bullet and project entries are matched by leading text so the wording is reused
verbatim from the base document rather than re-typed (and therefore drift-proof).
"""

# Which PROOF OF WORK bullets survive, by leading text of the bullet.
# The list length is the page-1 proof count: 3 engineering on Engineer/Creative,
# 3 engineering + 2 creative on Combined.
COMPRESSED_BULLET_PREFIXES = {
    "engineer": [
        "Adversarial red-teaming & hardening of a live frontier-model RL benchmark",
        "Harness-vs-harness agent benchmark, graded in code",
        "Calibrated abstention under attack",
    ],
    "creative": [
        "Universe 01 — The City & The God Story",
        "Dramatic Speeches & Voice Monologues",
        "Absence Ledger (Labelbox Meridian). The Forgetting Ledger",
    ],
    "combined": [
        "Adversarial red-teaming & hardening of a live frontier-model RL benchmark",
        "Harness-vs-harness agent benchmark, graded in code",
        "Calibrated abstention under attack",
        "Universe 01 — The City & World Bible",
        "Dramatic Speeches & Voice Monologues (6,871 words)",
    ],
}

# Top projects for page 2, matched by the project's leading name.
# Deliberately DISJOINT from COMPRESSED_BULLET_PREFIXES: page 1 carries the
# headline claim for a system, page 2 carries the evidence for the next five.
# Overlapping them would print the same headline twice across two pages.
COMPRESSED_PROJECTS = {
    "engineer": [
        "starreckon",
        "touchstone (Private Repository",
        "transcript-truth",
        "acme-refund-agent",
        "ai-architect-proof-of-work",
    ],
    "creative": [
        "00 · The God Story — Origin Synthesis",
        "01 · The Gift of Death",
        "02 · Ink",
        "03 · Another Path to the City",
        "04 · You've Heard of the City",
    ],
    "combined": [
        "starreckon",
        "touchstone (Private Repository",
        "transcript-truth",
        "acme-refund-agent",
        "Interactive Character & Multi-Agent Systems",
    ],
}

# Experience entries kept as one line each (role title paragraph only, body dropped).
# Matched by the em-dash-role header format used across all three base resumes.
COMPRESSED_EXPERIENCE = {
    "engineer": [
        "Principal AI Systems Architect & Independent Researcher",
        "Frontier-Model Red Team & Evaluation",
        "Server Repair Technician L1 → L2",
        "Junior Claims Evaluator",
    ],
    "creative": [
        "Independent World-Builder & Systems Designer",
        "Frontier-Model Evaluation & Environment Authoring",
    ],
    "combined": [
        "Principal AI Systems Architect & Independent Researcher",
        "Frontier-Model Red Team & Evaluation",
        "Server Repair Technician L1 → L2",
        "Junior Claims Evaluator",
    ],
}

# Section headings whose entire block is deleted from the compressed build.
# Matched against the start of an uppercase paragraph.
COMPRESSED_DELETE_SECTIONS = {
    "engineer": [
        "BY THE NUMBERS",
        "SHIPPED TOOLING & VERIFIED DOWNLOADS",
        "ALEXANDER SORRELL — PACKAGE METRICS & TELEMETRY",
        "QR CODE TARGET ENGINE",
        "PUBLIC INDEPENDENT VERIFICATION ENDPOINTS",
    ],
    "creative": [
        "UNIVERSE 01: THE CITY — ORIGINAL FICTION & WORLD BIBLE",
        "DRAMATIC SPEECHES & VOICE MONOLOGUES (READABLE ON SITE)",
    ],
    "combined": [
        "BY THE NUMBERS",
        "SHIPPED TOOLING & VERIFIED DOWNLOADS",
        "ALEXANDER SORRELL — PACKAGE METRICS & TELEMETRY",
        "QR CODE TARGET ENGINE",
        "PUBLIC INDEPENDENT VERIFICATION ENDPOINTS",
        "SELECTED WORLDS",
    ],
}

# Canonical output stems (no extension).
COMPRESSED_DOC_STEMS = {
    "engineer": "Alexander Sorrell Resume — Engineer (Compressed)",
    "creative": "Alexander Sorrell Resume — Creative (Compressed)",
    "combined": "Alexander Sorrell Resume — Engineer + Creative (Compressed)",
}

# One-line stats shown on the site's Compressed toggle and download buttons.
# Verified against the generated PDFs, not assumed.
COMPRESSED_STATS = {
    "engineer": "2 Pages · 3 Proofs · 5 Projects",
    "creative": "2 Pages · 3 Proofs · 5 Projects",
    "combined": "2 Pages · 5 Proofs · 5 Projects",
}
