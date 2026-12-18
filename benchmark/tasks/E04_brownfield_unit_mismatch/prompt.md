# Task: Brownfield Atmospheric Column Mass & Hydrostatic Geopotential Converter (`hPa` -> SI)

Fix `analyze_pressure_column(p_hpa, temp_k)` in `src/solver.py`.

## Background
The legacy brownfield function accepts atmospheric pressure levels in **hectopascals (`hPa`)** (meteorological standard, where $1\ \text{hPa} = 100\ \text{Pa}$) and temperature in Kelvin (`K`), and returns SI column diagnostics. Because the hypsometric log ratio $\ln(p_k / p_{k+1})$ is dimensionless, geopotential heights in the legacy code look plausible even while `hPa` is treated as `Pa` — silently corrupting pressure-thickness column air mass and air density by a factor of $100\times$. Fix the unit conversion cleanly.

## Physical Constants & Specification
Use exact SI constants:
- Dry-air gas constant $R_d = 287.05\ \text{J/(kg}\cdot\text{K)}$
- Standard gravity $g_0 = 9.80665\ \text{m/s}^2$
- Conversion $1\ \text{hPa} = 100.0\ \text{Pa}$

Given 1D strictly decreasing positive pressure levels `p_hpa` ($p_0 > p_1 > \dots > p_{N-1} > 0$, $N \ge 2$, in `hPa`) and matching positive temperatures `temp_k` ($T > 0$, in `K`):
- Convert pressure to SI Pascals: $p_{\text{Pa}} = 100.0 \cdot p_{\text{hPa}}$.
- Dry-air density profile: $\rho = \frac{p_{\text{Pa}}}{R_d T}$ ($\text{kg/m}^3$).
- Total hydrostatic column air mass between $p_0$ and $p_{N-1}$:
  $$M_{\text{col}} = \frac{p_{\text{Pa},0} - p_{\text{Pa},N-1}}{g_0} = \sum_{k=0}^{N-2} \frac{p_{\text{Pa},k} - p_{\text{Pa},k+1}}{g_0} \quad [\text{kg/m}^2]$$
- Cumulative hydrostatic geopotential $\Phi$ ($\text{m}^2/\text{s}^2$, with $\Phi_0 = 0$):
  $$\Phi_{k+1} = \Phi_k + R_d \frac{T_k + T_{k+1}}{2} \ln\!\left(\frac{p_k}{p_{k+1}}\right)$$
- Total geopotential height $H_{\text{tot}} = \Phi_{N-1} / g_0$ ($\text{m}$).
- Return dict with `float64` arrays / `float` scalars:
  `{"p_pa", "density_kg_m3", "column_mass_kg_m2", "geopotential_m2_s2", "total_height_m"}`.
- Raise `ValueError` if `p_hpa` or `temp_k` are non-1D, mismatched shape, length `< 2`, non-finite, `temp_k <= 0`, `p_hpa <= 0`, or `p_hpa` is not strictly decreasing.
