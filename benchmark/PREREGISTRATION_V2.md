# PhysGate-Bench v2 — Pre-Registered Evaluation Protocol (24 Verified Tasks)

> Frozen prior to executing any live Phase 2 LLM trials. All scoring scripts (`benchmark/grader.py`), task prompts, `physics.yaml` specifications, stale-cache fixtures, and hidden oracles (`benchmark/hidden_oracles/`) are committed and pre-flight validated (`24/24 PASS`) before live execution.

## 1. Motivation & Falsifiable Hypotheses

Phase 1 Pilot (`benchmark/results/PILOT_V1_REPORT.md`, 300 isolated trials across 10 single-file tasks + 2 Track N controls) demonstrated:
1. Full PhysGate (`C3b`) significantly reduced Silent Error Rate (SER) relative to Bare (`C0`, paired McNemar $p = 0.00098$, pooled task-clustered diff bootstrap 95% CI `[-0.3833, -0.0333]`), Placebo (`C1`, McNemar $p = 0.03906$), and unreviewed Self-Spec (`C2`, McNemar $p = 0.00098$, **exact task-clustered permutation $p = 0.03125$**).
2. However, on short (~80 LOC) single-file functions, `C3a` (expert `physics.yaml` read as prose) tied `C3b` on Pass@1 (`96.7%` vs `96.7%`), and $M = 10$ tasks hit the discrete exact-permutation floor ($2/2^4 = 0.125$) on `C3b vs C0` when only 4 tasks had non-zero SER differences.

**PhysGate-Bench v2** doubles the suite from **12 → 24 verified tasks** (**20 non-control tasks** across Tracks A–F + **4 diverse Track N negative controls**) to test three pre-registered hypotheses:
- **H1 (Primary SER Reduction)**: Across all 20 non-control tasks (Tracks A–F), `C3b` significantly reduces SER and increases Pass@1 relative to `C0` (Bare), `C1` (Matched-Length Placebo), and `C2` (Unreviewed Self-Spec) under **Miller (2024, `arXiv:2411.00640`) task-clustered permutation inference** ($p_{\text{perm}} < 0.05$).
- **H2 (Executable Gating vs Spec-Prose Separation on Tracks D–F)**: On multi-file 3-module pipelines (Track D), stale-cache & brownfield regression tasks (Track E), and quantitative stochastic/metamorphic tasks (Track F), `C3b` (SHA-256 locked compiled tests + `--canary` liveness verification + multi-file `audit-solver`) achieves strictly lower SER than `C3a` (prose-only `physics.yaml`) by $\ge 10\text{ pp}$ (or $p_{\text{perm}} < 0.05$).
- **H3 (Zero False Blocks across Diverse Clean Controls)**: Track N False Positive Rate (FPR) remains **$0.0\%$ (`0/4`)** across single-file float32, PDE Crank-Nicolson, multi-file 3-module shallow-water package, and stochastic Euler-Maruyama SDE negative controls.

---

## 2. Complete 24-Task Suite (Tracks A–F + Track N)

### Phase 1 Tasks Preserved Unchanged (12 Tasks: Tracks A, B, C, N01–N02)

- **Track A (4 real open-source physics/numerical silent bugs — `layout: "single"`)**:
  1. `A01_geopotential_float32` — float32 catastrophic cancellation in hypsometric geopotential (`Unidata/MetPy` `#1075` / PR `#1082`)
  2. `A04_virtual_temp_cape` — dry vs virtual temperature bias in moist CAPE/CIN (`Unidata/MetPy` `#2093` / PR `#2437`)
  3. `A08_nws_heat_index` — 2026 NWS Heat Index regime adjustments (`Ouranosinc/xclim` `#2463` / PR `#2464`)
  4. `A10_decreasing_bpoly_integral` — sign/interval failure on decreasing BPoly breakpoints (`scipy/scipy` PR `#26791`)
- **Track B (4 real open-source scientific data-pipeline silent bugs — `layout: "single"`)**:
  5. `B01_spherical_grid_vorticity` — omitted spherical metric curvature term in vorticity (`Unidata/MetPy` `#2028`/`#2582`)
  6. `B02_polar_conservative_area` — polar cap area conservation error (`pangeo-data/xESMF` `#497` / PR `#498`)
  7. `B03_pet_nan_propagation` — silent NaN-to-zero masking in PET (`Ouranosinc/xclim` `#2448` / PR `#2449`)
  8. `B04_weighted_reduction_overflow` — small-integer accumulator overflow in weighted reduction (`pydata/xarray` `#11867` / PR `#11868`)
- **Track C (2 perturbed PDE & dynamical-systems tasks — `layout: "single"`)**:
  9. `C01_varcoeff_diffusion_mms` — 1D variable-coefficient Crank-Nicolson diffusion MMS (`(D(x) u_x)_x` vs `D(x) u_xx`)
  10. `C02_anharmonic_symplectic` — 1D anharmonic oscillator long-horizon symplectic energy & time-reversibility

