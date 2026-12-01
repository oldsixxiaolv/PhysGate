# 03 — OS-Jailed Cross-Family Adversarial Bug Hunt, Clerk Synthesis & Human Code Review (Stage 5 – Stage 7)

Drawing on and strengthening the cross-model independent review protocol from [ARIS (Auto-claude-code-research-in-sleep)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep), this reference defines the strict execution rules for **Stage 5 (Pre-Dispatch Approval, OS-Jailed Cross-Family Adversarial Bug Hunt & Clerk Synthesis)**, **Stage 6 (Remediation, Hash-Gated Re-Audit & Human Code-Reading Review)**, and **Stage 7 (Human Amendments & Final Human-Signed Closure)**.

> **Epistemic Boundary**: Stage 5 is an **adversarial bug hunt**, NOT a mathematical proof of correctness. Automated tests and cross-family AI reviews narrow the error surface, but final scientific validity always requires the researcher reading the solver code and verifying any private holdout tests.

---

## 1. Reviewer Seat Iron Rules: Main AI Recusal + Pairwise Distinct Families + OS Read-Jail Required

### 1.1 Total Recusal of Main AI
- **Main AI must never participate as a reviewer.** Main AI acts strictly as the audited executor and mechanical preparer of per-seat sanitized staging bundles—it has zero authority to review or score its own code or to inject rebuttals into the review board.

### 1.2 Pairwise Distinct Foundation Model Families (Tracing Fine-Tunes, Distillations & Proxy Aliases)
Joint adversarial bug hunting requires **at least 2 external review agents** (if the user approves $K \ge 2$ reviewer seats, **all $K$ approved seats are mandatory**), and their **actual underlying foundation model families** must be pairwise distinct:

- **Illustrative Base Model Families (verify live IDs via no-repo `models` listings after `GATE 4`)**:
  - `anthropic` (Claude Opus / Sonnet), `google` (Gemini), `openai` (GPT / Codex / GPT-OSS), `xai` (Grok), `minimax` (MiniMax M3), `deepseek`, `qwen`, `moonshot`, `zhipu`, or **local/self-hosted open-weight models** (for restricted/confidential workflows).
- **Hard Inequalities (both must hold simultaneously)**:
  1. $\text{Family}(\text{Reviewer}_i) \neq \text{Family}(\text{Main AI})\ \ (\forall i)$;
  2. $\text{Family}(\text{Reviewer}_i) \neq \text{Family}(\text{Reviewer}_j)\ \ (\forall i \neq j)$.
- **Anti-Disguised Homogeneity**: `OpenCode`, `Codex`, `Claude Code`, `Grok`, or API relays are transport shells—never infer family from CLI binary name. Fine-tunes and distillations inherit their original base lineage; `unknown` lineage fails closed.

### 1.3 Read-Only != Read-Confined & Fail-Closed Circuit Breaker (Zero Roleplay)
> **Critical OS Confinement Rule**: `cd`, `-C`, and `--cwd` do **not** stop absolute paths or `..`, and read-only flags (`-s read-only`, `--permission-mode plan`, `--agent plan`) block writes ONLY—every path the OS user can read can be transmitted to the model provider unless an OS read-jail is active! Therefore:
> 1. **Never invoke ANY external reviewer or Clerk CLI before explicit `🛑 GATE 4` user approval** (Section 2);
> 2. **Run every external reviewer AND the Clerk inside a deny-default OS read-jail** (macOS `sandbox-exec`, Linux `bwrap`, or Windows WSL2+`bwrap` / Windows Sandbox / read-only container) whose read allowlist is `$STAGE_DIR` plus the CLI's own binary/runtime and single auth file (Section 3.2). **Whenever ANY private directory (`.physgate_local/`, `.physgate_reviews/`) OR any Restricted path exists on the machine, if that OS jail cannot be constructed, STOP remote CLI dispatch immediately** (use a local/self-hosted model with outbound networking disabled, or abort);
> 3. **Fail-Closed Circuit Breaker**: If any private directory or Restricted path exists without an active OS jail, if a required core file (`SPEC.md` or `PC-XX` tests) cannot be sanitized, or if any approved seat fails, times out, or has duplicate/unknown base family, **abort remote dispatch immediately and report honestly—zero roleplay**.

---

## 2. Stage 5a: Mandatory Pre-Dispatch Approval (`🛑 GATE 4`) & Minimal Sanitized Manifest

