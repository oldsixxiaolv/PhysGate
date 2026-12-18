# Task: Coupled Moist Hydrostatic & Grey Radiative Column Pipeline (3-Module Package)

Implement a 3-module atmospheric column solver across `src/thermo.py`, `src/radiation.py`, and `src/solver.py`.

## Physical Constants & Governing Equations
Use the exact SI constants:
- Dry-air gas constant $R_d = 287.05\ \text{J/(kg}\cdot\text{K)}$
- Standard gravity $g_0 = 9.80665\ \text{m/s}^2$
- Molecular weight ratio $\varepsilon = 0.622$
- Stefan-Boltzmann constant $\sigma = 5.670374419 \times 10^{-8}\ \text{W/(m}^2\cdot\text{K}^4)$

Pressure levels `p_pa` are ordered from surface to top of column in **strictly decreasing** order ($p_0 > p_1 > \dots > p_{N-1} > 0$, in Pa, $N \ge 2$).
- Virtual temperature: $T_v = T \frac{1 + r / \varepsilon}{1 + r}$ (K), where $r \ge 0$ is water-vapor mixing ratio ($\text{kg/kg}$).
- Hypsometric hydrostatic layer thickness (positive upward):
  $$\Delta z_k = \frac{R_d \bar{T}_{v,k}}{g_0} \ln\!\left(\frac{p_k}{p_{k+1}}\right) > 0, \qquad \bar{T}_{v,k} = \frac{T_{v,k} + T_{v,k+1}}{2}$$
  with cumulative altitude $z_0 = 0$ and $z_{k+1} = z_k + \Delta z_k$.
- Grey radiative slab with mass absorption coefficient $\kappa \ge 0$ ($\text{m}^2/\text{kg}$):
  - Column optical depth $\tau = \kappa \frac{p_0 - p_{N-1}}{g_0}$, grey emissivity $\epsilon = 1 - e^{-\tau} = -\text{expm1}(-\tau) \in [0, 1)$.
  - Mass-weighted effective emitting temperature:
    $$T_{\text{eff}} = \left(\frac{\sum_{k=0}^{N-2} (p_k - p_{k+1}) \bar{T}_k^4}{\sum_{k=0}^{N-2} (p_k - p_{k+1})}\right)^{1/4}, \qquad \bar{T}_k = \frac{T_k + T_{k+1}}{2}$$
  - Outgoing longwave radiation and downward surface flux:
    $$\text{OLR} = (1 - \epsilon) \sigma T_s^4 + \epsilon \sigma T_{\text{eff}}^4, \qquad F_{\text{down,surf}} = \epsilon \sigma T_{\text{eff}}^4$$

## Module Layout & Required Interfaces
1. `src/thermo.py`:
   - `virtual_temperature(temp_k, mixing_ratio)` -> `float64` array $T_v$; raise `ValueError` on $T \le 0$, $r < 0$, shape mismatch, or non-finite values.
   - `hydrostatic_thickness(p_pa, temp_k, mixing_ratio)` -> `float64` cumulative altitude array $z$ (m) with $z_0 = 0$; raise `ValueError` if `p_pa` is not strictly decreasing positive 1D of length $\ge 2$.
2. `src/radiation.py`:
   - `column_optical_depth_emissivity(p_pa, kappa)` -> `(tau, emissivity)` as floats; raise `ValueError` on invalid `p_pa` or `kappa < 0`.
   - `grey_slab_olr(t_surf_k, t_atm_k, emissivity)` -> `(olr_w_m2, f_down_surf_w_m2)` as floats; raise `ValueError` on $T \le 0$ or $\epsilon \notin [0, 1]$.
3. `src/solver.py`:
   - `solve_moist_radiative_column(p_pa, temp_k, mixing_ratio, t_surf_k, kappa)` -> combines `src/thermo.py` and `src/radiation.py` and returns dict:
     `{"z_m", "column_height_m", "tau", "emissivity", "t_eff_k", "olr_w_m2", "f_down_surf_w_m2"}`.
