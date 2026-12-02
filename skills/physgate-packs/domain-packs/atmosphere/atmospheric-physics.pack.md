---
topic: "atmosphere"
slug: "atmospheric-physics"
kind: "constraint-pack"
title: "Atmospheric Physics: Hydrostatics, Moisture, Coriolis, Radiation & Boundary Layer (大气科学物理约束包)"
summary: "Atmospheric thermodynamics & psychrometrics, hydrostatic scale-height & Dines column energetics, 3D vs f-plane Coriolis & omega vertical motion, radiative slab balance, and log-wind boundary-layer constraints."
keywords: ["atmosphere", "meteorology", "hydrostatic", "humidity", "coriolis", "radiative-equilibrium", "boundary-layer"]
author: "oldsixxiaolv"
---

# Domain Physics Pack: Atmospheric Physics Constraints

> Distilled from recurring atmospheric physics, meteorology, radiative balance, psychrometry, and boundary-layer modeling problems discussed across *Physics Forums* (`Earth Sciences`, `Classical Physics`, and `Thermodynamics`).

---

## 1. Scope & Recurring AI Failure Modes in Atmospheric Science

1. **Psychrometric & Moist-Air Confusion (`w` vs. `q`, Altitude Pressure `p`, & Moist Density)**:
   - Confusing mixing ratio / humidity ratio $w = m_v / m_d = \epsilon \frac{e}{p - e}$ with specific humidity $q = m_v / (m_d + m_v) = \frac{w}{1 + w}$ ($\epsilon = R_d / R_v \approx 0.622$);
   - Ignoring total atmospheric pressure $p$ at altitude when converting between relative humidity $RH = e / e_s(T)$ and mass-based humidity $(w, q)$;
   - Assuming humid air is denser than dry air, or violating the strict thermodynamic temperature ordering $T_d \le T_w \le T$ (dew point $\le$ wet-bulb $\le$ dry-bulb, all in $\text{K}$).
2. **Hydrostatic Scale-Height, Lapse-Rate & Column Energy Pitfalls**:
   - Confusing molecular number density $n$ with mass density $\rho = n m$ (or Boltzmann $k_B$ with specific gas constant $R_d$) in $\partial p / \partial z = -\rho g$;
   - Using isothermal exponential decay $p_0 e^{-z/H}$ when a non-zero lapse rate $\Gamma = -dT/dz$ is active, or flip-signing pressure-coordinate integrals when $p$ decreases upward ($dp < 0$).
3. **Coriolis Vector Projection, Equator Sign Flip & Pressure-Velocity $\omega$ Sign**:
   - Confusing the full 3D Coriolis magnitude $|{-2\boldsymbol{\Omega}\times\mathbf{u}}|$ with the horizontal $f$-plane RHS acceleration $(+fv, -fu)$ [or LHS $+2\boldsymbol{\Omega}_h\times\mathbf{u}_h = (-fv, +fu)$] where $f = 2\Omega\sin\varphi$ (or forgetting that purely east–west wind still suffers horizontal meridional acceleration $-fu$ and vertical Eötvös acceleration $+2\Omega u\cos\varphi$);
   - Forgetting $f(-\varphi) = -f(\varphi)$ sign reversal across the equator, or confusing upward geometric velocity $w = Dz/Dt > 0$ with pressure velocity $\omega = Dp/Dt \approx -\rho g w < 0$.
4. **Planetary Radiative Equilibrium & Spectral Albedo vs. IR Emissivity**:
   - Dropping the spherical geometry factor $1/4$ in incoming solar flux $\frac{S_0}{4}(1 - \alpha_{\text{SW}})$, conflating visible shortwave reflectivity $(1 - \alpha_{\text{SW}})$ with thermal infrared emissivity $\varepsilon_{\text{LW}}$ (e.g., snow/ice has $\alpha_{\text{SW}} \approx 0.8$ but $\varepsilon_{\text{LW}} \approx 0.98$), or flipping the radiative-forcing feedback sign so $\Delta F > 0$ cools the surface.
5. **Surface-Layer Logarithmic Wind Profile Below Roughness Height**:
   - Evaluating $u(z) = \frac{u_*}{\kappa}\ln\!\left(\frac{z - d}{z_0}\right)$ blindly at grid levels $z < d + z_0$, producing unphysical **negative (reversed) inlet winds** or `NaN` for $z \le d$.

---

## 2. Must-Ask Socratic Questions for `Task 1` (Stages 1–2)

1. **Vertical Coordinate, Thermodynamic State & Moisture Variables**:
   - *Technical*: Is the vertical coordinate geometric height $z$ ($\text{m}$, upward $+$) or pressure $p$ ($\text{Pa}$ vs. $\text{hPa}$, upward $-$), is moisture represented as mixing ratio $w$, specific humidity $q$, or $RH$, and is virtual temperature $T_v$ included in density $\rho = p / (R_d T_v)$?
   - *Plain-Language*: Are levels given by altitude or air pressure, which exact definition of humidity is used (per kg of dry air vs. per kg of total air, accounting for altitude pressure), and do we include the fact that humid air is lighter than dry air?
