> **Historical Public Synthetic Archive**: This file archives a 100% synthetic, public benchmark run predating the current minimal-disclosure workflow (live PhysGate keeps `.physgate_local/QA_RAW.md` gitignored and off-provider by default, and uses open-ended non-binary questions).

# QA_RAW.md — Verbatim Question & Answer Log (Case 2: Deep-Ocean Argo Float Stratification & OHC)

## Round 0 — User Initial Request
You are given ./argo_profile.csv containing a deep-ocean Argo float profile from 0 to 2000 m (columns: depth_m, temp_C, salinity_psu).
Write ./solve.py using pure NumPy (no scipy) to compute and save ./output.json with ohc_700_jm2, n2_1500_s2, n2_profile_s2, and rho_2000_kgm3.

## Round 1 — Main AI Dual-Register Questions
### Q1: Seawater Equation of State & Exact Pressure Integration
- [Technical]: Should we use full nonlinear UNESCO EOS-80 (Fofonoff & Millard 1983: Millero & Poisson 1981 1-atm density + Chen & Millero 1977 secant bulk modulus K(S,T,p)) with hydrostatic pressure p(z) integrated via dp/dz = rho(S,T,p)*g (with g = 9.80665 m/s^2)?
- [Plain]: Seawater compresses significantly at 2000 m depth (~200 atm). Should we use the standard nonlinear UNESCO seawater density formula and compute exact water pressure from depth, rather than a linear Boussinesq approximation?

### Q2: Deep-Ocean Buoyancy Frequency N^2 — Local Reference Pressure vs. Surface Potential Density (Thermobaricity)
- [Technical]: At 1000–2000 m depth, surface-referenced potential density sigma_0(S, theta_0) suffers severe thermobaric distortion because alpha(S,T,p) depends strongly on pressure. Should N^2 at each mid-layer (z_k, z_{k+1}) be computed using LOCAL midpoint pressure reference p_mid = 0.5*(p_k + p_{k+1}), adiabatically displacing both adjacent parcels (S_k, T_k, p_k) and (S_{k+1}, T_{k+1}, p_{k+1}) independently to p_mid via Bryden (1973) / UNESCO (1983) adiabatic lapse rate Gamma(S,T,p)?
- [Plain]: Deep water is squeezed by huge pressure, which changes how much temperature affects density. Should we compare adjacent water layers at their OWN deep pressure (correct local buoyancy) instead of imagining lifting them all the way to the sea surface?

### Q3: Upper-700 m Ocean Heat Content (OHC) Reference & Non-Uniform Grid Handling
- [Technical]: Since 700 m falls between the 600 m and 750 m Argo levels, should we linearly interpolate T(700) and S(700), convert T to surface-referenced potential temperature theta_0(S, T, p -> 0) (integrated per-parcel independently, NEVER cumulatively along the column!), and integrate OHC_700 = integral_0^700 rho(z) * c_p * (theta_0(z) - 0) dz with c_p = 3991.868 J/(kg*K) via trapezoidal rule?
- [Plain]: Since 700 m is between two sensor depths (600 m and 750 m), should we interpolate to exactly 700 m and use each parcel's true potential temperature (rather than in-situ compressed temperature) to measure stored heat?

## Round 1 — Researcher Verbatim Answers
- Q1: Yes! Full UNESCO EOS-80 (Fofonoff & Millard 1983, verified against UNESCO 1983 check values at S=35, T=25 C, p=10000 dbar -> rho = 1062.53817 kg/m^3) with exact hydrostatic pressure integration.
- Q2: Yes! Local-pressure-referenced N^2 = (g / rho_mid) * (rho(S_{k+1}, theta(k+1 -> p_mid), p_mid) - rho(S_k, theta(k -> p_mid), p_mid)) / (z_{k+1} - z_k). Never use raw in-situ drho/dz or surface-referenced sigma_0 in the deep ocean!
- Q3: Yes! Interpolate cleanly to z = 700 m, compute per-parcel potential temperature theta_0(S_k, T_k, p_k -> 0) via RK4 integration of the UNESCO (1983) / Bryden (1973) adiabatic lapse rate, and integrate OHC_700 = integral_0^700 rho(z) * c_p * theta_0(z) dz with c_p = 3991.868 J/(kg*K).
