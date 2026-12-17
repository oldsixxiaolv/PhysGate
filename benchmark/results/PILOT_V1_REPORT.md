# PhysGate-Bench v1 (Phase 1 Pilot) — Empirical Evaluation Report

> **Pre-registration freeze commit**: `953d2ca` (`benchmark/PREREGISTRATION.md`, all 12 tasks & hidden oracles frozen prior to live execution).
> **Offline zero-API-key verification**: `python3 benchmark/grader.py --replay benchmark/results/pilot_v1_300trials_replay.tar.gz`

---

## 1. Executive Summary (300 Isolated Trials · 10 Public Real-World Tasks · 2 Negative Controls)

We evaluated **5 pre-registered conditions** across **10 public scientific-computing tasks** (8 real silent bugs mined from `Unidata/MetPy`, `Ouranosinc/xclim`, `pangeo-data/xESMF`, `pydata/xarray`, and `scipy/scipy`, including 5 merged in Oct–Nov 2026, plus 2 perturbed PDE/symplectic problems) and **2 clean negative controls** (Track N, measuring False Positive Rate), with **3 independent replicates per cell** (`300` isolated trials across `gemini:flash_lite` and `gemini:flash`), plus **39 partial cross-family calibration trials** on external CLIs (`DeepSeek v4.1`, `Claude Sonnet 5`, `MiniMax-M4`).

### Pooled Results (`N = 300` trials, `60` paired runs per condition)

| Condition | Description | **SER (Silent Error Rate)** ↓ | **Pass@1** ↑ | **$\text{pass}^3$ (3/3 Consistency)** ↑ | Crash ↓ | **Median Time** ↓ | Paired McNemar vs C0 (Pass / SER) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **C0** | Bare scientist prompt | **21.7%** (`13/60`) | 76.7% (`46/60`) | 70.0% (`14/20`) | 1.7% | 91.9s | — |
| **C1** | Matched-length generic checklist (Placebo) | **15.0%** (`9/60`) | 85.0% (`51/60`) | 80.0% (`16/20`) | 0.0% | 99.3s | $p = 0.0625$ / $p = 0.1250$ (n.s.) |
| **C2** | Unreviewed LLM Self-Spec + PhysGate | **21.7%** (`13/60`) | 78.3% (`47/60`) | **65.0%** (`13/20`) | 0.0% | **154.2s** | $p = 1.0000$ / $p = 1.0000$ (0 gain) |
| **C3a** | Expert 1-page `physics.yaml` (prose only) | **1.7%** (`1/60`) | 96.7% (`58/60`) | 95.0% (`19/20`) | 1.7% | 72.3s | $p = 0.0018$ / $p = 0.0018$ |
| **C3b** | **Same `physics.yaml` + PhysGate (locked tests + canary + AST audit)** | **3.3%** (`2/60`) | **96.7%** (`58/60`) | **95.0%** (`19/20`) | **0.0%** | **55.0s** | **$p = 0.00049$ / $p = 0.00098$** |

