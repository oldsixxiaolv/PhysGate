# SPEC.md — Frozen Task Contract (Case 1: 3D Atmospheric River Diagnostics)

## Approved Physical Conventions (from QA_RAW.md)
- A-01 Thermodynamic Humidity Bound: Enforce 0 <= q <= q_sat(T, p) with e_s(T) = 611.2 * exp(17.67 * (T - 273.15) / (T - 273.15 + 243.5)) Pa, eps = R_d / R_v = 287.058 / 461.52.
- A-02 Spherical Divergence: div(F) = (1 / (a * cos(phi))) * [d(Fx)/d(lambda) + d(Fy * cos(phi))/d(phi)], a = 6.37122e6 m, 2nd-order central differences.
- A-03 Terrain-Aware Vertical Integration: Hydrostatic dp/g layer weights clipped strictly at surface pressure ps_pa; sum(dp/g) == (ps_pa - p_top)/g0 with g0 = 9.80665 m/s^2.
- A-04 Moist Thermal Wind: shear_36n = -(R_d / f(phi)) * (1/a) * d(T_v)/d(phi) at profile closest to lat=36N, lon=202E, with T_v = T*(1 + ((1/eps)-1)*q), f(phi) = 2*Omega*sin(phi), Omega = 7.2921159e-5 rad/s.
- A-05 Moist Static Energy: MSE = c_pd*T + g0*z + L_v*q, c_pd = 1004.67 J/(kg*K), L_v = 2.501e6 J/kg.

## Executable Physics Constraints (PC-01..PC-05)
- PC-01: Assert 0 <= q_phys <= q_sat(T, p) + 1e-12 everywhere; verify raw input contained negative & supersaturated values that were corrected.
- PC-02: Analytical spherical divergence test on F_lon = 0, F_lat = cos(phi) (exact div = -2*sin(phi)/a, proving the cos(phi) curvature term inside d(Fy*cos(phi))/d(phi) is NOT omitted!).
- PC-03: Exact column hydrostatic mass conservation sum(w, axis=0) == (ps_pa - p_top)/g0 to rtol=1e-12, and strictly zero weight on levels p >= 850 hPa over mountain crest ps < 800 hPa.
- PC-04: Thermal-wind shear_36n matches actual -du/d(ln p) of input geostrophic wind u within < 1.5% relative L2 norm across interior levels (300..900 hPa).
- PC-05: No NaN/Inf in any output; exact shapes ivt_mag (nlat,nlon), div_ivt (nlat,nlon), div_mse (nlat,nlon), shear_36n (nlev,).