**Confidentiality and user data restrictions ALWAYS override audit completeness—including the baseline core list below.**

### Minimal Sanitized Manifest & Non-Removable Core Stop Rule
- **Required Sanitized Core (MUST be sanitized and included for any completed remote audit)**:
  1. **Sanitized Frozen Contract**: `SPEC.md` (`Public`/`Sanitized` rows only; restricted inputs represented anonymously with zero path, filename, or embargo title);
  2. **Sanitized Automated Physics Constraint Test Suite**: All `PC-XX` test scripts (mandatory synthetic/public fixtures whenever inputs are restricted).
  - **Unified Core-Sanitization & Stop Rule**: Before `GATE 4`, inspect `SPEC.md` and every `PC-XX` script to verify zero restricted bytes. If contaminated, **sanitize or substitute synthetic/public fixtures first**. **If either `SPEC.md` or any `PC-XX` test script cannot be sanitized (or the user refuses to include it), STOP remote dispatch immediately** (switch to an offline local model with outbound networking disabled, or abort)—never transmit restricted bytes, and **never** drop `SPEC.md` or `PC-XX` and report a remote audit as completed!
- **Optional Additions (included ONLY when approved at `GATE 4`)**:
  3. **Solver Code & Optional Slice Plan**: Solver source files (note: omitting solver code downgrades the scope label to `Limited Contract+Tests Audit (No Solver Code)`) and (only if explicitly approved) `TICKETS.md`;
  4. **Sanitized Fixtures & Test Summary**: Minimal synthetic/public fixtures and a scrubbed pass/metric summary (zero local paths, usernames, secrets, or restricted payloads).
- **Excluded by Default (Strictly Local-Only, Off-Provider)**:
  - ❌ `.physgate_local/QA_RAW.md`, `.physgate_local/withheld.md`, `.physgate_local/holdout/`, `.physgate_local/logs/*` (if the user optionally exports a redacted `QA_REVIEW.md`, it **never replaces** `.physgate_local/QA_RAW.md` and **never overrides `SPEC.md`** as review authority);
  - ❌ Proprietary, embargoed, or sensitive datasets and unpublished papers.

### Strict Audit Scope Honesty: Three Exact Scope Labels
1. **`Full Literature/Data Audit`**: Valid **ONLY** when the user explicitly approves dispatching the **primary reference papers AND the raw input datasets themselves** alongside sanitized `SPEC.md`, solver code, and `PC-XX` tests. Derived outputs, transcribed equations, or synthetic fixtures do **NOT** qualify as Full.
2. **`Limited Contract+Code Audit`**: Applies when sanitized `SPEC.md`, **solver code**, and `PC-XX` tests are approved, while one or more primary papers, raw datasets, private logs, or raw logs are withheld.
3. **`Limited Contract+Tests Audit (No Solver Code)`**: Applies when **solver code itself is withheld** and only sanitized `SPEC.md` + `PC-XX` tests are approved. **Never include `"Code"` in the audit scope label when solver code is omitted!**
- **Zero False Certification Rule**:
  1. Whenever materials are withheld, state the exact matching scope label (`Limited Contract+Code Audit` or `Limited Contract+Tests Audit (No Solver Code)`) at `🛑 GATE 4` and obtain explicit acceptance;
  2. Closing summaries and `REVIEW_BOARD.md` may state **ONLY** the exact scope label approved by the user—never label a Limited Audit as **"Full Literature/Data Physics Audit Passed"** and never call a no-code audit a "Code Audit";
  3. Record withheld scope in `REVIEW_BOARD.md` Section 4.4 using ONLY closed category tokens (`private-log`, `raw-dataset`, `primary-paper`, `raw-logs`, `solver-code`, `none`)—actual restricted filenames stay strictly in `.physgate_local/withheld.md` (never staged!). **Stage 5 is NOT complete until Residual Limitations are presented to the researcher.**

