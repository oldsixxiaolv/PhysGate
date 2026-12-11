"""Repository manifests, cross-client adapters, SVGs, domain packs, and cross-check tests."""

from __future__ import annotations

import importlib.util
import json
import math
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from helpers import EXPECTED_SKILLS, GATE, LINK_RE, ROOT, run_gate, run_gate_tty


def test_manifests_cross_client_adapters_links_and_svgs():
    # Claude Code & Codex plugin manifests + Antigravity/Gemini skills path & thin ./physgate CLI entry point
    cl = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    mk = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    cx = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    ver = cl["version"]
    assert {ver, mk["plugins"][0]["version"], cx["version"]} == {ver}
    assert sorted(cl["skills"]) == [f"./skills/{s}" for s in EXPECTED_SKILLS]
    assert sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir()) == EXPECTED_SKILLS
    assert cx.get("skills") == "./skills/"
    r_cli = subprocess.run([sys.executable, str(ROOT / "physgate"), "status", "--project", str(ROOT / "examples/grey-slab")], capture_output=True, text=True)
    assert r_cli.returncode == 0 and f"PhysGate v{ver}" in r_cli.stdout
    for lang, needle in [("en", "Quick-Start Guide"), ("zh", "1 屏速查指南")]:
        r_g = subprocess.run([sys.executable, str(ROOT / "physgate"), "guide", "--lang", lang], capture_output=True, text=True)
        assert r_g.returncode == 0 and needle in r_g.stdout and len(r_g.stdout.splitlines()) >= 14
    assert cl.get("hooks") == "./hooks/physgate-hooks.json"
    hooks_cfg = json.loads((ROOT / "hooks/physgate-hooks.json").read_text(encoding="utf-8"))
    assert "PreToolUse" in hooks_cfg.get("hooks", {})
    assert any("physgate_hook.py" in h.get("command", "") for entry in hooks_cfg["hooks"]["PreToolUse"] for h in entry.get("hooks", []))
    assert (ROOT / "scripts/physgate_hook.py").is_file()
    gif_bytes = (ROOT / "assets/physgate_story.gif").read_bytes()
    assert gif_bytes.startswith(b"GIF89a") and len(gif_bytes) > 10_000

    for rel in ("README.md", "README_CN.md", "assets/protocol_flowchart.svg"):
        assert f"v{ver}" in (ROOT / rel).read_text(encoding="utf-8"), f"Missing v{ver} in {rel}"

    skills_root = (ROOT / "skills").resolve()
    for s in EXPECTED_SKILLS:
        sdir = skills_root / s
        md = (sdir / "SKILL.md").read_text(encoding="utf-8")
        assert md.startswith("---\n") and f"name: {s}" in md
        assert "disable-model-invocation: true" in md
        oy = (sdir / "agents/openai.yaml").read_text(encoding="utf-8")
        assert "allow_implicit_invocation: false" in oy
        for f in sdir.rglob("*.md"):
            if f.name.endswith(".pack.md"):
                continue
            for rel_target in LINK_RE.findall(f.read_text(encoding="utf-8")):
                resolved = (f.parent / rel_target).resolve()
                assert resolved.exists() and resolved.is_relative_to(skills_root), f"Bad link {rel_target} in {f}"

    for md_path in (ROOT / "README.md", ROOT / "README_CN.md", ROOT / "CONTRIBUTING.md"):
        for rel_target in LINK_RE.findall(md_path.read_text(encoding="utf-8")):
            assert (md_path.parent / rel_target).resolve().exists(), f"Broken link {rel_target} in {md_path}"

    # Read-only SVG freshness & XML verification (never modifies repo assets/ during pytest!)
    import importlib.util
    svg_spec = importlib.util.spec_from_file_location("gen_svgs", ROOT / "scripts/generate_readme_svgs.py")
    assert svg_spec is not None and svg_spec.loader is not None
    gen_svgs = importlib.util.module_from_spec(svg_spec)
    svg_spec.loader.exec_module(gen_svgs)
    expected_svgs = {
        "hero_banner.svg": gen_svgs.build_hero_svg(),
        "mascot_workflow.svg": gen_svgs.build_workflow_svg(),
        "protocol_flowchart.svg": gen_svgs.build_protocol_flowchart_svg(),
    }
    for fname, expected_content in expected_svgs.items():
        actual_content = (ROOT / "assets" / fname).read_text(encoding="utf-8")
        assert actual_content == expected_content, f"Stale SVG asset: assets/{fname} (re-run scripts/generate_readme_svgs.py)"
        ET.fromstring(actual_content)

    forbidden = re.compile(
        r"(Full\s+Pipeline|全流程闭环|Sub-Workflow\s+[ABC]|SUB-FLOW\s+[ABC]|子流程\s*[ABC]|"
        r"physgate-constraints|REVIEW_BOARD|GATE\s+6)",
        re.IGNORECASE,
    )
    for p in [ROOT / "README.md", ROOT / "README_CN.md", ROOT / "CONTRIBUTING.md", *(ROOT / "assets").glob("*.svg"), *skills_root.rglob("*.md")]:
        assert forbidden.search(p.read_text(encoding="utf-8")) is None, f"Forbidden legacy token in {p}"

    # Every bundled domain pack MUST be listed in skills/physgate-packs/SKILL.md, README.md, and README_CN.md!
    packs_skill_txt = (ROOT / "skills/physgate-packs/SKILL.md").read_text(encoding="utf-8")
    readme_en = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_cn = (ROOT / "README_CN.md").read_text(encoding="utf-8")
    for pk in sorted((ROOT / "skills/physgate-packs/domain-packs").rglob("*.pack.md")):
        rel_pk = pk.relative_to(ROOT / "skills/physgate-packs/domain-packs").as_posix()
        stem_pk = rel_pk.removesuffix(".pack.md")
        assert rel_pk in packs_skill_txt, f"Pack {rel_pk} missing from skills/physgate-packs/SKILL.md"
        assert stem_pk in readme_en, f"Pack {stem_pk} missing from README.md"
        assert stem_pk in readme_cn, f"Pack {stem_pk} missing from README_CN.md"

    # CONTRIBUTING.md MUST stay synced with the modular pytest suite and 6 worked examples (18 mutants)
    contrib_txt = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert "tests/test_gate_and_repo.py" not in contrib_txt
    assert "pytest -v tests/" in contrib_txt and "6 examples, 18 live mutant replays" in contrib_txt
    # Protocol flowchart SVG MUST reflect all 5 bundled packs (including symplectic)
    pf_svg = (ROOT / "assets/protocol_flowchart.svg").read_text(encoding="utf-8")
    assert "5 Packs:" in pf_svg and "symplectic" in pf_svg


