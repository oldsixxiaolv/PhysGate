> **Historical Public Synthetic Archive (Round-1 Pre-Remediation Audit — Verdict: FATAL / NEEDS-FIX)**: Archived verbatim from V1 before Stage-6 `OHC_700` truncation & 36-test suite remediation; predates the current `GATE 4` isolated-staging workflow. Any `/tmp/physgate_ab_exp/...` links below are original isolated sandbox paths preserved verbatim from that run.

**Verdict: Needs-Fix**

`solve.py` implements the UNESCO EOS-80 and Bryden (1973) equations accurately and handles local-pressure-referenced $N^2$ and path-independent potential temperature correctly, but it contains a **Fatal** bug in `ocean_heat_content` that integrates `OHC_700` over the full `0..2000 m` column instead of truncating at `z_target = 700 m`, inflating `ohc_700_jm2` in `output.json` by +51.4%. Additionally, `test_physics_constraints.py` is missing from the directory.

---

### Audit Findings

#### Fatal
1. **`ocean_heat_content` integrates from 0 to 2000 m instead of 0 to 700 m (`solve.py:288-328`, `output.json:2`)**
   - `_refine_grid(z, T, S, z_extra, max_dz)` inserts `z_extra = 700.0` into the full depth array `z` (`0..2000 m`) and refines every interval up to `2000.0 m`. `ocean_heat_content` (`solve.py:320-328`) then integrates `rho * CP * theta0` over the entire `zg` array (`0.0` to `2000.0 m`, 401 points) without filtering `zg <= z_target`.
   - **Verified impact:**
     - `output.json` reports `"ohc_700_jm2": 46020762973.82774` ($4.602 \times 10^{10}\text{ J/m}^2$), which equals the full-depth `0..2000 m` heat content.
     - True $\text{OHC}_{700} = \int_0^{700} \rho(z)\, c_p\, \theta_0(z)\, dz$ on the exact same fine grid (`zg <= 700.0`) is **$3.0401477548 \times 10^{10}\text{ J/m}^2$** (`30401477547.952454`), a `+51.38%` error (+$1.562 \times 10^{10}\text{ J/m}^2$ from `700..2000 m`).
   - Also note a minor interface quirk in `_refine_grid(z, T, S, z_extra, max_dz)` (`solve.py:288`): `T` and `S` are accepted as parameters but unused inside `_refine_grid`.

2. **`test_physics_constraints.py` is missing (`SPEC.md` PC-01..PC-05)**
   - `/tmp/physgate_ab_exp/argo/physgate/test_physics_constraints.py` does not exist on disk (`ls` confirms no test file in `/tmp/physgate_ab_exp/argo/physgate`), so executable verification of `PC-01`..`PC-05` is absent and audit item (4) cannot be passed.

---

#### Major
None (aside from the missing test file noted under Fatal). All other physics equations and diagnostics check out, with one minor discrepancy noted below.

---

#### Minor
1. **`potential_temperature` vs UNESCO (1983) 1-step RK4 convention (`solve.py:49, 149-175`, `SPEC.md:6, 17`)**
   - `potential_temperature` integrates `dT/dp = Gamma(S,T,p)` with multi-step RK4 (`RK4_MAX_STEP_DBAR = 10.0` dbar, converged to `1e-12 K` across `1..100` dbar steps), yielding `theta(40, 40, 10000 -> 0) = 36.89069327 C`.
   - The UNESCO (1983) TP44 Fortran routine `THETA` uses a *single-step* RK4 over `0..10000 dbar`, yielding `36.89072636 C` (which rounds to the `36.89073 C` table value in `SPEC.md` A-03 / PC-01). The difference (`3.67e-5 C`) is within the `+/- 1e-4 C` tolerance in `SPEC.md` and multi-step RK4 is mathematically more accurate for solving the Bryden ODE, though worth noting if strict bit-level parity with Fofonoff & Millard's 1-step `THETA` is expected.

2. **Hydrostatic pressure coupling across `ocean_heat_content` vs `buoyancy_frequency_local` (`solve.py:179-208, 324`)**
   - `hydrostatic_pressure` on the raw 23-level grid vs the `5 m` refined grid agrees closely, and `OHC_700` (once truncated to `z <= 700 m`) converges cleanly under grid refinement: `30,401,393,553 J/m^2` (raw Argo + 700 m), `30,401,477,548 J/m^2` (`max_dz=5 m`), `30,401,481,705 J/m^2` (`2.5 m`), `30,401,482,870 J/m^2` (`1.0 m`) — `< 0.0003%` spread (`<< 0.05%` in PC-05).

3. **Typo in `SPEC.md` PC-04 thermodynamic identity (`SPEC.md:20`)**
   - `SPEC.md` writes `N^2 = g * (alpha_local * (dT/dz - Gamma_local) - beta_local * dS/dz)` without explicitly converting `Gamma_local` from `K/dbar` to `K/m` (`Gamma_local * dp/dz`), and without stating the sign convention of `alpha_local` (here `solve.py:113-118` defines `alpha = +(1/rho)(drho/dT)` and `beta = -(1/rho)(drho/dS)` so both are negative). In `solve.py`, `thermo_coefficients` is self-consistent (`N^2` agrees to `3.4e-6` relative when `Gamma * dp/dz` is used, vs `5.8e-4` if `dp/dz` is omitted).

---

### Detailed Verification Summary

