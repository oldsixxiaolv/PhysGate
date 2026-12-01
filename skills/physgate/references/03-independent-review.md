# 03 — Process-Isolated, User-Approved Cross-Family Blind Review, Clerk Synthesis & Human Code Walkthrough (Stage 5 – Stage 7)

Drawing on and strengthening the cross-model independent review protocol from [ARIS (Auto-claude-code-research-in-sleep)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep), this reference defines the strict execution rules for **Stage 5 (Pre-Dispatch Approval, Process-Isolated Cross-Family Blind Review & Clerk Synthesis)**, **Stage 6 (First Remediation, Re-Audit & Human Code-Reading Walkthrough)**, and **Stage 7 (Human Amendments & Final Verified Delivery)**.

---

## 1. Reviewer Seat Iron Rules: Main AI Recusal + Pairwise Distinct Families + Read-Only != Private

### 1.1 Total Recusal of Main AI
- **Main AI must never participate as a reviewer.** Main AI acts strictly as the audited executor and mechanical dispatcher of the user-approved sanitized staging bundle—it has zero authority to review or score its own code or to inject rebuttals into the blind review board.

### 1.2 Pairwise Distinct Foundation Model Families (Tracing Fine-Tunes, Distillations & Proxy Aliases)
Joint blind review requires **at least 2 external review agents** (if the user approves $K \ge 2$ reviewer seats, **all $K$ approved seats are mandatory**), and their **actual underlying foundation model families** must be pairwise distinct:

- **Illustrative Base Model Families (verify exact live model IDs via no-repo `models` listings after `GATE 4`)**:
  - `anthropic` (e.g., Claude Opus / Claude Sonnet series)
  - `google` (e.g., Gemini series)
  - `minimax` (e.g., MiniMax M3 series)
  - `openai` (e.g., GPT / Codex / GPT-OSS series)
  - `deepseek` (e.g., DeepSeek series)
  - `xai` (e.g., Grok series)
  - `qwen`, `moonshot` (Kimi), `zhipu` (GLM), or **local/self-hosted open-weight models** (for restricted/confidential workflows).
- **Hard Inequalities (both must hold simultaneously)**:
  1. $\text{Family}(\text{Reviewer}_i) \neq \text{Family}(\text{Main AI})\ \ (\forall i)$ — no reviewer may share Main AI's base family;
  2. $\text{Family}(\text{Reviewer}_i) \neq \text{Family}(\text{Reviewer}_j)\ \ (\forall i \neq j)$ — no two reviewers may share a base family.
- **Anti-Disguised Homogeneity (Transport != Family; Trace Lineage)**:
  1. **CLI / Transport Shell != Model Family**: `OpenCode`, `Codex`, `Claude Code`, `Grok`, or API proxies are transport wrappers only—never infer model family from the CLI binary name!
  2. **Fine-Tunes & Distillations Map to Base Lineage**: Any model fine-tuned or distilled from an open base (e.g., Qwen, Llama, DeepSeek) belongs to its **original foundation family**. If base lineage cannot be verified (`unknown`), cross-family independence is unproven and must fail closed.

### 1.3 Read-Only != Private & Fail-Closed Circuit Breaker (Zero Roleplay)
> **Critical Security Boundary**: Read-only flags (`-s read-only`, `--permission-mode plan`, `--agent plan`) prevent local disk writes ONLY—**every file readable by an external CLI can still be transmitted to its provider!** Therefore:
> 1. **Never invoke ANY external reviewer or Clerk CLI before explicit `🛑 GATE 4` user approval** (Section 2 below);
> 2. **Never root ANY external reviewer or Clerk CLI at `<project_root>`**—every approved seat MUST run inside a fresh, process-isolated per-seat staging directory containing **pure file copies (never symlinks)** of only that seat's approved sanitized files (Section 3 below);
> 3. **Fail-Closed Circuit Breaker**: If **any user-approved external seat** is uninstalled, disconnected, fails authentication, times out, returns empty/error output, or fails to form `>= 2` pairwise distinct families distinct from Main AI—**abort immediately and report the exact failed command, exit code, and raw stderr/error**. Under no circumstances may Main AI **roleplay reviewers or spawn same-family local sub-agents masquerading as external auditors**.

---

