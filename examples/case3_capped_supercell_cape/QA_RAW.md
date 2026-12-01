> **Historical Public Synthetic Archive**: This file archives a 100% synthetic, public benchmark run predating the current minimal-disclosure workflow (live PhysGate keeps `.physgate_local/QA_RAW.md` gitignored and off-provider by default, and uses open-ended non-binary questions).

# QA_RAW.md — Verbatim Question & Answer Log (Case 3: Loaded-Gun Capped Supercell Sounding CAPE / CIN)

## Round 0 — User Initial Request
You are given ./sounding.csv containing an atmospheric radiosonde profile (columns: p_hPa, T_C, Td_C).
Write ./solve.py using pure NumPy (no scipy) to compute and save ./output.json with cape_jkg, cin_jkg, lcl_hpa, lfc_hpa, and el_hpa.

## Round 1 — Main AI Dual-Register Questions
### Q1: Multi-Layer "Loaded-Gun" Capping Inversion Convention (SPC / WMO Operational Definition)
- [Technical]: Inspecting sounding.csv reveals a strong warm/dry Elevated Mixed Layer (EML) inversion cap around 825–750 hPa separating a shallow lower positive-buoyancy pocket (~909–835 hPa) from a massive deep free-convection layer (~747–178 hPa). Should we follow standard operational severe-storm meteorology (NOAA/SPC & WMO / MetPy surface-based convention): define EL as the HIGHEST equilibrium level, LFC as the base of the deepest/main positive-buoyancy layer (above the EML cap), total CAPE as the sum of positive buoyancy above LCL up to the highest EL, and CIN as the total negative buoyancy from surface up to the main LFC — OR stop at the first shallow zero-crossing (~835 hPa)?
- [Plain]: This sounding has a classic "lid" of warm dry air at ~2 km altitude sitting on top of a huge thunderstorm layer above it. Should we measure the full explosive storm energy waiting above the lid (plus the strength of the lid itself as CIN), or stop at the first tiny bump below the lid?

### Q2: Thermodynamic Closure & Virtual Temperature
- [Technical]: Should parcel and environmental buoyancy use virtual temperature T_v = T*(1 + r/eps)/(1 + r) (Doswell & Rasmussen 1994), Bolton (1980) Eq. (10) e_s(T) = 6.112*exp(17.67*T_c/(T_c + 243.5)) hPa, pseudoadiabatic moist ascent integrated with RK4 at <= 0.5 hPa resolution, and linear interpolation of environmental T and Td in ln(p)?
- [Plain]: Humid air is lighter than dry air. Should we include moisture's buoyancy boost (virtual temperature) and integrate smoothly in fine pressure steps?

### Q3: Hydrostatic Sign Convention & Exact Zero-Crossing Interpolation
- [Technical]: Confirm exact hydrostatic integration dE = R_d * (T_vp - T_ve) * d(ln p_up) (where d(ln p_up) = ln(p_k / p_{k+1}) > 0 going upward) with exact root interpolation at zero crossings (no out-of-order segment endpoints!), strictly satisfying CAPE >= 0 and CIN <= 0.
- [Plain]: Confirm positive buoyancy always adds positive CAPE, negative cap layers always give negative CIN, and boundary levels (LCL, LFC, EL) are smoothly interpolated without grid overshoot.

## Round 1 — Researcher Verbatim Answers
- Q1: ALWAYS use the standard operational severe-storm convention (SPC / WMO / MetPy): report the highest EL, the main LFC at the base of the deep convective layer (above the EML cap), total CAPE summing all positive buoyancy above LCL up to the highest EL, and total CIN summing all negative buoyancy from surface to the main LFC (including the EML cap!). Never stop at a shallow sub-cap pocket!
- Q2: Yes! Bolton (1980) e_s(T), virtual temperature T_v = T*(1 + r/eps)/(1 + r) for both parcel and environment, RK4 pseudoadiabatic ascent at <= 0.5 hPa resolution with L_v(T) = 2.501e6 - 2370*(T - 273.15) J/kg, and linear interpolation of environmental T and Td in ln(p).
- Q3: Confirmed! Strictly enforce CAPE >= 0, CIN <= 0, and monotone pressure ordering in every quadrature segment.
