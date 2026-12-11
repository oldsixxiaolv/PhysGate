# Equation X-Ray Audit (`EQUATION_CHECK.md`)
> **Utility Pack**: `general/equation-xray.pack.md` (Prompt-Blind Code-to-Equation Reverse Extraction via `gate.py strip-comments`)
> **Target Files**: `src/radiative_slab.py` (comment-stripped SHA-256: `14111bfffe132d34...`), `src/atmosphere_column.py`

## 1. Code-to-Equation Verification Table (Comment-Stripped Reverse Extraction)
| Function / `file:line` | Actual Equation & Stripped Code Expression | Comment / Spec Claim | Verdict |
| :--- | :--- | :--- | :---: |
| `emission_temperature` (`src/radiative_slab.py:18-19`) | $T_e = \left[\frac{S_0(1-\alpha_{\text{SW}})}{4\sigma}\right]^{1/4}$ · `absorbed_flux = s0 * (1.0 - alpha_sw) / 4.0; (absorbed_flux / SIGMA_SB) ** 0.25` | `SPEC.md A-01`: global-mean SW/LW emission balance | **EXACT** |
| `surface_temperature` (`src/radiative_slab.py:28-32`) | $T_s = \left(\frac{2}{2-\varepsilon_{\text{atm}}}\right)^{1/4}\!\left[\frac{S_0(1-\alpha_{\text{SW}})/4 + \Delta F}{\sigma}\right]^{1/4}$ · `f_net = s0 * (1.0 - alpha_sw) / 4.0 + delta_f; te_eff = (f_net / SIGMA_SB) ** 0.25; ((2.0 / (2.0 - eps_atm)) ** 0.25) * te_eff` | `SPEC.md A-02`: 1-layer grey leaky greenhouse slab | **EXACT** |
| `radiative_relaxation_time` (`src/radiative_slab.py:41`) | $\tau_{\text{rad}} = \frac{c_p p_{\text{sfc}}}{4 g \sigma T_e^3}$ · `(CP_DRY * p_sfc) / (4.0 * G_STD * SIGMA_SB * (te ** 3))` | `SPEC.md A-03`: linearized dry column radiative damping | **EXACT** |
| `barometric_pressure_lapse` (`src/atmosphere_column.py:28-34`) | $p(z) = p_0 e^{-g z/(R_d T_0)}$ ($\Gamma=0$); $p_0\exp\!\left(\frac{g}{R_d\Gamma}\operatorname{log1p}(-\Gamma z/T_0)\right)$ · `frac = -gamma * z_arr / T0; p0 * np.exp((G_STD / (RD_DRY * gamma)) * np.log1p(frac))` | Constant-$g$ geometric-altitude barometric formula | **EXACT** |
| `barometric_pressure_geopotential` (`src/atmosphere_column.py:51-57`) | $H(z)=\frac{R_E z}{R_E+z}$, $p(z)=p_0\exp\!\left(\frac{g_0}{R_d\Gamma}\operatorname{log1p}(-\Gamma H(z)/T_0)\right)$ · `h_geopot = (r_earth * z_arr) / (r_earth + z_arr); p0 * np.exp((G_STD / (rd * gamma)) * np.log1p(frac))` | NOAA COESA 1976 geopotential-height troposphere (`PC-06`) | **EXACT** |
| `coriolis_step_cn` (`src/atmosphere_column.py:99-103`) | $\mathbf{u}^{n+1} = \frac{1}{1+a^2}\begin{pmatrix}1-a^2 & 2a\\-2a & 1-a^2\end{pmatrix}\mathbf{u}^n$, $a=\frac{1}{2}f\Delta t$ · `denom = 1.0 + a * a; u_new = ((1.0 - a * a) * u + 2.0 * a * v) / denom; v_new = (-2.0 * a * u + (1.0 - a * a) * v) / denom` | Energy-conserving Cayley Coriolis rotation | **EXACT** |
| `neutral_log_wind` (`src/atmosphere_column.py:135-137`) | $u(z) = \frac{u_*}{\kappa}\ln\!\left(\frac{z-d}{z_0}\right)$ · `(u_star / kappa) * np.log((z_arr - d) / z0)` | Neutral Monin–Obukhov surface-layer log profile | **EXACT** |

## 2. Silent-Bug Verdict
- **Zero hidden approximations, dropped factors, or sign flips found** between comment-stripped executable expressions and `SPEC.md` (`A-01..03`) / `atmospheric-physics.pack.md`.
- **Model-form comparison documented**: constant-$g$ geometric `barometric_pressure_lapse` diverges from NOAA COESA 1976 Table I by $0.242\%$ at $z = 10\ \text{km}$ due to geometric $z$ vs. COESA geopotential height $H(z)$, whereas `barometric_pressure_geopotential` matches Table I to $< 10^{-4}$ ($< 0.01\%$) across all five altitudes (`PC-06`).