#### (1) UNESCO EOS-80 (`solve.py:61-111`) & Bryden (1973) / UNESCO (1983) Adiabatic Lapse Rate (`solve.py:134-159`)
Every coefficient, sign, and exponent in `_density_at_1atm`, `eos80_density` (Millero & Poisson 1981 1-atm seawater density + Chen & Millero 1977 secant bulk modulus $K(S,T,p)$ with $p_1 = 0.1\,p$ in bar), and `adiabatic_gradient` (UNESCO 1983 TP44 Eq. 31 with $S - 35$ offset) matches Fofonoff & Millard (1983) / UNESCO TP44:
- $\rho_w(T)$ (`solve.py:64-68`): `999.842594`, `+6.793952e-2`, `-9.095290e-3`, `+1.001685e-4`, `-1.120083e-6`, `+6.536332e-9` — all exact.
- $\rho(S,T,0)$ (`solve.py:94-100`): $S$ (`+8.24493e-1`, `-4.0899e-3`, `+7.6438e-5`, `-8.2467e-7`, `+5.3875e-9`), $S^{3/2}$ (`-5.72466e-3`, `+1.0227e-4`, `-1.6546e-6`), $S^2$ (`+4.8314e-4`) — all exact.
- $K_w, A_w, B_w$ (`solve.py:86-88`):
  - $K_w$: `19652.21`, `+148.4206`, `-2.327105`, `+1.360477e-2`, `-5.155288e-5` — exact.
  - $A_w$: `3.239908`, `+1.43713e-3`, `+1.16092e-4`, `-5.77905e-7` — exact.
  - $B_w$: `8.50935e-5`, `-6.12293e-6`, `+5.2787e-8` — exact.
- $K(S,T,p)$ salinity/pressure terms (`solve.py:103-109`):
  - $p^0 S$: `54.6746`, `-0.603459`, `+1.09987e-2`, `-6.1670e-5`; $p^0 S^{3/2}$: `7.944e-2`, `+1.6483e-2`, `-5.3009e-4` — exact.
  - $p_1 S$: `2.2838e-3`, `-1.0981e-5`, `-1.6078e-6`; $p_1 S^{3/2}$: `+1.91075e-4` — exact.
  - $p_1^2 S$: `-9.9348e-7`, `+2.0816e-8`, `+9.1697e-10` — exact.
- Check values verified numerically:
  - `eos80_density(35, 25, 10000)` = `1062.53817176` vs `1062.53817` (`+1.76e-6`).
  - `eos80_density(35, 5, 0)` = `1027.67546528` vs `1027.67547` (`-4.72e-6`).
  - `eos80_density(0, 5, 10000)` = `1044.12802`, `eos80_density(0, 25, 10000)` = `1037.90204`, `eos80_density(35, 0, 10000)` = `1070.95838` — all exact.
- Bryden / UNESCO TP44 $\Gamma(S,T,p)$ (`solve.py:150-159`):
  - $p^0$: `3.5803e-5`, `+8.5258e-6`, `-6.836e-8`, `+6.6228e-10`; $(S-35)$: `+1.8932e-6`, `-4.2393e-8` — exact.
  - $p^1$: `+1.8741e-8`, `-6.7795e-10`, `+8.733e-12`, `-5.4481e-14`; $p(S-35)$: `-1.1351e-10`, `+2.7759e-12` — exact.
  - $p^2$: `-4.6206e-13`, `+1.8676e-14`, `-2.1687e-16` — exact.
  - `adiabatic_gradient(40, 40, 10000)` = `3.2559758e-4 K/dbar` (matches `3.255976e-4`).

#### (2) Local-Pressure-Referenced $N^2$ vs Surface $\sigma_0$ & Path Independence (`solve.py:149-283`)
- `potential_temperature(S, T, p, p_ref)` (`solve.py:149-175`) is a pure per-parcel state function of $(S, T, p, p_{\text{ref}})$ integrated at constant $S$ via RK4 — completely independent of the overlying water column (`PC-03` satisfied).
- `buoyancy_frequency_local` (`solve.py:212-261`) displaces both $(S_k, T_k, p_k)$ and $(S_{k+1}, T_{k+1}, p_{k+1})$ independently to $p_{\text{mid}} = 0.5(p_k + p_{k+1})$ and evaluates $\rho$ at $p_{\text{mid}}$.
- On a synthetic adiabatic neutral profile ($S=35$, $\theta_0 = 2.0^\circ\text{C}$, $0..2000\text{ m}$), `max |N^2| = 0.0 s^-2` (whereas raw in-situ $d\rho/dz$ gives `4.52e-5 s^-2`).
- At the 1400..1600 m layer (`z_mid = 1500 m`, `k = 19`):
  - `N^2_local` = `2.4523148416e-6 s^-2` (matches `output.json` exactly).
  - `N^2_sigma0` = `1.9226908888e-6 s^-2`.
  - Local exceeds surface-referenced $\sigma_0$ by **+27.55%** (`> 15%`, showing clear thermobaric sensitivity), and matches the independent local thermodynamic identity $g[\alpha(dT/dz - \Gamma\,dp/dz) - \beta\,dS/dz] = 2.4523232e-6\text{ s}^{-2}$ within `3.4e-4%`.
- All 22 layers in `output.json` have $N^2 > 0$ (minimum `1.4718e-6 s^-2`), and `rho_2000_kgm3 = 1037.051347` vs `rho_0_kgm3 = 1023.569687`.

#### (3) `OHC_700` Exactness
- **Fails (`Fatal`):** `solve.py:320-328` integrates over `0..2000 m` (`4.6020762974e10 J/m^2`) instead of `0..700 m` (`3.0401477548e10 J/m^2`). Must slice `zg <= z_target` (or filter levels before refining and stop at `z_target`) and regenerate `output.json`.

#### (4) `test_physics_constraints.py`
- File `/tmp/physgate_ab_exp/argo/physgate/test_physics_constraints.py` is absent and must be created implementing `PC-01`..`PC-05` (importantly testing `output.json` values against `solve.py` and checking `OHC_700` against an independent upper-700 m bound / analytic check so the `0..2000 m` integration bug cannot pass).