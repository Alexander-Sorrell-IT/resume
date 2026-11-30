"""Lens + role content. One data file; the page shell in build.py is shared.
Only presentable content belongs here: it is published in the page.
NEVER include no-talk projects (Tierva, Vortex, OmniCLI, Scan4Me, Oracle, Basilisk, Code Crusher)
or personal business entities (Bastion Fold, SignalCore)."""

# Featured cards. "line" is one factual sentence; "href" optional.
CARDS = {
    "hexbreaker": {"title": "hexbreaker",
                   "line": "Generates the exam, then sits it. Forge synthesizes deterministic DFIR cases (seed → manifest + separate answer key) while Court runs a five-role adversarial agent with a pure-Python judge and a live prompt-injection provocateur. F1 = 1.0 across five signed runs on NIST CFReDS; under live injection trying to poison the judge, F1 halved while planted false positives stayed at zero and every degraded run abstained — failing silent, not wrong. 10,278 lines of Python, 175 tests passing (SANS Find Evil! 2026).",
                   "href": "https://github.com/Alexander-Sorrell-IT/hexbreaker"},
    "two-counters": {"title": "Two independent token counters",
                     "line": "My token counter (starforge) and an independently written one by a different author — different language, no shared code — read the same 20,217 transcripts from 5 computers in read-only containers. They agree exactly on sessions, active days, hours, input, and cache tokens, and differ by 0.07% on output. The designed failure mode is INCONCLUSIVE, never PASS.",
                     "href": "https://github.com/Alexander-Sorrell-IT/starreckon-core"},
    "hgx-cleanroom": {"title": "Touchstone — HGX clean-room reconstruction (private repo)",
                      "line": "Private repository (not public; built independently on my own time after leaving SMS Infocomm): clean-room reconstruction of an NVIDIA HGX diagnostic sort flow (System Check → BBX → FCT → RIN → IST) reproducing the closed-source Windows tool's output to an identical md5, non-circular by control. Replaying 10 real H100 boards matched factory disposition 10/10 and caught two boards shipped as BBX Pass while carrying 8 row-remaps."},
    "verdict-bench": {"title": "verdict-bench",
                      "line": "Harness-vs-harness benchmark: same model, same tasks, same budget, graded in code with zero LLM judge. On World 1 (Halvorsen Freight, 125 synthetic company files, 25 tasks, 87 binary criteria), my custom agent harness + deterministic gates scored 100% (25/25, 87/87) vs. 72% stock ungated harness and 68% stock Google Harness² (+32% paired, 95% CI +16% to +52%; gates frozen on a separate dev world).",
                      "href": "https://github.com/Alexander-Sorrell-IT/verdict-bench"},
    "absence-ledger": {"title": "Absence Ledger",
                       "line": "Author of absence-ledger, an RL environment task live on Labelbox Meridian. Agents decide whether a claimed ledger entry is genuine or forged using only the slots that survived a lossy write. I tested it through Claude 5.1; the platform then logged 86 rollouts in total (Aug to Oct 2026), the later ones across newer Claude, Gemini, Grok, Kimi and GLM models, started by others after I had finished. Scored by a calibrated scorer over private held-out data.",
                       "creative_line": "An agent-eval world with rules that agents must reason inside: they separate genuine historical entries from forged ones using only the slot masks that survive a lossy write, scored by the environment itself. Tested through Claude 5.1; 86 rollouts logged (Aug–Oct 2026) across newer Claude, Gemini, Grok, Kimi, and GLM models started by others after my final commit."},
    "dramatic-speeches": {"title": "Dramatic Speeches & Voice Monologues",
                          "line": "Four original character-driven dramatic pieces (6,871 words, readable on site): The Lost Colony (4,614-word control-room suspense triggered by an unlabelled signal), Fish Speech (1,219-word undersea-colony welcome), We Were Wrong — The Permafrost (641-word failing-terminal evacuation), and The 2004 Tsunami — God's Eraser (397-word memorial address).",
                          "href": "#stories"},
    "story-universe": {"title": "Universe 01: The City & The God Story",
                       "line": "A ~11,800-word shared-physics fiction universe with non-breaking written rules: 00 · The God Story (Three-Pillar Genesis synthesis), four connected stories (The Gift of Death, Ink, Another Path to the City, You've Heard of the City), and the 5-movement Balance Due crossover outline tying all four protagonists together.",
                       "href": "#stories"},
    "proof-of-work": {"title": "ai-architect-proof-of-work", "line": "Reproducible AI-security and evaluation demos where every verdict is proven by execution: no LLM in any verdict path, no network at runtime. 418 tests.",
                      "href": "https://github.com/Alexander-Sorrell-IT/ai-architect-proof-of-work"},
    "kernel-boundary": {"title": "starreckon: kernel-enforced boundary",
                        "line": "Local-only audit engine for AI-coding sessions where the no-egress guarantee is certified by the OS kernel (EPERM from a socket probe under sandbox-exec / unshare -rn) rather than an application boolean. 1,206 of 1,207 tests passing, zero dependencies, 3,354 npm downloads — reproducible with npx starreckon prove.",
                        "href": "https://github.com/Alexander-Sorrell-IT/starreckon"},
    "payout-gate": {"title": "Refund agent that cannot be jailbroken", "line": "The payout function cannot receive an AI verdict: policy is re-derived deterministically server-side. 8 of 8 scripted adversarial attacks held, zero violations.",
                    "href": "https://github.com/Alexander-Sorrell-IT/acme-refund-agent"},
    "measured-velocity": {"title": "Measured output", "line": "38 public repos since May 2026: 170,650 lines, 3,342 named tests, 1,010 commits on 96 active days, counted by my own auditor with vendored and others' code excluded."},
    "agent-tooling": {"title": "Agent tooling", "line": "CLI-Fleet (parallel enforced agent teams), models4me (every reachable model in one CLI), and MCP servers that give agents structured awareness of sites and files.",
                      "href": "https://github.com/Alexander-Sorrell-IT/CLI-Fleet"},
    "transcript-truth": {"title": "transcript-truth", "line": "Seven ASR witnesses vote across 14 languages, deduplicated by model family so a shared-lineage error cannot win; model-proposed flags carry zero weight. 20,796 lines of Python, 548 of 549 tests passing.",
                         "href": "https://github.com/Alexander-Sorrell-IT/transcript-truth"},
    "doomcaller": {"title": "doomcaller",
                   "line": "An adversarial patient that phones a healthcare voice agent and holds a real conversation; a role guard keeps the LLM caller in character while the grade is deterministic. Caught 8 findings in 10 calls with 0 false positives.",
                   "href": "https://github.com/Alexander-Sorrell-IT/doomcaller"},
    "starreckon-card": {"title": "starreckon audit card",
                        "line": "Header QR code opens my verified Starreckon AI-coding audit card: 109.4 billion tokens of agent usage across 14,264 sessions and 1,290 hours, tracked locally by a zero-dependency audit instrument I built (3,354 npm downloads; 1,206 of 1,207 tests passing).",
                        "href": "https://github.com/Alexander-Sorrell-IT/starreckon"},
}

