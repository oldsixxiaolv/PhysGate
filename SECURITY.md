# PhysGate Security & Trust-Boundary Model

PhysGate enforces scientific verification integrity across two explicitly distinct layers: **local workflow guardrails** on a researcher's machine, and **out-of-band adversarial enforcement** in CI or isolated OS environments. Understanding this boundary is critical so teams do not over-rely on single-user client hooks as an adversarial sandbox.

---

## 1. Local Workflow Guardrails (Same-UID Developer Machine)

When an AI coding agent runs on your workstation under the same OS user account, PhysGate provides **hygiene and accidental-tamper guardrails**:

- **Pre-Code Cryptographic Locking (`physgate lock physics.yaml`)**: Validates `physics.yaml`, compiles deterministic `tests/test_physics.py`, and records SHA-256 digests (`lock_provenance.json` / `.physgate_local/test_physics.sha256` / `SPEC.md`). `physgate test` refuses to run if locked files are modified.
- **Anti-Stale-Cache Canary (`physgate test --canary <solver>`)**: Copies the project (excluding heavy caches/datasets) into a temp directory, sabotages solver functions to return `NaN`, and verifies the test suite actually fails — catching tests that silently pass by reading cached `.csv`/`.npy`/`.nc` outputs.
- **Static AST Audits (`audit-tolerances`, `audit-solver`)**: Rejects bare loose tolerances, unannotated tests, and high-risk numerical footguns (`float32` truncation unless explicitly waived via `numerics.allow_float32: true`, global `np.random.seed`, `exp(x)-1` cancellation, missing `2*pi` in `fftfreq`).
- **Claude Code Runtime Hooks ([`hooks/physgate-hooks.json`](./hooks/physgate-hooks.json) & [`scripts/physgate_hook.py`](./scripts/physgate_hook.py))**: Blocks agent edits to locked tests, blocks verification-weakening bypass flags (`--no-verify`, `audit-seal --force-override-reason`), blocks shell-chained reads of `.physgate_local/`, and checks `AUDIT_REPORT.md` closure on Stop.
- **Interactive TTY Confirmation (`close-gate5`, `holdout`, bypass flags)**: Requires a non-piped `stdin` TTY check across clients to discourage unattended script invocation.

### Honest Limitations on a Shared Local OS User

- **Cross-client hook asymmetry**: `PreToolUse` / `Stop` runtime hooks are a **Claude Code** feature and are not natively enforced in Codex, Antigravity, or Cursor.
- **Same-UID shell bypasses**: Against a deliberately adversarial or prompt-injected agent with unrestricted shell execution under the same OS user, neither regex command hooks nor POSIX `isatty()` checks (which a subprocess can satisfy via `os.openpty()`) constitute an unbypassable security boundary, nor can local directory conventions prevent a same-UID shell process from reading `.physgate_local/holdout/`.

---

## 2. Adversarial Trust Boundary (Out-of-Band CI & OS Isolation)

For high-stakes, publication-grade, or untrusted-agent workflows, enforce verification **outside the agent's read/write perimeter**:

1. **Out-of-Band CI Gate (GitHub Actions / GitLab CI)**: Commit `physics.yaml` and locked tests (protected by branch protection / `CODEOWNERS`), and run `physgate spec-validate`, `physgate verify-spec`, `physgate test --canary <solver>`, and `physgate audit-solver <solver>` in CI where the coding agent has zero write access.
2. **Offline Portable Replay (`physgate bundle` / `physgate replay`)**: Archive a SHA-256-sealed bundle of the solver, locked tests, and physics mutants, and re-verify it in a clean CI runner or collaborator machine via `physgate replay <bundle_dir>`.
3. **Private Holdout Tests**: Keep sensitive ground-truth holdout tests outside the agent's workspace (e.g. a separate OS user, container volume, or CI secret) rather than only in a same-UID subdirectory.

---

## 3. OS Sandboxing & Confidential Mode

- **Sandboxed Pack Self-Checks (`packs --validate`) & Jailed External CLIs (`exec-jailed`)**: PhysGate wraps untrusted pack equation checks and external blind-solver dispatches in OS-level sandboxes (`sandbox-exec` with least-privilege `file-read-metadata` ancestor traversal on macOS; `bubblewrap` / `docker --network=none` on Linux) and **fails closed** when no OS sandbox is available.
- **Confidential Mode (`c` / `--mode confidential`)**: Requires explicit pre-read clearance before opening unpublished workspace files, redacts private filenames into `.physgate_local/withheld.md`, and enforces **`STOP GATE 4`** human review of the SHA-256 staged file list before any external CLI dispatch.
- **Safe Spec Compilation**: `physics_spec.py` strictly validates `target.module` as a dotted Python identifier, restricts `validity.boundary_rejects[].raises` to an explicit exception allowlist, and AST-blocks imports, dunder attributes, and OS/IO identifiers inside spec snippets.

---

## 4. Reporting Security Issues

If you discover a sandbox escape, code-injection vector in `physics_spec.py`, or hook/lock bypass, please avoid disclosing exploit details in a public issue before a fix is available. Open a GitHub Security Advisory on [`oldsixxiaolv/PhysGate`](https://github.com/oldsixxiaolv/PhysGate/security) or contact the maintainer listed in [`.claude-plugin/marketplace.json`](./.claude-plugin/marketplace.json).
