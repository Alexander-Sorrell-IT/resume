# Shipped Adversarial Harnesses, Benchmarks & Audit Systems

Every adversarial system below enforces the same architectural principle: **models propose; a deterministic function owns the verdict; every decision ships with a receipt a stranger can re-check.**

## 1. Harness & Agent Benchmarks

### verdict-bench — Harness-vs-Harness Code-Graded Benchmark
- **What it tests:** Compares agent harnesses fairly — same model, same tasks, same tools, same budget, graded strictly in code with **zero LLM judge**.
- **Methodology:** Built on World 1 (*Halvorsen Freight*: `125` synthetic company files, `25` tasks, `87` binary code-graded criteria) alongside Mercor APEX-Agents methodology; deterministic gates were developed on a separate dev world and frozen prior to evaluation.
- **Measured Result:** Custom harness + deterministic gates scored **`100%` (`25/25` tasks, `87/87` criteria)** vs. `72%` stock ungated harness and `68%` stock Google Harness² (`+32%` paired improvement, 95% CI `+16%` to `+52%`).
- **Source:** `github.com/Alexander-Sorrell-IT/verdict-bench`

### hexbreaker — DFIR Exam Generator & Adversarial Triage Court (SANS Find Evil! 2026)
- **What it tests:** Whether an AI forensics agent can stay honest when an attacker injects adversarial prompt payloads directly into the evidence attempting to poison the judge.
- **Methodology:** **Forge** synthesizes deterministic disk-forensics cases from a seed (emitting a manifest + separate answer key that never travels with the case, including adversarial decoys). **Court** runs a five-role agent architecture with a pure-Python deterministic judge and a live prompt-injection provocateur.
- **Measured Result:** **`F1 = 1.0`** across five signed runs on the genuine NIST CFReDS disk image (`0.95–0.975` on generated cases). Under live judge-poisoning injection, F1 halved while **planted false positives stayed at `0`**, and every degraded run abstained cleanly — failing silent, never wrong.
- **Footprint:** `10,278` lines of Python · `175` tests passing · `60` commits · `github.com/Alexander-Sorrell-IT/hexbreaker`

## 2. Live Adversarial Agent Red-Teaming & Meta-Evaluation

### doomcaller — Adversarial Voice-Agent Red-Team Caller
- **What it tests:** Live healthcare voice agents under realistic, improvised multi-turn patient pressure.
- **Methodology:** Separates persona generation from verification: a deterministic role guard prevents the LLM caller from breaking character mid-call, while post-call compliance and handling scoring executes purely in code.
- **Measured Result:** Caught **`8` real handling and policy findings across `10` live calls with `0` false positives**.
- **Footprint:** `764` lines of Python · `11` commits · `github.com/Alexander-Sorrell-IT/doomcaller`

### sentinel — Meta-Evaluation Harness Grading an LLM-as-Judge (UiPath AgentHack 2026)
- **What it tests:** Whether an external platform's built-in guardrails and LLM-as-judge actually fire — rather than silently rubber-stamping failures.
- **Methodology:** Runs deterministic checks alongside UiPath's native LLM-as-judge left intact as the system under test, with a hook-based pre-action interceptor as ground truth over both. Every scenario executes twice (**guardrail OFF** then **guardrail ON**) so only a verified `OFF → FAILED` / `ON → CERTIFIED` causal flip counts as proof.
- **Footprint:** `2,850` lines of Python · `146` Shell · `47` tests passing · `35` commits · `github.com/Alexander-Sorrell-IT/sentinel`

### agent-colosseum — Multi-Model Arena & Lark Gatekeeper Boundary Red-Teaming
- **What it tests:** Comparative model behavior and automated security-boundary resistance across competing model families under identical world constraints.
- **Methodology:** Nemotron hosts competing Crusoe-backed agents inside a shared arena paired with **Lark Gatekeeper** automated security-boundary red-teaming and comparative host/run reporting.
- **Footprint:** `6,217` lines of Python · `14` tests passing · `41` commits · `github.com/Alexander-Sorrell-IT/agent-colosseum`

## 3. Un-Jailbreakable Boundaries, Code Audits & Hardware Clean-Room Verification

### acme-refund-agent — Un-Jailbreakable Transaction Authorization
- **Architecture:** The payout function cannot accept an AI verdict; policy eligibility is re-derived deterministically server-side and every approve/deny emits a tamper-evident offline-verifiable audit receipt.
- **Measured Result:** **`8 of 8` scripted jailbreak and prompt-injection attacks held with `0` policy violations**.
- **Footprint:** `1,576` Python + `359` JS lines · `27` tests passing · `github.com/Alexander-Sorrell-IT/acme-refund-agent`

### invisible-seam — Static & Behavioral Spec-vs-Code Contradiction Finder
- **Architecture:** Binary conflict isolation across Python and Solidity targets that deterministically surfaces where documented claims diverge from executable behavior.
- **Footprint:** `3,658` Python + `160` HTML + `138` Shell lines · `64` tests passing · `github.com/Alexander-Sorrell-IT/invisible-seam`

### robotruth — Deterministic AST Audit Receipts for AI-Generated Pull Requests
- **Architecture:** Extracts factual claims from model-written PR summaries, scans the actual git diff with deterministic AST analyzers, and outputs an A–F accuracy grade with zero models in the verdict path — citing every discrepancy at exact `file:line` coordinates.
- **Footprint:** `3,038` TypeScript + `2,521` Python lines · `96` tests passing · `83` commits · `github.com/Alexander-Sorrell-IT/robotruth`

### argus — Cross-Chain DeFi Exploit Confirmation Pipeline
- **Architecture:** AI drafts candidate detections while the triage verdict path makes zero AI calls — only a live Foundry exploit `PASS` executed on a mainnet fork is permitted to emit a `CONFIRMED` alert.
- **Footprint:** `4,022` Python + `474` Solidity + `406` JS lines · `37` commits · `github.com/Alexander-Sorrell-IT/argus`

### starreckon & starforge — Kernel-Enforced No-Egress & Dual-Counter Verification
- **Architecture:** OS-kernel `EPERM` socket probe under Apple `sandbox-exec` / Linux `unshare -rn` (`npx starreckon prove`, `INCONCLUSIVE` failure mode instead of `PASS`), plus two independent token counters by different authors agreeing on `20,217` transcripts across 5 computers (`0.07%` variance on output only; backing `109.4B` tokens / `14,264` sessions / `1,290` hrs).
- **Footprint:** `52,721` lines · `1,206/1,207` tests passing · `github.com/Alexander-Sorrell-IT/starreckon`

### touchstone (Private Repository — Not Public) — Clean-Room NVIDIA HGX Sort-Flow Verifier
- **Architecture:** Independent clean-room reconstruction (built on Alexander's own time after leaving SMS Infocomm; private repo on `matrixbuilderops`, walkthrough available on request) of an NVIDIA HGX diagnostic sort flow (`System Check → BBX → FCT → RIN → IST`).
- **Measured Result:** Replayed against `10` real H100 boards: matched factory disposition **`10/10`**, reproduced the closed-source vendor FPGA register CSV (`0x4C/0x4D/0x4E`) to an **identical MD5**, and caught **two boards shipped as BBX Pass while carrying `8` row-remaps**.
- **Footprint:** Private repo (`matrixbuilderops`) · `18,877` Python + `11,185` Shell + `669` HTML + `350` C lines · `140` commits · zero proprietary NVIDIA binaries
