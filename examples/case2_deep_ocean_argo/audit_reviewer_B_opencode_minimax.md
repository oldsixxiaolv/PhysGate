> **Historical Public Synthetic Archive (Round-1 Pre-Remediation Audit — Verdict: FATAL / NEEDS-FIX)**: Archived verbatim from V1 before Stage-6 `OHC_700` truncation & 36-test suite remediation; predates the current `GATE 4` isolated-staging workflow. Any `/tmp/physgate_ab_exp/...` links below are original isolated sandbox paths preserved verbatim from that run.

I'll start by reading all the raw files directly.
Now let me set up an isolated scratch area so I can numerically audit without touching the audited tree.
The code reproduces both SPEC check values exactly — but my independent rebuild disagrees. Let me diff the two implementations term by term.
The code's one-atmosphere density has an unusual bracketing. I need an authoritative EOS-80 reference to settle it.
The authoritative python-seawater EOS-80 confirms the code's unusual bracketing is actually correct. Now let me check the secant bulk modulus (`seck`) and install the reference package.
Now I'll vendor the authoritative EOS-80 reference locally and do a systematic comparison.
Let me verify the vendored reference reproduces its own doctest values, and reverse-engineer the code's effective K.
Now I have the true nesting. Let me run the comprehensive physics audit against the authoritative reference.
Now the OHC and the remaining constraints:
The baseline (pre-SPEC) run gives `ohc_700 = 3.045e10` — confirming the audited 4.60e10 is over-integrated. Final verification batch:
I have all the evidence I need. Here is the audit.

---

# Physical Oceanography Audit — Argo Case 2 (`/tmp/physgate_ab_exp/argo/physgate`)

**Verdict: NEEDS-FIX** — 1 Fatal, 1 Major, 5 Minor. The EOS-80/Bryden core is *exact*; the delivered OHC_700 number is *wrong by +51%*.

Verification setup (read-only; all work done in a scratch copy, audited tree untouched): vendored authoritative EOS-80 (`pyoceans/python-seawater` `eos80.py`+`library.py`, the implementation validated against UNESCO TP44 p.22), TEOS-10 via `gsw` 3.6.23, and `scipy.solve_ivp` as an independent integrator.

---

## FATAL

### F1 — `ohc_700_jm2` integrates 0–2000 m, not 0–700 m  (`solve.py:288-303, 320, 328`)

`_refine_grid` builds the quadrature grid by concatenating the **entire** input depth vector with the 700 m level and never truncates:

```
294:  zlev = np.concatenate((np.asarray(z, dtype=float), [z_extra]))   # z runs 0..2000
320:  zg = _refine_grid(z, T, S, z_target, max_dz)
328:  return float(np.trapezoid(rho * CP * theta0, zg))                 # integrates zg[0]..zg[-1] = 0..2000
```

Measured (`a6_ohc.py`):

| quantity | value (J/m²) |
|---|---|
| delivered `ohc_700_jm2` | **4.602076297e10** |
| correct 0–700 m (solve.py EOS, own quadrature, dz=1 m) | **3.040148e10** |
| independent EOS-80 + UNESCO `ptmp` re-implementation | 3.040148e10 |
| TEOS-10 density cross-check | 3.039761e10 |
| harness's own pre-SPEC baseline run (`argo/baseline/output.json`) | 3.044819e10 |
| 700–2000 m contribution wrongly **added** | +1.552336e10 |

Error = **+1.5619e10 J/m² (+51.4 %)**, contradicting SPEC A-05 ("`integral_0^700`") and the QA answer to Q3. `output.json` is bit-reproducible from `solve.py`, so this is a live defect, not stale output.

**Why nothing caught it:** PC-05's refinement test *passes* on the wrong quantity — `max_dz` 5→2.5 m changes the value by 9.1e-8 relative (spec asks 0.05 %). Refinement convergence tests the quadrature, never the integration domain. A domain assertion (`zg[-1] == 700`) was needed and is absent.

**Fix:** filter `zlev <= z_target` inside `_refine_grid`; the answer becomes 3.0401e10 J/m².

