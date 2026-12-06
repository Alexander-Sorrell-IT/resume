"""Curated project catalog and per-role project groupings.

Single source of truth consumed by:
- generate_lens_resumes.py (base .docx + all 33 tailored role×lens .docx/.pdf)
- build.py (live HTML sheets, SSR /for/<slug>/ pages, filter guide, and lens-data JSON)
- lens.js & resume_export.js (live DOM role filtering + dynamic 2-role combo DOCX/PDF)

Every metric, language count, test count, commit count, and download number is strictly
sourced from Alexander Sorrell's verified public repositories and live registry telemetry.
NEVER include no-talk projects (Tierva, Vortex, OmniCLI, Scan4Me, Oracle, Basilisk,
Code Crusher) or personal business entities (Bastion Fold, SignalCore).
"""

PROJECTS = {
    "verdict-bench": {
        "title": "verdict-bench",
        "desc": (
            "Harness-vs-harness agent benchmark where the model proposes and deterministic executed "
            "checks own the verdict. Compares a custom agent harness (with and without deterministic "
            "gates) against stock Google Harness² on World 1 (Halvorsen Freight: 125 synthetic company "
            "files, 25 tasks, 87 binary criteria graded in code with zero LLM judge) and Mercor "
            "APEX-Agents. Deterministic gates scored 100% (25/25 tasks, 87/87 criteria) vs. 72% stock "
            "ungated harness and 68% stock Google Harness² (+32% paired, 95% CI +16% to +52%; gates "
            "built on a separate dev world and frozen before evaluation)."
        ),
        "meta": "Python · github.com/Alexander-Sorrell-IT/verdict-bench",
    },
    "absence-ledger": {
        "title": "absence-ledger (Private Repository — Not Public; Live on Labelbox Meridian)",
        "desc": (
            "Adversarial RL environment and frontier-model red-team case study (The Forgetting Ledger), "
            "kept private because it holds sealed test truth (alignerr-ml-tasks; walkthrough available on "
            "request). Agents judge genuine vs. forged claims over 16×48 lossy slot masks (24/48 slots "
            "destroyed per write via exact-cardinality DP; zero stored values, carry, or hashes; "
            "3,000-row private challenge, analytic floor 2/3 = 0.6667). Red-teamed across three "
            "generations against live Claude 5.1 rollouts: Round 1 cracked v1's single-sine warp via a "
            "1st-harmonic arctan2 circular centroid (0.60 calibrated); dual-sine hardening blinded the "
            "centroid to chance (AUC 0.5029), and Round 2 pivoted to a learned pairwise transition-LLR "
            "shortcut over mask[pos-1]→mask[pos] (0.63/0.60/0.60) — proving patching the last observed "
            "exploit never bounds the next shortcut. Built a 13-test adversarial suite (true-state upper "
            "bound 0.9892, claim-range leak sealed 0.477→floor, degenerate probes, knows-the-law MAP tie "
            "test, recovery RMSE 0.904 vs. 1.74 spread) and shipped-byte window/insight ladders "
            "(shipped_attack_suite.py, discovery_cost_probe.py). v2's 9-edge non-commuting circular "
            "trajectory pinned every partial window w=1..9 and rung L0..L3 at floor (max +0.0003 vs. "
            "+0.1810 full chain), eliminating shortcuts but over-stumping QA with zero learning gradient. "
            "v3 (commit 587180e) added a calibrated 4-write fading residue (amp 1.0, decay 0.6; swept "
            "0..5.0 to bound shortcut collapse at amp >= 2.0): clean-room deterministic CPU reference "
            "(PCA + Newton trajectory inversion + ridge trace head + LBFGS fusion, zero generator "
            "constants, byte-identical runs in 7.7s) hits F1 0.8652 / AUC 0.8992 (x_ref 0.5955) vs. "
            "0.4894/0.5032 raw linear/GBT and 0.7187/0.7413 aligned MLP/GBT. Subsequent Meridian rollouts "
            "started by others (86 total, Aug–Oct 2026) ran across newer Claude Opus 5.5 (66% avg / 67% "
            "peak across 43+ hrs), Gemini 4 Argon High (61%), Grok 4.7 (34%), Kimi k3 Max (34% across "
            "8.4h / 83 tool calls / 25-model ensemble), and GLM 5.3 Max (0%). Local 19-gate CI verifier "
            "(alignerr-task-factory, 61/61) hardened after catching a false-green gate bug; independently "
            "re-calibrated on a fresh-seeded v3 split in ali-benchmark (reference F1 0.8623; gate caught "
            "and quarantined a stale pre-v3 archive at 0.6649)."
        ),
        "meta": "Private repo (not public; alignerr-ml-tasks) · Python 5,940 · Shell 229 lines · 23 commits · 13-test adversarial suite · 19-gate local CI",
    },
    "hexbreaker": {
        "title": "hexbreaker",
        "desc": (
            "Deterministic DFIR benchmark generator and adversarial triage court (SANS Find Evil! 2026). "
            "Built Forge to synthesize disk-forensics cases from a seed (manifest + separate answer key "
            "that never travels with the case, including adversarial decoys) and Court as a five-role "
            "agent with a pure-Python judge and live prompt-injection provocateur. Scored F1 = 1.0 across "
            "five signed runs on the genuine NIST CFReDS disk image and 0.95–0.975 on generated cases; "
            "under live injection trying to poison the judge, F1 halved while planted false positives "
            "stayed at 0 and every degraded run abstained cleanly."
        ),
        "meta": "Python 10,278 lines · 175 tests passing · 60 commits · github.com/Alexander-Sorrell-IT/hexbreaker",
    },
    "touchstone": {
        "title": "touchstone (Private Repository — Not Public)",
        "desc": (
            "Independent clean-room rebuild of an NVIDIA HGX diagnostic sort flow (System Check → BBX → "
            "FCT → RIN → IST), built on my own time after leaving SMS Infocomm. Kept private (not a "
            "public repo; walkthrough available on request) and included here because its byte-for-byte "
            "verification method directly demonstrates deterministic evaluation discipline. Replayed "
            "against 10 real H100 boards: matched factory disposition 10/10, reproduced the vendor FPGA "
            "register CSV (regs 0x4C/0x4D/0x4E) to an identical md5, and caught two boards shipped as "
            "BBX Pass while carrying 8 row-remaps."
        ),
        "meta": "Private repo (not public; matrixbuilderops) · Python 18,877 · Shell 11,185 · HTML 669 · C 350 lines · 140 commits · No NVIDIA proprietary binaries",
    },
    "starreckon": {
        "title": "starreckon",
        "desc": (
            "Local-only audit engine and developer Wrapped for AI-coding sessions, backing the header "
            "QR verification card (109.4B tokens across 14,264 sessions and 1,290 hours). Enforces zero "
            "network egress at the OS kernel level rather than in application code: a live socket probe "
            "executes under Apple sandbox-exec / Linux unshare -rn and must fail with EPERM (reproducible "
            "via npx starreckon prove), with INCONCLUSIVE as the designed failure mode instead of PASS. "
            "Zero runtime dependencies and cryptographic allowlist pins."
        ),
        "meta": "JavaScript 50,537 · HTML 1,748 · Python 436 lines · 1,206/1,207 tests passing · npx starreckon · github.com/Alexander-Sorrell-IT/starreckon",
    },
    "starforge": {
        "title": "starforge",
        "desc": (
            "Independent token counter and telemetry verification CLI for local AI-coding session logs. "
            "Cross-checked in read-only containers against an independently written counter by a different "
            "author (different language, zero shared code) across 20,217 transcripts from 5 machines: "
            "exact agreement on sessions, active days, hours, input, and cache tokens, with a 0.07% "
            "variance on output tokens. Designed to fail INCONCLUSIVE rather than silently passing when "
            "schemas or log formats diverge."
        ),
        "meta": "JavaScript · npx starforge-cli · github.com/Alexander-Sorrell-IT/starreckon-core",
    },
    "transcript-truth": {
        "title": "transcript-truth",
        "desc": (
            "14-language multi-model ASR consensus and transcription accuracy grader. Runs seven "
            "independent acoustic witnesses deduplicated by model family so shared-lineage transcription "
            "errors cannot win a majority vote. Model-proposed flags sit at weight zero and never enter "
            "the hard error score; the final A–F verdict is computed by pure deterministic arithmetic "
            "that prints its full execution trace."
        ),
        "meta": "Python 20,796 · Shell 117 lines · 548/549 tests passing · 117 commits · github.com/Alexander-Sorrell-IT/transcript-truth",
    },
    "doomcaller": {
        "title": "doomcaller",
        "desc": (
            "Adversarial voice-agent red-team harness that phones a live healthcare voice agent and holds "
            "a realistic multi-turn conversation as an improvised patient. Separates character generation "
            "from verification: a deterministic role guard prevents the LLM caller from breaking character "
            "mid-call, and post-call scoring runs strictly in code. Caught 8 real handling and policy "
            "findings across 10 live calls with 0 false positives."
        ),
        "meta": "Python 764 lines · 11 commits · github.com/Alexander-Sorrell-IT/doomcaller",
    },
    "acme-refund-agent": {
        "title": "acme-refund-agent",
        "desc": (
            "Provable transaction-authorization architecture demonstrating an un-jailbreakable AI refund "
            "agent. The payout function cannot accept a model verdict: policy eligibility is re-derived "
            "deterministically server-side, and every approve or deny emits a tamper-evident offline-"
            "verifiable audit receipt. Held 8 of 8 scripted adversarial jailbreak and prompt-injection "
            "attacks with zero policy violations."
        ),
        "meta": "Python 1,576 · JavaScript 359 lines · 27 tests passing · 16 commits · github.com/Alexander-Sorrell-IT/acme-refund-agent",
    },
    "ai-architect-proof-of-work": {
        "title": "ai-architect-proof-of-work",
        "desc": (
            "Reproducible reference suite of AI-security, verification, and deterministic evaluation "
            "architectures packaged for offline execution. Every demo enforces strict separation between "
            "model proposals and executable verdict paths — zero LLMs in any decision function, zero API "
            "keys, and zero network calls at runtime. Verified end-to-end across Python, TypeScript, and "
            "Solidity."
        ),
        "meta": "Python 21,251 · TypeScript 6,252 · Solidity 2,693 lines · 418 tests passing · github.com/Alexander-Sorrell-IT/ai-architect-proof-of-work",
    },
    "on-the-record": {
        "title": "on-the-record",
        "desc": (
            "Atomic receipt runtime for autonomous AI agents: every agent files its intent and supporting "
            "evidence before executing an action, producing an offline-verifiable cryptographic receipt "
            "chain. Built in JavaScript and Rust with a standalone client-side verifier so third parties "
            "can audit filings without trusting the originating server. Won the T3 ADK Bounty Challenge, "
            "Launch Edition."
        ),
        "meta": "JavaScript 2,536 · Rust 603 lines · 6 tests passing · T3 ADK Bounty Winner · github.com/Alexander-Sorrell-IT/on-the-record",
    },
    "groundwork": {
        "title": "groundwork (MCP Servers & Package Telemetry Suite)",
        "desc": (
            "Production suite of five published npm tools giving AI agents structured awareness of "
            "websites, files, and compliance rules without token blowup: sitemap-mcp (website topology), "
            "filelens-mcp (single-call AST/structural reading), verifier-mcp (deterministic EU e-invoice "
            "compliance, DevNetwork 2026), sorrell-engine-mcp (OpenAI WebMCP Challenge), and "
            "package-telemetry (the live PyPI/npm verifier behind the download metrics section below)."
        ),
        "meta": "Python 5,735 · JavaScript 3,510 · TypeScript 2,958 lines · 146 tests passing · 5 npm packages · github.com/matrixbuilderops/groundwork",
    },
    "CLI-Fleet": {
        "title": "CLI-Fleet",
        "desc": (
            "Hardware-aware parallel orchestration runtime for launching multiple enforced Claude Code "
            "agent teams concurrently across shared filesystem mailboxes. Combines a multi-team "
            "communication protocol, per-model launch specifications, and hook-level behavioral "
            "enforcement (wrapping fleetcode, cli-enforcement, and cli-wikia) so parallel teams "
            "coordinate cleanly without clobbering shared workspace state."
        ),
        "meta": "Shell 1,610 · Python 1,512 lines · 214/215 tests passing · PyPI cli-fleet · github.com/Alexander-Sorrell-IT/CLI-Fleet",
    },
    "models4me": {
        "title": "models4me",
        "desc": (
            "Unified model discovery and routing CLI that inspects every model reachable through local "
            "agent runtimes (opencode) alongside every model unlocked by configured API keys, exposing "
            "one consistent interface to query either pool. Includes Freebuff model and tier reporting "
            "for rapid multi-model evaluation and comparison workflows."
        ),
        "meta": "Python · github.com/Alexander-Sorrell-IT/models4me",
    },
    "agent-colosseum": {
        "title": "agent-colosseum",
        "desc": (
            "Multi-model agent simulation and red-team arena where Nemotron hosts competing AI agents, "
            "each backed by a distinct Crusoe-hosted model and rendered with a generated character "
            "persona. Includes automated security-boundary red-teaming (Lark Gatekeeper) and comparative "
            "host/run reporting to measure how model families behave under identical world constraints."
        ),
        "meta": "Python 6,217 lines · 14 tests passing · 41 commits · github.com/Alexander-Sorrell-IT/agent-colosseum",
    },
    "sentinel": {
        "title": "sentinel",
        "desc": (
            "Meta-evaluation harness that grades an external platform's LLM-as-judge (UiPath AgentHack "
            "2026). Combines deterministic checks, UiPath's native LLM-as-judge left intact as the system "
            "under test, and a hook-based pre-action interceptor as ground truth over both. Every scenario "
            "executes twice (guardrail OFF then ON) so only a verified OFF→FAILED / ON→CERTIFIED flip "
            "counts as evidence that a control actually fired."
        ),
        "meta": "Python 2,850 · Shell 146 lines · 47 tests passing · 35 commits · github.com/Alexander-Sorrell-IT/sentinel",
    },
    "robotruth": {
        "title": "robotruth",
        "desc": (
            "Deterministic verification receipts for AI-generated pull requests with an integrated MCP "
            "server. Extracts factual claims from model-written PR summaries, scans the actual git diff "
            "with deterministic AST analyzers, and computes an A–F accuracy grade with zero models in the "
            "verdict path — citing every discrepancy between claimed and actual behavior at exact "
            "file:line coordinates."
        ),
        "meta": "TypeScript 3,038 · Python 2,521 lines · 96 tests passing · 83 commits · github.com/Alexander-Sorrell-IT/robotruth",
    },
    "invisible-seam": {
        "title": "invisible-seam",
        "desc": (
            "Static and behavioral contradiction finder that isolates where a codebase's documented or "
            "stated claims diverge from executable behavior. Implements binary conflict isolation across "
            "Python and Solidity targets to surface silent specification-vs-implementation drift "
            "deterministically."
        ),
        "meta": "Python 3,658 · HTML 160 · Shell 138 lines · 64 tests passing · 18 commits · github.com/Alexander-Sorrell-IT/invisible-seam",
    },
    "glass-box-alpha": {
        "title": "glass-box-alpha",
        "desc": (
            "On-chain verifiable AI reasoning protocol where a four-agent ensemble commits a cryptographic "
            "hash of each decision's reasoning trace before market outcomes resolve, preventing post-hoc "
            "rationalization. Tested across three stacks (59 Foundry Solidity, 76 Python, and 15 "
            "TypeScript tests) with 5 smart contracts deployed and source-verified on Mantle Sepolia."
        ),
        "meta": "Python 3,601 · TypeScript 3,214 · Solidity 1,768 lines · 150 tests passing · github.com/Alexander-Sorrell-IT/glass-box-alpha",
    },
    "terminal3-agent-mesh": {
        "title": "terminal3-agent-mesh",
        "desc": (
            "Hardware-enforced financial governance boundary for autonomous LLM buyer agents. Physically "
            "separates reasoning from signing credentials so the agent cannot inspect payment secrets or "
            "exceed spending caps, while logging every attempted and settled transaction to a verifiable "
            "audit trail."
        ),
        "meta": "TypeScript 905 · Rust 263 · HTML 226 lines · 10 commits · github.com/Alexander-Sorrell-IT/terminal3-agent-mesh",
    },
    "me-html": {
        "title": "me-html",
        "desc": (
            "Sovereign, zero-server professional identity packaged as a single offline-verifiable HTML "
            "file (Anything Applied Agentic Hackathon, SF, Nov 2026). Generates ECDSA P-256 keys via the "
            "browser Web Crypto API, signs portable .me.json profiles, and merges two profiles offline "
            "through six deterministic gates with zero network calls and zero dependencies."
        ),
        "meta": "HTML 1,180 · JavaScript 520 lines · 26/26 tests passing · 0 network calls · github.com/Alexander-Sorrell-IT/me-html",
    },
    "argus": {
        "title": "argus",
        "desc": (
            "Splunk-native cross-chain DeFi security triage pipeline enforcing strict separation between "
            "detection authoring and exploit confirmation. AI drafts candidate detections, while the "
            "triage verdict path makes zero AI calls — only a real Foundry exploit PASS executed on a "
            "mainnet fork is permitted to emit a CONFIRMED alert."
        ),
        "meta": "Python 4,022 · Solidity 474 · JavaScript 406 lines · 37 commits · github.com/Alexander-Sorrell-IT/argus",
    },
    "CLI-Wikia": {
        "title": "CLI-Wikia",
        "desc": (
            "Offline, pip-installable reference knowledge base and CLI search engine covering major AI "
            "coding CLIs (Claude, DeepSeek, Copilot, ChatGPT, Gemini) with model discovery, version "
            "lookup, and zero hardcoded per-model lookup tables."
        ),
        "meta": "Python 2,884 lines · 83 tests passing · PyPI cli-wikia · github.com/Alexander-Sorrell-IT/CLI-Wikia",
    },
    "CLI-Collective": {
        "title": "CLI-Collective",
        "desc": (
            "Single-install meta-package and daemon supervisor bundling the complete AI coding-agent "
            "operational stack — offline reference wiki (cli-wikia), hook-level behavioral enforcement "
            "(cli-enforcement), and parallel team orchestration (cli-fleet)."
        ),
        "meta": "Python 412 lines · 14 tests passing · PyPI cli-collective · github.com/Alexander-Sorrell-IT/CLI-Collective",
    },
    # Shipped npm packages inside matrixbuilderops/groundwork (used on the matrixbuilderops sub-tab)
    "sitemap-mcp": {
        "title": "sitemap-mcp (via groundwork)",
        "desc": (
            "MCP server giving AI agents structured website topology and route discovery in a single "
            "tool call without raw HTML token blowup. Built in TypeScript on @modelcontextprotocol/sdk "
            "with schema validation and published directly to npm."
        ),
        "meta": "TypeScript · npx sitemap-mcp · github.com/matrixbuilderops/groundwork",
    },
    "filelens-mcp": {
        "title": "filelens-mcp (via groundwork)",
        "desc": (
            "MCP server collapsing multi-step repository inspection into single-call AST and structural "
            "file queries so coding agents navigate large codebases accurately with minimal context waste."
        ),
        "meta": "TypeScript · npx filelens-mcp · github.com/matrixbuilderops/groundwork",
    },
    "package-telemetry": {
        "title": "package-telemetry (via groundwork)",
        "desc": (
            "Cross-registry live telemetry engine querying PyPI and npm APIs directly to audit release "
            "history, age, and lifetime install metrics. Produces the verified telemetry tables and "
            "independent cURL check endpoints in the bottom section."
        ),
        "meta": "Python · JavaScript · npx package-telemetry · github.com/matrixbuilderops/groundwork",
    },
    "verifier-mcp": {
        "title": "verifier-mcp (via groundwork)",
        "desc": (
            "Deterministic EU e-invoice compliance engine and paradox resolver exposed as an MCP tool "
            "(DevNetwork 2026), returning code-checked validation verdicts instead of probabilistic guesses."
        ),
        "meta": "TypeScript · npx verifier-mcp · github.com/matrixbuilderops/groundwork",
    },
    "sorrell-engine-mcp": {
        "title": "sorrell-engine-mcp (via groundwork)",
        "desc": (
            "Browser-native neural OS and Tiny Model Swarm MCP runtime built for the OpenAI WebMCP "
            "Challenge, exposing structured local model coordination over the Model Context Protocol."
        ),
        "meta": "TypeScript · npx sorrell-engine-mcp · github.com/matrixbuilderops/groundwork",
    },
}


