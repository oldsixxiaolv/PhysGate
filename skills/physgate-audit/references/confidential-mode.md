# Confidential Protection Mode Policy (`c` / `confidential`)

Enforce whenever the researcher passes `c`/`confidential` or flags unpublished manuscripts, embargoed observations, or proprietary code.

## 1. Pre-Read Clearance & Redaction
1. **Ask Before Reading Workspace Files**: Reading a file on a cloud-hosted Main AI uploads its bytes to that host. Confirm which paths are cleared (`Public` / `Sanitized`) vs. off-cloud (`Restricted`—keep unopened and work from pasted equations or a local model).
2. **Private Withheld Log**: Keep `.physgate_local/` and `Restricted` paths gitignored (`gate.py lock` auto-guards `.physgate_local/`). Log restricted names **only** in `.physgate_local/withheld.md`—never in `DESIGN.md`, `SPEC.md`, `AUDIT_REPORT.md`, or `EQUATION_CHECK.md`.

## 2. Zero-Egress Default & `🛑 GATE 4` Sandboxed External Dispatch
- **Zero-Egress Default**: `/physgate-audit` **Engine `[1]` (Host Blank Sub-Agent)** sends **zero bytes** to any secondary external vendor.
- **Engine `[2]` External CLIs (`🛑 GATE 4`)**:
  1. Run `python3 ../../physgate-build/scripts/gate.py stage --for <blind|examiner> --confidential ...` (which copies pure files with zero symlinks, blocks `<solver_module>` on `--for blind`, computes exact byte + SHA-256 manifests, and executes the fail-closed sandbox probe—preferring `docker`/`podman` or Linux `bwrap`, and running a live `.jail_probe` verification on deprecated macOS `sandbox-exec`).
  2. Print external model names + the `gate.py` SHA-256 manifest + verified sandbox command, and **stop at `🛑 GATE 4` for explicit human approval** before invoking any external CLI. *(If `<solver_module>` is restricted from external CLIs, run Phase 5b Examiner on the zero-egress Host Blank Sub-Agent.)*