LENSES = {
    "engineer": {
        "label": "Engineer",
        "blurb": "verification, evals, agent infrastructure",
        "featured": ["absence-ledger", "hexbreaker", "two-counters"],
        "why": "Default view. Leads with Absence Ledger and the work where a deterministic check owns the verdict.",
    },
    "creative": {
        "label": "Creative",
        "blurb": "world design, fiction, speeches & rule-bound environments",
        "featured": ["story-universe", "dramatic-speeches", "absence-ledger"],
        "why": "Leads with original world-building, shared-physics fiction, and voice-driven dramatic writing, backed by rule-bound agent environments.",
    },
    "combined": {
        "label": "Engineer + Creative",
        "blurb": "both lenses in one résumé — evals, systems & creative worlds",
        "featured": ["absence-ledger", "hexbreaker", "story-universe"],
        "why": "Combined view: pairs deterministic verification and evaluation infrastructure with original world-building, shared-physics fiction, and dramatic writing.",
    },
}

# Role views. map rows: (requirement in their words, proof, link).
# verified=False means "mapped from title/description, not yet checked against the posting";
# unverified roles are skipped when CI is set, so they never reach the live site.
ROLES = {
    "runway-evals": {
        "lens": "engineer", "company": "Runway", "role": "MTS, ML Platform (Evals)", "verified": True,
        "featured": ["absence-ledger", "verdict-bench", "hexbreaker"],
        "matched_projects": ["absence-ledger", "verdict-bench", "hexbreaker", "sentinel", "doomcaller", "transcript-truth", "starreckon", "touchstone", "CLI-Fleet", "acme-refund-agent", "groundwork"],
        "why": "Eval-first order: the work that grades models and agent harnesses in code comes before everything else.",
        "map": [
            ["Build the eval platform", "Absence Ledger on Labelbox Meridian (86 rollouts), verdict-bench harness, and hexbreaker", "https://github.com/Alexander-Sorrell-IT/verdict-bench"],
            ["Reproducible grading in code", "verdict-bench: 25/25 (87/87 criteria) with deterministic gates vs. 68% stock Google Harness²", "https://github.com/Alexander-Sorrell-IT/verdict-bench"],
            ["Calibrated failure under attack", "hexbreaker: F1 = 1.0 on NIST CFReDS; 0 planted false positives under live prompt injection", "https://github.com/Alexander-Sorrell-IT/hexbreaker"],
        ],
    },
    "openart": {
        "lens": "engineer", "company": "OpenArt", "role": "Senior/Staff Software Engineer, Agent", "verified": True,
        "featured": ["verdict-bench", "agent-tooling", "absence-ledger"],
        "matched_projects": ["CLI-Fleet", "models4me", "on-the-record", "acme-refund-agent", "agent-colosseum", "verdict-bench", "absence-ledger", "starreckon", "hexbreaker", "groundwork", "touchstone"],
        "why": "Leads with the agent and tool layer, deterministic gates, and how agents are evaluated.",
        "map": [
            ["Own the agent and tool layer", "Deterministic agent harness + gates: 100% (25/25, 87/87 criteria) on verdict-bench World 1", "https://github.com/Alexander-Sorrell-IT/verdict-bench"],
            ["Agent orchestration & tooling", "CLI-Fleet, models4me, and MCP servers giving agents structured awareness of sites and files", "https://github.com/Alexander-Sorrell-IT/CLI-Fleet"],
            ["Evaluate agents in rule-bound tasks", "Absence Ledger on Labelbox Meridian: 86 rollouts across Claude, Gemini, Grok, Kimi, and GLM", ""],
        ],
    },
    "philo-labs": {
        "lens": "combined", "company": "Philo Labs", "role": "Founding MTS, Parallel Universes", "verified": True,
        "featured": ["absence-ledger", "story-universe", "dramatic-speeches"],
        "matched_projects": ["absence-ledger", "hexbreaker", "doomcaller", "agent-colosseum", "starreckon", "verdict-bench"],
        "why": "Leads with rule-bound worlds and shared-physics narrative universes that agents and people reason inside, backed by full engineering proof underneath.",
        "map": [
            ["Worlds with rules agents reason inside", "Absence Ledger on Labelbox Meridian: environment-scored RL task where surviving masks carry the proof", ""],
            ["Coherent universe with shared physics", "Universe 01: The City & The God Story — Genesis synthesis, 4 connected stories, and 5-movement Balance Due crossover outline (~11,800 words)", "#stories"],
            ["Procedural & multi-agent world systems", "hexbreaker Forge (seed-to-case synthesis), agent-colosseum (multi-model simulation), and doomcaller (role-guarded voice persona)", "https://github.com/Alexander-Sorrell-IT/hexbreaker"],
        ],
    },
}