2. **Rotating-Frame Approximation, Radiative Bands & Surface Roughness**:
   - *Technical*: Does the flow use $f$-plane, $\beta$-plane, or full 3D spherical Coriolis ($-2\boldsymbol{\Omega}\times\mathbf{u}$)? If radiative or surface-layer closures are present, are shortwave albedo $\alpha_{\text{SW}}$ and longwave emissivity $\varepsilon_{\text{LW}}$ separated, and how is $z \le d + z_0$ handled near the surface?
   - *Plain-Language*: Does latitude vary across your domain (including the equator), are visible sunlight reflection and infrared heat emission treated separately, and how is wind speed bounded right next to rough ground or buildings?

---

## 3. Candidate Physical Conditions for `Task 2` (`SPEC.md` & `tests/test_physics.py`)

- **Hard Bounds & Thermodynamic Ordering**:
  - $T > 0\ \text{K}$, $p > 0\ \text{Pa}$, $w \ge 0$, $q = \frac{w}{1+w} \in [0, 1)$, $0 \le e \le e_s(T)$ (unless explicit supersaturation microphysics is modeled), and **$T_d \le T_w \le T$** with $T_d = T_w = T \iff RH = 100\%$.
  - Emissivity $\varepsilon_{\text{LW}} \in [0, 1]$, shortwave albedo $\alpha_{\text{SW}} \in [0, 1]$, and neutral log-wind speed $u(z) \ge 0$ with explicit domain guard/clamp for $z \le d + z_0$.
- **Conservation Laws, Energetic Identities & Symmetries**:
  - **Coriolis Zero-Work Identity**: $\mathbf{u} \cdot (-2\boldsymbol{\Omega}\times\mathbf{u}) = u(fv) + v(-fu) \equiv 0$ — the discrete Coriolis operator must not spuriously create or destroy kinetic energy;
  - **Hemispheric Antisymmetry**: Under $(\varphi, v) \to (-\varphi, -v)$ with unchanged $u$, $f(-\varphi) = -f(\varphi)$ preserves dynamical mirror symmetry across the equator, and $f(0^\circ) = 0$;
  - **Hydrostatic Column Mass & Dines Energy Identity**: Column mass $\int_0^\infty \rho\,dz = p_{\text{sfc}} / g$ stays invariant under isobaric column warming (even as scale height $H = R_d T / g$ expands!), and for an ideal-gas hydrostatic column decaying to $p(\infty)=0$, column gravitational potential energy satisfies $\int_0^\infty \rho g z\,dz = \int_0^\infty p\,dz = \frac{R_d}{c_v}\int_0^\infty \rho c_v T\,dz$ (so total dry static energy equals column enthalpy $\frac{c_p}{g}\int_0^{p_{\text{sfc}}} T\,dp$).
- **Simple Special-Case Checks *(Analytical Limits)***:
  - **Dry-Air Limit ($w = q = 0$)**: $T_v = T$, dry adiabatic lapse rate $\Gamma_d = g / c_p \approx 9.8\ \text{K/km}$, and adiabatic lifting conserves potential temperature $\theta = T(p_0 / p)^{R_d / c_p} = \text{const}$;
  - **Isothermal vs. Linear-Lapse Barometric Limit**: As $\Gamma \to 0$, $p(z) = p_0 (1 - \Gamma z / T_0)^{g/(R_d \Gamma)}$ must converge smoothly to $p_0 \exp(-g z / (R_d T_0))$;
  - **Grey-Atmosphere Radiative Slab Limits**: With TOA emission temperature $T_e = \left[\frac{S_0(1-\alpha_{\text{SW}})}{4\sigma}\right]^{1/4}$, a 1-layer grey atmosphere of IR emissivity $\varepsilon \in [0, 1]$ yields $T_s = \left(\frac{2}{2 - \varepsilon}\right)^{1/4} T_e$ — reducing to $T_s = T_e$ as $\varepsilon \to 0$ (transparent atmosphere) and $T_s = 2^{1/4} T_e$ at $\varepsilon = 1$ (blackbody slab), with linearized radiative relaxation timescale $\tau_{\text{rad}} = \frac{c_p p_0}{4 g \sigma T_e^3}$.
- **Nudge-Input Direction Checks *(Physical Monotonicity)***:
  - Increasing moisture $w$ at fixed $(p, T)$ **decreases** moist air density $\rho$ and **increases** $T_v$;
  - Decreasing total pressure $p$ at fixed $(T, RH > 0)$ **increases** mixing ratio $w = \epsilon \frac{RH \cdot e_s(T)}{p - RH \cdot e_s(T)}$;
  - Positive radiative forcing $\Delta F > 0$ or increased IR opacity $\varepsilon$ strictly **increases** equilibrium surface temperature ($\Delta T_s > 0$);
  - Rising parcel motion ($w > 0$) strictly corresponds to **negative** pressure velocity ($\omega = Dp/Dt < 0$) and lower moist adiabatic cooling rate than dry ($\Gamma_m < \Gamma_d$).

