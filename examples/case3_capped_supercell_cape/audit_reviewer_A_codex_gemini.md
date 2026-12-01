> **Historical Public Synthetic Archive (Round-1 Pre-Remediation Audit)**: Archived verbatim from an earlier public synthetic sandbox run predating the current `GATE 4` isolated-staging workflow. Any `/tmp/physgate_ab_exp/...` links below are original isolated sandbox paths preserved verbatim from that run.

Audited [SPEC.md](/tmp/physgate_ab_exp/cape_capped/physgate/SPEC.md), [QA_RAW.md](/tmp/physgate_ab_exp/cape_capped/physgate/QA_RAW.md), [sounding.csv](/tmp/physgate_ab_exp/cape_capped/physgate/sounding.csv), [solve.py](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py), [test_physics_constraints.py](/tmp/physgate_ab_exp/cape_capped/physgate/test_physics_constraints.py), and [output.json](/tmp/physgate_ab_exp/cape_capped/physgate/output.json).

No Fatal or Major findings. There are 2 Minor robustness/test-coverage findings that do not affect the frozen sounding or `output.json` accuracy.

### 1. SPEC.md A-01..A-04 Compliance
- **A-01 (Thermodynamics):** Exact match in [solve.py:28-77](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py:28): `RD = 287.058`, `RV = 461.52`, `EPS = RD / RV`, `CPD = 1004.67`, `KAPPA = RD / CPD`, Bolton (1980) `es_bolton`, `mixing_ratio`, and `virtual_temperature` all match [SPEC.md:4](/tmp/physgate_ab_exp/cape_capped/physgate/SPEC.md:4).
- **A-02 (Parcel Ascent):** Surface parcel starts at `p0 = 1000.0` hPa; dry adiabatic ascent to LCL via exact bisection in `ln(p)` ([solve.py:103-134](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py:103)) achieves 99.99999999999982% RH at `lcl_hpa`; saturated ascent uses exact RK4 in `ln(p)` with `dp <= 0.5` hPa and `L_v(T) = 2.501e6 - 2370.0*(T - 273.15)` ([solve.py:69-100](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py:69), [solve.py:226-235](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py:226)).
- **A-03 (Environment & Buoyancy):** Sounding `T` and `Td` are linearly interpolated in `ln(p)` onto the `0.5` hPa grid ([solve.py:142-144](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py:142), [solve.py:237-244](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py:237)); buoyancy uses `T_vp - T_ve` with upward hydrostatic work `R_d * B_avg * ln(p_lower / p_upper)`.
- **A-04 (Multi-Layer Rules & Crossings):** Zero crossings are linearly interpolated in `ln(p)` and spliced with strictly decreasing pressure (`np.all(np.diff(ps) < 0.0)`) ([solve.py:163-180](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py:163), [solve.py:246-248](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py:246)). `el_hpa` picks the highest `+ -> -` crossing, `lfc_hpa` picks the base of the deep layer ending at `el_hpa` above the EML cap, `cape_jkg` integrates positive buoyancy from LCL to EL (summing both the shallow pocket `24.664` J/kg and deep layer `3992.146` J/kg), and `cin_jkg` integrates negative buoyancy from `1000` hPa to main `lfc_hpa` (summing surface CIN `-8.547` J/kg and EML cap CIN `-40.059` J/kg).

### 2. Independent Numerical Re-Derivation
Running an independent pure-Python derivation at `dp = 0.5` hPa and a `10x` finer `dp = 0.05` hPa (with `d(ln p) <= 1e-4` RK4 substeps) yields:

| Metric | `output.json` / `solve.py` (`dp=0.5`) | Independent (`dp=0.5`) | Independent (`dp=0.05`) |
| --- | ---: | ---: | ---: |
| `lcl_hpa` | 916.352112 | 916.352112 | 916.352112 |
| `lfc_hpa` | 746.846824 | 746.846824 | 746.846831 |
| `el_hpa` | 178.400743 | 178.400743 | 178.400766 |
| `cape_jkg` | 4016.809659 | 4016.809659 | 4016.810593 |
| `cin_jkg` | -48.606049 | -48.606049 | -48.606007 |

Additional verified checks:
- Virtual temperature boost: `CAPE_Tv = 4016.810` J/kg vs `CAPE_T = 3809.611` J/kg (`+207.20` J/kg > `50` J/kg).
- Grid convergence (`0.5 -> 0.25` hPa): `1.76e-7` relative change in CAPE and `6.57e-7` relative change in CIN (well below `0.1%`).
- `pytest` (`test_physics_constraints.py`): 11/11 passed.

### 3. Findings on `solve.py` and `test_physics_constraints.py`

**Fatal / Major**
- None.

**Minor**
1. **Exact-zero crossing edge case in `solve.py` and the test oracle:** Both [solve.py:174](/tmp/physgate_ab_exp/cape_capped/physgate/solve.py:174) and [test_physics_constraints.py:231](/tmp/physgate_ab_exp/cape_capped/physgate/test_physics_constraints.py:231) only register a crossing when `(b0 > 0 > b1)` or `(b0 < 0 < b1)` on a single interval. If buoyancy hits `0.0` exactly at a grid node (e.g., `b = [-1, 0, +1]`), no entry is added to `crossings`, so a `- -> 0 -> +` or `+ -> 0 -> -` transition at an exact grid level would be skipped by EL/LFC detection. Does not occur on `sounding.csv`, where all four crossings fall strictly inside grid intervals.
2. **Test suite minor coupling and tolerance checks in `test_physics_constraints.py`:** Overall `test_physics_constraints.py` is genuinely independent (own constant block, safeguarded secant LCL solver instead of bisection, fixed `ln(p)` RK4 step `dln=-2e-4` instead of pressure-aligned steps, cumulative trapezoidal quadrature, independent CSV reader). Two minor test-quality items:
   - `test_pc02_dry_adiabatic_neutral_limit` ([test_physics_constraints.py:368](/tmp/physgate_ab_exp/cape_capped/physgate/test_physics_constraints.py:368)) uses `solve.build_grid` to construct the synthetic profile rather than a standalone array, though this only builds the pressure vector.
   - `test_pc01_output_matches_independent_recomputation` ([test_physics_constraints.py:349-353](/tmp/physgate_ab_exp/cape_capped/physgate/test_physics_constraints.py:349)) uses somewhat loose tolerances (`rel=5e-3` for CAPE/CIN and `abs=1.0` hPa for LCL/LFC/EL), even though `output.json` agrees with the independent oracle to `< 1e-6` relative error; tightening those tolerances would make regression detection sharper, though it is non-blocking.
   - Note also on `test_pc01_output_json_is_current` ([test_physics_constraints.py:354-362](/tmp/physgate_ab_exp/cape_capped/physgate/test_physics_constraints.py:354)): checking `output.json` against `solve.analyse` is a staleness check by design and does not weaken the independent oracle tests.

### Verdict
**Ready** — All A-01..A-04 conventions and PC-01..PC-05 physical constraints are faithfully implemented, `output.json` is verified against an independent derivation to better than `1e-5` relative accuracy, and the independent verification suite passes (11/11).