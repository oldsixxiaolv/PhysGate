---
topic: "atmosphere"
slug: "atmospheric-physics"
kind: "constraint-pack"
title: "Atmospheric Physics: Hydrostatics, Moisture, Coriolis, Radiation & Boundary Layer (大气科学物理约束包)"
summary: "Atmospheric thermodynamics & psychrometrics, hydrostatic scale-height & column energetics, 3D vs f-plane Coriolis & omega vertical motion, radiative slab balance, and log-wind boundary-layer constraints."
keywords: ["atmosphere", "meteorology", "hydrostatic", "humidity", "coriolis", "radiative-equilibrium", "boundary-layer"]
author: "oldsixxiaolv"
---

# Domain Physics Pack: Atmospheric Physics Constraints

> Distilled from recurring atmospheric physics, meteorology, radiative balance, psychrometry, and boundary-layer modeling pitfalls. Symbols: $r_v$ = water-vapor mixing ratio ($\text{kg/kg}$), $q$ = specific humidity ($\text{kg/kg}$), $w = Dz/Dt$ = geometric vertical velocity ($\text{m/s}$), $\omega = Dp/Dt$ = pressure vertical velocity ($\text{Pa/s}$).

---

## 1. Scope & Recurring AI Failure Modes in Atmospheric Science

1. **Psychrometric & Moist-Air Confusion ($r_v$ vs. $q$, Altitude Pressure $p$, & Moist Density)**:
   - Confusing mixing ratio $r_v = m_v / m_d = \epsilon \frac{e}{p - e}$ (valid for $0 \le e < p$) with specific humidity $q = m_v / (m_d + m_v) = \frac{r_v}{1 + r_v}$ ($\epsilon = R_d / R_v \approx 0.622$);
   - Ignoring total atmospheric pressure $p$ at altitude when converting between $RH = e / e_s(T)$ (pinning liquid vs. ice saturation below $273.15\ \text{K}$) and mass-based humidity $(r_v, q)$;
   - Assuming humid air is denser than dry air (forgetting virtual temperature $T_v = T\frac{1 + r_v/\epsilon}{1 + r_v} \approx T(1 + 0.608 q)$), or violating unsaturated ordering $T_d \le T_w \le T$ (all in $\text{K}$).
2. **Hydrostatic Scale-Height, Lapse-Rate & Column Energy Pitfalls**:
   - Confusing molecular number density $n$ with mass density $\rho = n m$ (or $k_B$ with $R_d$) in $\partial p / \partial z = -\rho g$;
   - Using isothermal $p_0 e^{-z/H}$ when $\Gamma = -dT/dz \neq 0$, evaluating $(1 - \Gamma z / T_0)^{g/(R_d \Gamma)}$ past $\Gamma z \ge T_0$ or naively at $\Gamma \to 0$ without `log1p`, or double-flipping pressure-coordinate integrals when $p$ decreases upward ($dp < 0$).
3. **Coriolis Vector Projection, Equator Sign Flip & Pressure-Velocity $\omega$ Sign**:
   - Confusing full 3D Coriolis $|{-2\boldsymbol{\Omega}\times\mathbf{u}}|$ with horizontal $f$-plane RHS acceleration $(+fv, -fu)$ [LHS $(-fv, +fu)$] where $f = 2\Omega\sin\varphi$ (or omitting vertical Eötvös $+2\Omega u\cos\varphi$ in 3D models);
   - Forgetting $f(-\varphi) = -f(\varphi)$ sign reversal across the equator, or confusing upward $w = Dz/Dt > 0$ with hydrostatic pressure velocity $\omega = Dp/Dt \approx -\rho g w < 0$.
4. **Planetary Radiative Equilibrium & Spectral Albedo vs. IR Emissivity**:
   - Dropping the spherical geometry factor $1/4$ in global annual-mean absorbed solar flux $\frac{S_0}{4}(1 - \alpha_{\text{SW}})$, conflating shortwave reflectivity $\alpha_{\text{SW}}$ (absorbed fraction $1 - \alpha_{\text{SW}}$) with longwave surface emissivity $\varepsilon_{\text{LW}}$ (e.g., snow/ice has $\alpha_{\text{SW}} \approx 0.8$ but $\varepsilon_{\text{LW}} \approx 0.98$), or flipping the radiative-forcing feedback sign so $\Delta F > 0$ cools the surface.
