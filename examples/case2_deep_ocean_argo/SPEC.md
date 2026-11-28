# SPEC.md — Frozen Task Contract (Case 2: Deep-Ocean Argo Float Diagnostics)

## Approved Physical Conventions (from QA_RAW.md)
- A-01 Equation of State: Full UNESCO EOS-80 (Fofonoff & Millard 1983). Must match UNESCO (1983) Tech Paper 44 check value: rho(S=35, T=25 C, p=10000 dbar) = 1062.53817 kg/m^3 within 1e-4 kg/m^3.
- A-02 Hydrostatic Pressure: Exact iterative integration dp/dz = rho(S,T,p)*g / 1e4 [dbar] with g = 9.80665 m/s^2, converged to < 1e-8 dbar.
- A-03 Per-Parcel Potential Temperature: For ANY parcel (S, T, p) displaced to p_ref, integrate UNESCO (1983) / Bryden (1973) adiabatic temperature gradient Gamma(S, T, p) via 4th-order Runge-Kutta (RK4) at constant salinity S (state function — NEVER cumulative along the environmental water column!). Must match UNESCO (1983) check value: theta(S=40, T=40 C, p=10000 dbar -> 0 dbar) = 36.89073 C within 1e-4 C.
- A-04 Local-Pressure-Referenced Buoyancy Frequency N^2: For each layer (z_k, z_{k+1}) with midpoint pressure p_mid = 0.5*(p_k + p_{k+1}):
    T_top_adj = theta(S_k, T_k, p_k -> p_mid)
    T_bot_adj = theta(S_{k+1}, T_{k+1}, p_{k+1} -> p_mid)
    rho_top = rho(S_k, T_top_adj, p_mid)
    rho_bot = rho(S_{k+1}, T_bot_adj, p_mid)
    N^2 = (g / (0.5*(rho_top + rho_bot))) * (rho_bot - rho_top) / (z_{k+1} - z_k)
  Report n2_1500_s2 at z_mid = 1500 m (layer 1400..1600 m).
- A-05 Upper-700 m Ocean Heat Content: Linearly interpolate T and S to z = 700.0 m, integrate hydrostatic p and per-parcel theta_0(p -> 0), and compute trapezoidal OHC_700 = integral_0^700 rho(z) * c_p * theta_0(z) dz with c_p = 3991.868 J/(kg*K).

## Executable Physics Constraints (PC-01..PC-05)
- PC-01 (UNESCO Standard Table Verification): Assert EOS-80 rho(35, 25, 10000 dbar) == 1062.53817 (+/- 1e-4) AND rho(35, 5, 0) == 1027.67547 (+/- 1e-4) AND Bryden theta(40, 40, 10000 -> 0) == 36.89073 C (+/- 1e-4 C).
- PC-02 (Adiabatic Neutral Water Column Limit): Construct a purely adiabatic, constant-salinity synthetic profile (S=35, T(z) = theta_inv(35, T0=2.0 C, 0 -> p(z)) from 0 to 2000 m); assert |N^2(z)| < 1e-10 s^-2 at EVERY depth (kills raw in-situ compressibility bugs!).
- PC-03 (State-Function Path Independence): Assert theta(S=34.71, T=2.12, p=2000 -> 0) gives IDENTICAL result whether the overlying 0..1800 m water column is 25 C tropical water or 2 C polar water (kills environmental cumsum path-integral bugs!).
- PC-04 (Thermobaric Consistency / Local-vs-Surface Separation): On the 1400..1600 m deep layer, verify local-pressure N^2 agrees within 1% with the independent thermodynamic identity N^2 = g * (alpha_local * (dT/dz - Gamma_local) - beta_local * dS/dz) (where alpha_local, beta_local are evaluated at p_mid), and strictly exceeds surface-referenced sigma_0 N^2 by >15%.
- PC-05 (Grid-Refinement Convergence & Positivity): Assert all 22 layers of the Argo profile are stably stratified (N^2 > 0), OHC_700 converges within 0.05% under 2x sub-grid refinement of the piecewise-linear (T,S) profile, and rho_2000 > rho_0 + 10 kg/m^3.