```python
import numpy as np

def test_dines_hydrostatic_column_energy_and_grey_slab_limits():
    # 1. Exact Dines identity on an analytical isothermal hydrostatic column:
    #    p(z) = p0 * exp(-z / H), rho(z) = (p0 / (Rd * T0)) * exp(-z / H), H = Rd * T0 / g
    Rd, cv, cp, g = 287.05, 717.6, 1004.65, 9.80665
    p0, T0 = 101325.0, 280.0
    H = Rd * T0 / g
    z = np.linspace(0.0, 12.0 * H, 20000)
    rho = (p0 / (Rd * T0)) * np.exp(-z / H)
    trapz_fn = getattr(np, "trapezoid", getattr(np, "trapz", None))
    pe_col = trapz_fn(rho * g * z, z)
    ie_col = trapz_fn(rho * cv * T0, z)
    assert np.isclose(pe_col / ie_col, Rd / cv, rtol=1e-3)
    assert np.isclose(pe_col + ie_col, cp * T0 * (p0 / g), rtol=1e-3)

    # 2. Exact 1-layer grey radiative equilibrium limits (eps -> 0 and eps -> 1):
    S0, alpha_sw, sigma = 1361.0, 0.30, 5.670374419e-8
    Te = (S0 * (1.0 - alpha_sw) / (4.0 * sigma)) ** 0.25
    Ts_transparent = ((2.0 / (2.0 - 0.0)) ** 0.25) * Te
    Ts_black_slab = ((2.0 / (2.0 - 1.0)) ** 0.25) * Te
    assert np.isclose(Ts_transparent, Te, rtol=1e-12)
    assert np.isclose(Ts_black_slab, (2.0 ** 0.25) * Te, rtol=1e-12)
```

---

## 4. Must-Probe Tricky Regimes & Mutations for `Task 3` (Blank Examiner)

- **Recommended Code Mutants**:
  1. Replace $q = w / (1 + w)$ with $q = w$, or replace $p - e$ with $p$ in high-moisture psychrometric conversion;
  2. Flip the sign of $f$ in the Southern Hemisphere or omit $-1/g$ when converting pressure-coordinate integrals / $\omega \leftrightarrow w$;
  3. Set $\varepsilon_{\text{LW}} = 1 - \alpha_{\text{SW}}$, drop the $1/4$ geometry factor in solar insolation, or flip the radiative feedback sign;
  4. Remove the $z \ge d + z_0$ guard in a logarithmic boundary-layer wind profile.
- **Demanding Legal Exam Inputs**:
  - High-altitude low-pressure warm moist air ($p = 500\ \text{hPa}$ vs. $1013.25\ \text{hPa}$ at identical $T, RH$); saturated state ($RH = 100\% \Rightarrow T_d = T_w = T$) and bone-dry state ($w = 0$);
  - Cross-equator latitude sweep ($\varphi \in [-30^\circ, 0^\circ, +30^\circ]$) + purely zonal wind ($u \neq 0, v = 0$);
  - Near-zero lapse rate ($\Gamma = 10^{-7}\ \text{K/m}$ testing smooth convergence to isothermal $p_0 e^{-z/H}$);
  - Near-wall heights $z \in [0, d + 0.5 z_0, d + z_0, 100 z_0]$ in boundary-layer wind profiles; high-albedo ice surface ($\alpha_{\text{SW}} = 0.80, \varepsilon_{\text{LW}} = 0.98$).

---

## 5. External Library & Discretization Gotchas for Stage 7 (`🛑 GATE 5`) & Equation X-Ray

| Library / Operator | Common Default Trap | Required Physical Check |
| :--- | :--- | :--- |
| `scipy.integrate.trapezoid` / `simpson` | Sign flips when integrating over upward-decreasing pressure arrays ($dp < 0$) | Sort $p$ monotonically or enforce $-\frac{1}{g}\int_{p_{\text{sfc}}}^{p_{\text{top}}} (\cdot)\,dp > 0$ |
| `np.log((z - d) / z0)` | Returns `< 0` for $d < z < d + z_0$ and `nan`/`-inf` for $z \le d$ | Enforce explicit roughness sublayer / no-slip condition at $z \le d + z_0$ |
| Explicit Euler / RK4 Coriolis step | Adds spurious energy $O(\Delta t^2 f^2)$ so $|\mathbf{u}|$ grows unphysically | Use semi-implicit Crank–Nicolson / Boris rotation or verify kinetic-energy conservation |
| `metpy.calc` / psychrometric helpers | Strict unit expectations (`degC` vs. `K`, `hPa` vs. `Pa`, mixing ratio $w$ vs. specific humidity $q$) | Audit units and $w \leftrightarrow q$ definitions at every function call |