# Default curated project sets for the 3 Engineer sub-tabs (and Engineer + Creative base).
BASE_PROJECT_SETS = {
    "public": {
        "heading": "SELECTED PROJECTS",
        "intro": (
            "15 flagship systems (13 public repositories across github.com/Alexander-Sorrell-IT and "
            "github.com/matrixbuilderops, plus Touchstone and absence-ledger — private repos, not public) "
            "where the component that proposes is physically separate from the component that decides."
        ),
        "groups": [
            (
                "EVALUATION HARNESSES, BENCHMARKS & RED-TEAMING",
                ["verdict-bench", "absence-ledger", "hexbreaker", "touchstone", "transcript-truth", "doomcaller"],
            ),
            (
                "VERIFICATION, GUARDRAILS & SECURITY ARCHITECTURE",
                ["starreckon", "starforge", "acme-refund-agent", "ai-architect-proof-of-work", "on-the-record"],
            ),
            (
                "AGENT INFRASTRUCTURE, MCP SERVERS & SIMULATION",
                ["groundwork", "CLI-Fleet", "models4me", "agent-colosseum"],
            ),
        ],
        "footer": (
            "Additional verified public repositories — including sentinel, robotruth, invisible-seam, "
            "glass-box-alpha, argus, terminal3-agent-mesh, me-html, CLI-Wikia, and CLI-Collective — "
            "are open at github.com/Alexander-Sorrell-IT and github.com/matrixbuilderops."
        ),
    },
    "alexander-sorrell-it": {
        "heading": "SELECTED PROJECTS",
        "intro": (
            "15 flagship systems on Alexander-Sorrell-IT (14 public repositories at "
            "github.com/Alexander-Sorrell-IT, plus absence-ledger — private repo, not public) where the "
            "component that proposes is physically separate from the component that decides."
        ),
        "groups": [
            (
                "EVALUATION HARNESSES, BENCHMARKS & RED-TEAMING",
                ["verdict-bench", "absence-ledger", "hexbreaker", "sentinel", "transcript-truth", "doomcaller"],
            ),
            (
                "VERIFICATION, GUARDRAILS & SECURITY ARCHITECTURE",
                ["starreckon", "starforge", "acme-refund-agent", "ai-architect-proof-of-work", "on-the-record"],
            ),
            (
                "AGENT INFRASTRUCTURE, RECEIPTS & SIMULATION",
                ["CLI-Fleet", "models4me", "robotruth", "agent-colosseum"],
            ),
        ],
        "footer": (
            "Additional verified public repositories on github.com/Alexander-Sorrell-IT include "
            "invisible-seam, glass-box-alpha, argus, terminal3-agent-mesh, me-html, CLI-Wikia, and CLI-Collective."
        ),
    },
    "matrixbuilderops": {
        "heading": "SELECTED PROJECTS (MATRIXBUILDEROPS)",
        "intro": (
            "Production MCP servers and live package-telemetry tooling published from "
            "github.com/matrixbuilderops (5 npm packages, 146 automated tests), "
            "plus Touchstone (private repository on this account — not public)."
        ),
        "groups": [
            (
                "HARDWARE VERIFICATION (PRIVATE REPOSITORY — NOT PUBLIC)",
                ["touchstone"],
            ),
            (
                "MCP INFRASTRUCTURE & PACKAGE TELEMETRY",
                ["groundwork", "sitemap-mcp", "filelens-mcp", "package-telemetry"],
            ),
            (
                "DETERMINISTIC COMPLIANCE & WEBMCP RUNTIMES",
                ["verifier-mcp", "sorrell-engine-mcp"],
            ),
        ],
        "footer": (
            "Public matrixbuilderops repositories (including groundwork, cad-fea-pipeline, and endless-watch) "
            "are open at github.com/matrixbuilderops; Touchstone is a private repository (not public)."
        ),
    },
}