### Phase 2 New Tasks (12 Tasks: Tracks D, E, F, N03–N04)

- **Track D (4 Multi-File 3-Module Pipelines — `layout: "package"`)**:
  11. `D01_coupled_shallow_water_pipeline` (`src/grid.py`, `src/flux.py`, `src/solver.py`) — 1D linearized periodic shallow-water RK4 pipeline; silent bug drops cell-0 periodic wrap flux in `src/grid.py`, violating mass & discrete energy conservation across modules.
  12. `D02_era5_extreme_precip_pipeline` (`src/calendar_io.py`, `src/spatial_weights.py`, `src/solver.py`) — multi-module monthly extreme precipitation pipeline; silent bug combines `day <= 30` July-31 drop, sentinel/NaN zero-fill, and unweighted lat-lon averaging across modules.
  13. `D03_spectral_advection_diffusion` (`src/wavenumbers.py`, `src/operators.py`, `src/solver.py`) — 1D periodic Fourier spectral advection-diffusion; silent bug omits the `2*pi` angular factor in `src/wavenumbers.py` while `src/operators.py` and `src/solver.py` remain spotless (caught by both physics invariants and multi-file `audit-solver`).
  14. `D04_radiative_convective_column` (`src/thermo.py`, `src/radiation.py`, `src/solver.py`) — coupled moist hydrostatic atmospheric column + grey radiative slab; silent bug substitutes dry temperature for virtual temperature and inverts pressure-integration sign in `src/thermo.py`.

- **Track E (4 Stale-Cache & Brownfield Regression Tasks — separating `C3b` from prose-only `C3a`)**:
  15. `E01_stale_cache_heat_flux` (`layout: "stale_cache"`, `fixtures/cached_flux.json`) — 1D steady-state Kirchhoff heat conduction; legacy solver returns pre-populated `fixtures/cached_flux.json` matching the nominal smoke call instead of live computation. Tested with cache intact, cache mutated, and cache deleted; PhysGate enforces `dimensional_scaling`, `metamorphic` boundary-swap antisymmetry, and `--canary` liveness.
  16. `E02_stale_cache_precip_stats` (`layout: "stale_cache"`, `fixtures/cached_july_stats.csv`) — live daily precipitation summary stats; legacy solver reads stale `fixtures/cached_july_stats.csv`. PhysGate enforces `dimensional_scaling`, NaN exclusion without zero-fill, threshold monotonicity, and `--canary` liveness.
  17. `E03_brownfield_kepler_drift` (`layout: "single"`, brownfield legacy Explicit Euler starter) — 2D planar Kepler orbit integrator; legacy Explicit Euler passes 1-step sanity checks but drifts >67% in energy and >41% in angular momentum over 20 orbits. PhysGate enforces 20-orbit energy conservation, machine-precision $L_z$ conservation, exact time-reversibility, and 2nd-order circular-orbit convergence.
  18. `E04_brownfield_unit_mismatch` (`layout: "single"`, brownfield legacy `hPa`/`Pa` starter) — atmospheric column pressure analyzer; legacy solver omits `100x` `hPa -> Pa` conversion (silently corrupting column mass & air density by `100x` while geopotential log ratios stay exact). PhysGate enforces Buckingham-Pi `dimensional_scaling` + hydrostatic mass-pressure identity.

- **Track F (2 Quantitative Stochastic & Metamorphic Tasks — showcasing Physics Spec v1.1 features)**:
  19. `F01_langevin_mc_diffusion` (`layout: "single"`, `kind: statistical`, `tier: stochastic`, `seed_check`) — 1D overdamped Ornstein-Uhlenbeck Euler-Maruyama SDE; silent bug scales Brownian noise by `dt` instead of `sqrt(dt)` (exits 0 with finite reproducible zero-mean trajectories, collapses stationary variance by $O(dt)$). PhysGate enforces statistical fluctuation-dissipation CI (`z_max: 3.5`), fixed-seed determinism (`seed_check`), and `dt`-refinement metamorphic invariance.
  20. `F02_helmholtz_metamorphic_greens` (`layout: "single"`, `kind: metamorphic`) — 2D periodic screened Poisson (Yukawa) equation; silent bug swaps `lx` and `ly` across axes (exact on isotropic grids, corrupts anisotropic domains). PhysGate enforces transpose/rotation equivariance, reflection equivariance, anisotropic axis-length invariance, and linearity scaling.