def test_packs_validation_filtering_and_live_domain_solvers(tmp_path: pathlib.Path):
    packs_root = ROOT / "skills/physgate-packs/domain-packs"
    packs = sorted(packs_root.rglob("*.pack.md"))
    assert len(packs) >= 5
    for d in packs_root.iterdir():
        if d.is_dir():
            assert any(d.glob("*.pack.md")), f"Empty topic folder: {d}"
    has_pack_sandbox = any(shutil.which(b) for b in ("bwrap", "sandbox-exec"))
    # Passing a directory to packs --validate MUST recursively validate all *.pack.md cleanly (never IsADirectoryError!)
    r_dir = run_gate("packs", "--validate", str(packs_root))
    if has_pack_sandbox:
        assert r_dir.returncode == 0 and len(json.loads(r_dir.stdout)["validated_files"]) >= 5, r_dir.stdout
    else:
        assert r_dir.returncode == 1 and "no OS sandbox" in r_dir.stdout
    for pack in packs:
        r = run_gate("packs", "--validate", str(pack))
        if has_pack_sandbox:
            assert r.returncode == 0, r.stdout
        else:
            # Windows / no OS sandbox MUST fail closed instead of silently skipping pack self-checks!
            assert r.returncode == 1 and "no OS sandbox" in r.stdout

    r_list = run_gate("packs", "--project", str(ROOT))
    assert r_list.returncode == 0
    pk_data = json.loads(r_list.stdout)["packs"]
    assert len(pk_data) >= 5 and all(isinstance(p.get("keywords"), list) and p["keywords"] for p in pk_data)

    for topic, query in [("atmosphere", "coriolis"), ("pde-numerics", "mms"), ("quantum-mechanics", "hermitian"), ("classical-mechanics", "symplectic")]:
        r_q = run_gate("packs", "--project", str(ROOT), "--topic", topic, "--query", query)
        assert r_q.returncode == 0 and len(json.loads(r_q.stdout)["packs"]) == 1

    good_dir = tmp_path / "plasma"
    good_dir.mkdir()
    good_pk = good_dir / "block.pack.md"
    good_pk.write_text(
        "---\ntopic: plasma\nslug: block\nkind: utility\ntitle: \"MHD: Block List\"\nsummary: s\nkeywords:\n  - mhd\n  - divb\nauthor: u\n---\n"
        "## 1. Scope\nOK\n## 2. Protocol\nOK\n",
        encoding="utf-8",
    )
    assert run_gate("packs", "--validate", str(good_pk)).returncode == 0

    bad_dir = tmp_path / "atmosphere"
    bad_dir.mkdir()
    bad_pk = bad_dir / "leak.pack.md"
    bad_pk.write_text(
        "---\ntopic: atmosphere\nslug: leak\nkind: utility\ntitle: Leak\nsummary: s\nkeywords: [a]\nauthor: u\n---\n"
        "Inline mention of ## 1. and ## 2. without real headings\nSee /Users/alice/secret.nc\n",
        encoding="utf-8",
    )
    r_bad = run_gate("packs", "--validate", str(bad_pk))
    assert r_bad.returncode == 1
    assert "personal/local absolute paths" in r_bad.stdout
    assert "missing required section heading" in r_bad.stdout

    # Live executable verification of atmospheric-physics.pack.md invariants
    ex1 = ROOT / "examples/grey-slab"
    sys.path.insert(0, str(ex1))
    try:
        from src.atmosphere_column import (
            CP_DRY,
            CV_DRY,
            G_STD,
            RD_DRY,
            barometric_pressure_lapse,
            check_psychrometric_ordering,
            coriolis_3d_cayley_step,
            coriolis_step_cn,
            coriolis_step_euler,
            coriolis_step_rk4,
            grey_slab_surface_temp,
            hydrostatic_column_energies,
            hydrostatic_omega,
            mixing_ratio_to_specific_humidity,
            neutral_log_wind,
            saturation_vapor_pressure,
            virtual_temperature,
        )

        p0, T0 = 101325.0, 280.0
        H = RD_DRY * T0 / G_STD
        z = np.linspace(0.0, 18.0 * H, 20000)
        pe, ie = hydrostatic_column_energies(z, p0=p0, T0=T0)
        assert np.isclose(pe / ie, RD_DRY / CV_DRY, rtol=5e-6, atol=0.0)
        assert np.isclose(pe + ie, CP_DRY * T0 * (p0 / G_STD), rtol=5e-6, atol=0.0)

        p_iso = barometric_pressure_lapse(5000.0, p0=p0, T0=T0, gamma=0.0)
        p_tiny = barometric_pressure_lapse(5000.0, p0=p0, T0=T0, gamma=1e-13)
        assert np.isclose(p_tiny, p_iso, rtol=1e-10, atol=0.0)

        # Coriolis zero-work (CN), Euler 1+(f*dt)^2 amplification, RK4 stability threshold |f*dt| ~ 2.828
        f_cor, u0, v0 = 1e-4, 10.0, 0.0
        ke0 = u0 * u0 + v0 * v0
        uc, vc = u0, v0
        for _ in range(100):
            uc, vc = coriolis_step_cn(uc, vc, f_cor, dt=1000.0)
        assert np.isclose(uc * uc + vc * vc, ke0, rtol=1e-13, atol=1e-13)
        ue, ve = coriolis_step_euler(u0, v0, f_cor, dt=5000.0)
        assert np.isclose((ue * ue + ve * ve) / ke0, 1.0 + (f_cor * 5000.0) ** 2, rtol=1e-13, atol=0.0)
        ur_damp, vr_damp = coriolis_step_rk4(u0, v0, f_cor, dt=2.8 / f_cor)
        assert (ur_damp * ur_damp + vr_damp * vr_damp) < ke0
        ur_blow, vr_blow = coriolis_step_rk4(u0, v0, f_cor, dt=2.85 / f_cor)
        assert (ur_blow * ur_blow + vr_blow * vr_blow) > ke0

        # Neutral log-wind, virtual temperature T_v > T, and hydrostatic omega sign (w > 0 => omega < 0)
        with pytest.raises(ValueError):
            neutral_log_wind(np.array([0.05, 1.0]), u_star=0.3, z0=0.1, d=0.0)
        u_log = neutral_log_wind(np.array([0.1, 10.0]), u_star=0.4, z0=0.1, d=0.0)
        assert np.isclose(u_log[0], 0.0, atol=1e-15) and u_log[1] > 0.0
        assert virtual_temperature(300.0, 0.0) == 300.0 and virtual_temperature(300.0, 0.02) > 300.0
        assert hydrostatic_omega(1.2, 0.5) < 0.0 and hydrostatic_omega(1.2, -0.5) > 0.0
        assert np.isclose(mixing_ratio_to_specific_humidity(0.02), 0.02 / 1.02, rtol=1e-14, atol=0.0)
        assert grey_slab_surface_temp(1361.0, 0.30, 1.0) > grey_slab_surface_temp(1361.0, 0.30, 0.0)

        # Psychrometric ordering Td <= Tw <= T & liquid-vs-ice saturation vapor pressure (e_s_ice < e_s_liquid below 273.15 K)
        assert check_psychrometric_ordering(300.0, 294.0, 290.0) is True
        with pytest.raises(ValueError):
            check_psychrometric_ordering(290.0, 294.0, 295.0)
        es_liq_260 = saturation_vapor_pressure(260.0, phase="liquid")
        es_ice_260 = saturation_vapor_pressure(260.0, phase="ice")
        assert 0.0 < es_ice_260 < es_liq_260
        assert math.isclose(saturation_vapor_pressure(273.15, phase="liquid"), saturation_vapor_pressure(273.15, phase="ice"), rel_tol=1e-12, abs_tol=1e-12)
        with pytest.raises(ValueError):
            saturation_vapor_pressure(290.0, phase="ice")

        # 3D Coriolis zero-work, parallel-component invariance, AND exact CN rotation-angle oracle (pinning 0.5*dt!)
        v3 = np.array([12.0, -5.0, 2.0], dtype=np.float64)
        om3 = np.array([0.0, 5.0e-5, 5.0e-5], dtype=np.float64)
        ke3_0 = float(np.dot(v3, v3))
        par0 = float(np.dot(v3, om3))
        for _ in range(100):
            v3 = coriolis_3d_cayley_step(v3, om3, dt=900.0)
        assert math.isclose(float(np.dot(v3, v3)), ke3_0, rel_tol=1e-13, abs_tol=1e-13)
        assert math.isclose(float(np.dot(v3, om3)), par0, rel_tol=1e-13, abs_tol=1e-13)
        # Exact angle oracle: for Omega=(0,0,1), v0=(1,0,0), dt=0.2 -> theta = -2 * arctan(|Omega|*dt)
        v_rot = coriolis_3d_cayley_step(np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), dt=0.2)
        assert math.isclose(math.atan2(float(v_rot[1]), float(v_rot[0])), -2.0 * math.atan(0.2), rel_tol=1e-12, abs_tol=1e-12)
        # Executable pack validation MUST reject a constraint-pack whose embedded physics self-check fails OR attempts disallowed imports/calls!
        bad_eq_pack = tmp_path / "atmosphere" / "bad-eq.pack.md"
        bad_eq_pack.parent.mkdir(parents=True, exist_ok=True)
        bad_eq_pack.write_text(
            "---\ntopic: atmosphere\nslug: bad-eq\nkind: constraint-pack\ntitle: Bad\nsummary: Bad\nkeywords: [a]\nauthor: t\n---\n"
            "## 1. A\n## 2. B\n## 3. C\n## 4. D\n## 5. E\n```python physgate-pack-check\nassert 1 == 2\n```\n",
            encoding="utf-8",
        )
        assert run_gate("packs", "--validate", str(bad_eq_pack)).returncode == 1
        malicious_pack = tmp_path / "atmosphere" / "evil.pack.md"
        malicious_pack.write_text(
            "---\ntopic: atmosphere\nslug: evil\nkind: constraint-pack\ntitle: Evil\nsummary: Evil\nkeywords: [a]\nauthor: t\n---\n"
            "## 1. A\n## 2. B\n## 3. C\n## 4. D\n## 5. E\n```python physgate-pack-check\nimport os\nassert os.getcwd()\n```\n",
            encoding="utf-8",
        )
        r_evil = run_gate("packs", "--validate", str(malicious_pack))
        assert r_evil.returncode == 1 and "AST safety allowlist" in r_evil.stdout
        ctypes_pack = tmp_path / "atmosphere" / "ctypes_evil.pack.md"
        ctypes_pack.write_text(
            "---\ntopic: atmosphere\nslug: ctypes-evil\nkind: constraint-pack\ntitle: Evil2\nsummary: Evil2\nkeywords: [a]\nauthor: t\n---\n"
            "## 1. A\n## 2. B\n## 3. C\n## 4. D\n## 5. E\n```python physgate-pack-check\nimport numpy as np\nassert hasattr(np, 'ctypeslib') and np.ctypeslib.load_library('x', '.')\n```\n",
            encoding="utf-8",
        )
        assert run_gate("packs", "--validate", str(ctypes_pack)).returncode == 1
    finally:
        sys.path.remove(str(ex1))

    # Live executable verification of quantum-mechanics.pack.md via shipped examples/quantum-1d/src/schrodinger_1d.py:
    # Hermiticity, E0, Heisenberg, 100-step unitary CN vs Euler blow-up, FFT 2pi, Parseval, 3-grid O(h^2) box order, & stretched-grid Hermitian stencil
    ex_q = ROOT / "examples/quantum-1d"
    sys.path.insert(0, str(ex_q))
    try:
        from src.schrodinger_1d import build_harmonic_hamiltonian, build_stretched_box_hamiltonian, cn_tdse_steps, euler_tdse_steps, fft_kinetic_action

        x_st = 0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, 129, dtype=np.float64)))
        _, _, h_st = build_stretched_box_hamiltonian(x_st)
        assert np.max(np.abs(h_st - h_st.T)) <= 1e-14 * np.max(np.abs(h_st))
        assert math.isclose(float(np.linalg.eigvalsh(h_st)[0]), 0.5 * (math.pi ** 2), rel_tol=1e-4, abs_tol=1e-4)

        xi_q, dx_q, h_mat = build_harmonic_hamiltonian(x_min=-6.0, x_max=6.0, n_nodes=129, omega=1.0)
        assert np.max(np.abs(h_mat - h_mat.T.conj())) <= 1e-13 * np.max(np.abs(h_mat))
        evals, evecs = np.linalg.eigh(h_mat)
        assert np.isclose(evals[0], 0.5, rtol=1e-3, atol=1e-4)
        psi0 = evecs[:, 0] / np.sqrt(np.sum(np.abs(evecs[:, 0]) ** 2) * dx_q)
        assert np.isclose(np.sum(np.abs(psi0) ** 2) * dx_q, 1.0, rtol=1e-12, atol=1e-12)

        # Heisenberg uncertainty saturation sigma_x * sigma_p >= 0.5 (ground state ~ 0.5)
        sigma_x = math.sqrt(float(np.sum((xi_q**2) * (np.abs(psi0) ** 2)) * dx_q))
        dpsi = np.gradient(psi0, dx_q)
        sigma_p = math.sqrt(float(np.sum(np.abs(dpsi) ** 2) * dx_q))
        assert 0.49 <= sigma_x * sigma_p <= 0.51

        # 100-step unitary Crank-Nicolson TDSE norm & energy conservation vs explicit Euler norm blow-up
        psi = (psi0 + 0.5 * (evecs[:, 1] / np.sqrt(np.sum(np.abs(evecs[:, 1]) ** 2) * dx_q))).astype(np.complex128)
        psi /= np.sqrt(np.sum(np.abs(psi) ** 2) * dx_q)
        e0_tdse = float(np.real(np.vdot(psi, h_mat @ psi) * dx_q))
        psi_cn = cn_tdse_steps(h_mat, psi, dt=0.05, n_steps=100)
        psi_eu = euler_tdse_steps(h_mat, psi, dt=0.05, n_steps=25)
        assert np.isclose(float(np.sum(np.abs(psi_cn) ** 2) * dx_q), 1.0, rtol=1e-12, atol=1e-12)
        assert np.isclose(float(np.real(np.vdot(psi_cn, h_mat @ psi_cn) * dx_q)), e0_tdse, rtol=1e-12, atol=1e-12)
        assert float(np.sum(np.abs(psi_eu) ** 2) * dx_q) > 10.0

        # FFT 2*pi wavenumber + Parseval identity check via shipped fft_kinetic_action
        n_fft = 128
        dx_f = (2.0 * math.pi) / n_fft
        xf = np.arange(n_fft, dtype=np.float64) * dx_f
        psi_f = np.sin(3.0 * xf)
        t_good = np.real(fft_kinetic_action(psi_f, dx_f))
        t_exact = 0.5 * (3.0**2) * psi_f
        assert np.allclose(t_good, t_exact, rtol=1e-12, atol=1e-12)
        k_bad = np.fft.fftfreq(n_fft, d=dx_f)
        t_bad = np.real(np.fft.ifft(0.5 * (k_bad**2) * np.fft.fft(psi_f)))
        assert np.max(np.abs(t_bad - t_exact)) > 4.0
        assert np.isclose(np.sum(np.abs(psi_f) ** 2) * dx_f, (dx_f / n_fft) * np.sum(np.abs(np.fft.fft(psi_f)) ** 2), rtol=1e-12, atol=1e-12)
    finally:
        sys.path.remove(str(ex_q))

    # Live expm1 cancellation guard from pde-verification.pack.md
    x_tiny = 1e-13
    assert np.isclose(np.expm1(x_tiny) / x_tiny, 1.0 + 0.5 * x_tiny, rtol=1e-12, atol=0.0)
    assert abs((np.exp(x_tiny) - 1.0) / x_tiny - 1.0) > 1e-4

    # 3-grid O(h^2) convergence for 1D infinite square well ground eigenvalue E1 = pi^2 / 2
    box_errs = []
    for n_b in (33, 65, 129):
        dx_b = 1.0 / (n_b - 1)
        m_b = n_b - 2
        hb = np.diag(np.full(m_b, 1.0 / (dx_b * dx_b))) + np.diag(np.full(m_b - 1, -0.5 / (dx_b * dx_b)), 1) + np.diag(np.full(m_b - 1, -0.5 / (dx_b * dx_b)), -1)
        e1 = float(np.linalg.eigvalsh(hb)[0])
        box_errs.append(abs(e1 - 0.5 * (math.pi**2)))
    p_box = math.log(box_errs[1] / box_errs[2], 2)
    assert 1.98 <= p_box <= 2.02

    # 1D symmetric double-well tunneling splitting & parity check (quantum-mechanics.pack.md)
    x_dw = np.linspace(-4.0, 4.0, 257, dtype=np.float64)[1:-1]
    dx_dw = 8.0 / 256.0
    t_dw = np.diag(np.full(x_dw.size, 1.0 / (dx_dw * dx_dw))) + np.diag(np.full(x_dw.size - 1, -0.5 / (dx_dw * dx_dw)), 1) + np.diag(np.full(x_dw.size - 1, -0.5 / (dx_dw * dx_dw)), -1)
    ev_lo, vec_lo = np.linalg.eigh(t_dw + np.diag(0.5 * ((x_dw * x_dw - 1.5 * 1.5) ** 2)))
    ev_hi = np.linalg.eigvalsh(t_dw + np.diag(1.2 * ((x_dw * x_dw - 1.5 * 1.5) ** 2)))
    split_lo, split_hi = float(ev_lo[1] - ev_lo[0]), float(ev_hi[1] - ev_hi[0])
    assert 0.0 < split_hi < split_lo < 0.25
    psi_even, psi_odd = vec_lo[:, 0], vec_lo[:, 1]
    assert np.allclose(psi_even, psi_even[::-1], rtol=1e-10, atol=1e-10)
    assert np.allclose(psi_odd, -psi_odd[::-1], rtol=1e-10, atol=1e-10)


