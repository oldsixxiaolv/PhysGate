# Confidential Protection Mode Policy (`c` / `confidential`)

Enforce whenever the researcher passes `c`/`confidential`, sets `mode: "confidential"` in `.physgate_local/paper.json`, or flags unpublished manuscripts, embargoed observations, or proprietary code.

## 1. Pre-Read Clearance & Redaction
1. **Ask Before Reading Workspace Files**: Reading a file on a cloud-hosted Main AI uploads its bytes to that host. Confirm which paths are cleared (`Public` / `Sanitized`) vs. off-cloud (`Restricted`—keep unopened and work from pasted equations or a local model).
2. **Private Withheld Log**: Keep `.physgate_local/` and `Restricted` paths gitignored (`gate.py init`/`lock` auto-guards `.physgate_local/`). Log restricted names **only** in `.physgate_local/withheld.md`—never in `DESIGN.md`, `SPEC.md`, `AUDIT_REPORT.md`, or `EQUATION_CHECK.md` (redact restricted solver filenames in audit headers too).

## 2. Zero-Egress Default & `🛑 GATE 4` Sandboxed External Dispatch
- **Zero-Egress Default**: `/physgate-audit` **Engine `[1]` (Host Blank Sub-Agent)** sends **zero bytes** to any secondary external vendor.
- **Engine `[2]` External CLIs (`🛑 GATE 4`)**:
  1. Resolve `PAPER="$PWD"` and `GATE` from the installed `physgate-build/scripts/gate.py` path, then run `python3 "$GATE" stage --for <blind|examiner> --confidential --project "$PAPER" ...`.
     - `gate.py` rejects symlinks and out-of-project paths, blocks `<solver_module>` on `--for blind`, blocks `.physgate_local/`/`DESIGN.md`/`AUDIT_REPORT.md` on `--for examiner`, computes exact byte + SHA-256 manifests, and either runs a **verified syntax + leak-probe check** on macOS `sandbox-exec` (escaping SBPL strings and blocking the paper root plus `~/.ssh`, `~/.aws`, `~/.gnupg`) or emits a **hardened `--network none` / `--unshare-all` template** for `docker`/`podman`/`bwrap` (which is **not** auto-executed and must be inspected and run explicitly).
  2. Print external model names + the `gate.py` SHA-256 manifest + sandbox profile/template, **stop at `🛑 GATE 4` and end the turn**. Do **not** invoke any external CLI until a subsequent user message explicitly approves dispatch. *(If `<solver_module>` is restricted from external CLIs, run Phase 5b Examiner on the zero-egress Host Blank Sub-Agent.)*
  3. **Post-Audit Cleanup**: Delete the temporary confidential `$STAGE_DIR` immediately after copying Sections `1–3` of `AUDIT_REPORT.md`.
