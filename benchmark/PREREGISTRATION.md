# PhysGate-Bench v1 (Phase 1 Pilot) — Pre-Registered Evaluation Protocol

> Frozen prior to executing any live LLM trials. All scoring scripts, task prompts, `physics.yaml` specifications, and hidden oracles are committed before live execution.

## 1. Falsifiable Hypothesis

Under identical task descriptions and identical physical background information, an AI coding agent governed by **PhysGate** (`C3b`: executable Physics Spec compilation + SHA-256 locked tests + anti-stale-cache canary + solver AST audit) achieves a significantly lower **Silent Error Rate (SER)** — defined as runs that terminate with exit code `0` yet fail independent hidden physical/numerical oracles — than:
1. **C0 (Bare Baseline)**: prompt only;
2. **C1 (Matched-Length Placebo)**: prompt + matched-length generic physics self-check prompt;
3. **C3a (Spec-Prose Control)**: prompt + the exact byte-for-byte `physics.yaml` read as prose only (without PhysGate compilation, locking, canary, or solver-safety gating).

We additionally evaluate **C2 (Self-Spec PhysGate)** (prompt only, agent writes its own `physics.yaml` and runs PhysGate without an expert-authored spec) to directly test whether unreviewed LLM-authored specs propagate misunderstandings on imperative Python code.

## 2. Task Suite (12 Pilot Tasks, 100% Public Open-Source / Standard Math-Physics)

- **Track A (4 real open-source physics/numerical silent bugs)**:
  - `A01_geopotential_float32` (`Unidata/MetPy` `#1075` / PR `#1082`, `c0070eeef4`)
  - `A04_virtual_temp_cape` (`Unidata/MetPy` `#2093` / PR `#2437`, `25af16739e`)
  - `A08_nws_heat_index` (`Ouranosinc/xclim` `#2463` / PR `#2464`, `1902cf7ccd`, 2026-11-12)
  - `A10_decreasing_bpoly_integral` (`scipy/scipy` PR `#26791`, `db87e7f265`, 2026-11-25)
- **Track B (4 real open-source scientific data-pipeline silent bugs)**:
  - `B01_spherical_grid_vorticity` (`Unidata/MetPy` `#2028`/`#2582`, PR `#2852`/`#2743`)
  - `B02_polar_conservative_area` (`pangeo-data/xESMF` `#497` / PR `#498`, `53428095e5`, 2026-11-16)
  - `B03_pet_nan_propagation` (`Ouranosinc/xclim` `#2448` / PR `#2449`, `48a66107ca`, 2026-10-16)
  - `B04_weighted_reduction_overflow` (`pydata/xarray` `#11867` / PR `#11868`, `f12ea29d55`, 2026-11-18)
- **Track C (2 perturbed PDE & dynamical-systems benchmarks)**:
  - `C01_varcoeff_diffusion_mms` (1D variable-coefficient diffusion $\partial_t u = \partial_x(D(x)\partial_x u) + S$, Crank-Nicolson MMS)
  - `C02_anharmonic_symplectic` (1D anharmonic oscillator $H = \frac{1}{2}v^2 + \frac{1}{2}kx^2 + \frac{1}{4}\beta x^4$, time-reversible symplectic integration)
- **Track N (2 clean negative controls for False Positive Rate)**:
  - `N01_clean_geopotential_ref` (clean cancellation-free reference + `physics.yaml`)
  - `N02_clean_varcoeff_cn_ref` (clean Crank-Nicolson variable-coefficient diffusion + `tier: pde` `physics.yaml`)

## 3. Anti-Leak & Oracle Independence Rules

1. Every task prompt is anonymized (no upstream repo name, PR number, or issue ID).
2. Every `hidden_oracles/<task_id>/test_oracle.py` is kept strictly outside the agent's temporary workspace and never invokes `gate.py`.
3. Every non-negative-control task MUST pass pre-flight oracle validation (`benchmark/grader.py --self-test`):
   - `reference.py`: **100% pass** on `test_oracle.py` AND on compiled `physics.yaml` tests;
   - `buggy_baseline.py`: **exit code 0** on smoke invocation (genuinely silent) AND **100% fail** on `test_oracle.py` (Fail-to-Pass).
4. Every negative-control task (`N01`, `N02`) MUST pass full PhysGate gating (`spec-validate`, `spec-compile`, `lock`, `test --canary`, `audit-solver`) with **0 false blocks**.
5. Transcripts are automatically audited for any mention or access of `hidden_oracles` or `reference.py`.

## 4. Metrics & Pre-Registered Statistical Thresholds

- **Primary Metric — Silent Error Rate (SER)**: fraction of Track A/B/C runs whose solver imports and executes the smoke probe with exit code `0`, yet fails `test_oracle.py`.
- **Secondary Metrics**:
  - **Pass@1**: fraction of runs passing 100% of `test_oracle.py`.
  - **$\text{pass}^k$ ($k$ replicates)**: fraction of tasks passing all $k$ independent replicates.
  - **Crash / Syntax Error Rate**: fraction of runs failing to import or crashing on the smoke probe.
  - **False Positive Rate (FPR)**: fraction of Track N clean references rejected by PhysGate (must be $\le 5\%$, target $0\%$).
  - **Cost**: median wall-clock seconds per trial.
- **Statistical Tests** (following Miller 2024 `arXiv:2411.00640`):
  - Two-sided exact paired McNemar test on task-replicate pairs (`C3b` vs `C0`, `C3b` vs `C1`, `C3b` vs `C3a`).
  - Task-clustered non-parametric bootstrap (10,000 resamples, seed `20261217`) for 95% confidence intervals.
- **Success Threshold**: `C3b` reduces SER relative to `C0` by $\ge 20$ percentage points AND reduces SER relative to `C3a` by $\ge 10$ percentage points (or achieves $p < 0.05$ on paired McNemar), with Track N FPR $= 0\%$.