---

## MAJOR

### M2 — `test_physics_constraints.py` does not exist; PC-01…PC-05 were never executed

The file listed in the audit prompt is **absent** (`ls`: only `solve.py`, `output.json`, `argo_profile.csv` + frozen `SPEC.md`/`QA_RAW.md`). The sibling case (`case1/physgate/`) contains a 548-line independent constraint suite written by the same agent — the argo case shipped **none**.

Answering audit item (4) directly: there is nothing circular or watered-down, because **there is no test artifact at all** — SPEC.md's "Executable Physics Constraints (PC-01..PC-05)" section (§16-21) is unimplemented, so F1, and any future regression, ships unverified.

Two of the SPEC's constraints are additionally formulated so weakly that a faithful implementation would *pass vacuously*:

- **PC-03** as written ("theta(S=34.71, T=2.12, p=2000 → 0) gives IDENTICAL result whether the overlying column is tropical or polar") is satisfied by construction: `potential_temperature(S,T,p,p_ref)` is a pure 4-argument function (`solve.py:162`), so repeat calls are bit-identical (measured Δ = 0.0). The *physical* version is **not** bit-identical: hydrostatic p(2000 m) is 2015.985 dbar under a 25 °C overlying column vs 2025.332 dbar under a 2 °C column (Δ = 9.35 dbar), giving θ = 1.98009106 vs 1.97929559 (Δ = 8.0e-4 °C). The code's per-parcel state-function approach is *correct* and satisfies the QA's real intent ("never cumulative along the environmental column", `solve.py:162-192`); it is the SPEC's test formulation that is vacuous.
- **PC-04**'s identity `N² = g[α(dT/dz − Γ_local) − β·dS/dz]` mixes units (Γ [K/dbar] vs dT/dz [K/m]). The dimensionally correct form is `N² = g[α(dT/dz − Γ·dp/dz) − β·dS/dz]`. With correct units the code's N² matches to **3.4e-6 relative** (2.452323e-6 vs 2.452315e-6) — excellent — but the code never performs this check: `thermo_coefficients` (`solve.py:114`) and `sigma0_buoyancy_frequency` (`solve.py:264`) are **dead code**, never called anywhere in `solve.py`.

---

## MINOR