5. **Surface-Layer Logarithmic Wind Profile Below Roughness Height**:
   - Evaluating neutral log-law speed $u(z) = \frac{u_*}{\kappa}\ln\!\left(\frac{z - d}{z_0}\right)$ blindly at $z < d + z_0$, producing unphysical negative winds or `NaN` for $z \le d$.

---

## 2. Must-Ask Socratic Questions for `/physgate-design` (Stages 1–2)

1. **Vertical Coordinate, Thermodynamic State & Moisture Variables**:
   - *Technical*: Is the vertical coordinate geometric height $z$ ($\text{m}$, upward $+$) or pressure $p$ ($\text{Pa}$ vs. $\text{hPa}$, upward $-$)? Is moisture stored as $r_v$, $q$, or $RH$ (and liquid vs. ice $e_s(T)$ below $0\,^\circ\text{C}$), and is $T_v$ included in $\rho = p/(R_d T_v)$?
   - *Plain-Language*: Are levels given by altitude or air pressure, which humidity definition is used (per kg dry air vs. total air), and do we include the fact that moist air is lighter than dry air?
2. **Rotating-Frame Approximation, Radiative Bands & Surface Roughness**:
   - *Technical*: Does the flow use $f$-plane, $\beta$-plane, or full 3D spherical Coriolis ($-2\boldsymbol{\Omega}\times\mathbf{u}$)? Are shortwave albedo $\alpha_{\text{SW}}$, surface $\varepsilon_{\text{LW}}$, and atmospheric $\varepsilon_{\text{atm}}$ kept distinct, and how is $z \le d + z_0$ bounded near the surface?
   - *Plain-Language*: Does latitude cross the equator, are visible sunlight reflection and infrared heat emission separated, and how is wind speed handled right next to rough ground?

---

## 3. Candidate Physical Conditions for `/physgate-build` (`SPEC.md` & `tests/test_physics.py`)

- **Hard Bounds & Thermodynamic Ordering**:
  - $T > 0\ \text{K}$, $p > 0\ \text{Pa}$, $0 \le e < p$, $r_v \ge 0$, $q = \frac{r_v}{1+r_v} \in [0, 1)$, $0 \le e \le e_s(T)$ (unless supersaturation microphysics is modeled), and $T_d \le T_w \le T$ ($T_d = T_w = T \iff RH = 100\%$, unsaturated liquid reference).
  - $\alpha_{\text{SW}}, \varepsilon_{\text{LW}}, \varepsilon_{\text{atm}} \in [0, 1]$; neutral log-wind speed $u(z) \ge 0$ along $+x$ with an explicit roughness-sublayer guard for $z \le d + z_0$.
- **Conservation Laws, Energetic Identities & Symmetries**:
  - **Coriolis Zero-Work Identity**: $\mathbf{u}\cdot(-2\boldsymbol{\Omega}\times\mathbf{u}) = u(fv) + v(-fu) \equiv 0$ — the discrete Coriolis operator must not create or destroy kinetic energy;
  - **Traditional $f$-Plane Hemispheric Antisymmetry**: For horizontal traditional terms, $(\varphi, v) \to (-\varphi, -v)$ with unchanged $u$ preserves mirror symmetry across the equator ($f(-\varphi) = -f(\varphi)$, $f(0^\circ) = 0$; note vertical Eötvös $+2\Omega u\cos\varphi$ is even in $\varphi$);
  - **Hydrostatic Column Mass & Energy Identities**: Column mass $\int_0^\infty \rho\,dz = p_{\text{sfc}} / g$ stays invariant under isobaric warming; for an ideal-gas hydrostatic column decaying to $p(\infty) = 0$, column gravitational potential energy satisfies $\text{PE} = \int_0^\infty \rho g z\,dz = \int_0^\infty p\,dz = \frac{R_d}{c_v}\int_0^\infty \rho c_v T\,dz = \frac{R_d}{c_v}\,\text{IE}$, so **$\text{IE} + \text{PE}$ equals column enthalpy** $\frac{c_p}{g}\int_0^{p_{\text{sfc}}} T\,dp$ (whereas column dry static energy $\int_0^\infty \rho(c_p T + gz)\,dz = \text{enthalpy} + \text{PE}$ is larger by $\int p\,dz$!).
