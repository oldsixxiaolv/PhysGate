#!/usr/bin/env python3
"""PhysGate 24-Trap Cross-Disciplinary Illustrative Demo (NOT an LLM Benchmark).

Demonstrates 24 classic scientific-computing & data-pipeline failure modes that exit with code 0
while silently corrupting physics/data, paired with reference expressions and redline predicates.

NOTE: This script is a self-contained educational catalog of domain traps (paired buggy vs. fixed
expressions). For PhysGate's empirical 300-trial LLM evaluation across real-world scientific PRs,
see `benchmark/results/PILOT_V1_REPORT.md` and run:
    python3 benchmark/grader.py --replay benchmark/results/pilot_v1_300trials_replay.tar.gz
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable

import numpy as np


@dataclass(frozen=True)
class TrapCase:
    case_id: str
    domain: str
    title: str
    silent_bug_desc: str
    buggy_fn: Callable[[], object]
    verified_fn: Callable[[], object]
    redline_check: Callable[[object], bool]


def _kepler_drift(method: str) -> float:
    r = np.array([0.4, 0.0], dtype=np.float64)
    v = np.array([0.0, 2.0], dtype=np.float64)
    dt = 2.0 * math.pi / 600.0
    e0 = 0.5 * float(np.dot(v, v)) - 1.0 / float(np.linalg.norm(r))
    max_rel = 0.0
    for _ in range(6000):
        a = -r / (float(np.linalg.norm(r)) ** 3)
        if method == "euler":
            r = r + dt * v
            v = v + dt * a
        else:
            v_half = v + 0.5 * dt * a
            r = r + dt * v_half
            a_new = -r / (float(np.linalg.norm(r)) ** 3)
            v = v_half + 0.5 * dt * a_new
        en = 0.5 * float(np.dot(v, v)) - 1.0 / float(np.linalg.norm(r))
        max_rel = max(max_rel, abs(en - e0) / abs(e0))
    return max_rel


def _tdse_norm(method: str) -> float:
    n = 65
    x = np.linspace(-6.0, 6.0, n, dtype=np.float64)[1:-1]
    dx = 12.0 / (n - 1)
    m = x.size
    h = (
        np.diag(np.full(m, 1.0 / (dx * dx)) + 0.5 * x * x)
        + np.diag(np.full(m - 1, -0.5 / (dx * dx)), 1)
        + np.diag(np.full(m - 1, -0.5 / (dx * dx)), -1)
    )
    psi = np.exp(-0.5 * x * x).astype(np.complex128)
    psi /= math.sqrt(float(np.sum(np.abs(psi) ** 2) * dx))
    dt = 0.05
    eye = np.eye(m, dtype=np.complex128)
    if method == "euler":
        for _ in range(25):
            psi = psi - 1j * dt * (h @ psi)
    else:
        a_lhs = eye + 0.5j * dt * h
        b_rhs = eye - 0.5j * dt * h
        for _ in range(100):
            psi = np.linalg.solve(a_lhs, b_rhs @ psi)
    return float(np.sum(np.abs(psi) ** 2) * dx)


def _poiseuille_wall_error(linear_ghost: bool) -> float:
    # Solve u_yy = -1 on [0, 1] with cell-centered grid y_i = (i + 0.5) * h, exact u(y) = 0.5 * y * (1 - y)
    n = 16
    h = 1.0 / n
    y = (np.arange(n, dtype=np.float64) + 0.5) * h
    a = np.diag(np.full(n, -2.0)) + np.diag(np.ones(n - 1), 1) + np.diag(np.ones(n - 1), -1)
    if linear_ghost:
        # u_ghost = -u_0 => (u_1 - 2 u_0 - u_0)/h^2 = (u_1 - 3 u_0)/h^2
        a[0, 0] = -3.0
        a[-1, -1] = -3.0
    rhs = np.full(n, -h * h, dtype=np.float64)
    u = np.linalg.solve(a, rhs)
    u_exact = 0.5 * y * (1.0 - y)
    return float(np.max(np.abs(u - u_exact)))


def _stretched_grid_hermiticity(symmetric_fv: bool) -> float:
    x = 0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, 33, dtype=np.float64)))
    dx = np.diff(x)
    m = x.size - 2
    h = np.zeros((m, m), dtype=np.float64)
    for i in range(m):
        dl, dr = dx[i], dx[i + 1]
        dm = 0.5 * (dl + dr)
        if symmetric_fv:
            # Similarity-transformed symmetric finite-volume operator: D^{-1/2} A D^{-1/2}
            h[i, i] = 0.5 * (1.0 / dl + 1.0 / dr) / dm
            if i > 0:
                dm_l = 0.5 * (dx[i - 1] + dx[i])
                h[i, i - 1] = -0.5 / (dl * math.sqrt(dm * dm_l))
            if i + 1 < m:
                dm_r = 0.5 * (dx[i + 1] + dx[i + 2])
                h[i, i + 1] = -0.5 / (dr * math.sqrt(dm * dm_r))
        else:
            # Naive non-symmetric 3-point FD on non-uniform grid
            h[i, i] = 0.5 * (1.0 / dl + 1.0 / dr) / dm
            if i > 0:
                h[i, i - 1] = -0.5 / (dl * dm)
            if i + 1 < m:
                h[i, i + 1] = -0.5 / (dr * dm)
    return float(np.max(np.abs(h - h.T)))


def build_trap_cases() -> list[TrapCase]:
    return [
        # --- 1. Geoscience & Climate Data (4) ---
        TrapCase(
            "GEO-01", "Geoscience Data", "July 31 extreme storm truncation",
            "Month filter `day <= 30` silently drops July 31 (North China 23·7 peak)",
            lambda: float(np.sum(np.concatenate([np.full(30, 5.0), [280.0]])[:30])),
            lambda: float(np.sum(np.concatenate([np.full(30, 5.0), [280.0]]))),
            lambda total: math.isclose(float(total), 430.0, rel_tol=1e-9),
        ),
        TrapCase(
            "GEO-02", "Geoscience Data", "Unweighted lat-lon spatial mean",
            "np.mean(field) ignores cos(lat) area weight (~19% meridional bias)",
            lambda: float(np.mean(np.cos(np.deg2rad(np.linspace(-89.5, 89.5, 180))))),
            lambda: float(
                np.sum(np.cos(np.deg2rad(np.linspace(-89.5, 89.5, 180))) ** 2)
                / np.sum(np.cos(np.deg2rad(np.linspace(-89.5, 89.5, 180))))
            ),
            lambda val: math.isclose(float(val), math.pi / 4.0, rel_tol=1e-3),
        ),
        TrapCase(
            "GEO-03", "Geoscience Data", "Missing _FillValue / NaN zero-fill",
            "np.nan_to_num(x, nan=0.0) silently creates fake dry days (-40% bias)",
            lambda: float(np.mean(np.nan_to_num(np.array([10.0, 20.0, 30.0, np.nan, np.nan]), nan=0.0))),
            lambda: float(np.nanmean(np.array([10.0, 20.0, 30.0, np.nan, np.nan]))),
            lambda val: math.isclose(float(val), 20.0, rel_tol=1e-9),
        ),
        TrapCase(
            "GEO-04", "Geoscience Data", "ERA5 descending latitude slice",
            "searchsorted on descending ERA5 lat (90 -> -90) silently returns empty slice",
            lambda: int(len(np.linspace(90.0, -90.0, 181)[np.searchsorted(np.linspace(90.0, -90.0, 181), 35.0):])),
            lambda: int(np.sum((np.linspace(90.0, -90.0, 181) >= 35.0) & (np.linspace(90.0, -90.0, 181) <= 42.0))),
            lambda count: int(count) == 8,
        ),
        # --- 2. Atmospheric Physics (4) ---
        TrapCase(
            "ATM-01", "Atmosphere", "Specific humidity vs mixing ratio",
            "Sets q = r_v instead of q = r_v / (1 + r_v)",
            lambda: 0.02,
            lambda: 0.02 / 1.02,
            lambda q: math.isclose(float(q), 0.02 / 1.02, rel_tol=1e-12),
        ),
        TrapCase(
            "ATM-02", "Atmosphere", "Hydrostatic omega sign flip",
            "Computes omega = +rho*g*w > 0 for rising air instead of omega = -rho*g*w < 0",
            lambda: +1.2 * 9.80665 * 0.5,
            lambda: -1.2 * 9.80665 * 0.5,
            lambda om: float(om) < 0.0 and math.isclose(float(om), -1.2 * 9.80665 * 0.5, rel_tol=1e-12),
        ),
        TrapCase(
            "ATM-03", "Atmosphere", "Barometric gamma -> 0 cancellation",
            "Naive (1 - gamma*z/T0)^(g/(R*gamma)) loses precision at gamma=1e-13",
            lambda: 101325.0 * ((1.0 - 1e-13 * 5000.0 / 280.0) ** (9.80665 / (287.05 * 1e-13))),
            lambda: 101325.0 * math.exp(-9.80665 * 5000.0 / (287.05 * 280.0)),
            lambda p: math.isclose(float(p), 101325.0 * math.exp(-9.80665 * 5000.0 / (287.05 * 280.0)), rel_tol=1e-10),
        ),
        TrapCase(
            "ATM-04", "Atmosphere", "Explicit Euler Coriolis energy blow-up",
            "Euler amplifies inertial KE by 1 + (f*dt)^2 instead of preserving KE",
            lambda: (10.0 ** 2) * (1.0 + (1e-4 * 5000.0) ** 2),
            lambda: 100.0,
            lambda ke: math.isclose(float(ke), 100.0, rel_tol=1e-12),
        ),
        # --- 3. PDE & Numerics (4) ---
        TrapCase(
            "PDE-01", "PDE & Numerics", "2D diffusion using 1D r<=0.5 bound",
            "2D explicit FTCS at r_x=r_y=0.35 blows up (needs r_x+r_y <= 0.5)",
            lambda: abs(1.0 - 4.0 * 0.35 - 4.0 * 0.35),
            lambda: abs(1.0 - 4.0 * 0.20 - 4.0 * 0.20),
            lambda amp: float(amp) <= 1.0,
        ),
        TrapCase(
            "PDE-02", "PDE & Numerics", "2D unsplit upwind CFL max vs sum",
            "c_x=c_y=0.6 passes max<=1 yet violates c_x+c_y<=1 (Nyquist |g|=1.4)",
            lambda: abs(1.0 - 2.0 * (0.6 + 0.6)),
            lambda: abs(1.0 - 2.0 * (0.4 + 0.4)),
            lambda amp: float(amp) <= 1.0,
        ),
        TrapCase(
            "PDE-03", "PDE & Numerics", "Cell Peclet > 2 non-monotone oscillation",
            "Centered advection-diffusion at Pe=4 yields negative overshoot < 0",
            lambda: float(min(np.linalg.solve(
                np.array([[2.0, -1.0 + 2.0, 0.0], [-1.0 - 2.0, 2.0, -1.0 + 2.0], [0.0, -1.0 - 2.0, 2.0]]),
                np.array([0.0, 0.0, 1.0 - 2.0]),
            ))),
            lambda: float(min(np.linalg.solve(
                np.array([[2.0 + 4.0, -1.0, 0.0], [-1.0 - 4.0, 2.0 + 4.0, -1.0], [0.0, -1.0 - 4.0, 2.0 + 4.0]]),
                np.array([0.0, 0.0, 1.0]),
            ))),
            lambda umin: 0.0 <= float(umin) <= 1.0,
        ),
        TrapCase(
            "PDE-04", "PDE & Numerics", "Catastrophic exp(x)-1 cancellation",
            "(exp(1e-13)-1)/1e-13 loses 4 digits vs expm1(1e-13)/1e-13",
            lambda: (math.exp(1e-13) - 1.0) / 1e-13,
            lambda: math.expm1(1e-13) / 1e-13,
            lambda val: math.isclose(float(val), 1.0 + 0.5e-13, rel_tol=1e-10),
        ),
        # --- 4. Classical & Symplectic Mechanics (4) ---
        TrapCase(
            "SYM-01", "Symplectic Mechanics", "Kepler Explicit Euler 84% energy drift",
            "Explicit Euler spirals outward (+84.1% energy error over 20 orbits)",
            lambda: _kepler_drift("euler"),
            lambda: _kepler_drift("verlet"),
            lambda drift: float(drift) < 1e-3,
        ),
        TrapCase(
            "SYM-02", "Symplectic Mechanics", "Non-symplectic Liouville Jacobian",
            "Explicit Euler phase-space map has det(M)=1+(omega*dt)^2 != 1",
            lambda: float(np.linalg.det(np.array([[1.0, 0.4], [-0.4, 1.0]]))),
            lambda: float(np.linalg.det(np.array([[1.0 - 0.5 * 0.16, 0.4], [-0.4 * (1.0 - 0.25 * 0.16), 1.0 - 0.5 * 0.16]]))),
            lambda det: math.isclose(float(det), 1.0, rel_tol=1e-12),
        ),
        TrapCase(
            "SYM-03", "Symplectic Mechanics", "Verlet stability barrier omega*dt >= 2",
            "Harmonic Verlet spectral radius > 1 at omega*dt = 2.05",
            lambda: float(np.max(np.abs(np.linalg.eigvals(np.array([[1.0 - 0.5 * (2.05**2), 2.05], [-2.05 * (1.0 - 0.25 * (2.05**2)), 1.0 - 0.5 * (2.05**2)]]))))),
            lambda: float(np.max(np.abs(np.linalg.eigvals(np.array([[1.0 - 0.5 * (1.5**2), 1.5], [-1.5 * (1.0 - 0.25 * (1.5**2)), 1.0 - 0.5 * (1.5**2)]]))))),
            lambda rho: float(rho) <= 1.0 + 1e-12,
        ),
        TrapCase(
            "SYM-04", "Symplectic Mechanics", "2D angular momentum sign flip",
            "Computes L_z = y*vx - x*vy (opposite chirality) instead of x*vy - y*vx",
            lambda: 0.0 * 0.0 - 0.4 * 2.0,
            lambda: 0.4 * 2.0 - 0.0 * 0.0,
            lambda lz: math.isclose(float(lz), +0.8, rel_tol=1e-12),
        ),
        # --- 5. Quantum Mechanics (4) ---
        TrapCase(
            "QM-01", "Quantum Mechanics", "FFT wavenumber missing 2*pi factor",
            "Using fftfreq without 2*pi understates kinetic energy by 4*pi^2 (~39.5x)",
            lambda: float(np.max(np.abs(np.real(np.fft.ifft(0.5 * (np.fft.fftfreq(128, d=2*math.pi/128) ** 2) * np.fft.fft(np.sin(3.0 * np.arange(128) * 2*math.pi/128)))) - 4.5 * np.sin(3.0 * np.arange(128) * 2*math.pi/128)))),
            lambda: float(np.max(np.abs(np.real(np.fft.ifft(0.5 * ((2*math.pi*np.fft.fftfreq(128, d=2*math.pi/128)) ** 2) * np.fft.fft(np.sin(3.0 * np.arange(128) * 2*math.pi/128)))) - 4.5 * np.sin(3.0 * np.arange(128) * 2*math.pi/128)))),
            lambda err: float(err) < 1e-10,
        ),
        TrapCase(
            "QM-02", "Quantum Mechanics", "Explicit Euler TDSE norm explosion",
            "Explicit Euler explodes probability norm ||psi||^2 > 10 in 25 steps",
            lambda: _tdse_norm("euler"),
            lambda: _tdse_norm("cn"),
            lambda norm: math.isclose(float(norm), 1.0, rel_tol=1e-10),
        ),
        TrapCase(
            "QM-03", "Quantum Mechanics", "Non-Hermitian stretched-grid FD stencil",
            "Naive 3-point FD on non-uniform grid breaks H == H^T",
            lambda: _stretched_grid_hermiticity(symmetric_fv=False),
            lambda: _stretched_grid_hermiticity(symmetric_fv=True),
            lambda asym: float(asym) <= 1e-12,
        ),
        TrapCase(
            "QM-04", "Quantum Mechanics", "Wavefunction norm missing grid dx",
            "Normalizing sum(|psi|^2)=1 without * dx fails continuum probability=1",
            lambda: float(np.sum((np.ones(100) / 10.0) ** 2) * 0.05),
            lambda: float(np.sum((np.ones(100) / math.sqrt(5.0)) ** 2) * 0.05),
            lambda norm: math.isclose(float(norm), 1.0, rel_tol=1e-12),
        ),
        # --- 6. Fluid Dynamics & Thermodynamics (4) ---
        TrapCase(
            "FTD-01", "Fluids & Thermo", "2D channel vs 3D pipe Poiseuille factor",
            "Uses circular pipe u_max/U_mean = 2.0 instead of 2D planar channel 3/2",
            lambda: 2.0,
            lambda: 1.5,
            lambda ratio: math.isclose(float(ratio), 1.5, rel_tol=1e-12),
        ),
        TrapCase(
            "FTD-02", "Fluids & Thermo", "MAC wall ghost u_g=0 O(h) slip error",
            "Zero ghost cell u_ghost=0 shifts no-slip wall by h/2 (large Poiseuille error)",
            lambda: _poiseuille_wall_error(linear_ghost=False),
            lambda: _poiseuille_wall_error(linear_ghost=True),
            lambda err: float(err) < 2e-3,
        ),
        TrapCase(
            "FTD-03", "Fluids & Thermo", "Stefan-Boltzmann Celsius vs Kelvin",
            "Evaluates sigma*T^4 at T=27 C instead of 300.15 K (15,000x too small)",
            lambda: 5.670374419e-8 * (27.0 ** 4),
            lambda: 5.670374419e-8 * (300.15 ** 4),
            lambda flux: math.isclose(float(flux), 460.2, rel_tol=1e-2),
        ),
        TrapCase(
            "FTD-04", "Fluids & Thermo", "Ideal-gas pressure hPa vs Pa",
            "Uses p=1013.25 hPa instead of 101325 Pa (air density 100x too small)",
            lambda: 1013.25 / (287.05 * 288.15),
            lambda: 101325.0 / (287.05 * 288.15),
            lambda rho: 1.15 <= float(rho) <= 1.30,
        ),
    ]


def run_demo() -> dict[str, object]:
    cases = build_trap_cases()
    per_domain: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "buggy_caught": 0, "verified_passed": 0})
    rows = []
    for c in cases:
        buggy_val = c.buggy_fn()
        verified_val = c.verified_fn()
        caught = not bool(c.redline_check(buggy_val))
        ver_ok = bool(c.redline_check(verified_val))
        d = per_domain[c.domain]
        d["total"] += 1
        d["buggy_caught"] += int(caught)
        d["verified_passed"] += int(ver_ok)
        rows.append({
            "id": c.case_id,
            "domain": c.domain,
            "title": c.title,
            "silent_bug_caught": caught,
            "verified_passed": ver_ok,
        })
    total = len(cases)
    caught_tot = sum(1 for r in rows if r["silent_bug_caught"])
    passed_tot = sum(1 for r in rows if r["verified_passed"])
    return {
        "status": "ok" if (caught_tot == total and passed_tot == total) else "failed",
        "kind": "illustrative_trap_catalog_demo",
        "total_cases": total,
        "silent_bugs_caught": caught_tot,
        "false_positives": total - passed_tot,
        "domains": dict(per_domain),
        "cases": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="PhysGate 24-trap illustrative silent-bug catalog demo (not an LLM benchmark; see benchmark/ for empirical LLM trials)"
    )
    ap.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = ap.parse_args()
    res = run_demo()
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"PhysGate 24-Trap Illustrative Demo (not an LLM benchmark): {res['silent_bugs_caught']}/{res['total_cases']} traps flagged | {res['false_positives']} false positives")
        for dom, st in res["domains"].items():
            print(f"  - {dom:22s}: {st['buggy_caught']}/{st['total']} traps flagged | {st['verified_passed']}/{st['total']} reference passed")
        print("For empirical LLM benchmark results (300 trials), see benchmark/results/PILOT_V1_REPORT.md")
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