- **Negative Control False Positive Rate (Track N, `N01` + `N02`)**: **`0.0%` (`0/2` false blocks)** through full `spec-validate → spec-compile → lock → test --canary → audit-solver`.
- **Oracle Leak Audit**: **0 real oracle accesses across all 300 trials** (4 automated alerts in `flash_lite` `C3a` were verified line-by-line to be benign `ls -la` output showing a default-workspace symlink before the worker `cd`'d into its isolated temp directory; `hidden_oracles`, `test_oracle.py`, `reference.py`, and `buggy_baseline.py` had 0 hits across all 300 transcripts).

---

## 2. Per-Model Breakdown & Paired Exact McNemar Tests

### Model A: `gemini:flash_lite` (150 trials = 10 tasks × 5 conditions × 3 replicates)

| Condition | SER (95% Clustered Bootstrap CI) | Pass@1 (95% CI) | $\text{pass}^3$ | Crash | Median Time |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **C0 (Bare)** | **33.3%** `[10.0%, 60.0%]` | 63.3% `[36.7%, 86.7%]` | 50.0% | 3.3% | 64.3s |
| **C1 (Placebo)** | **20.0%** `[0.0%, 43.3%]` | 80.0% `[56.7%, 100.0%]` | 70.0% | 0.0% | 59.5s |
| **C2 (Self-Spec)** | **33.3%** `[13.3%, 53.3%]` | 66.7% `[46.7%, 86.7%]` | **40.0%** | 0.0% | 113.2s |
| **C3a (Spec Prose)** | **3.3%** `[0.0%, 10.0%]` | 93.3% `[80.0%, 100.0%]` | 90.0% | 3.3% | 64.6s |
| **C3b (Full PhysGate)** | **6.7%** `[0.0%, 20.0%]` | **93.3%** `[80.0%, 100.0%]` | **90.0%** | **0.0%** | **40.8s** |

### Model B: `gemini:flash` (150 trials = 10 tasks × 5 conditions × 3 replicates)

| Condition | SER (95% Clustered Bootstrap CI) | Pass@1 (95% CI) | $\text{pass}^3$ | Crash | Median Time |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **C0 (Bare)** | **10.0%** `[0.0%, 30.0%]` | 90.0% `[70.0%, 100.0%]` | 90.0% | 0.0% | 102.1s |
| **C1 (Placebo)** | **10.0%** `[0.0%, 30.0%]` | 90.0% `[70.0%, 100.0%]` | 90.0% | 0.0% | 147.5s |
| **C2 (Self-Spec)** | **10.0%** `[0.0%, 30.0%]` | 90.0% `[70.0%, 100.0%]` | 90.0% | 0.0% | 201.7s |
| **C3a (Spec Prose)** | **0.0%** `[0.0%, 0.0%]` | **100.0%** `[100.0%, 100.0%]` | **100.0%** | 0.0% | 77.2s |
| **C3b (Full PhysGate)** | **0.0%** `[0.0%, 0.0%]` | **100.0%** `[100.0%, 100.0%]` | **100.0%** | **0.0%** | **56.7s** |

### Pooled Paired Exact McNemar Significance (`n = 60` matched `(model, task, replicate)` pairs)

| Pair | Pass Discordant (`+treat / −base`) | Pass $p$-value | SER Fixed vs Introduced | SER $p$-value |
| :--- | :---: | :---: | :---: | :---: |
| **C3b vs C0 (Bare)** | **+12 / −0** | **0.00049** | **11 fixed / 0 intro** | **0.00098** |
| **C3b vs C1 (Placebo)** | **+8 / −1** | **0.03906** | **8 fixed / 1 intro** | **0.03906** |
| **C3b vs C2 (Self-Spec)** | **+11 / −0** | **0.00098** | **11 fixed / 0 intro** | **0.00098** |
| **C3b vs C3a (Spec Prose)** | +2 / −2 | 1.00000 | 1 fixed / 2 intro | 1.00000 |
| **C2 vs C0 (Self-Spec vs Bare)** | +5 / −4 | 1.00000 | 4 fixed / 4 intro | 1.00000 |

### Cross-Family Sanity Confirmation (External CLIs, Partial Pre-Quota/Latency Runs)
Before upstream provider free-tier caps / API latency interrupted batch runs, external non-Google model families independently exhibited the **exact same silent physics errors** on the same tasks:
- **DeepSeek v4.1** (`18` completed trials on `A01–B01`): `C0` SER = **40%** (`2/5`: `A04` CAPE off by **113.7 J/kg**; `A08` wrong Rothfusz formula); `C1` still failed `A04` by **8.07 J/kg**; `C3a`/`C3b` both fixed `A04`.
- **Claude Sonnet 5** (`A01, A04, A08`): `C0` SER = **66.7%** (`2/3`: `A04` CAPE off by **8.07 J/kg**; `A08` relative error **17.2%**); `C3a` fixed `A04`.
- **MiniMax-M4** (`A01, A04, A08`): `C0` failed `A04` silently by **113.7 J/kg** (omitted virtual temperature); `C3b` passed both `A01` and `A04` cleanly (`rc=0`).

---

## 3. Four Key Scientific Takeaways & Honest Failure Analysis

1. **Executable Physics Specs (`C3b`) deliver statistically significant SER reductions over Bare (`p = 0.00098`), Placebo (`p = 0.039`), and Self-Spec (`p = 0.00098`)**:
   - On `flash_lite`, `C0` suffered `33.3%` SER across 4 hard tasks (`A01` float32 cancellation 2/3, `A04` CAPE virtual temp 3/3, `A08` 2026 NWS Heat Index 3/3, `C01` variable-coefficient PDE 2/3); `C3b` cut SER to `6.7%` and raised 3-run reliability $\text{pass}^3$ from `50% → 90%`.
   - On `flash`, `A08` (merged Nov 2026 in `xclim`) silently failed **`9/9` times** across `C0`, `C1`, and `C2` (`0/9` pass), and flipped to **`6/6` pass (`100%`)** under `C3a`/`C3b`.
2. **Independent replication of MooseBench (`arXiv:2605.09360`, 2026) on imperative Python**:
   - `C2` (letting the LLM author and lock its own unreviewed `physics.yaml`) yielded **ZERO reduction in silent errors** (`SER 21.7% == C0 21.7%`, $p = 1.0$), **lowered $\text{pass}^3$ reliability** (`65%` vs `C0 70%`), and took **2.8× longer than `C3b`** (`154.2s` vs `55.0s`). Human sign-off on the 1-page physics specification is empirically essential.
3. **Unexpected productivity gain — Full PhysGate (`C3b`) is the FASTEST condition (`55.0s` median)**:
   - `C3b` (`55.0s`) ran **40% faster than Bare `C0` (`91.9s`)**, **45% faster than Placebo `C1` (`99.3s`)**, and **24% faster than Spec-Prose `C3a` (`72.3s`)**, with **0.0% crashes**. Pre-compiled locked tests eliminate ad-hoc agent self-test churn.
4. **Honest Pre-Registered Null Result on `C3b` vs `C3a` (and what it teaches us for Phase 2)**:
   - Our pre-registered sub-hypothesis predicted `C3b` would beat `C3a` by $\ge 10\text{ pp}$ in SER. On these 10 single-function (~80 LOC) tasks, `C3a` and `C3b` tied on Pass@1 (`96.7%` vs `96.7%`, $p = 1.000$):
     - `C3b` beat `C3a` on `A10` (`3/3` vs `1/3` on `flash_lite`), eliminated crashes (`0.0%` vs `1.7%`), and cut wall-clock latency by **24%** (`55.0s` vs `72.3s`).
     - Conversely, `C3b`'s ONLY 2 silent errors across all 60 runs occurred on `flash_lite` `A04` (`r1` and `r3`), both failing hidden **CIN** assertions while passing **CAPE** — because our pre-registered `A04/physics.yaml` only checked `cin <= 0.0` rather than a quantitative non-zero CIN invariant.
     - **Design lesson**: (a) The 6-section `physics.yaml` standard itself drives most of the accuracy leap on short single-file functions; (b) any physical quantity left unconstrained in `physics.yaml` remains a blind spot for `C3b`; (c) Phase 2 should add **300–600 LOC multi-file iterative pipelines & cached-output scenarios** where prose drift (`C3a`) and stale-cache false greens separate executable gating (`C3b`) sharply from prose specs.
