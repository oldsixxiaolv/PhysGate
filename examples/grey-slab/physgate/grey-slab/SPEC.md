# SPEC.md — Frozen Physical Conditions & Test Contract (Task 2)
- **Task**: Single-Layer Grey Atmosphere Radiative Balance (`grey-slab`) | **Mode**: Open | **Approved**: 2026-12-09
- **Solver Signature & Units**: `src/radiative_slab.py :: emission_temperature(s0 [W/m^2], alpha_sw [-]) -> Te [K]`, `surface_temperature(s0 [W/m^2], alpha_sw [-], eps_atm [-], delta_f [W/m^2]) -> Ts [K]`, `radiative_relaxation_time(te [K], p_sfc [Pa]) -> tau_rad [s]`
- **Locked Test Suite**: `physgate/grey-slab/tests/test_physics.py` | **SHA-256**: `b2e06f669712243e7f4b8eeddd206afcb17ea83ad36480e7a665a6c66d397fad`

## 1. Governing Equations & Boundary Rules (`A-01..03`)
- `A-01`: $T_e = \left[\frac{S_0(1-\alpha_{\text{SW}})}{4\sigma}\right]^{1/4}$, $\sigma = 5.670374419\times 10^{-8}\ \text{W m}^{-2}\text{K}^{-4}$.
- `A-02`: $T_s = \left(\frac{2}{2 - \varepsilon_{\text{atm}}}\right)^{1/4}\!\left[\frac{S_0(1-\alpha_{\text{SW}})/4 + \Delta F}{\sigma}\right]^{1/4}$ for $\varepsilon_{\text{atm}} \in [0, 1]$ and $F_{\text{abs}} > 0$.
- `A-03`: $\tau_{\text{rad}} = \frac{c_p p_{\text{sfc}}}{4 g \sigma T_e^3}$; invalid domains raise `ValueError` (never `0.0` sentinel).

## 2. Approved Physical Conditions (`PC-01..04`)
| ID | Class / Axis | Physical Meaning (Tech + Plain) | Exact Criterion & Setup | Tolerance (`rtol`/`atol` + Budget) | Test Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PC-01` | `Code-Verif` / Bounds | Unphysical $S_0 \le 0$, $\alpha_{\text{SW}} \ge 1$, $\varepsilon_{\text{atm}} > 1$, or $F_{\text{abs}} \le 0$ must raise | `pytest.raises(ValueError)` on 4 illegal inputs | Exact exception | `test_pc01_bounds_and_invalid_inputs` |
| `PC-02` | `Code-Verif` / Analytical Limits | Transparent ($\varepsilon_{\text{atm}} = 0 \Rightarrow T_s = T_e$) & opaque ($\varepsilon_{\text{atm}} = 1 \Rightarrow T_s = 2^{1/4} T_e$) | $S_0 = 1361\ \text{W/m}^2, \alpha_{\text{SW}} = 0.30$ | `rtol=1e-12, atol=1e-12` (float64 rounding `< 1e-13`) | `test_pc02_exact_grey_slab_limits` |
| `PC-03` | `Code-Verif` / Monotonicity | Higher IR opacity $\varepsilon_{\text{atm}}$ or positive forcing $\Delta F > 0$ strictly warms surface | $\varepsilon_{\text{atm}}: 0.4 \to 0.8$; $\Delta F: 0 \to +3.7\ \text{W/m}^2$ | Strict `>` inequality | `test_pc03_monotonicity_forcing_and_emissivity` |
| `PC-04` | `Code-Verif` / Benchmark | Earth-like column radiative damping timescale about $T_e \approx 254.6\ \text{K}$ | $p_{\text{sfc}} = 101325\ \text{Pa} \Rightarrow \tau_{\text{rad}} \approx 32.104\ \text{days}$ | `rtol=1e-6, atol=1e-6` | `test_pc04_radiative_relaxation_timescale` |