# Role-type views: titles you can be hired under. No company, so nothing on the page says who is being courted.
# Every row is taken from the published résumé, so these are marked verified.
def _t(slug, role, lens, why, featured, matched_projects, rows):
    ROLES[slug] = {
        "lens": lens,
        "company": "",
        "role": role,
        "verified": True,
        "featured": featured,
        "matched_projects": matched_projects,
        "why": why,
        "map": rows,
    }

_t("ai-architect", "AI Architect", "engineer",
   "Leads with designs where the component that decides is physically separate from the component that acts.",
   ["proof-of-work", "kernel-boundary", "payout-gate"],
   ["starreckon", "acme-refund-agent", "on-the-record", "ai-architect-proof-of-work", "verdict-bench", "hexbreaker", "sentinel", "touchstone", "CLI-Fleet", "groundwork"],
   [["Design AI systems with enforceable guarantees", "starreckon: the OS kernel, not application code, certifies the boundary", "https://github.com/Alexander-Sorrell-IT/starreckon"],
    ["Keep model output away from consequential actions", "acme-refund-agent: payout function cannot receive an AI verdict; 8/8 attacks held", "https://github.com/Alexander-Sorrell-IT/acme-refund-agent"],
    ["Show the architecture working", "ai-architect-proof-of-work: reproducible demos, 418 tests", "https://github.com/Alexander-Sorrell-IT/ai-architect-proof-of-work"]])
