# Red-Teaming Work Volume & Verified Record

This dossier documents the measured volume, methodology, exploit autopsies, adversarial test suites, and live benchmark results across Alexander Sorrell's red-teaming and adversarial evaluation work. Every figure below is pulled directly from verified benchmark archives, execution logs, CI artifacts, and shipped codebases.

## 1. Paid Frontier-Model Red-Team & Evaluation Contracts (2026)

| Engagement | Scope & Deliverables |
|---|---|
| **Alignerr — ML Envs (Labelbox Meridian)** | Authored and adversarially red-teamed `absence-ledger` (*The Forgetting Ledger*) across 3 hardening generations, 2 live Claude 5.1 exploit autopsies, 13-test adversarial suite, 30 custom attack/sweep scripts, 19-gate local CI (`alignerr-task-factory`), and production commit `587180e`. |
| **Handshake AI — Project Vox** | Frontier-model adversarial prompt red-teaming, failure-mode elicitation, rubric-based grading, and multi-turn reasoning evaluation to harden model truthfulness and alignment. |
| **Mercor — Les Artistes** | Adversarial response evaluation, reference-answer authoring, and structured rubric verification across complex multi-step reasoning tasks. |

## 2. Absence Ledger — Quantified Red-Teaming Audit Volume

The flagship end-to-end red-team record is `absence-ledger` (`labelbox/absence-ledger`; public demo repo `github.com/Alexander-Sorrell-IT/absence-ledger`, released Dec 29, 2026, after the rollouts below; full walkthrough available on request):

| Metric | Verified Count / Value | Source & Context |
|---|---|---|
| **Platform Lifecycle** | **62 days, 9 hours** | Boreal V1 (Aug 14, 2026) through RL Gym V2 (Oct 22, 2026) on Labelbox Meridian |
| **Live Meridian Rollout Jobs** | **86 total jobs** | 62 Boreal jobs (V1–V62) + 15 Labelbox Trusted Grader jobs + 9 RL Gym jobs across 5 frontier model families |
| **Task Registry Versions** | **64 task versions** | Iterated through v1 single-sine, dual-sine hardening, v2 non-commuting trajectory, and v3 fading residue |
| **Exploit-Driven Hardening Generations** | **3 full generations** | Driven by 2 live Claude 5.1 shortcut autopsies (1st-harmonic Fourier centroid & pairwise transition-LLR) |
| **Adversarial Verification Suite** | **13 tests (Tests A–M)** | True-state upper bound `0.9892`, claim-range leak sealed `0.477 → floor`, degenerate & parity probes, MAP tie test, recovery RMSE `0.904`, determinism `1.0000` |
| **Custom Attack, Sweep & Ladder Scripts** | **30 Python scripts (54 files w/ logs)** | Includes `shipped_attack_suite.py` (window cliff `w=1..10`), `discovery_cost_probe.py` (`L0..L4`), `trajectory_downstream_sweep.py`, `adversarial.py`/`2.py`, `sweep.py`–`sweep7.py` |
| **Local & Platform CI Gates** | **19 local gates (61/61) + 17/17 Trusted CI** | `alignerr-task-factory` hardened after catching a false-green gate bug; Trusted CI ground-truth run passed all 17 stages (`5m 44s`) |
| **Repository Footprint** | **5,940 Python + 229 Shell lines · 23 commits** | Private repo `alignerr-ml-tasks` (production commit `587180e`), plus `687` SHA-256 verified archive files (`164.21 MiB`) |
| **Infrastructure Incident Audit** | **1 formal GPU dispatch ticket** | Isolated 5/5 Boreal H100 host-side `UEnv` container-acquisition crashes (`gpu-uenv-dispatch-66118e3f`) |
| **Independent Re-Calibration** | **Fresh-seeded v3 split (`ali-benchmark`)** | Reference confirmed at `F1 0.8623`; integrity gate caught and quarantined a stale pre-v3 archive at `0.6649` |

> **Attribution Note:** Alexander authored, red-teamed, and hardened `absence-ledger` through production commit `587180e`. Subsequent post-submission Meridian rollouts (Claude Opus 5.5, Gemini 4 Argon High, Grok 4.7, Kimi k3 Max, and GLM 5.3 Max) were started by others on the platform and scored over held-out data that was private at the time.

## 3. Shipped Adversarial Harnesses, Benchmarks & Audit Systems (9 Additional Systems)

Beyond frontier RL environments, Alexander built and shipped deterministic red-team harnesses, prompt-injection courts, adversarial voice callers, and verification boundaries across **46 public repositories** (`177,801` lines of code, `2,767` named tests, `1,098` commits on `122` active days) backed by **109.4 billion verified AI-coding tokens** across `14,264` sessions and `1,290` hours (`starreckon`):

| System | Red-Team / Evaluation Role | Measured Result | Codebase / Proof |
|---|---|---|---|
| **absence-ledger** | Adversarial RL benchmark & 3-gen exploit hardening | CPU ref `F1 0.8652 / AUC 0.8992` vs. `0.6667` floor; `86` Meridian rollouts | public demo repo `github.com/Alexander-Sorrell-IT/absence-ledger` · full build `5,940` Py lines · `23` commits |
| **verdict-bench** | Harness-vs-harness code-graded benchmark | `100%` (`25/25`, `87/87` criteria) vs. `72%` ungated & `68%` Google Harness² (`+32%` paired) | `github.com/Alexander-Sorrell-IT/verdict-bench` |
| **hexbreaker** | DFIR Forge + 5-role Court + live injection provocateur | `F1 = 1.0` on NIST CFReDS; `0` planted FPs under live judge-poisoning attack | `10,278` Py lines · `175` tests · `github.com/Alexander-Sorrell-IT/hexbreaker` |
| **doomcaller** | Live adversarial patient calling healthcare voice agents | `8` real handling/policy findings in `10` live calls, `0` false positives | `764` Py lines · `11` commits · `github.com/Alexander-Sorrell-IT/doomcaller` |
| **sentinel** | Meta-eval grading an external LLM-as-judge (AgentHack 2026) | Paired guardrail OFF→FAILED / ON→CERTIFIED causal flips | `2,850` Py lines · `47` tests · `github.com/Alexander-Sorrell-IT/sentinel` |
| **acme-refund-agent** | Un-jailbreakable payout authorization boundary | `8/8` scripted jailbreak & prompt-injection attacks held, `0` violations | `1,935` Py/JS lines · `27` tests · `github.com/Alexander-Sorrell-IT/acme-refund-agent` |
| **invisible-seam** | Static + behavioral spec-vs-code contradiction isolator | Binary conflict isolation across Python & Solidity | `3,956` lines · `64` tests · `github.com/Alexander-Sorrell-IT/invisible-seam` |
| **robotruth** | Deterministic AST audit receipts for AI-generated PRs | Pure AST grading (A–F) with exact `file:line` discrepancy receipts | `5,559` TS/Py lines · `96` tests · `github.com/Alexander-Sorrell-IT/robotruth` |
| **agent-colosseum** | Multi-model arena + Lark Gatekeeper boundary red-teaming | Automated cross-model boundary probes under identical world constraints | `6,217` Py lines · `14` tests · `github.com/Alexander-Sorrell-IT/agent-colosseum` |
| **touchstone** *(private)* | Clean-room NVIDIA HGX H100 sort-flow verifier | `10/10` factory disposition match; caught `2` shipped BBX Pass boards w/ `8` row-remaps | Private (`matrixbuilderops`) · `31,081` lines · `140` commits |
