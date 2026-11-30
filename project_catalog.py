"""Selected project write-ups and per-role groupings.

Every sentence and number here is taken from the already-published resumes.
Do not add new claims or figures.
Never include no-talk projects or company entities (Bastion Fold, SignalCore).
"""

# name, 2-4 line description, metrics/link line
PROJECTS = {
    "touchstone": {
        "name": "touchstone (Private Repository, Not Public)",
        "body": (
            "Independent clean-room rebuild of the test flow I used when I repaired and tested "
            "NVIDIA HGX H100 servers, built on my own time after leaving SMS Infocomm. Kept private "
            "(not a public repo; walkthrough available on request). Replaying 10 real H100 boards "
            "through the rebuilt suite matched factory disposition 10/10 and caught two boards shipped "
            "as pass while carrying 8 row-remaps. The FPGA register check reproduces the vendor CSV "
            "byte-for-byte."
        ),
        "meta": (
            "Private repo (not public) · Python 18,877 · Shell 11,185 · HTML 669 · C 350 lines · "
            "140 commits · No NVIDIA proprietary manufacturing binaries"
        ),
    },
    "CLI-Fleet": {
        "name": "CLI-Fleet",
        "body": (
            "Launches multiple enforced Claude agent teams in parallel, with a hardware-aware wrapper "
            "over fleetcode (shared filesystem mailbox for cross-team coordination), cli-enforcement, "
            "and cli-wikia (an offline, pip-installable reference wiki for AI coding CLIs). Also shipped "
            "as CLI-Collective, one install for the whole stack. PyPI downloads: cli-enforcement 10.6k, "
            "cli-wikia 9.4k, cli-collective 7.6k, cli-fleet 7.2k."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/CLI-Fleet",
    },
    "starreckon": {
        "name": "starreckon",
        "body": (
            "Local-only audit engine for AI-coding sessions. The no-egress guarantee is enforced by the "
            "OS sandbox — the kernel refuses the socket — and the designed failure mode is INCONCLUSIVE, "
            "not PASS. 1,206 of 1,207 tests passing, zero dependencies, 3,354 npm downloads (npx starreckon). "
            "The token counter (starforge, 4,981 npm downloads) and an independently written counter by a "
            "different author — different language, no shared code — read the same 20,217 transcripts from "
            "5 computers and agree exactly on sessions, active days, hours, input and cache tokens, differing "
            "by 0.07% on output."
        ),
        "meta": (
            "JavaScript 50,537 · HTML 1,748 · Python 436 · Shell 218 lines · 228 commits on 29 days "
            "(2026-08-06 → 2026-10-30) · github.com/Alexander-Sorrell-IT/starreckon"
        ),
    },
    "verdict-bench": {
        "name": "verdict-bench",
        "body": (
            "Harness-vs-harness benchmark: the same model, tasks, and budget, graded in code with no model "
            "in the scoring path. On World 1 (Halvorsen Freight: 125 synthetic company files, 25 tasks, "
            "87 binary criteria) a custom agent harness with those checks scored 100% (25/25, 87/87) vs. "
            "72% for the stock ungated harness and 68% for stock Google Harness² (+32% paired, 95% CI "
            "+16% to +52%; checks were developed on a separate dev world and frozen before the run). Also "
            "covers Mercor APEX-Agents."
        ),
        "meta": "Python · github.com/Alexander-Sorrell-IT/verdict-bench",
    },
    "absence-ledger": {
        "name": "absence-ledger",
        "body": (
            "An RL environment task live on Labelbox Meridian: agents separate genuine historical ledger "
            "entries from forged ones using only the slots that survived a lossy write. I tested it through "
            "Claude 5.1; the platform then logged 86 rollouts (Aug–Oct 2026) across newer Claude, Gemini, "
            "Grok, Kimi, and GLM models started by others after my final commit, scored by a calibrated "
            "grader over private held-out data."
        ),
        "meta": "Live on Labelbox Meridian",
    },
    "hexbreaker": {
        "name": "hexbreaker",
        "body": (
            "Generates the exam, then sits it. Forge synthesizes DFIR cases from a seed (manifest plus a "
            "separate answer key, so the key never travels with the cases), including an adversarial mode. "
            "Court is a five-role adversarial agent with a pure-Python judge. F1 = 1.0 across five signed "
            "runs on NIST CFReDS. Under live prompt injection trying to poison the judge, F1 halved, planted "
            "false positives stayed at zero, and every degraded run abstained — it fails silent, not wrong. "
            "10,278 lines of Python, 175 tests passing."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/hexbreaker",
    },
    "doomcaller": {
        "name": "doomcaller",
        "body": (
            "An adversarial patient that phones a healthcare voice agent and holds a real conversation. A "
            "role guard keeps the caller in character, and the grade is produced by a check in code, not by "
            "another model. Caught 8 findings in 10 calls, with 0 false positives."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/doomcaller",
    },
    "groundwork": {
        "name": "groundwork",
        "body": (
            "MCP servers and the telemetry behind the download numbers on this résumé: sitemap-mcp and "
            "filelens-mcp give agents structured awareness of sites and files; verifier-mcp, "
            "sorrell-engine-mcp, and package-telemetry sit alongside them. 146 tests. npm downloads: "
            "package-telemetry 2.0k, sitemap-mcp 1.2k, filelens-mcp 1.2k, verifier-mcp 0.3k, "
            "sorrell-engine-mcp 0.2k."
        ),
        "meta": "146 tests · github.com/matrixbuilderops and the published npm packages above",
    },
    "models4me": {
        "name": "models4me",
        "body": (
            "One CLI that lists every model opencode can reach plus every model your own API keys unlock, "
            "and talks to either set. Includes Freebuff model/level reporting."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/models4me",
    },
    "on-the-record": {
        "name": "on-the-record",
        "body": (
            "Receipt runtime for AI agents: an agent files before it acts, with the action and its evidence "
            "written together. Won the T3 ADK Bounty Challenge, Launch Edition."
        ),
        "meta": (
            "JavaScript 2,536 · Rust 603 · HTML 51 · Python 44 lines · 6 tests passing · "
            "12 commits on 7 days · github.com/Alexander-Sorrell-IT/on-the-record"
        ),
    },
    "acme-refund-agent": {
        "name": "acme-refund-agent",
        "body": (
            "Provable transaction authorization: the payout function cannot receive a model's verdict; "
            "policy is re-derived server-side so nothing upstream can trick it into an unauthorized state. "
            "An 8-attack scripted red-team battery held 8/8 with zero violations, and the system emits "
            "tamper-evident audit receipts. Related work in terminal3-agent-mesh: an agent under "
            "hardware-enforced governance that cannot overspend, cannot see the payment secret, and has "
            "every action audited."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/acme-refund-agent",
    },
    "sentinel": {
        "name": "sentinel",
        "body": (
            "Grades somebody else's judge. Three layers: checks in code, UiPath's native LLM-as-judge left "
            "intact as the thing under test, and a hook-based pre-action interceptor as ground truth over "
            "both. Every scenario runs twice, guardrail off then on — the OFF→FAILED / ON→CERTIFIED "
            "pattern is the proof that the guardrail, not luck, changed the outcome."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/sentinel",
    },
    "transcript-truth": {
        "name": "transcript-truth",
        "body": (
            "14-language multi-model ASR consensus. Seven ASR witnesses vote, deduplicated by model family "
            "so a shared-lineage error cannot win a majority. Flags proposed by a model sit at weight zero "
            "and never enter the hard error score. The A–F grade is a few lines of arithmetic that prints "
            "its own execution trace. 20,796 lines of Python, 548 of 549 tests passing."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/transcript-truth",
    },
    "robotruth": {
        "name": "robotruth",
        "body": (
            "Receipts for AI-generated pull requests. Heuristics extract the model's claims, scanners read "
            "the diff, and a pure function grades A–F. Every divergence between what the model claimed and "
            "what the diff shows is cited at file:line. No model sits in the grading path."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/robotruth",
    },
    "invisible-seam": {
        "name": "invisible-seam",
        "body": (
            "Finds where a project's claims contradict its behavior. Binary conflict isolation — The iPhone "
            "Problem doctrine made executable."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/invisible-seam",
    },
    "agent-colosseum": {
        "name": "agent-colosseum",
        "body": (
            "Multi-model agent simulation platform: Nemotron hosts a box of AI agents, each backed by a "
            "different Crusoe model and rendered with a Perfect-Corp-generated character."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/agent-colosseum",
    },
    "ai-architect-proof-of-work": {
        "name": "ai-architect-proof-of-work",
        "body": (
            "Reproducible demos of my AI-security and evaluation tools. Every verdict is proven by "
            "execution: no model in any verdict path, no API keys, no network at runtime. 418 tests."
        ),
        "meta": (
            "Python 21,251 · TypeScript 6,252 · Solidity 2,693 · Shell 561 lines · 418 tests passing · "
            "14 commits on 5 days (2026-06-17 → 2026-10-31) · "
            "github.com/Alexander-Sorrell-IT/ai-architect-proof-of-work"
        ),
    },
    "glass-box-alpha": {
        "name": "glass-box-alpha",
        "body": (
            "Verifiable AI reasoning on-chain: a four-agent ensemble commits each decision's reasoning hash "
            "before the outcome resolves. 150 tests across three stacks (59 Foundry, 76 Python, 15 TypeScript); "
            "5 contracts deployed and source-verified on Mantle Sepolia."
        ),
        "meta": "github.com/Alexander-Sorrell-IT/glass-box-alpha",
    },
    "argus": {
        "name": "argus",
        "body": (
            "Splunk-native security triage for cross-chain DeFi. AI authors the detections; the triage "
            "verdict path makes zero AI calls, and only a real Foundry PASS on a mainnet fork may say "
            "CONFIRMED. Related hackathon layer in keeperhub: argus plus a deterministic on-chain execution "
            "layer."
        ),
        "meta": "Python, SPL · github.com/Alexander-Sorrell-IT/argus",
    },
}

# Section headings used on engineer résumés.
SEC_GPU = "GPU & HARDWARE"
SEC_AGENTS = "AGENT SYSTEMS & FLEETS"
SEC_EVALS = "EVALS & RED-TEAM"
SEC_TOOLS = "DEVELOPER TOOLS & MCP"
SEC_WORLDS = "WORLDS & INTERACTIVE SYSTEMS"
SEC_ARCH = "ARCHITECTURE & GUARDRAILS"

# also_shipped strings use only projects that still exist and are not given a full write-up
# on that version. Cut repos (workspace, token-ledger, truthfit, grantscribe, ghost-reviews,
# anvilcourt-devvit, me-html) are never named here.

DEFAULT_SECTIONS = [
    (SEC_GPU, ["touchstone"]),
    (SEC_AGENTS, ["CLI-Fleet", "models4me", "on-the-record", "acme-refund-agent"]),
    (SEC_EVALS, ["verdict-bench", "absence-ledger", "hexbreaker", "starreckon", "doomcaller"]),
    (SEC_TOOLS, ["groundwork", "sentinel"]),
]
DEFAULT_ALSO = (
    "Also shipped: transcript-truth, robotruth, invisible-seam, agent-colosseum, "
    "and ai-architect-proof-of-work (demo suite of the evaluation tools above)."
)

# slug -> (sections, also_shipped or "")
# Engineer role versions aim for ~10-14 full write-ups.
ROLE_SECTIONS = {
    "founding-engineer": (
        [
            (SEC_GPU, ["touchstone"]),
            (SEC_AGENTS, ["CLI-Fleet", "models4me", "on-the-record", "acme-refund-agent"]),
            (SEC_EVALS, ["verdict-bench", "starreckon", "hexbreaker", "absence-ledger"]),
            (SEC_TOOLS, ["groundwork", "sentinel", "doomcaller"]),
        ],
        "Also shipped: transcript-truth, robotruth, agent-colosseum, and ai-architect-proof-of-work "
        "(a demo suite of the evaluation tools above).",
    ),
    "agent-systems": (
        [
            (SEC_AGENTS, ["CLI-Fleet", "models4me", "on-the-record", "acme-refund-agent", "agent-colosseum"]),
            (SEC_EVALS, ["verdict-bench", "starreckon", "hexbreaker", "doomcaller", "sentinel"]),
            (SEC_TOOLS, ["groundwork"]),
            (SEC_GPU, ["touchstone"]),
        ],
        "Also shipped: absence-ledger, transcript-truth, robotruth.",
    ),
    "evals-red-team": (
        [
            (SEC_EVALS, [
                "absence-ledger", "verdict-bench", "hexbreaker", "doomcaller",
                "starreckon", "sentinel", "transcript-truth", "robotruth", "invisible-seam",
            ]),
            (SEC_GPU, ["touchstone"]),
            (SEC_AGENTS, ["acme-refund-agent"]),
            (SEC_TOOLS, ["groundwork"]),
        ],
        "Also shipped: CLI-Fleet, models4me, on-the-record.",
    ),
    "ai-engineer": (
        [
            (SEC_AGENTS, ["CLI-Fleet", "models4me", "on-the-record", "acme-refund-agent", "agent-colosseum"]),
            (SEC_EVALS, ["verdict-bench", "starreckon", "transcript-truth", "hexbreaker"]),
            (SEC_TOOLS, ["groundwork", "sentinel"]),
            (SEC_GPU, ["touchstone"]),
        ],
        "Also shipped: absence-ledger, doomcaller, robotruth.",
    ),
    "ai-architect": (
        [
            (SEC_ARCH, ["starreckon", "acme-refund-agent", "on-the-record", "ai-architect-proof-of-work"]),
            (SEC_EVALS, ["verdict-bench", "hexbreaker", "sentinel"]),
            (SEC_GPU, ["touchstone"]),
            (SEC_AGENTS, ["CLI-Fleet", "groundwork"]),
        ],
        "Also shipped: models4me, doomcaller, glass-box-alpha, argus.",
    ),
    "principal-engineer": (
        [
            (SEC_GPU, ["touchstone"]),
            (SEC_EVALS, ["starreckon", "verdict-bench", "hexbreaker", "transcript-truth", "absence-ledger"]),
            (SEC_AGENTS, ["CLI-Fleet", "on-the-record", "acme-refund-agent"]),
            (SEC_TOOLS, ["groundwork", "sentinel"]),
        ],
        "Also shipped: models4me, doomcaller, robotruth, ai-architect-proof-of-work.",
    ),
    "ai-safety": (
        [
            (SEC_ARCH, ["acme-refund-agent", "starreckon", "on-the-record"]),
            (SEC_EVALS, ["hexbreaker", "doomcaller", "sentinel", "verdict-bench", "robotruth", "invisible-seam"]),
            (SEC_GPU, ["touchstone"]),
            (SEC_AGENTS, ["CLI-Fleet"]),
        ],
        "Also shipped: absence-ledger, groundwork, transcript-truth.",
    ),
    "ml-platform-evals": (
        [
            (SEC_EVALS, [
                "verdict-bench", "absence-ledger", "hexbreaker", "sentinel",
                "doomcaller", "transcript-truth", "starreckon",
            ]),
            (SEC_GPU, ["touchstone"]),
            (SEC_AGENTS, ["CLI-Fleet", "acme-refund-agent"]),
            (SEC_TOOLS, ["groundwork"]),
        ],
        "Also shipped: models4me, on-the-record, robotruth.",
    ),
    "runway-evals": (
        [
            (SEC_EVALS, [
                "absence-ledger", "verdict-bench", "hexbreaker", "sentinel",
                "doomcaller", "transcript-truth", "starreckon",
            ]),
            (SEC_GPU, ["touchstone"]),
            (SEC_AGENTS, ["CLI-Fleet", "acme-refund-agent"]),
            (SEC_TOOLS, ["groundwork"]),
        ],
        "Also shipped: models4me, on-the-record, robotruth.",
    ),
    "openart": (
        [
            (SEC_AGENTS, ["CLI-Fleet", "models4me", "on-the-record", "acme-refund-agent", "agent-colosseum"]),
            (SEC_EVALS, ["verdict-bench", "absence-ledger", "starreckon", "hexbreaker"]),
            (SEC_TOOLS, ["groundwork"]),
            (SEC_GPU, ["touchstone"]),
        ],
        "Also shipped: doomcaller, sentinel, transcript-truth.",
    ),
    # World-facing roles: a short systems set, not the engineer catalog.
    "world-systems": (
        [
            (SEC_WORLDS, [
                "absence-ledger", "hexbreaker", "doomcaller", "agent-colosseum",
                "starreckon", "verdict-bench",
            ]),
        ],
        "Also builds the systems under the worlds: CLI-Fleet, Touchstone (private NVIDIA HGX test-flow rebuild), "
        "and on-the-record (T3 ADK Bounty Challenge, Launch Edition).",
    ),
    "philo-labs": (
        [
            (SEC_WORLDS, [
                "absence-ledger", "hexbreaker", "doomcaller", "agent-colosseum",
                "starreckon", "verdict-bench",
            ]),
        ],
        "Also builds the systems under the worlds: CLI-Fleet, Touchstone (private NVIDIA HGX test-flow rebuild), "
        "and on-the-record (T3 ADK Bounty Challenge, Launch Edition).",
    ),
}

# matrixbuilderops tab is a small account-specific view.
MATRIX_SECTIONS = [
    (SEC_TOOLS, ["groundwork"]),
]
MATRIX_ALSO = "This tab is the matrixbuilderops account only. The All Public tab has the selected work across both accounts."

PROJECTS_INTRO = (
    "Selected work, grouped by kind. Each entry says what it is, what I did, and a measurable result."
)

NEW_SUMMARY = (
    "I design, build, and ship systems end to end at high volume: 38 public repositories since May 2026 "
    "(170,650 lines, 3,342 named tests, 1,010 commits on 96 active days), 11 published packages, and "
    "109.4 billion tokens of audited agent usage across 14,264 sessions. I repaired and tested NVIDIA "
    "HGX H100 servers, and I build software the same way those servers were tested — the model can propose, "
    "but a check you can re-run owns the decision, with a receipt a stranger can re-check."
)

NEW_SMS_PARA = (
    "Repaired and tested NVIDIA HGX H100 servers (and HGX/DGX A100 systems): hands-on sort testing, "
    "golden-part swaps, full unit teardowns and rebuilds, isolating GPU-versus-baseboard faults and flashing "
    "re-timer and NVSwitch firmware. Ordered millions of dollars (USD) in replacement hardware parts weekly "
    "and trained incoming technicians. The same discipline — do not treat hardware as good until an independent "
    "test agrees — is what I build into evaluation software."
)

# Headings that start the page-6 appendix (everything from here to end, after Education, is removed).
APPENDIX_HEAD_STARTS = (
    "LIVE TERMINAL TELEMETRY",
    "ALEXANDER SORRELL — PACKAGE METRICS",
    "AVERAGES & SUMMARY",
    "PROGRAM DIRECTORY",
    "QR CODE TARGET ENGINE",
    "PUBLIC INDEPENDENT VERIFICATION",
    "ALEXANDER SORRELL — VERIFIED PACKAGE TELEMETRY",
)

APPENDIX_BODY_STARTS = (
    "Identity: Alexander Sorrell",
    "Source: Real-time Registry API",
)


def count_projects(sections):
    return sum(len(ids) for _, ids in sections)


def sections_for(slug=None, account="public"):
    if account == "matrixbuilderops":
        return MATRIX_SECTIONS, MATRIX_ALSO
    if slug and slug in ROLE_SECTIONS:
        return ROLE_SECTIONS[slug]
    return DEFAULT_SECTIONS, DEFAULT_ALSO


def _text(p):
    return (p.text or "").strip()


def _is_heading(text):
    t = text.strip()
    return bool(t) and t.isupper() and len(t) < 90 and "•" not in t and "│" not in t


def _find_para(doc, pred):
    for p in doc.paragraphs:
        if pred(_text(p)):
            return p
    return None


def _remove_el(el):
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)


def _iter_body_elements_after(start_el, stop_el=None):
    el = start_el.getnext()
    while el is not None and el is not stop_el:
        nxt = el.getnext()
        yield el
        el = nxt


def trim_appendix(doc):
    """Remove the telemetry / program-directory / QR-engine appendix after Education."""
    edu = _find_para(doc, lambda t: t.startswith("EDUCATION"))
    if edu is None:
        return False
    # Keep the education heading and the following degree line(s). Start cutting
    # at the first appendix marker after Education, or at a telemetry title.
    cut_from = None
    seen_edu = False
    for p in doc.paragraphs:
        t = _text(p)
        if p._p is edu._p:
            seen_edu = True
            continue
        if not seen_edu:
            continue
        if not t:
            continue
        if t.startswith(APPENDIX_HEAD_STARTS) or t.startswith(APPENDIX_BODY_STARTS):
            cut_from = p
            break
        # Skip real education content (the degree line). Cut leftover telemetry intro titles.
        if t.startswith("Alexander Sorrell — Verified Package"):
            cut_from = p
            break
    if cut_from is None:
        return False
    el = cut_from._p
    while el is not None:
        nxt = el.getnext()
        # do not remove sectPr
        tag = el.tag.split("}")[-1] if "}" in (el.tag or "") else el.tag
        if tag == "sectPr":
            break
        _remove_el(el)
        el = nxt
    return True


def apply_selected_projects(doc, clone_para_with_runs, sections, also_shipped, intro=PROJECTS_INTRO):
    """Replace the projects catalog with selected, grouped write-ups. No Code/Run lines."""
    # Templates
    heading_p = _find_para(doc, lambda t: t in ("PROFESSIONAL SUMMARY", "PROOF OF WORK") or t.startswith("PROJECTS"))
    if heading_p is None:
        heading_p = doc.paragraphs[0]
    normal_p = doc.paragraphs[1] if len(doc.paragraphs) > 1 else doc.paragraphs[0]
    bullet_p = _find_para(doc, lambda t: t.startswith("•")) or normal_p

    start = _find_para(
        doc,
        lambda t: t.startswith("PROJECTS") or t.startswith("SELECTED PROJECTS"),
    )
    stop = _find_para(
        doc,
        lambda t: t.startswith("SHIPPED TOOLING") or t.startswith("EDUCATION"),
    )
    if start is None or stop is None:
        return False

    # Delete everything from the old projects heading up to (not including) stop
    el = start._p
    while el is not None and el is not stop._p:
        nxt = el.getnext()
        _remove_el(el)
        el = nxt

    def add_before(el):
        stop._p.addprevious(el)

    def add_heading(text):
        add_before(clone_para_with_runs(heading_p, [(text, True)]))

    def add_para(text):
        add_before(clone_para_with_runs(normal_p, [(text, False)]))

    add_heading("SELECTED PROJECTS")
    add_para(intro)
    for sec_name, ids in sections:
        add_heading(sec_name)
        for pid in ids:
            proj = PROJECTS[pid]
            add_before(clone_para_with_runs(
                normal_p,
                [
                    (proj["name"], True, 7.5),
                    (" — " + proj["body"] + "\n", False, 7.5),
                    (proj["meta"], False, 6.5),
                ],
            ))
    if also_shipped:
        add_before(clone_para_with_runs(
            bullet_p,
            [("• ", False), (also_shipped, False)],
        ))
    return True


def drop_engineer_projects_keep_creative(doc, clone_para_with_runs, sections, also_shipped):
    """For combined world-systems: remove the engineer project catalog; keep creative sections.
    If a SELECTED/PROJECTS block exists, replace it with the short world-systems set.
    """
    return apply_selected_projects(doc, clone_para_with_runs, sections, also_shipped, intro=(
        "Selected systems that make the worlds run. The fiction and speeches are in the creative "
        "sections above. This is not a catalog of every repository."
    ))


def replace_summary(doc, clone_para_with_runs, new_text=NEW_SUMMARY):
    heading = _find_para(doc, lambda t: t == "PROFESSIONAL SUMMARY")
    if heading is None:
        return False
    nxt = heading._p.getnext()
    if nxt is None:
        return False
    # Find the paragraph object for nxt
    target = None
    for p in doc.paragraphs:
        if p._p is nxt:
            target = p
            break
    if target is None:
        return False
    t = _text(target)
    if t.startswith("I design, build, and ship systems end to end at high volume"):
        return False
    # Don't rewrite the creative summary.
    if "Systems-first world-builder" in t or "rule-bound worlds that people and AI agents" in t:
        return False
    replaced = clone_para_with_runs(target, [(new_text, False)])
    target._p.getparent().replace(target._p, replaced)
    return True


def replace_nvidia_experience(doc, clone_para_with_runs, new_text=NEW_SMS_PARA):
    target = None
    for p in doc.paragraphs:
        t = p.text or ""
        if "NVIDIA HGX" in t and ("H100" in t or "HGX/DGX" in t) and "technician" in t.lower():
            target = p
            break
        if "NVIDIA HGX" in t and "repaired and tested" not in t.lower() and (
            "sort testing" in t or "sort flow" in t or "Server Repair" not in t
        ) and "Private repo" not in t and "touchstone" not in t.lower() and "clean-room" not in t.lower():
            target = p
            break
    if target is None:
        return False
    if _text(target).startswith("Repaired and tested NVIDIA HGX H100 servers"):
        return False
    replaced = clone_para_with_runs(target, [(new_text, False)])
    target._p.getparent().replace(target._p, replaced)
    return True