## 2. Stage 5a: Mandatory Pre-Dispatch Approval (`🛑 GATE 4`) & Minimal Sanitized Manifest

**Confidentiality and user data restrictions ALWAYS override audit completeness—including the non-removable core below.** Never copy or symlink restricted datasets, unpublished papers, or private chat transcripts into any reviewer-accessible directory.

### Minimal Sanitized Manifest & Core Sanitization Override
- **Baseline Core (must remain in every valid audit so review cannot be weakened—UNLESS a file contains unsanitizable restricted content)**:
  1. **Sanitized Frozen Contract**: `SPEC.md` (sole governing review contract);
  2. **Automated Physics Constraint Test Suite**: All `PC-XX` test scripts (built on synthetic/public fixtures whenever inputs are restricted).
  - **Mandatory Pre-Dispatch Core Sanitization Check**: Before `GATE 4`, inspect `SPEC.md` and every `PC-XX` test script to verify they contain zero restricted payloads. If a core file contains restricted data, **sanitize it or substitute a synthetic fixture first**—never drop `PC-XX` coverage to "simplify" review and never transmit restricted bytes. **If a core file cannot be sanitized, user refusal ALWAYS overrides the baseline core**: withhold those bytes, record a Limited scope (or halt remote dispatch), and refuse Full certification.
- **Optional Default Additions (included ONLY when approved at `GATE 4`)**:
  3. **Slice Plan & Solver Code**: `TICKETS.md` (optional) and solver source files;
  4. **Sanitized Fixtures & Test Summary**: Minimal synthetic/public fixtures and a scrubbed pass/metric summary (zero local usernames/paths, secrets, or restricted payloads).
- **Excluded by Default (Strictly Local-Only, Off-Provider)**:
  - ❌ **Private Local Log**: `.physgate_local/QA_RAW.md` (if the user optionally exports a redacted `QA_REVIEW.md`, it **never replaces** `.physgate_local/QA_RAW.md` and **never overrides `SPEC.md`** as review authority);
  - ❌ **Proprietary, Embargoed, or Sensitive Datasets & Unpublished Papers**;
  - ❌ **Complete Raw Execution Logs** (`.physgate_local/logs/*`).

### Strict Audit Scope Honesty: Full Audit vs. Limited Audit
- **Full Literature/Data Audit**: Valid **ONLY** when the user explicitly approves dispatching the **primary reference papers AND the raw input datasets themselves** (alongside `SPEC.md`, solver code, and `PC-XX` tests). Derived outputs, transcribed equations, or synthetic fixtures do **NOT** qualify as a Full Audit.
- **Limited Contract+Code Audit**: Applies whenever any primary paper, raw input dataset, transcript, or full log is withheld (or represented only by transcribed equations, derived outputs, or synthetic fixtures).
- **Zero False Certification Rule**:
  1. Whenever materials are withheld, Main AI **must** label the dispatch as **`Limited Contract+Code Audit`** at `🛑 GATE 4`, and the researcher must explicitly accept that limited scope before dispatch;
  2. Closing summaries and `REVIEW_BOARD.md` may state **ONLY** the exact scope label approved by the user—never label a Limited Audit as **"Full Literature/Data Physics Audit Passed"**;
  3. Every withheld category and unverified boundary must be recorded in `REVIEW_BOARD.md` Section 4.4 (**Residual Limitations**) and surfaced to the researcher—**Stage 5 is NOT complete until Residual Limitations are presented to the user**.

### Mandatory Pre-Dispatch Approval Presentation (`🛑 GATE 4`)
Before running ANY external preflight or audit CLI, present the following table to the user and **stop immediately**:
1. **Named Reviewer Seats & Clerk Seat (All Providers Named)**: List every reviewer seat **AND the Clerk seat** (exact CLI tool, model ID, base family, remote provider or local/self-hosted endpoint);
2. **Exact Per-Seat Sanitized File List + SHA-256 Content Hashes**: List every single file path and its SHA-256 hash to be copied into each seat's isolated staging directory (and for the Clerk: `raw_reviewer_*.md`, `REVIEW_BOARD.md`, and sanitized `SPEC.md` only);
3. **Explicitly Withheld Local-Only Categories** *(shown to the human here at `GATE 4`; NEVER printed into provider-bound prompts!)*: Confirm which restricted datasets, papers, private logs, and raw logs remain off-provider;
4. **Declared Audit Scope (`Full Literature/Data Audit` vs. `Limited Contract+Code Audit`)**: Explicitly state what external reviewers *can* verify vs. what remains human-verified only;
5. **Explicit Warning & Sign-Off Request**: State clearly that **even in read-only mode, each named CLI transmits every file in its staging directory to its provider**, and ask: **"Please confirm whether you approve dispatching these exact hashed files to these named reviewer and Clerk providers—and, if materials are withheld, confirm that you accept a Limited Contract+Code Audit—or specify files to remove, redact, or restrict to local-only models."**
- **Stop immediately and wait for explicit user approval.**

