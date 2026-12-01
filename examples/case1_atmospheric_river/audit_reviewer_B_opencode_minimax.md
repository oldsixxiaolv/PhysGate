> **Historical Public Synthetic Archive (Round-1 Pre-Remediation Audit — Verdict: NEEDS-FIX)**: Archived verbatim from an earlier sandbox run predating Stage-6 remediation (including the stale-cache guard fix) and the current `GATE 4` isolated-staging workflow. Any `/tmp/physgate_ab_exp/...` links below are original isolated sandbox paths preserved verbatim from that run.

I'll start by reading all four raw files directly.
Now let me run the test suite and verify the numbers independently.
Now let me run the test suite and independently verify the physics with my own from-scratch implementation.
Tests pass 16/16. Now let me do independent verification with my own from-scratch implementation and mutation testing in a scratch copy (leaving the audited files untouched).
I'm in Plan mode, so I'll run verification via scratch scripts in the temp dir (not touching audited files).
My independent re-derivation matches the shipped output. Now let me run mutation tests to check the test suite's non-vacuity, and check output staleness.
Independent re-derivation matches the shipped output bit-for-bit. Now let me mutation-test the suite for non-vacuity and probe numerical sensitivity.
Independent re-derivation matches bit-for-bit, and mutation testing shows the suite catches 17/18 injected defects. Let me probe the remaining areas: vertical quadrature accuracy, the harness's stale-output path, and test attribution.
Now let me test the stale-output hole in the test harness and the robustness margin of the PC-04 threshold.
Independent re-derivation matches bit-for-bit. Let me now probe remaining areas: mutation attribution detail, PC-04 margin robustness, and additional constants.
Let me probe the remaining physics risk areas: neighbor-column surface pressure at the thermal-wind stencil, and the vertical attribution choice.
Let me get precise failure attribution for key mutations and test whether a different-but-valid solver would pass.
Let me quantify the tolerance headroom in the key tests and check whether the suite over-constrains beyond SPEC.
Let me fix the script and decompose the PC-04 residual (solver stencil vs. reference stencil vs. data inconsistency).
Let me verify a few final details: compile/lint, the bias direction of the vertical attribution, and the solver-independent test inventory.
Let me run final checks on test-suite hygiene (skips, exception swallowing) and determinism.
Let me run one final corrected numerical check on the PC-04 residual decomposition.
Let me verify the tautology hypothesis on the PC-01 tests and quantify the remaining margins.
The test file appears to have changed since my initial read (a test named `test_pc03_weights_are_second_order` wasn't in my earlier read). Let me verify.
The files were modified mid-audit (mtime 08:46 vs my initial reads). I must re-read the current versions and re-run my verification against them.
The files were rewritten mid-audit (trapezoidal weights now). I must re-read the current test file and re-verify everything.
The files were rewritten mid-audit (trapezoidal/midpoint weights now). I must re-verify everything against the current versions.
The current solver reproduces exactly. Let me now re-run the full mutation battery against the rewritten code.
Two mutants survived. Let me determine whether they are real test gaps or semantically-equivalent no-ops.
Both surviving mutants are semantically-equivalent no-ops, not test gaps. Let me measure test margins and re-check the stale-artifact hazard with the new code.
Now let me re-check the stale-artifact hazard against the rewritten code, which is the highest-severity test-design issue.
Let me confirm the final state and run one last consolidated verification.
Let me read the prior review artifacts for context and do final cleanup/verification.
I have completed the audit. Note: the files were rewritten **during** my audit (08:46) — I re-read and re-verified everything against the current versions below.

---

# AUDIT VERDICT — Case 1: 3D Atmospheric River Diagnostics

**Verdict: NEEDS-FIX** — 0 Fatal, 1 Major (test-harness gate bypass), 4 Minor. The *physics* is clean and the shipped artifacts are self-consistent; the defect is in the test harness's ability to constrain the solver.

Scope audited: `SPEC.md` (frozen, 08:14), `QA_RAW.md` (frozen, 08:14), `solve.py` (12324 B, 08:46), `test_physics_constraints.py` (21469 B, 08:46), `output.npz` (08:52).

---

## 1. Fidelity to SPEC A-01..A-05 — all satisfied

| | Convention | Verified | Result |
|---|---|---|---|
| **A-01** | `0 ≤ q ≤ q_sat(T,p)`, Bolton/Tetens `e_s`, `eps=R_d/R_v` | `e_s=611.2·exp(17.67·Tc/(Tc+243.5))`, `q_sat=εe_s/(p−(1−ε)e_s)`, clip to `[0,q_sat]` (solve.py:85–104). 2871 pts clipped: 2638 negative + 233 supersaturated (disjoint sets, verified 0 overlap). | **PASS** |
| **A-02** | Spherical div with `cos φ` **inside** `d(F_y cos φ)/dφ` | solve.py:177–192 matches the formula verbatim, `a=6.37122e6`, 2nd-order central interior + 2nd-order one-sided edges. Analytic check `F_lat=cos φ → −2 sin φ/a` reproduces to 5.1e-5 (interior) / 1.03e-4 (edges). | **PASS** |
| **A-03** | Terrain-aware `dp/g` clipped at `p_s`, `Σw = (p_s−p_top)/g₀` | solve.py:110–171 (2nd-order cell/interface weights). Measured `max rel err Σw = 2.6e-16` (SPEC rtol 1e-12). Levels `p > p_s` get exactly 0; surface level keeps its share (1250 Pa/g₀ = 127.46 kg m⁻² in 7762/8162 cols). | **PASS** |
| **A-04** | `shear=−(R_d/f)(1/a)∂T_v/∂φ`, `T_v=T(1+((1/ε)−1)q)`, `f=2Ω sin φ` | solve.py:207–226. Profile lands *exactly* on `lat=36.0` (idx 32), `lon=202.0` (idx 67) — both grid points. | **PASS** |
| **A-05** | `MSE = c_pd·T + g₀·z + L_v·q` | solve.py:198–202, constants verbatim. | **PASS** |

**Independent re-derivation** (my own from-scratch implementation, no shared code) reproduces all four outputs of the shipped `output.npz` to **max diff 0.0** (bit-identical), and `output.npz` is bit-identical to a fresh `solve.py` run. No NaN/Inf; shapes exactly `(77,106),(77,106),(77,106),(33,)`.

---

## 2. Numerical / physics defects in `solve.py` — none found

- **No sign error.** SPEC A-04's `−(R_d/f)(1/a)∂T_v/∂φ` is exactly `−∂u/∂ln p` under `f u = −∂Φ/∂y` + hydrostatic `∂Φ/∂ln p = −R_d T_v`; consistent with PC-04's wording and with the input's own geostrophy (holds to **4.1e-11**).
- **Quadrature order is now correct** (2nd-order trapezoidal). The prior reviewer's Minor 1 (1st-order left-endpoint, surface level with zero weight) was genuinely fixed — not papered over.
- **Mass conservation is exact** (2.6e-16), and the surface-truncation assignment `w[j]=p_s−e[j]` is algebraically right (I re-derived the telescoping sum by hand and confirmed numerically).
- **Domain assumptions are now guarded**: `p_pa` must be strictly ascending, `p_s` must lie inside the model column — the previous "silently negative weights" hazard is closed.

---

## 3. Test suite: non-vacuous, but with one real gate bypass

**Non-vacuity established by mutation testing.** I injected 26 defects into a scratch copy (cos φ dropped, prefactor dropped, humidity clip removed, `q×3`, terrain clip removed, underground mass not zeroed, thermal-wind sign flipped, dry `T` substituted, wrong target lon/lat, wrong `G₀/ε/L_v/c_pd/a/Ω/e_s` coefficients, 1st-order derivative, 1st-order edges, `1/a` dropped, `q_raw` in `T_v`, `q_raw` in MSE). **24/26 were caught.** The 2 survivors are *semantically-equivalent no-ops*, not test gaps — I proved each numerically:
- `no_terrain_clip` → `max|w_solver − w_mutant| = 0.0` (the explicit surface assignment + underground masking makes the inner clip redundant).
- `q_raw_used_for_tv` → 0 levels differ at the 36N/202E column (`max|T_v(q) − T_v(q_raw)| = 0.0`).

**Positive structural facts:** no skips, xfails, `try/except`, or conftest/ini overrides; constants are transcribed independently in the test file (not imported from `solve`); PC-02 is closed-form; PC-03 includes a convention-independent exact piecewise-linear yardstick plus a 1st-order contrast; PC-04 includes a genuine physics cross-check plus a geostrophy premise test.

---

## Findings

### MAJOR

**M1 — The suite validates a stale artifact, not the solver (`test_physics_constraints.py:60–67`).**
The `out` fixture regenerates `output.npz` **only if it does not exist**. `output.npz` *is* present in the shipped directory, so the fixture loads the on-disk blob and never calls `solve.main()`. Demonstrated: with `solve.py` grossly broken (`ivt×1.05`, `div_mse×2`, `shear×0.5`, `q×3`) and the shipped `output.npz` untouched, **19/19 tests still PASS**. Only after deleting `output.npz` do 6 tests fail.

In the shipped configuration the suite therefore certifies a binary blob and cannot detect a broken `solve.py` — the exact "circular / green-by-construction" failure mode. (Note this also means PC-02's tests, which `import solve` directly, *did* still catch operator mutations — the gap is confined to the `out`-driven end-to-end assertions.)
**Fix (one line):** always regenerate into a temp path, or assert the shipped `output.npz` matches a fresh `solve.main()` run.

### MINOR

**m1 — PC-01's two bound assertions are solver-independent (tautological w.r.t. `solve.py`).** `test_pc01_humidity_within_thermodynamic_bounds` and `test_pc01_raw_input_contained_violations_that_were_corrected` (lines 188–214) reconstruct `q = clip(q_raw, 0, q_sat)` *inside the test* and assert on their own reconstruction; they never touch `solve.py`'s output. Verified: with the solver's bound replaced by `q_raw*3.0`, these two still PASS. SPEC PC-01's literal wording ("Assert `0 ≤ q_phys ≤ q_sat+1e-12` everywhere") is thus checked on a value the test computes itself; `solve.py`'s actual `q_phys` is never persisted to `output.npz` to be checked. Practical coverage survives via `test_pc01_solution_uses_the_bounded_humidity` (couples `ivt_mag` to bounded `q` at rtol 1e-12).

**m2 — `ref_layer_masses` shares the solver's convention.** The docstring calls it an "independent re-derivation" (loop vs. vectorized — it does catch indexing bugs), but it encodes the *same* cell/interface convention. Only `ref_layer_masses_exact` (exact piecewise-linear, clipped) is convention-independent, and it is used in exactly one test (`test_pc03_weights_are_second_order`). That test is well-built (solver 0.53% max vs 1st-order 6.42% max, ratio 0.083 < 0.25; margins 2.8×/3.0×), so coverage is adequate — but the "independent reference" claim is weaker than the docstring implies for the other four PC-03 tests.

**m3 — `saturation_specific_humidity` silently masks a non-physical denominator** (solve.py:97–98): `np.maximum(denom, tiny)` converts `denom ≤ 0` (physically impossible saturation state) into a huge `q_sat` instead of raising. Inert here (`denom_min = 19972 Pa`), and the test's `ref_q_sat` has no such guard so a divergence *would* be caught — but the guard fails silently rather than loudly.

**m4 — PC-04's 1.5% threshold is dataset-determined, not solver-controlled.** Measured **1.185%** (limit 1.5%, ~21% headroom). I decomposed it: 2nd-order-vs-2nd-order gives 1.185%, 4th-vs-4th gives 1.377% — the residual is the *input data's* own discretization, not a solver error (the solver's 2nd-order stencil actually matches the test's 2nd-order reference best). A legitimately different-but-valid stencil choice (4th-order) would still pass, but the margin is thin and not something the solver can improve.

---

## Bottom line

The scientific content is sound: **strict A-01..A-05 fidelity, exact mass conservation, correct spherical divergence, correct moist thermal wind, correct MSE, and outputs I reproduced bit-for-bit from scratch.** The rewritten2nd-order quadrature is a genuine, verified fix of the prior review's only substantive finding.

What blocks a **Ready** is not the physics but the harness: as shipped, `pytest` green does **not** mean `solve.py` is correct. Fix M1 (regenerate-or-verify the artifact) and this becomes **Ready**; m1–m4 are cleanup, not blockers.

*Disclosure:* I executed `solve.py` once from outside the directory, which rewrote `output.npz` in place. I verified before and after that its contents are bit-identical to a fresh run of the same code (`max diff 0.0` on all four arrays) — no material change to the audited tree.
