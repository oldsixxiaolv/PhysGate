# 05 — Confidential Protection Mode (`[2] 涉密保护模式`)

Load and enforce this reference **whenever the user selects `[2] Confidential Protection Mode` in Step 0** (unpublished manuscripts, embargoed observations, or proprietary code/data).

---

## 1. Zero Unclassified File Reads & Local Ignore Lock

1. **Confirm Before Opening Workspace Files**:
   - On a cloud-hosted Main AI, calling `Read` on a workspace file already uploads its bytes to the host provider. Before opening any workspace PDF, dataset, or script, ask the user which paths are cleared for Main AI to read vs. **strictly off-cloud (`Restricted`)**.
   - For files restricted even from Main AI's cloud host, keep them unopened—work from researcher-pasted equations/schemas or advise running Main AI on a local model.
2. **Gitignore & Private Withheld Log**:
   - Immediately ignore `.physgate_local/`, `.physgate_reviews/`, `.worktrees/`, and all `Restricted` paths in `.gitignore` (if clean) or `.git/info/exclude`.
   - Record restricted filenames **solely** in `.physgate_local/withheld.md`—never write restricted filenames, local user paths, or embargoed paper titles into `DESIGN.md`, `SPEC.md`, `AUDIT_REPORT.md`, or `EQUATION_CHECK.md` (use anonymous placeholders such as `"1 restricted dataset replaced by synthetic fixture F1"`).

---

## 2. Zero-Egress Default vs. Sandboxed Multi-Family Dispatch

- **Recommended Confidential Default — Engine `[1]` (Host Blank Examiner-Clerk)**:
  - Running `Task 3` with **Engine `[1]` (Host Blank Examiner-Clerk)** sends **zero bytes to any secondary external model vendor**, keeping the entire workflow inside your single trusted host/local environment with synthetic fixtures in `tests/test_physics.py`.
- **When Using Engine `[2]` (Multi-Family External CLIs) Under Confidential Mode (`🛑 GATE 4 — CONFIDENTIAL EGRESS GATE`)**:
  1. **Sanitized Core Only**: Verify `SPEC.md` and `tests/test_physics.py` contain zero restricted data or filenames (if unsanitizable, stop external CLI dispatch immediately and use Engine `[1]` or an offline local model).
  2. **Explicit SHA-256 Pre-Dispatch Approval**: Before invoking any external CLI, present the named external providers/models, exact staged files + SHA-256 hashes, and active sandbox mechanism, and **stop for explicit user approval**.
  3. **Verified Read-Jail Confinement (Allowing Scratch Runs Inside `$STAGE_DIR` Only)**:
     External CLIs must be able to run scratch Python inside `$STAGE_DIR` while being **blocked at the OS/container level from reading `<project_root>` or restricted host directories**:
     - **Primary (macOS / Linux / Windows) — Isolated Container**:
       ```bash
       docker run --rm \
         --mount type=bind,source="$STAGE_DIR",target=/work \
         --mount type=bind,source="$CLI_AUTH_FILE",target=/auth,readonly \
         -w /work <cli-image> <cli-command>
       ```
     - **Linux Native — `bubblewrap` (`bwrap`)**:
       ```bash
       bwrap --unshare-all --share-net --dev /dev --proc /proc \
         --ro-bind /etc /etc --bind "$STAGE_DIR" "$STAGE_DIR" \
         --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind /lib /lib --ro-bind-try /lib64 /lib64 \
         --ro-bind "$CLI_REAL_DIR" "$CLI_REAL_DIR" --ro-bind "$CLI_AUTH_FILE" "$CLI_AUTH_FILE" \
         --chdir "$STAGE_DIR" <cli-command>
       ```
     - **macOS Legacy Fallback — `sandbox-exec` *(Deprecated by Apple; Requires `realpath` + Leak Probe)***:
       ```bash
       STAGE_DIR="$(python3 -c 'import os,tempfile; print(os.path.realpath(tempfile.mkdtemp()))')"
       REPO_REAL="$(python3 -c 'import os; print(os.path.realpath("."))')"
       SANDBOX_PROFILE="(version 1)
       (allow default)
       (deny file-read-data (subpath \"${REPO_REAL}\"))
       (deny file-write* (subpath \"${REPO_REAL}\"))
       (allow file-read-data (subpath \"${STAGE_DIR}\"))
       (allow file-write* (subpath \"${STAGE_DIR}\"))"

       if sandbox-exec -p "$SANDBOX_PROFILE" /bin/cat "$REPO_REAL/SPEC.md" >/dev/null 2>&1; then
         echo "FATAL: OS read-jail leak probe failed — aborting external dispatch" >&2
         rm -rf "$STAGE_DIR"
         exit 1
       fi
       ```