- **m1 — Unstated temperature scale.** The code treats CSV temperatures as IPTS-68 (EOS-80's native scale). The Argo CSV is presumably ITS-90. Measured impact: ΔOHC +0.024 %, ΔN²_1500 +0.020 %, Δρ_2000 −7.0e-5 kg/m³. PC-01's check values are IPTS-68-based, so both conventions pass; the convention should be documented.
- **m2 — A-02's "converged to < 1e-8 dbar" is a claim about the Newton residual only.** The layer-wise trapezoidal *scheme* error vs an independent `solve_ivp` of dp/dz = ρ(S,T,p)g/1e4 is **2.35e-2 dbar** at 2000 m (p_code = 2023.88571 vs p_ivp = 2023.88693 dbar), i.e. 2300× the quoted tolerance. Physically negligible (Δθ ≈ 2e-6 °C), but the wording is false as written.
- **m3 — Dead code**: `thermo_coefficients` (`:114`), `sigma0_buoyancy_frequency` (`:264`) never called; the PC-04 cross-check is therefore never self-verified.
- **m4 — `np.trapezoid` (`:328`) requires NumPy ≥ 2.0** (env has 2.5.3 ✓); `np.trapz` is portable to NumPy 1.x.
- **m5 — No self-check in `main()`**: the two TP44 density check values and the Bryden θ check are never evaluated at runtime, so a coefficient regression would pass silently.

---

## What is CORRECT (explicitly verified, not assumed)

**1. UNESCO EOS-80 coefficients — EXACT, no sign/exponent errors.** The code's unusual bracketing is the genuine TP44 form, not a bug (I initially mis-parsed the nesting; the authoritative implementation settles it):

```
ro = ρw + S·[A(T) + √S·(B(T) + √S·4.8314e-4)]        →  S, S^{3/2}, S² terms  ✓
K  = Kw + S·[f(T) + √S·g(T)] + p1·[Aw + S·(i(T) + √S·1.91075e-4)] + p1²·[Bw + S·m(T)]  ✓
```
(`solve.py:94-100`, `:103-109` — the `p1²` on the B term and the `S^{3/2}` structure are both correct and are what make the check values land.)

| check | code | TP44 | Δ |
|---|---|---|---|
| ρ(35,25,10000 dbar) | 1062.53817176 | 1062.53817 | 1.8e-6 |
| ρ(35,5,0) | 1027.67546528 | 1027.67547 | 4.7e-6 |
| ρ(35,0,0) (TP44 p.22) | 1028.10633141 | 1028.10633141 | 0 |
| ρ(0,0,10000) (TP44 p.22) | 1045.33710972 | 1045.33710972 | 0 |
| ρ(35,30,10000) | 1060.55351765 | 1060.55058771 | 2.9e-3 (ITS-68/90 only) |

**2. Bryden (1973) / UNESCO TP44 eq. 31 — EXACT.** Coefficient sets `a=[3.5803e-5, 8.5258e-6, −6.836e-8, 6.6228e-10]`, `b=[1.8932e-6, −4.2393e-8]`, `c=[1.8741e-8, −6.7795e-10, 8.733e-12, −5.4481e-14]`, `d=[−1.1351e-10, 2.7759e-12]`, `e=[−4.6206e-13, 1.8676e-14, −2.1687e-16]` (`solve.py:154-159`) match the reference **term-for-term, sign-for-sign**. Γ(40,40,10000) = 3.2559758e-4 = the TP44 tabulated 3.255976e-4 ✓. The `(S−35)` shift is applied correctly (`:150`).

**3. Potential temperature — correct and path-independent.** RK4 on dT/dp = Γ; step-independent to 4.3e-14 K (20→1 dbar); matches the UNESCO TP44 4-stage `ptmp` scheme to 2.6e-5 °C; hits the SPEC check θ(40,40,10000→0) = **36.89069327** (|Δ| = 3.7e-5 < 1e-4) ✓. Per-parcel, never accumulated along the column ✓.

**4. Local-pressure N² — physically right.** Displaced-parcel formulation at p_mid (`solve.py:235-261`) matches the units-correct thermodynamic identity to 3.4e-6 relative. At 1400–1600 m: local = 2.4523e-6 vs σ₀-referenced = 1.9227e-6 → **+27.6 %** (SPEC PC-04 needs >15 %) ✓. All 22 layers N² > 0 ✓ (min 1.472e-6). The separation grows with depth (1.40× at 1900 m), as thermobaricity requires. Note this is ~28 % above the harness baseline's surface-referenced 1.9144e-6 — exactly the effect the QA asked for.

**5. PC-02 (adiabatic column) holds exactly:** max|N²| = **0.000e+00** s⁻² on a synthetic adiabatic S=35 profile (this test is EOS-independent, which is why it would not have caught coefficient errors).

**6. Hydrostatic pressure:** p(2000 m) = 2023.88571 dbar, within 2.35e-2 dbar of an independent IVP ✓. **ρ_2000 = 1037.05135 kg/m³**, matching the harness's independent baseline run to 5e-6 ✓. `output.json` is bit-reproducible from `solve.py`; all four required keys present; 22 N² values ✓.

---

## Bottom line

The physics *machinery* is high quality and the EOS/Bryden transcription — the part most likely to hide sign and exponent errors — is **exact**. What is broken is the **integration domain** of `ocean_heat_content`, which silently converts "upper 700 m OHC" into "upper 2000 m OHC" (+51 %), and the **absence of the executable constraint suite** that was supposed to police exactly this. Fix F1 (truncate the grid to z ≤ 700 m → 3.0401e10 J/m²) and add the PC-01…PC-05 suite with an explicit `zg[-1] == 700` domain assertion plus an independent OHC re-implementation; then this ships.
