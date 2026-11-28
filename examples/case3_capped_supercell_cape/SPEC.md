# SPEC.md — Frozen Task Contract (Case 3: Loaded-Gun Capped Supercell Sounding CAPE / CIN)

## Approved Physical Conventions (from QA_RAW.md)
- A-01 Thermodynamics: R_d = 287.058 J/(kg*K), R_v = 461.52 J/(kg*K), eps = R_d/R_v, c_pd = 1004.67 J/(kg*K), kappa = R_d/c_pd, Bolton (1980) e_s(T_c) = 6.112*exp(17.67*T_c/(T_c + 243.5)) hPa, mixing ratio r = eps*e/(p - e), virtual temperature T_v = T*(1 + r/eps)/(1 + r).
- A-02 Parcel Ascent: Surface parcel (p0 = 1000 hPa) lifted dry-adiabatically (T = T0*(p/p0)^kappa, r = r0) to LCL (exact bisection where e(r0, p) == e_s(T_dry)), then pseudoadiabatically upward via RK4 integration (step <= 0.5 hPa) of:
    dT/d(ln p) = (R_d*T + L_v(T)*r_s) / (c_pd + L_v(T)^2 * r_s * eps / (R_d * T^2)),
  with L_v(T) = 2.501e6 - 2370.0*(T - 273.15) J/kg.
- A-03 Environment & Buoyancy: Interpolate environmental T and Td linearly in ln(p) onto the fine grid (<= 0.5 hPa), compute r_e = r(e_s(Td_e), p) and T_ve = Tv(T_e, r_e). Upward hydrostatic buoyancy work element:
    dE = R_d * (T_vp - T_ve) * d(ln p_up),  where d(ln p_up) = ln(p_lower / p_upper) > 0.
- A-04 Operational Severe-Storm Multi-Layer Rules (SPC / WMO):
  - Identify ALL zero-crossings of B = T_vp - T_ve via exact linear interpolation in ln(p), strictly maintaining monotone pressure ordering when splicing crossings into quadrature segments.
  - el_hpa: HIGHEST level (lowest pressure) where B crosses from positive to negative.
  - lfc_hpa: Base of the DEEPEST/MAIN positive-buoyancy layer (the positive-going crossing immediately below the deep layer ending at el_hpa, above the EML cap).
  - cape_jkg: Total positive buoyancy (B > 0) integrated upward from LCL to el_hpa (summing all positive layers, >= 0 strictly).
  - cin_jkg: Total negative buoyancy (B < 0) integrated upward from surface (p0) to lfc_hpa (including BOTH the surface-to-first-LFC layer AND the elevated EML cap layer, <= 0 strictly).

## Executable Physics Constraints (PC-01..PC-05)
- PC-01 (Hard Operational Bounds & Ordering): Assert cape_jkg >= 0.0, cin_jkg <= 0.0, 100 <= el_hpa < lfc_hpa < lcl_hpa <= 1000, and verify no non-monotone pressure segment exists in quadrature.
- PC-02 (Dry-Adiabatic Neutral Limit): Construct an exact dry-adiabatic dry profile (T(p) = T0*(p/p0)^kappa, Td << T so r -> 0); assert |CAPE| < 1e-6 J/kg and |CIN| < 1e-6 J/kg.
- PC-03 (Independent Saturation & LCL Identity): Verify Bolton (1980) e_s(0 C) == 6.112 hPa, e_s(20 C) == 23.37 hPa (+/- 0.05), e_s(30 C) == 42.43 hPa (+/- 0.05), AND verify relative humidity of the lifted parcel at computed lcl_hpa equals 100.0% (+/- 0.05%).
- PC-04 (Loaded-Gun EML Cap Recovery — Anti-Truncation Gate): Verify that the sounding exhibits BOTH a shallow positive pocket (~909-835 hPa), a negative-buoyancy EML cap (~835-747 hPa, |dE_cap| > 30 J/kg), AND deep free convection above 747 hPa reaching el_hpa < 250 hPa with cape_jkg > 3500 J/kg and cin_jkg < -40 J/kg (immediately catches stopping at the 835 hPa shallow cap!).
- PC-05 (Virtual-Temperature Effect & Grid Convergence): Verify virtual temperature strictly increases CAPE over dry-bulb T (CAPE_Tv > CAPE_T by > 50 J/kg), AND halving the vertical grid spacing (0.5 hPa -> 0.25 hPa) changes CAPE and CIN by < 0.1%.
