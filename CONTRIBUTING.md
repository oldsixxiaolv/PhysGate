# Contributing to PhysGate

PhysGate pairs **five instant domain-neutral slash commands** (`/physgate-init`, `/physgate-design`, `/physgate-build`, `/physgate-audit`, `/physgate-packs`) backed by [`gate.py`](./skills/physgate-build/scripts/gate.py) with a community-extensible library of **Domain & Topic Packs** ([`skills/physgate-packs/domain-packs/`](./skills/physgate-packs/SKILL.md)), currently shipping:

- [`atmosphere/atmospheric-physics.pack.md`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md)
- [`pde-numerics/pde-verification.pack.md`](./skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md)
- [`quantum-mechanics/quantum-mechanics.pack.md`](./skills/physgate-packs/domain-packs/quantum-mechanics/quantum-mechanics.pack.md)
- [`classical-mechanics/symplectic-dynamics.pack.md`](./skills/physgate-packs/domain-packs/classical-mechanics/symplectic-dynamics.pack.md)
- [`general/equation-xray.pack.md`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md)

---

## 1. Contributing a Domain or Topic Pack

Place new packs at `skills/physgate-packs/domain-packs/<topic>/<slug>.pack.md` (use `/physgate-packs` → `[2] Generate a New Pack` or follow [`skills/physgate-packs/SKILL.md`](./skills/physgate-packs/SKILL.md)).

### Schema & Safety Contract (Mechanically Checked by `gate.py packs --validate`)

1. **YAML Frontmatter**: Required keys `topic` (must match lowercase kebab-case parent folder), `slug`, `kind` (`constraint-pack` or `utility`), `title`, `summary`, `keywords` (non-empty list), and `author`.
2. **Required Sections**: `## 1.` through `## 5.` for `constraint-pack` (`## 1.` through `## 2.` for `utility`).
3. **Self-Contained Portability**: Zero `../` relative links, zero personal/local paths (`/Users/`, `/home/`, `C:\Users\`), zero empty placeholder topic directories, and zero unpublished data.
4. **Executable Physics Self-Check (`python physgate-pack-check`)**:
   - Every `constraint-pack` **must** include at least one fenced ```` ```python physgate-pack-check ```` block verifying its core analytical/numerical identities.
   - Before execution, `gate.py` runs an **AST safety allowlist**: imports are restricted to `math`, `numpy`, `io`, `tokenize`, `cmath`, `fractions`, `decimal`, and `statistics`; file/FFI/eval calls (`open`, `eval`, `exec`, `__import__`, `ctypeslib`, `load_library`, `fromfile`, `save`, `load`, `memmap`, and dunder attributes) are rejected.
   - On macOS (`sandbox-exec`) and Linux (`bwrap`), the block runs inside a network-denied, read-only OS sandbox (timeout 15 s).

---

## 2. Tolerance Tier Ceilings (`gate.py audit-tolerances` & `gate.py lock`)

Every Python physics test locked by `gate.py lock` must carry a `# physgate-tier:` annotation and respect `TOLERANCE_TIER_CEILINGS`:

| Tier | Max `rtol` | Max `atol` | Required Structure |
| :--- | :---: | :---: | :--- |
| `analytical` | `1e-12` | `1e-12` | Closed-form, conservation, symmetry, exact limits |
| `quadrature` | `1e-6` | `1e-8` | High-order numerical integration / ODE benchmarks |
| `pde` | `1e-3` | `1e-4` | Must include a `>= 3`-level refinement loop invoking the solver + numeric-bounded `log(e1 / e2)` order assertion |
| `validation` | `1e-1` | `1e-1` | Experimental/observational checks; RSS `u_val = sqrt(...)` accepted when `u_val / ref <= 0.10` is explicitly asserted |

Bare `np.allclose` / `math.isclose` / `assert_almost_equal` / `assert_array_almost_equal` calls without explicit literal tolerances are rejected.

---

## 3. Local Verification Checklist Before Opening a PR

Run all checks from the repository root before submitting:

```bash
# 1. Validate your pack (schema + AST allowlist + sandboxed equation self-check)
./physgate packs --validate skills/physgate-packs/domain-packs/<topic>/<slug>.pack.md

# 2. Run the full modular test suite (includes all 6 examples, 18 live mutant replays, OS jail probes, hooks & meta-mutations)
python3 -m pytest -v tests/

# 3. Run behavioral protocol fixture grader
python3 evals/eval_protocol.py --self-test

# 4. Verify environment & walkthrough
./physgate doctor && ./physgate demo
```

---

## 4. Non-Negotiable Core Guardrails

1. **Domain-Neutral Core, Specialized Packs**: Keep core `SKILL.md` files, `gate.py`, and `README*.md` general-physics; place subfield rules inside `skills/physgate-packs/domain-packs/<topic>/`.
2. **Bilingual README Parity**: Keep [`README.md`](./README.md) and [`README_CN.md`](./README_CN.md) synchronized on user-facing changes and measured numbers.
3. **Honest Enforcement Boundaries**: Preserve manual-only invocation (`disable-model-invocation: true`, `allow_implicit_invocation: false`), `--solver-absent` test locking before solver code, live-re-executed mutation kills, decoupled Blank Examiner auditing, and honest documentation of host hook differences across Claude Code, Codex, and Antigravity.