---

## 3. Stage 5b: Process-Isolated Staging, Preflight & Parallel Blind Execution

### Step 1: No-Repo Identity Preflight (Only After `GATE 4` Names Each Provider)
After `🛑 GATE 4` sign-off, verify connectivity and model listings for each approved provider using **no-repo commands** (e.g., `codex --version`, `opencode models`, `grok models`, `claude --version`)—never launch a repo-rooted audit command as a preflight! Record real echoed model identities (`model:`/`provider:` or `modelUsage`) in `REVIEW_BOARD.md` Section 1 (never pre-fill `PASS`).

### Step 2: Per-Seat Isolated Staging Directories (Process-Enforced Boundary)
For **each approved reviewer seat** (and separately for the Clerk if using a CLI), create a fresh staging directory **outside `<project_root>`** (e.g., `STAGE_DIR="$(mktemp -d /tmp/physgate_stage_A_XXXXXX)"`) and **copy (`cp`, NEVER symlinks)** ONLY the exact files approved for that seat (verifying SHA-256 matches `GATE 4`), plus that seat's neutral prompt file:
- **Never give any reviewer process a working directory or tool root containing `<project_root>`, `.physgate_local/`, `data/`, or `refs/`!**
- **Explicit Read-Only Isolated Launch Templates** (replace `<model_id>` / `<provider>/<model>` with live `GATE 4`-approved IDs; recommended timeout `300s`–`600s`; clean up `$STAGE_DIR` immediately after archiving raw output):
  - **Gemini CLI**: `(cd "$STAGE_DIR" && gemini -p "$(cat review_prompt.txt)" -m "<model_id>") > ".physgate_reviews/raw_reviewer_A.md"`
  - **Codex CLI** (`-s read-only -C "$STAGE_DIR"`): `codex exec -s read-only -C "$STAGE_DIR" -m "<model_id>" -o ".physgate_reviews/raw_reviewer_B.md" - < "$STAGE_DIR/review_prompt.txt"`
  - **OpenCode CLI** (`--agent plan`): `(cd "$STAGE_DIR" && opencode run --agent plan -m "<provider>/<model>" "$(cat review_prompt.txt)") > ".physgate_reviews/raw_reviewer_B.md"`
  - **Grok CLI** (`--permission-mode plan --tools "Read,Grep,Glob"`): `grok --prompt-file "$STAGE_DIR/review_prompt.txt" --permission-mode plan --tools "Read,Grep,Glob" --disable-web-search --no-memory --cwd "$STAGE_DIR" > ".physgate_reviews/raw_reviewer_B.md"`
  - **Claude Code CLI** (`--permission-mode plan --tools "Read,Grep,Glob"`): `(cd "$STAGE_DIR" && claude -p --permission-mode plan --tools "Read,Grep,Glob" --output-format json < review_prompt.txt) > ".physgate_reviews/raw_reviewer_C.json"` followed by extracting `d["result"]` into `.physgate_reviews/raw_reviewer_C.md`.

### Step 3: Neutral Dispatch Prompt Template (Zero Excluded-Path Leakage, Zero Self-Praise)
Populate ONLY files actually approved and copied into `$STAGE_DIR` (do **not** hardcode `TICKETS.md` if unapproved, and **never name excluded local paths** such as `.physgate_local/QA_RAW.md` in any provider-bound prompt!):