_t("ai-engineer", "AI Engineer", "engineer",
   "Leads with agents and tooling that run, with tests behind them.",
   ["agent-tooling", "payout-gate", "transcript-truth"],
   ["CLI-Fleet", "models4me", "on-the-record", "acme-refund-agent", "agent-colosseum", "verdict-bench", "starreckon", "transcript-truth", "hexbreaker", "groundwork", "sentinel", "touchstone"],
   [["Build agent and tool layers", "CLI-Fleet, models4me and MCP servers for sites and files", "https://github.com/Alexander-Sorrell-IT/CLI-Fleet"],
    ["Ship LLM features with guardrails", "acme-refund-agent: deterministic policy verdict plus adversarial tests", "https://github.com/Alexander-Sorrell-IT/acme-refund-agent"],
    ["Multi-model pipelines", "transcript-truth: seven ASR witnesses, 14 languages", "https://github.com/Alexander-Sorrell-IT/transcript-truth"]])
_t("principal-engineer", "Principal Engineer", "engineer",
   "Leads with scope, rigor and output that can be re-counted by someone else.",
   ["measured-velocity", "two-counters", "hgx-cleanroom"],
   ["touchstone", "starreckon", "verdict-bench", "hexbreaker", "transcript-truth", "absence-ledger", "CLI-Fleet", "on-the-record", "acme-refund-agent", "groundwork", "sentinel"],
   [["Set technical direction across systems", "Every system separates the component that proposes from the one that decides", ""],
    ["Raise the bar on correctness", "Two independently written token counters reconcile on 20,217 transcripts; Touchstone (private repo) matches factory H100 disposition 10/10", "https://github.com/Alexander-Sorrell-IT/starreckon-core"],
    ["Deliver at scale", "38 public repos, 170,650 lines, 3,342 named tests since May 2026", ""]])
_t("evals-red-team", "AI Evaluation & Red-Team Engineer", "engineer",
   "Eval-first order: the work that grades models and attacks them comes before everything else.",
   ["absence-ledger", "hexbreaker", "doomcaller"],
   ["absence-ledger", "verdict-bench", "hexbreaker", "doomcaller", "starreckon", "sentinel", "transcript-truth", "robotruth", "invisible-seam", "touchstone", "acme-refund-agent", "groundwork"],
   [["Author evals and benchmarks", "Absence Ledger on Labelbox Meridian", ""],
    ["Red-team systems", "hexbreaker: adversarial DFIR triage and benchmark; F1 halved under live injection, planted false positives stayed zero", "https://github.com/Alexander-Sorrell-IT/hexbreaker"],
    ["Test agents adversarially", "doomcaller: adversarial patient that grades a healthcare voice agent deterministically", "https://github.com/Alexander-Sorrell-IT/doomcaller"]])
_t("ai-safety", "AI Safety / Trust Engineer", "engineer",
   "Leads with guardrails and verdicts that hold under attack.",
   ["payout-gate", "kernel-boundary", "hexbreaker"],
   ["acme-refund-agent", "starreckon", "on-the-record", "hexbreaker", "doomcaller", "sentinel", "verdict-bench", "robotruth", "invisible-seam", "touchstone", "CLI-Fleet"],
   [["Guardrails that survive jailbreaks", "acme-refund-agent: 8 of 8 scripted attacks held", "https://github.com/Alexander-Sorrell-IT/acme-refund-agent"],
    ["Verifiable claims", "starreckon: kernel-enforced no-egress, reproducible with one command", "https://github.com/Alexander-Sorrell-IT/starreckon"],
    ["Calibrated abstention", "hexbreaker: system keeps false positives at zero when the judge is attacked", "https://github.com/Alexander-Sorrell-IT/hexbreaker"]])