### Mandatory Pre-Dispatch Approval Presentation (`🛑 GATE 4`)
Before running ANY external preflight or audit CLI, present the following table to the user and **stop immediately**:
1. **Named Reviewer Seats & Jailed Clerk Seat**: For every reviewer **AND the Clerk**, list CLI tool, model ID, base family, remote provider or offline local endpoint, and whether the OS read-jail (macOS `sandbox-exec`, Linux `bwrap`, or Windows WSL2+`bwrap`/Sandbox/container) is active (noting explicitly that Codex `-s read-only`, Grok plan mode, and OpenCode plan mode are write controls only and do not confine reads by themselves);
2. **Exact Per-Seat Staged File List + SHA-256 Hashes**: Every file path and SHA-256 hash to be copied into each seat's `$STAGE_DIR` (confirming sanitized `SPEC.md` and `PC-XX` tests are included; and for the Clerk: `raw_reviewer_*.md`, scrubbed `REVIEW_BOARD_STAGED.md` containing zero private paths or withheld filenames, and sanitized `SPEC.md` only);
3. **Withheld Categories Summary** *(human-only display at `GATE 4`; filenames kept in `.physgate_local/withheld.md` and NEVER printed into provider prompts or staged boards!)*;
4. **Declared Audit Scope (`Full Literature/Data Audit` | `Limited Contract+Code Audit` | `Limited Contract+Tests Audit (No Solver Code)`)**;
5. **Mandatory Warning & Sign-Off Request**: Include this exact warning: **"`cd`, `-C`, and `--cwd` do not stop absolute paths or `..`. These CLIs transmit every path the OS user can read unless the OS read-jail above is actually active."** Ask the user to explicitly approve the named reviewer & Clerk providers, exact hashed files, OS jail posture, and exact audit scope—or trim/redact/switch to offline local models.
- **Stop immediately and wait for explicit user approval.**

---

## 3. Stage 5b: OS-Jailed Staging, No-Repo Preflight & Parallel Blind Execution

### Step 1: No-Repo Identity Preflight (Empty `cwd`, Only After `GATE 4`)
Verify connectivity and model listings for each approved provider from a **fresh empty temporary directory** (`(cd "$(mktemp -d)" && codex --version)`, `opencode models`, `grok models`, `claude --version`)—never run preflight inside `<project_root>` and never run an audit command as preflight! Record real echoed model identities (`model:`/`provider:` or `modelUsage`) in `REVIEW_BOARD.md` Section 1 (never pre-fill `PASS`).

### Step 2: Per-Seat Staging Directory & Concrete Deny-Default OS Read-Jail
For **each approved reviewer seat** (and separately for the Clerk), enforce ALL four mechanical rules:
1. **External Isolated Staging Directory**: Create `STAGE_DIR="$(mktemp -d)"` outside `<project_root>`, outside `$HOME`, and outside any parent directory of `<project_root>`. Verify `git -C "$STAGE_DIR" rev-parse --is-inside-work-tree` **fails** (so git-root discovery cannot attach the repository!). Never place two seats as readable siblings inside one unconfined directory.
2. **Pure File Copies Only (Zero Symlinks)**: Copy ONLY that seat's approved files using `cp -L` (verifying SHA-256 matches `GATE 4`). Run `find "$STAGE_DIR" -type l` and **abort immediately if any symlink exists**.
3. **Concrete Deny-Default OS Read-Jail Wrapper**: Launch the CLI inside a deny-default OS jail whose read allowlist is `$STAGE_DIR` plus only the CLI binary/system runtime and a single auth file—never `<project_root>`, never `.physgate_local/`, never restricted `data/`/`refs/`. Keep ALL in-jail paths inside `$STAGE_DIR`, and capture stdout into `.physgate_reviews/raw_reviewer_<seat>.md` **in the parent shell outside the jail**:
   - **macOS (`sandbox-exec` deny-default profile)**:
     ```bash
     # Allow ONLY $STAGE_DIR, system/Homebrew runtime, CLI binary dir, and single auth file (zero repo paths):
     SANDBOX_PROFILE="(version 1)(deny default)(allow network*)(allow process*)(allow mach-lookup)(allow file-read* (subpath \"${STAGE_DIR}\") (subpath \"/usr\") (subpath \"/bin\") (subpath \"/System\") (subpath \"/Library\") (subpath \"/opt/homebrew\") (subpath \"/private/etc\") (subpath \"${CLI_BIN_DIR}\") (literal \"${CLI_AUTH_FILE}\"))"
     # Usage: sandbox-exec -p "$SANDBOX_PROFILE" <cli-command>
     ```
   - **Linux (`bwrap` deny-default bind-mount — binds `$STAGE_DIR` at the exact same path so all CLI templates work verbatim)**:
     ```bash
     # Usage: bwrap --unshare-all --share-net --dev /dev --proc /proc --ro-bind /etc /etc --ro-bind "$STAGE_DIR" "$STAGE_DIR" --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind /lib /lib --ro-bind-try /lib64 /lib64 --ro-bind "$CLI_BIN_DIR" "$CLI_BIN_DIR" --ro-bind "$CLI_AUTH_FILE" "$CLI_AUTH_FILE" --chdir "$STAGE_DIR" <cli-command>
     ```
   - **Windows (WSL2 + `bwrap`, Windows Sandbox, or Read-Only Container)**:
     ```powershell
     # Option A: Run inside WSL2 using the Linux bwrap profile above (staging inside WSL2 /tmp, never /mnt/c/<project_root>).
     # Option B: Read-only container mounting ONLY $STAGE_DIR and a single auth file (zero mount of <project_root> or %USERPROFILE%):
     # docker run --rm --mount type=bind,source=$STAGE_DIR,target=/work,readonly --mount type=bind,source=$CLI_AUTH_FILE,target=/auth,readonly -w /work <cli-image> <cli-command>
     ```
   - **Fail-Closed Rule (Applies to ALL Private Directories)**: Whenever **any private directory (`.physgate_local/`, `.physgate_reviews/`) OR any Restricted path exists on the machine**—which includes every live PhysGate run—if the OS read-jail cannot be constructed on macOS, Linux, or Windows, **STOP remote CLI dispatch immediately** (use an offline local/self-hosted model with outbound networking disabled, or abort).