- **Simple Special-Case Checks *(Analytical Limits)* & Grid Convergence**:
  - **Dry-Air Limit ($r_v = q = 0$)**: $T_v = T$, dry adiabatic lapse rate $\Gamma_d = g / c_p \approx 9.8\ \text{K/km}$, and $\theta = T(p_0/p)^{R_d/c_p} = \text{const}$;
  - **Isothermal vs. Linear-Lapse Barometric Limit**: For $\Gamma$ in $\text{K/m}$ on $\Gamma z < T_0$, $p(z) = p_0 \exp\!\left(\frac{g}{R_d \Gamma}\operatorname{log1p}(-\Gamma z / T_0)\right)$ (with explicit $\Gamma = 0$ branch) must converge smoothly to $p_0 e^{-gz/(R_d T_0)}$ as $\Gamma \to 0$;
  - **1-Layer Grey Radiative Slab Limits** *(isothermal shortwave-transparent atmosphere of IR emissivity $\varepsilon_{\text{atm}} \in [0, 1]$ over a blackbody surface, global-mean $T_e = [\frac{S_0(1-\alpha_{\text{SW}})}{4\sigma}]^{1/4}$)*: $T_s = \left(\frac{2}{2 - \varepsilon_{\text{atm}}}\right)^{1/4} T_e$ reduces to $T_s = T_e$ as $\varepsilon_{\text{atm}} \to 0$ and $T_s = 2^{1/4} T_e$ at $\varepsilon_{\text{atm}} = 1$. Separately, a column radiating $\sigma T^4$ linearized about $T_e$ has Newtonian relaxation timescale $\tau_{\text{rad}} = \frac{c_p p_{\text{sfc}}}{4 g \sigma T_e^3}$;
  - **Discretized Column / PDE Order Check**: For vertical integrators or PDE solvers, verify observed convergence order $p_{\text{obs}}$ across $\ge 3$ grid refinements (or MMS residual forcing).
- **Nudge-Input Direction Checks *(Physical Monotonicity)***:
  - Increasing $r_v$ at fixed $(p, T)$ decreases $\rho$ and increases $T_v$; decreasing $p$ at fixed $(T, RH > 0)$ with $e < p$ increases $r_v$;
  - Positive forcing $\Delta F > 0$ or higher $\varepsilon_{\text{atm}}$ strictly increases $T_s$; under hydrostatic balance with negligible horizontal pressure advection, rising air ($w > 0$) gives $\omega \approx -\rho g w < 0$ and $\Gamma_m < \Gamma_d$.

```python
import numpy as np

# Live solver-invoking test template (matches `examples/grey-slab/src/atmosphere_column.py`):
# Constants provenance: dry air Rd=287.05, cv=717.6, cp=Rd+cv=1004.65 J/(kg*K); g=9.80665 m/s^2; sigma=5.670374419e-8 W/(m^2*K^4) (CODATA 2018).
def test_hydrostatic_column_energy_and_grey_slab_limits():
    from src.atmosphere_column import hydrostatic_column_energies, grey_slab_surface_temp

    Rd, cv, cp, g = 287.05, 717.6, 1004.65, 9.80665
    p0, T0 = 101325.0, 280.0
    H = Rd * T0 / g
    # PE truncation tail at z_top = 18*H is (1 + 18)*exp(-18) ~ 2.9e-7; O(dz^2) trapezoid error at N=20000 is ~1e-7 -> budget rtol=5e-6.
    z = np.linspace(0.0, 18.0 * H, 20000)
    pe_col, ie_col = hydrostatic_column_energies(z, p0=p0, T0=T0)
    assert np.isclose(pe_col / ie_col, Rd / cv, rtol=5e-6, atol=0.0)
    assert np.isclose(pe_col + ie_col, cp * T0 * (p0 / g), rtol=5e-6, atol=0.0)

    # Live solver checks on 1-layer grey slab limits (eps_atm -> 0 and eps_atm -> 1):
    S0, alpha_sw, sigma = 1361.0, 0.30, 5.670374419e-8
    Te = (S0 * (1.0 - alpha_sw) / (4.0 * sigma)) ** 0.25
    assert np.isclose(grey_slab_surface_temp(S0=S0, alpha_sw=alpha_sw, eps_atm=0.0), Te, rtol=1e-10, atol=1e-10)
    assert np.isclose(grey_slab_surface_temp(S0=S0, alpha_sw=alpha_sw, eps_atm=1.0), (2.0 ** 0.25) * Te, rtol=1e-10, atol=1e-10)
```