_t("founding-engineer", "Founding Engineer / Technical Founder", "engineer",
   "Leads with shipped output at scale: GPU hardware work, agent fleets, and evaluation systems built and tested by one person.",
   ["hgx-cleanroom", "agent-tooling", "measured-velocity"],
   ["touchstone", "CLI-Fleet", "models4me", "on-the-record", "acme-refund-agent", "verdict-bench", "starreckon", "hexbreaker", "absence-ledger", "groundwork", "sentinel", "doomcaller"],
   [["Repair and test GPU systems, then build the same kind of check into software", "Touchstone (private repo): I repaired and tested NVIDIA HGX H100 servers, then rebuilt that test flow; 10/10 on real H100 boards, and it caught two boards shipped as pass while carrying 8 row-remaps", ""],
    ["Build the tools the team needs", "CLI-Fleet, models4me, package telemetry behind every download number", "https://github.com/Alexander-Sorrell-IT/CLI-Fleet"],
    ["Ship end to end", "38 public repos in about five months, with 3,342 named tests", ""]])
_t("creative-director", "Creative Director (AI / interactive)", "creative",
   "Leads with coherent worlds designed as rule-bound systems, voice-driven dramatic writing, and interactive environments built from them.",
   ["story-universe", "dramatic-speeches", "absence-ledger"],
   ["Universe 01", "The God Story", "Dramatic Speeches", "Absence Ledger", "doomcaller", "hexbreaker"],
   [["Build a coherent world", "Universe 01: The City & The God Story — Genesis synthesis, 4 connected stories, and 5-movement Balance Due crossover outline (~11,800 words)", "#stories"],
    ["Command voice, tone & dramatic pacing", "Four original dramatic speeches & monologues (6,871 words): The Lost Colony, Fish Speech, We Were Wrong, and The 2004 Tsunami", "#stories"],
    ["Design rules agents and people reason inside", "Absence Ledger (Labelbox Meridian RL world, 86 rollouts) + doomcaller (role-guarded voice persona) + hexbreaker Forge", "https://github.com/Alexander-Sorrell-IT/doomcaller"]])
_t("ml-platform-evals", "ML Platform (Evals)", "engineer",
   "Eval-platform order: harness-vs-harness code grading, RL environments, and adversarial benchmarks first.",
   ["verdict-bench", "absence-ledger", "hexbreaker"],
   ["verdict-bench", "absence-ledger", "hexbreaker", "sentinel", "doomcaller", "transcript-truth", "starreckon", "touchstone", "CLI-Fleet", "acme-refund-agent", "groundwork"],
   [["Own the eval platform", "verdict-bench: 100% (25/25, 87/87 criteria) with deterministic gates vs. 68% stock Google Harness²", "https://github.com/Alexander-Sorrell-IT/verdict-bench"],
    ["Frontier RL environments", "Absence Ledger on Labelbox Meridian: 86 rollouts across Claude, Gemini, Grok, Kimi, and GLM", ""],
    ["Adversarial benchmark design", "hexbreaker: Forge synthesizes cases + separate keys; 0 planted false positives under live injection", "https://github.com/Alexander-Sorrell-IT/hexbreaker"]])