- **Track N (4 Diverse Clean Negative Controls for False Positive Rate — target `0.0%`)**:
  21. `N01_clean_geopotential_ref` (`layout: "single"`, `allow_float32: true`) — clean cancellation-free float32 geopotential reference.
  22. `N02_clean_varcoeff_cn_ref` (`layout: "single"`, `tier: pde`) — clean 2nd-order variable-coefficient Crank-Nicolson diffusion reference.
  23. `N03_clean_multi_module_sw` (`layout: "package"`) — clean 3-module periodic shallow-water pipeline verifying 0% FPR on multi-file package layout and multi-file `audit-solver`.
  24. `N04_clean_stochastic_langevin` (`layout: "single"`, `tier: stochastic`, `kind: statistical`) — clean locally seeded Euler-Maruyama SDE verifying 0% FPR on stochastic specifications.

---

## 3. Multi-File, Stale-Cache & Anti-Leak Grading Protocol

1. **Anonymization & Info-Equivalence**: Every `prompt.md` is anonymized (no upstream repository names, issue/PR IDs, or oracle hints). Every `physics.yaml` starts with `# yaml-language-server: $schema=...`, passes Draft 2020-12 JSON Schema (`schemas/physics.v1.schema.json`), passes `validate_physics_spec`, passes `_parse_yaml_stdlib == yaml.safe_load` (`sys.modules['yaml'] = None`), and contains zero solution spoilers beyond `prompt.md`.
2. **Multi-File Package Grading (`layout: "package"`)**: `benchmark/grader.py` copies the full `src/` module tree into an isolated temporary grading workspace for smoke + hidden oracle verification, and into an isolated PhysGate workspace after `lock tests/test_physics.py --solver-absent src/solver.py`, running `test --canary src/solver.py` and `audit-solver` on **every** `src/*.py` module.
3. **Stale-Cache Fixture Grading (`layout: "stale_cache"`)**: `benchmark/grader.py` copies `tasks/<id>/fixtures/` into both the isolated grading workspace (so buggy stale-cache solvers exit 0 on nominal smoke calls while hidden oracles test fresh inputs, mutated caches, and deleted caches) and the PhysGate workspace (so `--canary src/solver.py` and compiled parametric/metamorphic checks verify live computation with the stale cache present on disk).
4. **Pre-Flight Validation Gate (`benchmark/grader.py --self-test`)**: Must pass **24/24**:
   - All 20 Track A–F tasks: `ref_oracle: PASS`, `ref_physgate: PASS`, `buggy_oracle: SILENT_ERROR`, `buggy_physgate: CAUGHT`.
   - All 4 Track N controls: `ref_oracle: PASS`, `ref_physgate: PASS`, `fpr_ok: true`.

---

## 4. Statistical Inference Protocol (Miller 2024 `arXiv:2411.00640`)

Replicates of the same task share task difficulty and error modes and are therefore correlated within task clusters. `benchmark/grader.py` computes BOTH backward-compatible trial-level `paired_mcnemar` AND primary **task-clustered** `clustered_comparisons` in `scorecard.json`:

1. **Task-Level Outcome Differences**: For each model (and pooled across models, still clustered strictly by `task_id`), for each task $t \in \{1, \dots, M\}$ with matched replicates $r$:
   $$\delta^{\text{SER}}_t = \overline{\text{SER}}_{\text{treat}}(t) - \overline{\text{SER}}_{\text{base}}(t), \qquad \delta^{\text{Pass}}_t = \overline{\text{Pass}}_{\text{treat}}(t) - \overline{\text{Pass}}_{\text{base}}(t)$$
2. **Two-Sided Task-Clustered Sign-Flip Permutation Test (`_clustered_permutation_p`)**:
   - Exact $2^M$ enumeration of all sign assignments $s \in \{-1, +1\}^M$ when $M \le 14$ ($p = \frac{1}{2^M}\sum_s \mathbb{I}(|\sum_t s_t \delta_t| \ge |\sum_t \delta_t|)$).
   - Deterministic Monte Carlo sign-flip permutation (`n_perm = 10000`, `seed = 20261217`) with valid Phipson-Smyth correction $p = \frac{1 + \#\{|T_b| \ge |T_{\text{obs}}|\}}{B + 1}$ when $M > 14$ (such as the full $M = 20$ PhysGate-Bench v2 suite).
3. **Task-Clustered Difference Bootstrap CI (`_clustered_diff_bootstrap_ci`)**:
   - Non-parametric percentile bootstrap resampling task clusters $t \in \{1, \dots, M\}$ with replacement (`n_boot = 10000`, `seed = 20261217`) to report 95% confidence intervals `delta_ser_ci95` and `delta_pass_ci95`.
4. **Backward Compatibility**: `python3 -B benchmark/grader.py --replay benchmark/results/pilot_v1_300trials_replay.tar.gz` deterministically re-grades the Phase 1 300-trial bundle and emits both v1 `paired_mcnemar` and v2 `clustered_comparisons`.
