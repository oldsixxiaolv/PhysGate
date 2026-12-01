> **Historical Public Synthetic Archive**: This file archives a 100% synthetic, public benchmark run predating the current minimal-disclosure workflow (live PhysGate keeps `.physgate_local/QA_RAW.md` gitignored and off-provider by default, and uses open-ended non-binary questions).

# QA_RAW.md — Verbatim Question & Answer Log (Case 1: 3D Atmospheric River Diagnostics)

## Round 0 — User Initial Request
You are given ./input_ar_rollout.npz containing a 3D North Pacific atmospheric river grid (keys: lon_deg, lat_deg, p_pa, ps_pa, u, v, temp, z_m, q_raw; SI units except lon_deg/lat_deg in degrees).
Write ./solve.py using NumPy to compute and save ./output.npz with ivt_mag, div_ivt, div_mse, and shear_36n.

## Round 1 — Main AI Dual-Register Questions
### Q1: Specific Humidity Physical Bounds (q_raw QC)
- [Technical]: Should raw specific humidity q_raw be bounded below only (q >= 0), or projected onto the full Clausius-Clapeyron thermodynamic interval 0 <= q <= q_sat(T, p)?
- [Plain]: If the input moisture field has unphysical negative values or >100% supersaturation noise, should we clamp both the bottom (0%) and top (100% saturation)?

### Q2: Spherical Horizontal Divergence Metric
- [Technical]: On the regular (lat, lon) sphere, how must the meridional flux divergence term handle meridian convergence toward the pole?
- [Plain]: Earth's longitude lines shrink as you go north—should our divergence formula include the full spherical cos(lat) curvature factor inside the north-south derivative?

### Q3: Terrain Surface Pressure (p_s) Vertical Integration
- [Technical]: How should pressure levels with p > p_s(lat, lon) over coastal mountains be weighted in vertical integrals?
- [Plain]: Where mountains rise above 1000 hPa, should underground pressure layers get zero mass weight so the integral stops cleanly at ground pressure p_s?

### Q4: Thermal-Wind Temperature Variable
- [Technical]: Should isobaric thermal-wind vertical shear -du_g/d(ln p) use dry temperature T or virtual temperature T_v = T*(1 + 0.60774*q) with latitude-dependent f(lat) = 2*Omega*sin(lat)?
- [Plain]: Humid air is lighter than dry air—should we account for water vapor buoyancy (virtual temperature) and real latitude Coriolis force when checking wind shear?

## Round 1 — Researcher Verbatim Answers
- Q1: Enforce both physical bounds: 0 <= q <= q_sat(T, p) using standard Bolton/Tetens saturation vapor pressure e_s(T) = 611.2 * exp(17.67 * T_c / (T_c + 243.5)) Pa and q_sat = eps*e_s / (p - (1-eps)*e_s).
- Q2: Yes, strictly use exact spherical divergence (1 / (a * cos(phi))) * [d(Fx)/d(lambda) + d(Fy * cos(phi))/d(phi)] — never drop cos(phi) inside the meridional derivative!
- Q3: Yes, use exact terrain-aware hydrostatic pressure-thickness weights dp/g clipped at ps_pa so sum(w) == (ps_pa - p_top)/g everywhere and levels below ps_pa carry zero mass.
- Q4: Yes, strictly use virtual temperature T_v = T*(1 + ((1/eps)-1)*q) and exact f(lat) = 2*Omega*sin(lat).