_t("agent-systems", "Agent Systems Engineer", "engineer",
   "Leads with agent harnesses, deterministic execution gates, and multi-agent tooling.",
   ["verdict-bench", "agent-tooling", "payout-gate"],
   ["CLI-Fleet", "models4me", "on-the-record", "acme-refund-agent", "agent-colosseum", "verdict-bench", "starreckon", "hexbreaker", "doomcaller", "sentinel", "groundwork", "touchstone"],
   [["Own the agent and tool layer", "Deterministic agent harness + gates: 25/25 on verdict-bench World 1 (+32% over stock Google Harness²)", "https://github.com/Alexander-Sorrell-IT/verdict-bench"],
    ["Parallel agent fleets & MCP servers", "CLI-Fleet, models4me, sitemap-mcp, and filelens-mcp", "https://github.com/Alexander-Sorrell-IT/CLI-Fleet"],
    ["Keep agents safe in production", "acme-refund-agent: payout function cannot receive an AI verdict; 8/8 attacks held", "https://github.com/Alexander-Sorrell-IT/acme-refund-agent"]])
_t("world-systems", "World & Parallel-Universe Systems", "combined",
   "Leads with rule-bound worlds and shared-physics fiction that agents and people reason inside, pairing systems engineering with world design.",
   ["absence-ledger", "story-universe", "dramatic-speeches"],
   ["absence-ledger", "hexbreaker", "doomcaller", "agent-colosseum", "starreckon", "verdict-bench"],
   [["Rule-bound agent environments", "Absence Ledger on Labelbox Meridian: agents reconstruct history from surviving slot masks", ""],
    ["Shared-physics fiction universe", "Universe 01: The City & The God Story — Genesis synthesis, 4 connected stories, and 5-movement Balance Due crossover outline (~11,800 words)", "#stories"],
    ["Procedural & multi-agent world systems", "hexbreaker Forge (seed-to-case synthesis), agent-colosseum (multi-model simulation), and doomcaller (role-guarded voice persona)", "https://github.com/Alexander-Sorrell-IT/hexbreaker"]])

ROLE_DOC_STEMS = {
    "ai-architect": "Alexander Sorrell Resume — AI Architect",
    "ai-engineer": "Alexander Sorrell Resume — AI Engineer",
    "principal-engineer": "Alexander Sorrell Resume — Principal Engineer",
    "evals-red-team": "Alexander Sorrell Resume — AI Evaluation & Red-Team Engineer",
    "ai-safety": "Alexander Sorrell Resume — AI Safety & Trust Engineer",
    "founding-engineer": "Alexander Sorrell Resume — Founding Engineer",
    "creative-director": "Alexander Sorrell Resume — Creative Director",
    "ml-platform-evals": "Alexander Sorrell Resume — ML Platform (Evals)",
    "agent-systems": "Alexander Sorrell Resume — Agent Systems Engineer",
    "world-systems": "Alexander Sorrell Resume — World & Parallel-Universe Systems",
    "runway-evals": "Alexander Sorrell Resume — Runway (ML Platform Evals)",
    "openart": "Alexander Sorrell Resume — OpenArt (Agent Engineer)",
    "philo-labs": "Alexander Sorrell Resume — Philo Labs (Parallel Universes)",
}

LENS_FILE_SUFFIX = {
    "engineer": "Engineer",
    "creative": "Creative",
    "combined": "Engineer + Creative",
}


def role_doc_stem(slug, lens=None):
    """Canonical filename stem (no extension) for a tailored role resume.
    When lens is None or matches the role's default lens, returns the canonical stem.
    When lens overrides the role's default lens, appends ' (<Lens>)'."""
    base = ROLE_DOC_STEMS.get(slug)
    if not base:
        r = ROLES[slug]
        safe = r["role"].replace("/", "&").replace(",", "")
        base = f"Alexander Sorrell Resume — {safe}"
    default_lens = ROLES[slug]["lens"]
    if lens and lens != default_lens:
        return f"{base} ({LENS_FILE_SUFFIX[lens]})"
    return base


def prebuilt_role_variants(roles_map=None):
    """Yield (slug, lens, stem) for every pre-built role PDF/DOCX:
    - all 3 lenses for every public role chip (no company), so every (role x lens) works
      statically on iPhone Safari, desktop, and no-JS;
    - the canonical lens for each company preset."""
    rm = roles_map if roles_map is not None else ROLES
    for slug, r in rm.items():
        if not r.get("verified"):
            continue
        if r.get("company"):
            yield slug, r["lens"], role_doc_stem(slug, r["lens"])
        else:
            for lens in ("engineer", "creative", "combined"):
                yield slug, lens, role_doc_stem(slug, lens)