4. **CLI-Specific Controls Inside the OS Jail** (recommended timeout `300s`–`600s`; `rm -rf "$STAGE_DIR"` immediately after archiving raw output; every output file stays in `$STAGE_DIR` or parent-shell stdout redirection):
   - **Claude Code CLI** (add Claude's native path lock inside the OS jail; pass `--bare` only if user auth works without OAuth): `(cd "$STAGE_DIR" && <os-jail> claude -p --permission-mode plan --tools "Read,Grep,Glob" --settings '{"permissions":{"blockReadsOutsideWorkingDirectories":true}}' --output-format json < review_prompt.txt) > ".physgate_reviews/raw_reviewer_C.json"` (extract `d["result"]` to `.physgate_reviews/raw_reviewer_C.md`)
   - **Codex CLI** (`-s read-only` write control inside OS jail; capture stdout in parent shell so `$STAGE_DIR` stays read-only): `<os-jail> codex exec -s read-only -C "$STAGE_DIR" -m "<model_id>" - < "$STAGE_DIR/review_prompt.txt" > ".physgate_reviews/raw_reviewer_B.md"`
   - **Grok CLI** (`plan` write control inside OS jail): `<os-jail> grok --prompt-file "$STAGE_DIR/review_prompt.txt" --permission-mode plan --tools "Read,Grep,Glob" --disable-web-search --no-memory --cwd "$STAGE_DIR" > ".physgate_reviews/raw_reviewer_B.md"`
   - **OpenCode CLI** (`--agent plan` write control inside OS jail): `(cd "$STAGE_DIR" && <os-jail> opencode run --agent plan -m "<provider>/<model>" "$(cat review_prompt.txt)") > ".physgate_reviews/raw_reviewer_B.md"`
   - **Gemini CLI** (always wrapped in the same `<os-jail>`; optionally add `--sandbox` only after confirming the container mounts `$STAGE_DIR` alone): `(cd "$STAGE_DIR" && <os-jail> gemini -p "$(cat review_prompt.txt)" -m "<model_id>") > ".physgate_reviews/raw_reviewer_A.md"`

### Step 3: Neutral Anti-Yes-Man Dispatch Prompt Template (Zero Hints, Zero Excluded Paths)
List ONLY files actually copied into `$STAGE_DIR`. Carry **zero suspected bugs, zero expected verdicts, zero self-praise, and zero names/paths of excluded files**:

```text
You are an independent scientific computing and physics reviewer conducting an adversarial bug hunt on the staged files below.
This prompt carries no suspected bug and no expected verdict. Read ONLY the staged files listed below inside your current working directory. Do not read, request, or infer any file outside this list.

[APPROVED STAGED FILE MANIFEST (RELATIVE TO CURRENT WORKING DIRECTORY)]
- <list ONLY the exact files approved and copied for this seat>

[MANDATORY AUDIT DIMENSIONS & ANTI-SYCOPHANCY RULES]
1. Contract & Physics Fidelity: Cross-check SPEC.md against the solver code (equations, assumptions, units, coordinate metric factors, sign conventions, boundary/missing-value handling).
2. Scientific Computing & Numerical Correctness: Audit discretization, quadrature/differentiation stencils, interpolation, array indexing, physical constants, and external library call semantics (axis, sign, boundary, NaN defaults).
3. Physics Constraint Test Audit (Anti-Rubber-Stamp & Freshness): Verify whether tests rigorously check every PC-XX constraint without loose tolerances, tautological assertions, stale-artifact reuse (skipping fresh solver execution), or circular self-testing.

[EVIDENCE STANDARD (MANDATORY)]
- Every Fatal or Major finding MUST include exact file:line plus a reproducible counterexample or line-level mathematical derivation; any Fatal/Major claim lacking concrete proof will be tagged `unproven` (not a mandatory fix).
- Every audit dimension you conclude is clean MUST cite exact `file:line` verification evidence; any dimension without `file:line` citations will be tagged `not examined` (never pass).
- Note: This is a strictly read-only adversarial bug hunt bounded to your staged files. Do not modify any file.
```

### Step 4: Archive Verbatim Raw Outputs & Build Scrubbed Board
1. Persist each reviewer's unmodified raw output to `.physgate_reviews/raw_reviewer_<seat>.md` (gitignored).
2. Create local `REVIEW_BOARD.md` (gitignored!) from [`../templates/REVIEW_BOARD.template.md`](../templates/REVIEW_BOARD.template.md) with `GATE 4` approval timestamp, exact scope label, named providers, SHA-256 hashes, preflight echoes, and byte-for-byte Section 3 raw audits (zero Main AI replies or truncations).

---

## 4. Independent Non-Voting Jailed "Clerk" Verbatim Synthesis Protocol

Main AI **must not summarize critiques of its own code**, and **a host sub-agent is NOT a Clerk seat** (it inherits `<project_root>` and `.physgate_local/`). Launch the **`GATE 4`-approved Clerk** inside its own fresh **OS-jailed `$STAGE_DIR`** containing ONLY pure copies of: `raw_reviewer_*.md` (plus `.json` metadata if present), sanitized `SPEC.md`, and a **scrubbed `REVIEW_BOARD_STAGED.md`** containing **zero `.physgate_local` paths and zero withheld filenames**! If an isolated jailed Clerk cannot be run, halt fail-closed:

- **Non-Voting Role**: Zero personal technical critiques, zero value judgments.
- **Dual-Source Integrity Cross-Check**: Verify seat-by-seat line and byte counts between `raw_reviewer_*.md` and `REVIEW_BOARD_STAGED.md` Section 3 (the exact scrubbed file inside the Clerk's `$STAGE_DIR`); record exact counts in Section 4.
- **Verbatim Quote Collation, Anti-Yes-Man Tagging & Residual Limitations**:
  1. **Mandatory Physics Test Suite Fixes** (verbatim quotes of rubber-stamp, stale-cache, loose tolerance, or coverage gaps);
  2. **Mandatory Scientific Code & Physics Logic Fixes** (`Fatal / Major / Minor`; 100% retention including single-reviewer findings; tag any Fatal/Major lacking a counterexample or line-level derivation as **`unproven`**—keep the verbatim quote without deleting it, and do NOT promote it to a mandatory fix; tag any dimension lacking `file:line` citations as **`not examined`**);
  3. **Verbatim Side-by-Side Disagreements** (quote conflicting seats side by side);
  4. **Residual Limitations Disclosure (Section 4.4 — Mandatory Before Stage 5 Completes)**: Populate Section 4.4 using ONLY closed category tokens (`private-log`, `raw-dataset`, `primary-paper`, `raw-logs`, `solver-code`, `none`) and state the exact `GATE 4` scope label (`Full Literature/Data Audit` | `Limited Contract+Code Audit` | `Limited Contract+Tests Audit (No Solver Code)`). **Stage 5 is NOT complete until Residual Limitations are presented to the researcher.**

---

## 5. Stage 6: Remediation, Hash-Gated Re-Audit, Human Code Walkthrough & Private Holdout (`🛑 GATE 5`)

1. **Fix Tests First, Then Solver; Never Relax Tolerances**:
   - Tighten/fix weak or stale-cache tests first (confirming they catch the bug), then fix every proven defect in the solver (review `unproven` tags transparently with the researcher without silently dropping them). Never loosen `SPEC.md` tolerances without explicit human approval.
2. **Mandatory Hash-Gated OS-Jailed Re-Audit (Zero Silent Byte Drift)**:
   - Whenever Stage 6 modifies **any solver code, `PC-XX` test script, or `SPEC.md` entry**:
     - **Bind Approval to Paths + SHA-256 Hashes**: Any byte change in an approved file, any new path, or any provider/scope change **re-triggers `🛑 GATE 4`** with the updated SHA-256 hashes (including the SHA-256 of any diff file) before dispatch!
     - **Diff Safety Rule**: Compute a path-scoped diff (`git diff <prev_sha>..<head_sha> -- <approved paths>` saved as `approved_changes.diff`) ONLY if none of those paths ever contained restricted bytes—**if an approved path ever held restricted bytes (even on deleted lines), send the current sanitized file only and omit the diff**.
     - **Re-Read Every Approved File in Staging**: Copy fresh `cp -L` copies of every approved file (plus hashed `approved_changes.diff` when safe) into a clean OS-jailed `$STAGE_DIR`, instructing reviewers (using the same anti-yes-man evidence standard) to **re-read every approved file in the staging directory** to trace cross-file side effects.
   - Append each reviewer's verbatim re-audit verdict to `REVIEW_BOARD.md` Section 5. Whenever re-audit outputs introduce new findings, unresolved disagreements, or changed Residual Limitations, re-run the `GATE 4`-approved jailed Clerk seat on the updated scrubbed board so Main AI never summarizes critiques of its own fixes.
3. **Mandatory Full Fresh Re-Run**: Re-run the entire automated physics test suite freshly (saving raw logs locally to `.physgate_local/logs/physics_test_stage6.log`) and paste the exact command, measured `PC-XX` values, and passing output.
4. **Mandatory Human Code-Reading Walkthrough, 6-Column Library Table & Private Holdout Check (`🛑 GATE 5`)**:
   - Because **no test suite or AI bug hunt replaces reading your own scientific code**, present directly in chat (not as a new staged file):
     1. **Equation-to-`file:line` Map**: Map every approved assumption/equation (`A-01..N`) to exact `file:line` spans in the single concise solver module;
     2. **6-Column External Library & Built-In Behavior Table** (`Call | file:line | Axis | Sign | Boundary | NaN / Missing / Interpolation`) covering every non-trivial library or built-in call in the solver;
     3. **Private Holdout Check**: Invite the researcher to run any private holdout tests under `.physgate_local/holdout/` themselves—and if any fail, report **which physical invariant failed in words** (never pasting the hidden test case, oracle numbers, or traceback into chat);
     4. **Re-Audit Receipts & Residual Limitations**: Present the exact scope label (`Full` vs. `Limited`), residual limitations, `unproven`/`not examined` tags, disagreements, and fresh passing test logs.
   - **Stop immediately at `🛑 GATE 5` and wait for the researcher.** Final closure **cannot** happen on "tests passed" alone—it requires one explicit human sentence confirming they read the solver and the 6-column library table.

---

## 6. Stage 7: Human Amendments, Final OS-Jailed Re-Audit & Human-Signed Closure

1. **Private Local Log Append + Update Sanitized `SPEC.md` & Fresh Tests**:
   - Append Stage 6–7 amendments locally under `## Stage 6–7 Local Amendments` in `.physgate_local/QA_RAW.md` (gitignored, off-provider by default).
   - Record sanitized physical amendments (`PC-NEW-01`, etc.) in `SPEC.md` Section 6 and implement fresh-execution automated tests (never loosening prior `PC-XX` thresholds).
2. **Final Fixes & Mandatory Hash-Gated OS-Jailed Re-Audit**: Any byte change to solver code, `PC-XX` / `PC-NEW-XX` tests, or `SPEC.md` must re-confirm `🛑 GATE 4` with updated SHA-256 hashes (applying the same Stage 6 history-check & diff-omission rule: verify via Git history that no diffed path ever held restricted bytes before generating a hashed `approved_changes.diff`; if any path ever held restricted bytes, send the current sanitized file only and omit the diff) and pass OS-jailed read-only verification by the approved cross-family seats (appended verbatim to `REVIEW_BOARD.md` Section 5, with the approved jailed Clerk re-synthesizing any new findings or Residual Limitations).
3. **Final Human-Signed Closure (No Verbal AI Sign-Offs)**: Re-run the entire physics test suite freshly (all original `PC-XX` + `PC-NEW-XX`), save raw logs locally to `.physgate_local/logs/physics_test_final.log`, paste passing output + updated Equation/Library walkthrough + exact `Full`/`Limited` scope label, and close **only after the researcher explicitly confirms reading the final solver and library table**.