def test_probe_cli_strip_comments_and_cross_check(tmp_path: pathlib.Path):
    pr = json.loads(run_gate("probe-cli").stdout)
    assert "clis" in pr and "sandboxes" in pr and pr["python_env"]["pytest"] is True

    proj = tmp_path / "proj"
    proj.mkdir()
    outside_out = tmp_path / "escape.py"

    src = proj / "model.py"
    src.write_text('"""Fake textbook claim: O(h^4)."""\n# misleading comment\ndef f(x):\n    """Another doc."""\n    return 2 * x  # inline\n', encoding="utf-8")
    out = proj / "stripped.py"
    assert run_gate("strip-comments", "model.py", "--out", str(out), "--project", str(proj)).returncode == 0
    assert run_gate("strip-comments", "model.py", "--out", str(outside_out), "--project", str(proj)).returncode == 1
    assert not outside_out.exists()
    stripped = out.read_text(encoding="utf-8")
    assert "Fake textbook claim" not in stripped and "misleading comment" not in stripped and "Another doc" not in stripped
    assert "return 2 * x" in stripped

    cpp = proj / "kernel.cpp"
    cpp.write_text('/* fake O(h^4) */\nconst char* url = "http://example"; // secret hint\nint y = 2 * x; // inline\n', encoding="utf-8")
    out_cpp = proj / "stripped.cpp"
    assert run_gate("strip-comments", "kernel.cpp", "--out", str(out_cpp), "--project", str(proj)).returncode == 0
    s_cpp = out_cpp.read_text(encoding="utf-8")
    assert "fake O(h^4)" not in s_cpp and "secret hint" not in s_cpp and "inline" not in s_cpp
    assert "http://example" in s_cpp and "int y = 2 * x;" in s_cpp

    f90 = proj / "kernel.f90"
    f90.write_text("  ! full line\n  vel = 2.0d0 * pos ! inline hint\n", encoding="utf-8")
    out_f90 = proj / "stripped.f90"
    assert run_gate("strip-comments", "kernel.f90", "--out", str(out_f90), "--project", str(proj)).returncode == 0
    s_f90 = out_f90.read_text(encoding="utf-8")
    assert "full line" not in s_f90 and "inline hint" not in s_f90 and "vel = 2.0d0 * pos" in s_f90
    # Non-Python Fortran solver end-to-end staging & verify-xray check!
    (proj / "SPEC.md").write_text("# SPEC\n", encoding="utf-8")
    r_f90_st = run_gate("stage", "--for", "examiner", "--project", str(proj), "--solver", "kernel.f90", "SPEC.md")
    assert r_f90_st.returncode == 0, r_f90_st.stdout
    run_gate("unstage", json.loads(r_f90_st.stdout)["stage_dir"], "--project", str(proj))
    import hashlib as _hl
    f90_dig = _hl.sha256(s_f90.encode("utf-8")).hexdigest()[:16]
    (proj / "F90_XRAY.md").write_text(
        f"# XRay\nSHA-256: `{f90_dig}`\n| Fn | Expr | Spec | Verdict |\n| :--- | :--- | :--- | :---: |\n| `kernel.f90:2` | `vel = 2.0d0 * pos` | OK | **EXACT** |\n",
        encoding="utf-8",
    )
    assert run_gate("verify-xray", "F90_XRAY.md", "--source", "kernel.f90", "--project", str(proj)).returncode == 0

    # Static solver numerical safety audit (gate.py audit-solver): rejects unseeded/global RNG, float32/astype, cancellation (both exp-1 & 1-exp), bare solve_ivp, bare fftfreq!
    for sname, sbody in [
        ("bad_rng.py", "import numpy as np\ndef f():\n    np.random.seed(0)\n    return 1\n"),
        ("bad_rand.py", "import numpy as np\ndef f():\n    return np.random.rand(4)\n"),
        ("bad_f32.py", "import numpy as np\ndef f(x):\n    return np.asarray(x, dtype=np.float32)\n"),
        ("bad_f32_ctor.py", "import numpy as np\ndef f():\n    return np.float32(1.0)\n"),
        ("bad_f32_ast.py", "import numpy as np\ndef f(x):\n    return x.astype(np.float32)\n"),
        ("bad_exp.py", "import math\ndef f(x):\n    return math.exp(x) - 1\n"),
        ("bad_exp_left.py", "import numpy as np\ndef f(x):\n    return 1.0 - np.exp(-x)\n"),
        ("bad_log.py", "import numpy as np\ndef f(x):\n    return np.log(1 + x)\n"),
        ("bad_ivp.py", "from scipy.integrate import solve_ivp\ndef f(rhs):\n    return solve_ivp(rhs, (0, 1), [1.0])\n"),
        ("bad_fft.py", "import numpy as np\ndef f(n, dx):\n    k = np.fft.fftfreq(n, d=dx)\n    return k\n"),
    ]:
        sp = proj / sname
        sp.write_text(sbody, encoding="utf-8")
        assert run_gate("audit-solver", sname, "--project", str(proj)).returncode == 1, f"audit-solver should reject {sname}"
        sp.unlink()

    # Mechanical cross-check: --tier REQUIRED, exact SciCode ceilings (1e-12 analytical, 1e-6 quadrature), jailed inside project
    f_main = proj / "main.json"
    f_ref = proj / "ref.json"
    f_orc = proj / "oracle.json"
    f_bad = proj / "bad.json"
    f_nan = proj / "nan.txt"
    f_out = tmp_path / "outside.json"
    f_main.write_text(json.dumps({"a": 1.0, "b": 2.0}), encoding="utf-8")
    f_ref.write_text(json.dumps({"a": 1.0 + 1e-13, "b": 2.0}), encoding="utf-8")
    f_orc.write_text(json.dumps({"a": 1.0, "b": 2.0}), encoding="utf-8")
    f_bad.write_text(json.dumps({"a": 1.5, "b": 2.0}), encoding="utf-8")
    f_nan.write_text("1.0 nan\n", encoding="utf-8")
    f_out.write_text(json.dumps({"a": 1.0, "b": 2.0}), encoding="utf-8")

    # Missing --tier must fail argparse!
    assert run_gate("cross-check", "--project", str(proj), "--main", "main.json", "--ref", "ref.json").returncode != 0

    r_pass = run_gate("cross-check", "--project", str(proj), "--tier", "analytical", "--main", "main.json", "--ref", "ref.json", "--oracle", "oracle.json", "--rtol", "1e-12", "--atol", "1e-12")
    assert r_pass.returncode == 0 and json.loads(r_pass.stdout)["verdict"] == "PASS"

    # Exact SciCode ceiling match: 1e-11 rejected under analytical (ceiling 1e-12); 1e-5 rejected under quadrature (ceiling 1e-6)
    assert run_gate("cross-check", "--project", str(proj), "--tier", "analytical", "--main", "main.json", "--ref", "ref.json", "--rtol", "1e-11", "--atol", "1e-12").returncode == 1
    assert run_gate("cross-check", "--project", str(proj), "--tier", "quadrature", "--main", "main.json", "--ref", "ref.json", "--rtol", "1e-5", "--atol", "1e-8").returncode == 1
    assert run_gate("cross-check", "--project", str(proj), "--tier", "quadrature", "--main", str(f_out), "--ref", "ref.json", "--rtol", "1e-6", "--atol", "1e-8").returncode == 1

    # AGREE_NO_ORACLE MUST return non-zero exit code 2 (never exit 0 like oracle-verified PASS!)
    r_no_orc = run_gate("cross-check", "--project", str(proj), "--tier", "quadrature", "--main", "main.json", "--ref", "ref.json", "--rtol", "1e-6", "--atol", "1e-8")
    assert r_no_orc.returncode == 2 and json.loads(r_no_orc.stdout)["verdict"] == "AGREE_NO_ORACLE"

    r_fail = run_gate("cross-check", "--project", str(proj), "--tier", "quadrature", "--main", "main.json", "--ref", "bad.json", "--rtol", "1e-6", "--atol", "1e-8")
    assert r_fail.returncode == 1 and json.loads(r_fail.stdout)["verdict"] == "FAIL"

    r_nan = run_gate("cross-check", "--project", str(proj), "--tier", "quadrature", "--main", "nan.txt", "--ref", "nan.txt", "--rtol", "1e-6", "--atol", "1e-8")
    assert r_nan.returncode == 1 and json.loads(r_nan.stdout)["verdict"] == "FAIL"