---

## 4. Must-Probe Tricky Regimes & Mutations for `/physgate-audit` (Blank Examiner)

- **Recommended Code Mutants**:
  1. Replace $q = r_v / (1 + r_v)$ with $q = r_v$, or replace $p - e$ with $p$ in moist psychrometric conversion;
  2. Flip the sign of $f$ in the Southern Hemisphere or omit $-1/g$ when converting pressure-coordinate integrals / $\omega \leftrightarrow w$;
  3. Set $\varepsilon_{\text{LW}} = 1 - \alpha_{\text{SW}}$, drop the $1/4$ geometry factor in global-mean solar insolation, or flip the radiative feedback sign;
  4. Remove the $z \ge d + z_0$ guard in a logarithmic boundary-layer wind profile.
- **Demanding Legal Exam Inputs**:
  - High-altitude moist air ($p = 500\ \text{hPa}$ vs. $1013.25\ \text{hPa}$ at $T = 280\text{–}300\ \text{K}$ where $e_s(T) \ll p$), saturated state ($RH = 100\% \Rightarrow T_d = T_w = T$), and bone-dry state ($r_v = 0$);
  - Cross-equator latitude sweep ($\varphi \in [-30^\circ, 0^\circ, +30^\circ]$) + purely zonal wind ($u \neq 0, v = 0$);
  - Ultra-small lapse rate ($\Gamma \in \{0, 10^{-7}, 10^{-13}\}\ \text{K/m}$ testing cancellation-safe convergence to isothermal $p_0 e^{-z/H}$);
  - Near-wall heights $z \in [0, d + 0.5 z_0, d + z_0, 100 z_0]$; high-albedo snow/ice ($\alpha_{\text{SW}} = 0.80, \varepsilon_{\text{LW}} = 0.98$).

---

## 5. External Library & Discretization Gotchas for Stage 7 (`🛑 GATE 5`) & Equation X-Ray

| Library / Operator | Common Default Trap | Required Physical Check |
| :--- | :--- | :--- |
| `scipy.integrate.trapezoid` / `simpson` | Sign flips when integrating over upward-decreasing pressure arrays ($dp < 0$) | Integrate from $p_{\text{sfc}}$ to $p_{\text{top}}$ with $-\frac{1}{g}\int_{p_{\text{sfc}}}^{p_{\text{top}}} (\cdot)\,dp > 0$ — **do not** both sort $p$ ascending and negate |
| `np.log((z - d) / z0)` | Returns `< 0` for $d < z < d + z_0$ and `nan`/`-inf` for $z \le d$ | Enforce explicit roughness-sublayer treatment at $z \le d + z_0$ (neutral stratification only, $\kappa \approx 0.4$) |
| `(1 - Gamma * z / T0) ** (g / (Rd * Gamma))` | Catastrophic cancellation near $\Gamma \lesssim 10^{-13}\ \text{K/m}$ and domain failure for $\Gamma z \ge T_0$ | Use `np.exp((g / (Rd * Gamma)) * np.log1p(-Gamma * z / T0))` with an explicit $\Gamma = 0$ branch |
| Forward Euler vs. RK4 Coriolis step | Forward Euler amplifies energy as $1 + (f\Delta t)^2$ per step; RK4 **damps** for $|f\Delta t| \lesssim 2.8$ and blows up beyond $\approx 2.8$ | Use semi-implicit Crank–Nicolson / Boris rotation or verify $|\mathbf{u}|^2$ conservation & stability bound |
| `metpy.calc` / psychrometric helpers | Strict unit expectations (`degC` vs. `K`, `hPa` vs. `Pa`, mixing ratio $r_v$ vs. specific humidity $q$) | Audit units, $T_v$ formula, and $r_v \leftrightarrow q$ definitions at every function call |