```text
You are a rigorous, skeptical independent scientific computing and physics reviewer conducting a blind audit of the following research micro-task.
Read ONLY the approved sanitized files staged in your current working directory listed below. No other local file exists in this review scope. Do not read, request, or infer any file outside the list below.

[APPROVED STAGED FILE MANIFEST (RELATIVE TO CURRENT WORKING DIRECTORY)]
- <list ONLY the exact files approved and copied for this seat, e.g., SPEC.md, solver files, PC-XX test scripts, and any approved optional files>

[MANDATORY AUDIT DIMENSIONS]
1. Contract & Physics Fidelity: Cross-check SPEC.md against the solver code. Verify whether every approved assumption, equation, unit conversion, coordinate convention, and boundary condition is faithfully implemented with zero distortion or omission.
2. Scientific Computing & Numerical Correctness: Audit discretization, quadrature/differentiation stencils, interpolation, array indexing, physical constants, and extreme/missing-value edge cases line by line for physical or software defects.
3. Dedicated Audit of Physics Constraint Tests (Anti-Rubber-Stamp & Freshness Check): Verify whether the test suite rigorously and completely tests every PC-XX constraint in SPEC.md. Actively hunt for overly loose tolerances, tautological assertions, vacuous passes, stale-artifact reuse (skipping fresh solver execution), circular self-testing, hardcoded "PASS" plot labels, skipped edge cases, or coverage gaps.

Output your complete independent audit report clearly listing:
- Every concrete defect graded as [Fatal / Major / Minor], citing exact file path, line numbers, and physical/mathematical evidence;
- An explicit verdict on whether the physics constraint test suite contains any rubber-stamp, stale-cache, or circular tests;
- Concrete, verifiable remediation requirements.
Note: This is a strictly read-only audit bounded to your current staging directory. Do not modify any file.
```

### Step 4: Initialize `REVIEW_BOARD.md` & Archive Verbatim Raw Outputs
1. `Read` [`../templates/REVIEW_BOARD.template.md`](../templates/REVIEW_BOARD.template.md), create `<project_root>/REVIEW_BOARD.md`, and record `GATE 4` approval timestamp, declared scope (`Full` vs. `Limited`), named reviewer & Clerk seats, approved file hashes, and preflight identity echoes.
2. Persist each reviewer's unmodified raw output to `.physgate_reviews/raw_reviewer_<seat>.md` (gitignored) and copy it **byte-for-byte into `REVIEW_BOARD.md` Section 3** (zero Main AI replies, rebuttals, or truncations).

---

## 4. Independent Non-Voting "Clerk" Sub-Agent Verbatim Synthesis Protocol

Once all external blind reports are archived, Main AI **must not summarize critiques of its own code**. Use the **`GATE 4`-approved Clerk seat** (a fresh isolated sub-agent, or—only if explicitly approved at `GATE 4`—a read-only CLI launched inside its own isolated staging directory containing ONLY `raw_reviewer_*.md`, `REVIEW_BOARD.md`, and sanitized `SPEC.md`). If no isolated Clerk is available, halt fail-closed—never launch a repo-rooted Clerk CLI:

- **Non-Voting Role**: The Clerk adds zero personal technical critiques and makes zero value judgments.
- **Dual-Source Integrity Cross-Check**: Read both `raw_reviewer_*.md` (plus `.json` metadata if present), `REVIEW_BOARD.md`, and `SPEC.md`; verify line/byte counts seat by seat to prove Section 3 matches raw outputs byte-for-byte; record the verified receipt in Section 4.
- **Verbatim Quote Collation & Mandatory Residual Limitations**:
  1. **Mandatory Physics Test Suite Fixes** (verbatim quotes of every rubber-stamp, stale-cache, loose tolerance, or coverage gap);
  2. **Mandatory Scientific Code & Physics Logic Fixes** (`Fatal / Major / Minor`; 100% retention including single-reviewer findings);
  3. **Verbatim Side-by-Side Disagreements** (quote conflicting reviewers verbatim side by side);
  4. **Residual Limitations Disclosure (Section 4.4 — Mandatory Before Stage 5 Completes)**: Record the exact `GATE 4` scope label (`Full Literature/Data Audit` vs. `Limited Contract+Code Audit`), withheld categories, and exact verification boundaries remaining human-checked. **Stage 5 is NOT complete until Residual Limitations are surfaced to the researcher.**

---

