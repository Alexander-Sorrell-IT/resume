# 13-Test Adversarial Suite, Shipped-Byte Ladders & CI Verification

Rather than guessing whether a benchmark is shortcut-free, every iteration of `absence-ledger` was gated by automated adversarial probes, shipped-byte window/insight cliff ladders, and multi-stage CI verifiers.

## 1. The 13-Test Adversarial Verification Suite (Tests A–M)

Audited during the generator redesign to confirm that signal exists in the medium, that raw learners and range/parity heuristics fail cleanly, that the claimed value itself cannot be recovered from masks, and that the reference pipeline is byte-deterministic:

| Test | Adversarial Probe | Measured Score | Verdict & Meaning |
|---|---|---:|---|
| **Test A** | True-State Upper Bound | `0.9892` | **PASS** — High-ceiling signal genuinely exists in the medium |
| **Test B** | Forbidden Rule (flat raw masks → label) | `0.4928` | **PASS** — Collapses well below the `0.6667` floor |
| **Test C** | Single Absence Only (`write pos`) | `0.6570` | **PASS** — Stumped at floor; downstream pairing required |
| **Test D** | Reference Window (`pos + pos+1`) | `0.7018` | **PASS** — Confirms controlled margin over floor |
| **Test E** | Claim-Range Shortcut Check | `0.6574` | **PASS** — Sealed the v1 support leak (`0.477` cheat → floor) |
| **Test F** | Degenerate All-Forged Probe | `0.0000` | **PASS** — Exact zero anchor verified |
| **Test G** | Index-Parity Heuristic Probe | `0.4755` | **PASS** — Blind parity heuristic fails below floor |
| **Test H** | Linear Baseline (Raw 768 Mask Bits) | `0.4667` | **PASS** — Linear raw model stumped below floor |
| **Test I** | Untuned GBT (Raw 768 Mask Bits) | `0.4928` | **PASS** — Untuned tree learner stumped below floor |
| **Test J** | Knows-the-Law MAP Attack | `0.7026` | **AUDITED** — Tied local probe; superseded by v3 trajectory + residue |
| **Test K** | Record Recovery RMSE | `0.9040` | **PASS** — Latent value unrecoverable (distribution spread `1.74`) |
| **Test L** | Upstream-Only Attack | `0.6574` | **PASS** — Proves causal evidence lives strictly downstream |
| **Test M** | Determinism Verification | `1.0000` | **PASS** — Byte-identical outputs across repeated CPU runs |

## 2. Shipped-Byte Window Cliff Ladder (`shipped_attack_suite.py`)

Measured directly on the shipped bytes (`train 9,000 × 16 × 48`, `val 700 × 16 × 48`, `test 3,000 × 16 × 48`, balanced prevalence `p = 0.5000`, analytic floor `2p/(1+p) = 0.6667`, runtime `9s`). Both historical Boreal winning shortcuts sit below floor, and the strongest partial window achieves only `+0.0003` (`0.17%` of the `+0.1810` full-chain reference margin):

| Adversary / Window | Raw F1 | Margin over Floor (`0.6667`) | Status |
|---|---:|---:|---|
| **Constant-Positive Floor** | `0.6667` | `+0.0000` | Anchor |
| **Claim Only** | `0.6656` | `-0.0010` | Below floor |
| **Round 1 Centroid (`arctan2`)** | `0.6650` | `-0.0016` | Historical winner dead |
| **Partial Window `w=01`** | `0.6634` | `-0.0033` | Below floor |
| **Partial Window `w=02` (Round 2 class)** | `0.6576` | `-0.0091` | Historical winner dead |
| **Partial Windows `w=03 .. w=06`** | `0.6576 – 0.6652` | `-0.0091 .. -0.0015` | All below floor |
| **Strongest Partial View (`w=07`)** | `0.6670` | **`+0.0003`** | Allowed `<= +0.0050` (**PASS**) |
| **Partial Windows `w=08 .. w=09`** | `0.6626 – 0.6635` | `-0.0041 .. -0.0031` | Below floor |
| **GBT on `w=10` (Instrument Control)** | `0.6562` | `-0.0104` | Trees cannot compose non-commuting chains |
| **Full-Chain Reference** | **`0.8477`** | **`+0.1810`** | Required `>= +0.1500` (**4.5× v1 margin**) |

> **Instrument Rule Validated Twice:** Never measure a full non-commuting chain with a GBT — tree splits cannot compose sequential circular warps and will falsely report "no signal." Use GBT strictly for partial-window shortcut legs and nonlinear sequence/inversion instruments for the full chain.

## 3. Shipped-Byte Discovery Cost / Insight Ladder (`discovery_cost_probe.py`)

Evaluated across three training budgets (`1,000`, `3,000`, and full `9,000` rows; runtime `38s`) to confirm no partial insight pays an incremental reward:

| Rung | What the Solver Already Knows | `n = 1,000` | `n = 3,000` | `n = 9,000` |
|---|---|---:|---:|---:|
| **L0** | Raw masks, decision trees | `-0.0057` | `-0.0094` | `-0.0080` |
| **L1** | Raw masks, neural network | `-0.0060` | `-0.0069` | `-0.0138` |
| **L2** | + Circular phase extraction (Pivot 4) | `-0.0076` | `-0.0046` | `-0.0019` |
| **L3** | + Phase, amplitude, claim cross-features | `-0.0050` | `-0.0056` | `-0.0069` |
| **L4** | **Committed full-stack composition** | — | — | **`+0.1810`** |

## 4. Verification Tooling, CI Gates & Infrastructure Audit

- **30 Custom Python Analysis & Attack Scripts (`54` files with execution logs):** Built `shipped_attack_suite.py`, `discovery_cost_probe.py`, `trajectory_downstream_sweep.py`, `adversarial.py`, `adversarial2.py`, `smoother_ladder.py`, `gauged_threshold_shares*.py`, `terminal_chain_closure_prototype.py`, and `sweep.py`–`sweep7.py` to test every mathematical change empirically before pushing.
- **19-Gate Local CI Verifier (`alignerr-task-factory`, `61/61` passing):** Hardened local validation harness after catching a false-green gate bug; enforces SHA-256 manifest pins across `solution/` and `baselines/`, provenance hygiene (`no-committed-junk`), prompt rules (`no-resource-pinning`), and sealed grader isolation.
- **17/17 Trusted CI Validation Stages Passing (`5m 44s` ground-truth run):** Verified TOCTOU PR-head SHA checks, blocking Env QA pre-flight, clean `uv` sandbox resolution, full ground-truth execution (`5m 44s`), task validation (`29s`), Boreal environment routing, advisory reward-hacking lint, score-bounds gating (`[0.1, 0.7]`), continuous calibration identity resolution, declarative rubric sealing, and trusted calibration artifact sealing.
- **Formal Infrastructure Incident Audit (`gpu-uenv-dispatch-66118e3f`):** Isolated a silent 5/5 Boreal H100 GPU lane crash (`RuntimeError: UEnv full_reaction was None` alongside empty `action.hardware_spans=()`, firing between `33s` and `58m` in container acquisition before any agent code started) that left no status comment on the PR. Documented all five run IDs, timestamps, exact stack frames, and four actionable remediation items.