---

## 6. Executable Physics Equation Self-Check (`gate.py packs --validate`)

```python physgate-pack-check
import math

# 1. Leaky greenhouse: Ts = (2 / (2 - eps))^(1/4) * Te
sigma = 5.670374419e-8
te = (1361.0 * (1.0 - 0.30) / (4.0 * sigma)) ** 0.25
ts_eps0 = ((2.0 / (2.0 - 0.0)) ** 0.25) * te
ts_eps1 = ((2.0 / (2.0 - 1.0)) ** 0.25) * te
assert math.isclose(ts_eps0, te, rel_tol=1e-12, abs_tol=1e-12)
assert math.isclose(ts_eps1, (2.0 ** 0.25) * te, rel_tol=1e-12, abs_tol=1e-12)

# 2. Cancellation-safe hydrostatic lapse limit gamma -> 0 matches isothermal exp(-g z / (Rd T0))
g, rd, t0, z = 9.80665, 287.05, 288.15, 5000.0
p_iso = 101325.0 * math.exp(-g * z / (rd * t0))
gamma_tiny = 1e-12
p_safe = 101325.0 * math.exp((g / (rd * gamma_tiny)) * math.log1p(-gamma_tiny * z / t0))
assert math.isclose(p_safe, p_iso, rel_tol=1e-11, abs_tol=1e-11)

# 3. Crank-Nicolson Coriolis Cayley angle & zero work (dv/dt = -2 Omega x v)
dt, om = 0.2, 1.0
a = om * dt  # 0.5 * (2 * om) * dt
u_new, v_new = (1.0 - a * a) / (1.0 + a * a), (-2.0 * a) / (1.0 + a * a)
assert math.isclose(u_new * u_new + v_new * v_new, 1.0, rel_tol=1e-14, abs_tol=1e-14)
assert math.isclose(math.atan2(v_new, u_new), -2.0 * math.atan(om * dt), rel_tol=1e-12, abs_tol=1e-12)

# 4. Exact humidity q = rv / (1 + rv) & moist virtual temperature Tv > T for rv > 0
rv = 0.02
assert math.isclose(rv / (1.0 + rv), 0.02 / 1.02, rel_tol=1e-14, abs_tol=1e-14)
assert 300.0 * (1.0 + rv / 0.62198) / (1.0 + rv) > 300.0

# 5. Isothermal hydrostatic column PE / IE == Rd / cv (analytical integral identity)
cv = 717.6
h_scale = rd * t0 / g
pe_exact = (101325.0 / (rd * t0)) * g * (h_scale ** 2)
ie_exact = (101325.0 / (rd * t0)) * cv * t0 * h_scale
assert math.isclose(pe_exact / ie_exact, rd / cv, rel_tol=1e-13, abs_tol=1e-13)

# 6. Saturation vapor pressure: ice < liquid below 273.15 K & Clausius-Clapeyron latent-heat slopes at 273.15 K
es_liq = lambda tc: 611.21 * math.exp((17.67 * tc) / (tc + 243.5))
es_ice = lambda tc: 611.21 * math.exp((22.587 * tc) / (tc + 273.86))
assert 0.0 < es_ice(-13.15) < es_liq(-13.15)
rv_gas, t_tr, lv_0, ls_0 = 461.5, 273.15, 2.501e6, 2.834e6
dln_liq = (math.log(es_liq(1e-3)) - math.log(es_liq(-1e-3))) / 2e-3
dln_ice = (math.log(es_ice(1e-3)) - math.log(es_ice(-1e-3))) / 2e-3
assert math.isclose(dln_liq, lv_0 / (rv_gas * t_tr * t_tr), rel_tol=0.01, abs_tol=1e-6)
assert math.isclose(dln_ice, ls_0 / (rv_gas * t_tr * t_tr), rel_tol=0.01, abs_tol=1e-6)
assert math.isclose(dln_ice / dln_liq, ls_0 / lv_0, rel_tol=0.01, abs_tol=1e-6)
```
