# Frontier Model Scoreboard & Live Rollout Autopsies (86 Meridian Rollouts)

Over a **62-day, 9-hour lifecycle** (Aug 14 – Oct 22, 2026), Labelbox Meridian logged **86 total rollout jobs** against `absence-ledger` across **64 task versions**, spanning five frontier model families plus the platform's own Trusted Grader.

## 1. Complete 86-Rollout Platform Breakdown (Aug 14 – Oct 22, 2026)

| Platform Lane | Model / Runner | Recorded Rollout Jobs | Role in Lifecycle |
|---|---|---:|---|
| **Boreal (CPU / GPU)** | `claude-fable-5-1` (CPU) & `claude-fable-5-1-gpu` (GPU) | **46** (`23` CPU + `23` GPU) | Primary red-team adversaries across v1–v3 hardening rounds |
| **Boreal (CPU / GPU)** | `claude-opus-5` (CPU) & `claude-fable-5-gpu` (GPU) | **14** (`7` CPU + `7` GPU) | Early Boreal V1–V14 validation runs (Aug 14–16) |
| **Boreal (CPU / GPU)** | `claude-opus-5-5` (CPU V62) & `claude-opus-5-5-gpu` (GPU V61) | **2** (`10` attempts total) | Post-v3 frontier evaluation runs (Oct 16–19, 43+ hrs compute on V62) |
| **Labelbox Trusted Grader** | `Labelbox` CPU verification runner | **15** | Ground-truth grading & continuous calibration audits |
| **RL Gym (CPU)** | `gemini-4-argon-high` | **3** | Post-v3 multi-family evaluation (`V1–V3`) |
| **RL Gym (CPU)** | `grok-4.7` | **2** | Post-v3 multi-family evaluation (`V1–V2`) |
| **RL Gym (CPU)** | `kimi-k3-max` | **2** | Post-v3 multi-family evaluation (`V1–V2`, up to `8h 23m` / run) |
| **RL Gym (CPU)** | `glm-5.3-max` | **2** | Post-v3 multi-family evaluation (`V1–V2`) |
| **Total** | **5 Frontier Model Families + Trusted Grader** | **86 jobs** | **62 Boreal + 15 Labelbox Trusted Grader + 9 RL Gym** |

## 2. Executive Scoreboard — Post-v3 Production Commit (`587180e`)

Following Alexander's final production commit (`587180e`), subsequent Meridian rollouts started by others evaluated five frontier model families over the `3,000`-row challenge, which was sealed at the time (the answers became public with the demo repo on Dec 29, 2026):

| Rank | Model / Runner | Version | Compute Lane | Per-Run Breakdown | Avg Score | Peak Score | Date |
|---:|---|---|---|---|---:|---:|---|
| 1 | **Claude Opus 5.5** | V62 | Boreal · CPU | Run 1: `66%` (`42.7ks`), Run 2: `67%` (`46.2ks`), Run 3: `66%` (`9.1ks`), Run 4: `66%` (`46.3ks`), Run 5: `65%` (`11.9ks`) | **66%** | **67%** | Oct 19, 2026 |
| 2 | **Labelbox Trusted Grader** | #15 | Labelbox · CPU | Run 1: `66%` | **66%** | **66%** | Oct 16, 2026 |
| 3 | **Claude Opus 5.5 GPU** | V61 | Boreal · GPU | Run 1: Failed, Run 2: `66%`, Run 3: `65%`, Run 4: `63%`, Run 5: `65%` | **65%** | **66%** | Oct 16, 2026 |
| 4 | **Gemini 4 Argon High** | V3 | RL Gym · CPU | Run 1: `61%`, Run 2: Failed | **61%** | **61%** | Oct 16, 2026 |
| 5 | **Grok 4.7** | V2 | RL Gym · CPU | Run 1: `38%`, Run 2: `37%`, Run 3: `28%` | **34%** | **38%** | Oct 16, 2026 |
| 6 | **Kimi k3 Max** | V2 | RL Gym · CPU | Run 1: `32%` (`5.3h`), Run 2: `33%` (`7.5h`), Run 3: `36%` (`8.4h` / `83` tool calls) | **34%** | **36%** | Oct 22, 2026 |
| 7 | **GLM 5.3 Max** | V2 | RL Gym · CPU | Run 1: `0%` | **0%** | **0%** | Oct 22, 2026 |

## 3. Live Agent Attack-Trajectory Autopsies

Full unrolled agent traces (`385,484` characters across `225` expanded step accordions) document exactly how frontier models probed the benchmark physics and where they plateaued:

### Kimi k3 Max (RL Gym V2, Run 3 — `8h 23m`, `83` Tool Calls, `307` Steps)

> *"There's a weak direct correlation between claim and masks at lag 1-2 (the 'fading residue'), which fades. The stronger evidence is the joint trajectory of the hidden state."*

> *"MLP with interactions: AUC 0.775, F1 0.75 — about the same as GBM classifier. So per-lag multiplicative interactions are captured, but not the trajectory. Need sequence modeling to track the state."*

> *"The BiGRU with late fusion of claim completely fails — it can't learn the interaction between claim and trajectory."*

> *"The GRU regressor gets R² 0.478 — same as GBM (~0.48-0.53), no better. So the sequence model is NOT extracting extra trajectory information for the point estimate."*

> *"Trained a 25-model ensemble (11 GRU + 14 Transformers) across 8 hours: AUC 0.8688, F1 0.8246 on validation, plateauing at 36% final task score."*

### Claude Opus 5.5 (Boreal V62 — 5 Runs Totaling 43+ Hours of Compute)

Claude Opus 5.5 identified the exact-cardinality DP mask sampler and attempted circular harmonic decomposition across all five runs (`9.1ks` to `46.3ks` per attempt). Even with 43+ hours of CPU compute, its scores clustered tightly at `65%–67%` (`66%` average, `67%` peak), held in check by the non-commuting circular warp and calibrated fading-residue boundary — confirming wide separation across frontier families (`0%` → `34%` → `61%` → `66%`) with zero trivial shortcut collapse.