## 5. Stage 6: Remediation, Hash-Gated Re-Audit, Human Code Walkthrough & Holdout Check (`🛑 GATE 5`)

1. **Fix Tests First, Then Solver; Never Relax Tolerances**:
   - Tighten/fix weak or stale-cache tests first (confirming they catch the bug), then fix the solver. Never loosen `SPEC.md` tolerances, delete assertions, or comment out failing tests without explicit human approval.
2. **Mandatory Hash-Gated Isolated Re-Audit (Zero Silent Byte Drift)**:
   - Whenever Stage 6 modifies **any solver code, `PC-XX` test script, or `SPEC.md` entry**, Main AI **must** re-verify via the original approved cross-family seats:
     - **Bind Approval to Paths + Content Hashes**: Any byte change in an approved file, any newly added path, or any provider/scope change **re-triggers `🛑 GATE 4`** so the user approves the exact updated file hashes before dispatch!
     - **Isolated Staging + Scoped Sanitized Diff**: Stage fresh pure copies of **every approved file** into a clean per-seat staging directory, together with a sanitized path-scoped diff (`git diff <prev_sha>..<head_sha> -- <approved paths>` saved as `approved_changes.diff`, verified free of restricted values/paths). Never pass an unbounded `git diff`.
     - **Cross-File Impact Tracing**: Explicitly instruct reviewers to trace callers, shared constants, unit conventions, and data structures across **every approved file in the isolated staging directory** (re-reading all approved files—not just the diff—whenever core equations, units, coordinates, interfaces, or `SPEC.md` clauses change).
   - Append each reviewer's verbatim re-audit verdict to `REVIEW_BOARD.md` Section 5.
3. **Mandatory Full Fresh Re-Run**: Re-run the entire automated physics test suite freshly (saving raw logs locally to `.physgate_local/logs/physics_test_stage6.log`) and paste the exact test command, measured `PC-XX` values, and passing output.
4. **Mandatory Human Code-Reading & Library-Call Walkthrough + Holdout Check (`🛑 GATE 5`)**:
   - Because **no test suite or AI audit replaces reading your own scientific code**, Main AI must present:
     1. **Equation-to-Code Map**: Map every approved assumption/equation (`A-01..N`) to exact `file:line` spans so the researcher can inspect every line of the solver directly;
     2. **External Library & Built-In Function Audit**: List every non-trivial third-party or built-in function called (`np.gradient`, `scipy.integrate`, interpolation/axis/NaN defaults, etc.) and state precisely what mathematical operation and boundary behavior it executes;
     3. **Private Holdout Reminder**: Invite the researcher to run any **private extreme-case holdout tests** they kept off-AI and supply any missing or refined physical conditions;
     4. **Re-Audit Receipts & Residual Limitations**: Show the exact scope label (`Full` vs. `Limited`), residual limitations, verbatim disagreements (if any), and real passing test logs.
   - **Stop immediately at `🛑 GATE 5` and wait for the user's reply.**

---

## 6. Stage 7: Human Amendments, Final Isolated Re-Audit & Verified Closure

1. **Private Local Log Append + Update Sanitized `SPEC.md` & Tests**:
   - Append Stage 6–7 amendments locally under `## Stage 6–7 Local Amendments` in `.physgate_local/QA_RAW.md` (gitignored, off-provider by default).
   - Record sanitized physical amendments (`PC-NEW-01`, etc.) in `SPEC.md` Section 6 and implement fresh-execution automated tests (never loosening prior `PC-XX` thresholds).
2. **Final Fixes & Mandatory Hash-Gated Isolated Re-Audit**: Any modification to solver code, `PC-XX` / `PC-NEW-XX` tests, or `SPEC.md` must re-confirm `🛑 GATE 4` for the updated file hashes and pass isolated read-only verification by the approved cross-family reviewers (appended verbatim to `REVIEW_BOARD.md` Section 5).
3. **Final Empirical Closure (No Verbal Sign-Offs)**: Re-run the entire physics test suite freshly (all original `PC-XX` + `PC-NEW-XX`), save raw logs locally to `.physgate_local/logs/physics_test_final.log`, paste the complete passing output and measured numbers (plus exact `Full` vs. `Limited` audit scope label), and wait for user sign-off.