# Per-role curated selections (11-14 projects per role, grouped under role-relevant headings).
ROLE_PROJECT_GROUPS = {
    "ai-architect": [
        ("ARCHITECTURE, SECURITY BOUNDARIES & RECEIPT RUNTIMES", ["starreckon", "acme-refund-agent", "ai-architect-proof-of-work", "on-the-record", "terminal3-agent-mesh"]),
        ("DETERMINISTIC VERIFICATION & EVALUATION", ["absence-ledger", "verdict-bench", "hexbreaker", "touchstone", "robotruth"]),
        ("MULTI-AGENT & CRYPTOGRAPHIC SYSTEMS", ["glass-box-alpha", "me-html", "groundwork"]),
    ],
    "ai-engineer": [
        ("AGENT INFRASTRUCTURE, CLIS & MCP SERVERS", ["groundwork", "CLI-Fleet", "models4me", "CLI-Collective", "CLI-Wikia"]),
        ("PRODUCTION GUARDRAILS & MULTI-MODEL PIPELINES", ["acme-refund-agent", "transcript-truth", "agent-colosseum", "robotruth"]),
        ("EVALUATION & AUDIT TOOLING", ["absence-ledger", "verdict-bench", "starreckon", "starforge"]),
    ],
    "principal-engineer": [
        ("GROUND-TRUTH VERIFICATION & INDEPENDENT RECONCILIATION", ["touchstone", "starreckon", "starforge", "verdict-bench", "transcript-truth"]),
        ("ADVERSARIAL EVALUATION & CODE-GRADED SYSTEMS", ["absence-ledger", "hexbreaker", "ai-architect-proof-of-work", "robotruth", "sentinel"]),
        ("DEVELOPER INFRASTRUCTURE & SHIPPED PACKAGES", ["groundwork", "CLI-Fleet", "CLI-Collective", "on-the-record"]),
    ],
    "evals-red-team": [
        ("ADVERSARIAL BENCHMARKS & RED-TEAM HARNESSES", ["absence-ledger", "hexbreaker", "verdict-bench", "doomcaller", "sentinel", "invisible-seam"]),
        ("DETERMINISTIC VERIFICATION & CONSENSUS", ["touchstone", "transcript-truth", "robotruth", "ai-architect-proof-of-work"]),
        ("GUARDRAILS & REPRODUCIBLE AUDIT", ["acme-refund-agent", "starreckon", "argus"]),
    ],
    "ai-safety": [
        ("ENFORCEABLE GUARDRAILS & KERNEL BOUNDARIES", ["acme-refund-agent", "starreckon", "terminal3-agent-mesh", "on-the-record", "me-html"]),
        ("ADVERSARIAL RESISTANCE & JUDGE AUDITING", ["absence-ledger", "hexbreaker", "sentinel", "robotruth", "invisible-seam"]),
        ("VERIFIABLE MULTI-AGENT & AUDIT SYSTEMS", ["ai-architect-proof-of-work", "glass-box-alpha", "transcript-truth"]),
    ],
    "founding-engineer": [
        ("SHIPPED DEVELOPER PACKAGES & MCP INFRASTRUCTURE", ["groundwork", "CLI-Fleet", "models4me", "CLI-Wikia", "CLI-Collective"]),
        ("END-TO-END VERIFICATION & AUDIT PRODUCTS", ["starreckon", "starforge", "on-the-record", "ai-architect-proof-of-work"]),
        ("EVALUATION HARNESSES & GUARDRAILS", ["absence-ledger", "verdict-bench", "acme-refund-agent", "robotruth"]),
    ],
    "creative-director": [
        ("INTERACTIVE WORLDS, VOICE PERSONAS & PROCEDURAL SYSTEMS", ["absence-ledger", "agent-colosseum", "doomcaller", "hexbreaker", "verdict-bench"]),
        ("VERIFICATION, PROVENANCE & SOVEREIGN TOOLS", ["starreckon", "me-html", "on-the-record"]),
        ("AGENT TOOLING & MULTI-MODEL PIPELINES", ["groundwork", "models4me", "transcript-truth"]),
    ],
    "ml-platform-evals": [
        ("EVALUATION HARNESSES & ADVERSARIAL BENCHMARKS", ["absence-ledger", "verdict-bench", "hexbreaker", "sentinel", "doomcaller", "transcript-truth"]),
        ("GROUND-TRUTH RECONCILIATION & VERIFICATION", ["touchstone", "starreckon", "starforge", "invisible-seam"]),
        ("AGENT & MULTI-MODEL INFRASTRUCTURE", ["models4me", "groundwork", "agent-colosseum"]),
    ],
    "agent-systems": [
        ("AGENT HARNESSES, FLEETS & MODEL ROUTING", ["verdict-bench", "CLI-Fleet", "models4me", "CLI-Collective", "CLI-Wikia"]),
        ("MCP SERVERS & TOOL AWARENESS", ["groundwork", "robotruth", "agent-colosseum"]),
        ("AGENT GOVERNANCE, EVALS & SAFETY GATES", ["absence-ledger", "acme-refund-agent", "on-the-record", "terminal3-agent-mesh", "starreckon"]),
    ],
    "world-systems": [
        ("PROCEDURAL WORLDS, SIMULATION & VOICE PERSONAS", ["absence-ledger", "hexbreaker", "agent-colosseum", "doomcaller", "verdict-bench"]),
        ("DETERMINISTIC VERIFICATION & PROVENANCE", ["starreckon", "starforge", "touchstone", "on-the-record"]),
        ("MULTI-AGENT INFRASTRUCTURE & TOOLING", ["groundwork", "models4me", "CLI-Fleet"]),
    ],
    "runway-evals": [
        ("EVALUATION PLATFORMS & HARNESS BENCHMARKS", ["absence-ledger", "verdict-bench", "hexbreaker", "sentinel", "doomcaller", "transcript-truth"]),
        ("GROUND-TRUTH & INDEPENDENT VERIFICATION", ["touchstone", "starreckon", "starforge", "invisible-seam"]),
        ("MULTI-MODEL & AGENT INFRASTRUCTURE", ["models4me", "agent-colosseum", "groundwork"]),
    ],
    "openart": [
        ("AGENT HARNESSES, FLEETS & MODEL ROUTING", ["verdict-bench", "CLI-Fleet", "models4me", "CLI-Collective", "CLI-Wikia"]),
        ("MCP SERVERS & MULTI-MODEL SIMULATION", ["groundwork", "agent-colosseum", "robotruth"]),
        ("GUARDRAILS, EVALS & VERIFIABLE EXECUTION", ["absence-ledger", "acme-refund-agent", "on-the-record", "terminal3-agent-mesh", "starreckon"]),
    ],
    "philo-labs": [
        ("PROCEDURAL WORLDS, SIMULATION & VOICE PERSONAS", ["absence-ledger", "hexbreaker", "agent-colosseum", "doomcaller", "verdict-bench"]),
        ("DETERMINISTIC VERIFICATION & PROVENANCE", ["starreckon", "starforge", "touchstone", "on-the-record"]),
        ("MULTI-AGENT INFRASTRUCTURE & TOOLING", ["groundwork", "models4me", "CLI-Fleet"]),
    ],
}


def role_project_spec(slug, role_dict):
    """Build the curated project-section spec for a single tailored role."""
    groups = ROLE_PROJECT_GROUPS.get(slug) or BASE_PROJECT_SETS["public"]["groups"]
    total = sum(len(ids) for _, ids in groups)
    target = f"{role_dict['company']} — {role_dict['role']}" if role_dict.get("company") else role_dict["role"]
    return {
        "heading": "SELECTED PROJECTS",
        "intro": (
            f"{total} selected systems matched to {target} (out of 38 public repositories across "
            "github.com/Alexander-Sorrell-IT and github.com/matrixbuilderops), grouped by domain."
        ),
        "groups": groups,
        "footer": (
            "Full public portfolio (38 repositories, 170,650 lines, 3,342 named tests) is open at "
            "github.com/Alexander-Sorrell-IT and github.com/matrixbuilderops."
        ),
    }
