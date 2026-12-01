# 03 — User-Approved Minimal-Disclosure Cross-Family Blind Review, Clerk Synthesis & Dual-Loop Remediation (Stage 5 – Stage 7)

Drawing on and strengthening the cross-model independent review protocol from [ARIS (Auto-claude-code-research-in-sleep)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep), this reference defines the strict execution rules for **Stage 5 (Pre-Dispatch Approval, Minimal-Disclosure Cross-Family Blind Review & Clerk Synthesis)**, **Stage 6 (First Remediation, Re-Audit & Human Review)**, and **Stage 7 (Human Amendments & Final Verified Delivery)**.

---

## 1. Reviewer Seat Iron Rules: Main AI Recusal + Pairwise Distinct Families + Read-Only != Private

### 1.1 Total Recusal of Main AI
- **Main AI must never participate as a reviewer.** Main AI acts strictly as the audited executor and mechanical dispatcher of the user-approved sanitized file list—it has zero authority to review or score its own code or to inject rebuttals into the blind review board.

### 1.2 Pairwise Distinct Foundation Model Families (Tracing Fine-Tunes, Distillations & Proxy Aliases)
Joint blind review requires **at least 2 external review agents** (if the user approves $K \ge 2$ reviewer seats, **all $K$ approved seats are mandatory**), and their **actual underlying foundation model families** must be pairwise distinct:

- **Illustrative Base Model Families (verify exact live model IDs via host `models` listings)**:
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
  1. **CLI / Transport Shell != Model Family**: `OpenCode`, `Codex`, `Claude Code`, or API proxies are transport wrappers only—never infer model family from the CLI binary name! For example, `Claude Code` routed to `MiniMax M3` has base family `minimax` (not `anthropic`); `Codex` routed to `Gemini` has base family `google` (not `openai`).
  2. **Fine-Tunes & Distillations Map to Base Lineage**: Any model fine-tuned or distilled from an open base (e.g., Qwen, Llama, DeepSeek) belongs to its **original foundation family**. If base lineage cannot be verified (`unknown`), cross-family independence is unproven and must fail closed.

### 1.3 Read-Only != Private, Explicit Invocation Templates & Fail-Closed Circuit Breaker (Zero Roleplay)
> **Critical Security Boundary**: Read-only flags (`-s read-only`, `--permission-mode plan`, `--agent plan`) prevent local disk modifications ONLY—**every file read by an external CLI is still transmitted to that model's provider!** Therefore, **never run ANY external reviewer CLI until the user explicitly approves the exact sanitized file list and named providers at `🛑 GATE 4` (Section 2 below).**

Before launching approved blind audits, verify connectivity and real model identity for **every user-approved external seat** (recommended per-audit timeout: `300s`–`600s`), enforcing explicit read-only mode on every command:
- **Standard Explicit Read-Only Non-Interactive Templates** (replace `<model_id>` and `<provider>/<model>` with live verified IDs approved by the user):
  - **Gemini CLI** (read-only planning mode): `gemini -p "$(cat .physgate_reviews/review_prompt_A.txt)" -m "<model_id>" > ".physgate_reviews/raw_reviewer_A.md"`
  - **Codex CLI** (explicit `-s read-only` sandbox): `codex exec -s read-only -C "<project_root>" -m "<model_id>" -o ".physgate_reviews/raw_reviewer_B.md" - < ".physgate_reviews/review_prompt_B.txt"` (record echoed `model:` and `provider:` session headers)
  - **OpenCode CLI** (explicit `--agent plan` read-only planning agent, supporting MiniMax / DeepSeek / local self-hosted models): check `opencode models` first, then run `opencode run --agent plan -m "<provider>/<model>" "$(cat .physgate_reviews/review_prompt_B.txt)" > ".physgate_reviews/raw_reviewer_B.md"`
  - **Claude Code CLI** (`--permission-mode plan` + read-only tools, saving `.json` metadata and extracting `.md` body so the Clerk can inspect uniform `raw_reviewer_<seat>.md` files): `cat ".physgate_reviews/review_prompt_C.txt" | claude -p --permission-mode plan --tools "Read,Grep,Glob" --output-format json > ".physgate_reviews/raw_reviewer_C.json"` followed by `python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); open(sys.argv[2],"w").write(d["result"])' .physgate_reviews/raw_reviewer_C.json .physgate_reviews/raw_reviewer_C.md`
- **Preflight Evidence & Gateway Honesty Boundary**: Paste each seat's real echoed model identity (session header `model:`/`provider:` or `modelUsage` in `raw_reviewer_*.json`) into `REVIEW_BOARD.md` Section 1—never pre-fill `PASS`. If an opaque third-party relay hides the true base lineage, classify it as `unknown` and trip the fail-closed breaker.
- **Fail-Closed Circuit Breaker**: If **any user-approved external reviewer seat** is uninstalled, disconnected, fails authentication, times out, returns empty/error output, or fails to form `>= 2` pairwise distinct families distinct from Main AI—**abort immediately and report the exact failed command, exit code, and raw stderr/error to the user**.
- **Absolute Prohibition**: Under no circumstances may Main AI **roleplay reviewers, split into multiple personas, fabricate critiques, or spawn same-family local sub-agents masquerading as independent cross-family auditors**.

---

## 2. Stage 5a: Mandatory Pre-Dispatch Approval (`🛑 GATE 4`) & Minimal Sanitized Manifest

**Confidentiality and data restrictions ALWAYS override audit completeness.** Never copy or symlink restricted datasets, unpublished papers, or private chat transcripts into reviewer-accessible directories, and never let the reviewer manifest override user confidentiality rules.

### Default Minimal Sanitized Manifest (Non-Removable Core vs. Default Exclusions)
- **Non-Removable Core (MUST remain in every valid audit; never drop to "simplify" review)**:
  1. **Sanitized Frozen Contract**: `<project_root>/SPEC.md` (sole authoritative contract for review);
  2. **Automated Physics Constraint Test Suite**: All `PC-XX` test scripts (ensuring anti-rubber-stamp verification can always run).
- **Included by default alongside the non-removable core (subject to explicit user approval)**:
  3. **Slice Plan & Solver Code**: `<project_root>/TICKETS.md` and solver source files;
  4. **Sanitized Fixtures & Test Summary**: Minimal synthetic/public test fixtures and a scrubbed pass/metric summary (no local usernames/paths, no secrets, no restricted payloads).
- **Excluded by default (strictly local-only, off-provider unless explicitly sanitized & approved by the user)**:
  - ❌ **Private Q&A Transcript**: `.physgate_local/QA_RAW.md` (stays local and gitignored; if the user optionally exports a redacted `QA_REVIEW.md`, it **never replaces** local `.physgate_local/QA_RAW.md` and **never serves as the governing review authority**—`SPEC.md` remains authoritative);
  - ❌ **Proprietary, Embargoed, or Sensitive Datasets & Unpublished Papers**: Must never be listed or read by external remote CLIs;
  - ❌ **Complete Raw Execution Logs**: `.physgate_local/logs/*` (may contain local filesystem paths, environment variables, or raw data dumps).

### Audit Scope Honesty: Full Audit vs. Limited Audit
- **Full Literature/Data Audit**: All primary reference papers/equations, datasets (or approved full outputs), `SPEC.md`, `TICKETS.md`, solver code, and `PC-XX` physics tests are explicitly approved and dispatched.
- **Limited Contract+Code Audit**: One or more primary papers, raw datasets, transcripts, or full logs are intentionally withheld for confidentiality.
- **Zero False Certification Rule**:
  1. Whenever materials are withheld, Main AI **must** explicitly label the dispatch as a **Limited Contract+Code Audit** at `🛑 GATE 4`, and the researcher must explicitly accept that limited scope before dispatch;
  2. Neither reviewers nor Main AI may ever represent a **Limited Audit** as **"Full Literature/Data Physics Audit Passed"**;
  3. Every withheld item and its unverified surface must be recorded in `REVIEW_BOARD.md` Section 4.4 (**Residual Limitations**) and explicitly presented to the researcher—**Stage 5 is NOT complete until Residual Limitations are surfaced to the user**.

### Mandatory Pre-Dispatch Approval Presentation (`🛑 GATE 4`)
Before executing ANY external reviewer CLI, Main AI must present the following disclosure table to the user and **stop immediately**:
1. **Named Reviewer Seats & Providers**: For each seat, list the exact CLI tool, model ID, base family, and remote provider (or local/self-hosted endpoint);
2. **Exact Sanitized File List per Provider**: List every single file path that will be exposed to each named provider (confirming `SPEC.md` and `PC-XX` tests are included, and supporting per-provider subsets if the user trusts a local model with more files than a cloud API);
3. **Explicitly Excluded Local-Only Files**: Confirm which datasets, papers, private transcripts, and raw logs are intentionally withheld;
4. **Declared Audit Scope (`Full Literature/Data Audit` vs. `Limited Contract+Code Audit`)**: Explicitly state what external reviewers *can* verify vs. what remains unverified (human-verified only) due to withheld inputs;
5. **Explicit Warning & Sign-Off Request**: State clearly that **even in read-only mode, each named CLI transmits every file it reads to its provider**, and ask: **"Please confirm whether you approve dispatching this exact sanitized file list to these named providers—and, if materials are withheld, confirm that you accept a Limited Audit with the stated scope boundaries—or specify files to remove, redact, or restrict to local-only models."**
- **Stop immediately and wait for explicit user approval.** Never dispatch any file or invoke any provider not explicitly approved here.

### Strictly Forbidden Contamination (Anti-Bias Discipline)
Even within the approved sanitized manifest, Main AI must never inject:
- ❌ Main AI's own **paraphrases, justifications, or self-praise** about how careful the code is;
- ❌ **Leading questions** (e.g., "Is this approximation reasonable?");
- ❌ Other reviewers' reports (strict blind isolation during initial audit).

### Standard Neutral Dispatch Prompt Template (Apply Mechanically; Insert ONLY User-Approved Paths)

```text
You are a rigorous, skeptical independent scientific computing and physics reviewer conducting a blind audit of the following research micro-task.
Read ONLY the user-approved sanitized files listed below directly from disk. Do NOT inspect or request any unlisted local files, private transcripts, or restricted datasets.

[USER-APPROVED MINIMAL SANITIZED FILE MANIFEST]
1. Sanitized Frozen Contract & Slice Plan:
   - <project_root>/SPEC.md
   - <project_root>/TICKETS.md
2. Implementation Code & Automated Physics Constraint Tests:
   - Solver code: <approved source file path list>
   - Physics constraint test scripts: <approved test script path list>
3. Approved Public/Synthetic Fixtures & Sanitized Test Summary (if any):
   - <approved sanitized fixture / summary paths, or "None">

[INTENTIONALLY EXCLUDED LOCAL-ONLY ARTIFACTS (DO NOT REQUEST OR ACCESS)]
- <e.g., private local Q&A transcript (.physgate_local/QA_RAW.md), restricted datasets/papers, raw full logs>

[MANDATORY AUDIT DIMENSIONS]
1. Contract & Physics Fidelity: Cross-check SPEC.md against the solver code. Verify whether every approved assumption, equation, unit conversion, coordinate convention, and boundary condition is faithfully implemented with zero distortion or omission.
2. Scientific Computing & Numerical Correctness: Audit discretization, quadrature/differentiation stencils, interpolation, array indexing, physical constants, and extreme/missing-value edge cases line by line for physical or software defects.
3. Dedicated Audit of Physics Constraint Tests (Anti-Rubber-Stamp Check): Verify whether the test suite rigorously and completely tests every PC-XX constraint in SPEC.md. Actively hunt for overly loose tolerances, tautological assertions, vacuous passes, circular self-testing (using solver output as ground truth), hardcoded "PASS" plot labels, skipped edge cases, or untested constraints.

Output your complete independent audit report clearly listing:
- Every concrete defect graded as [Fatal / Major / Minor], citing exact file path, line numbers, and physical/mathematical evidence;
- An explicit verdict on whether the physics constraint test suite contains any rubber-stamp tests or coverage gaps;
- Concrete, verifiable remediation requirements.
Note: This is a strictly read-only audit bounded to the approved file manifest above. Do not read unlisted files or modify any project file.
```

---

## 3. Mandatory Raw Archiving & `REVIEW_BOARD.md` Parallel Blind Protocol

1. **Initialize Review Board**: `Read` [`../templates/REVIEW_BOARD.template.md`](../templates/REVIEW_BOARD.template.md), create `<project_root>/REVIEW_BOARD.md`, and record the user's `🛑 GATE 4` approval timestamp, named providers, exact approved sanitized file list, explicitly excluded local-only items, and real preflight model echo evidence.
2. **Parallel Blind Audit & Local Raw Archive**: Launch all approved external reviewers in parallel using only each seat's approved sanitized file list. **Persist each reviewer's unmodified output to `.physgate_reviews/raw_reviewer_<seat>.md` first** (gitignored), then copy the entire text **byte-for-byte into `REVIEW_BOARD.md` Section 3** (extend `3.3`, `3.4`, ... when 3+ seats are approved).
3. **Zero-Interference Ban**: Main AI must never insert replies, rebuttals, annotations, truncations, or wording edits inside `REVIEW_BOARD.md`.

---

## 4. Independent Non-Voting "Clerk" Sub-Agent Verbatim Synthesis Protocol

Once all external blind reports are archived on disk, Main AI **must not summarize the reviews itself**. Spawn a dedicated **Clerk sub-agent with a fresh, isolated context window** (if the host cannot spawn an isolated sub-agent, either trip the circuit breaker or run a clean non-interactive read-only CLI invocation on an approved provider for this pure collation task—never let Main AI summarize critiques of its own code):

- **Non-Voting Role**: The Clerk adds zero personal technical critiques and makes zero value judgments.
- **Dual-Source Integrity Cross-Check (Anti-Truncation / Anti-Tampering)**: The Clerk must read **both `.physgate_reviews/raw_reviewer_*.md` (plus `.json` metadata if present), `REVIEW_BOARD.md`, and `SPEC.md`**, verify line counts and byte counts seat by seat to prove `REVIEW_BOARD.md` Section 3 matches every `raw_reviewer_<seat>.md` with zero omissions, and record the verified line/byte receipt in `REVIEW_BOARD.md` Section 4.
- **Verbatim Quote Collation (Zero Dilution)**: Write the organized **Joint Action Items** into `REVIEW_BOARD.md` Section 4, preserving each reviewer's **original severity grade, exact `file:line`, and verbatim critique quote**:
  1. **Mandatory Physics Test Suite Fixes** (verbatim quotes of every rubber-stamp, vacuous assertion, loose tolerance, or coverage gap);
  2. **Mandatory Scientific Code & Physics Logic Fixes** (grouped by `Fatal / Major / Minor`; 100% retention even for issues raised by a single reviewer—never drop minority findings);
  3. **Verbatim Side-by-Side Disagreements**: Where reviewers disagree or give conflicting recommendations, quote each seat verbatim side by side—never smooth over disagreements;
  4. **Residual Limitations Disclosure (Mandatory Before Stage 5 Completes)**: Populate `REVIEW_BOARD.md` Section 4.4 listing the declared audit scope (`Full` vs. `Limited`), every withheld paper/dataset/transcript/log, and exact verification boundaries that remain human-checked only. **Stage 5 is NOT complete until these Residual Limitations are presented to the researcher.**

---

## 5. Stage 6: First Remediation, Scoped Re-Audit, Empirical Re-Run & Human Review (`🛑 GATE 5`)

1. **Fix Tests First, Then Solver; Never Relax Tolerances**:
   - Whenever Joint Action Items flag weak or missing physics tests, **tighten/add the test assertions first** (confirming they catch the bug), then fix the solver code.
   - **Anti-Relaxation Rule**: Without explicit human approval, Main AI **must never loosen `SPEC.md` tolerances, delete assertions, or comment out failing tests in Stage 6**.
2. **Mandatory Read-Only Re-Audit (Within Approved Scope + Cross-File Impact Tracing)**:
   - Whenever Stage 6 modifies **any solver code, `PC-XX` test script, or `SPEC.md` entry**, Main AI **must** re-dispatch a read-only verification to the original user-approved external reviewer seats (Main AI may never skip on the grounds of a "small edit"):
     - **Strict Disclosure Boundary**: If the approved file list and named providers are **unchanged**, prior `🛑 GATE 4` approval carries forward automatically. If remediation adds any **new file** outside the approved manifest, changes providers, or changes audit scope, **stop at `🛑 GATE 4` for fresh user approval first**!
     - **Cross-File Impact & Full-Codebase Escalation**: Provide the **complete user-approved sanitized code/test/`SPEC.md` manifest (including untouched approved files) plus the `git diff`**, explicitly instructing reviewers to trace callers, shared constants, unit conventions, and data structures across **all approved files (including untouched ones)**—and escalate to a full-codebase audit within the approved sanitized scope whenever core equations, units, coordinates, interfaces, or `SPEC.md` clauses change.
   - Append each reviewer's verbatim re-audit verdict to `REVIEW_BOARD.md` Section 5.
3. **Mandatory Full Re-Run & Pasted Real Output**: Regenerate results/figures, **run the entire automated physics constraint test suite** (saving raw logs locally to `.physgate_local/logs/physics_test_stage6.log`), and **paste the exact test command, measured `PC-XX` values, and passing output** when reporting to the user.
4. **Submit for Human Review (`🛑 GATE 5`)**: Present the item-by-item fix mapping, re-audit receipts, verbatim disagreements (if any), empirical test output, and updated results; invite the user to review and **supply any missing or refined physical conditions**; **stop immediately and wait for the user's reply**.

---

## 6. Stage 7: Human Amendments, Final Re-Audit & Verified Closure

1. **Private Local Log Append + Update Sanitized `SPEC.md` & Tests**:
   - Append every Stage 6–7 user amendment locally under `## Stage 6–7 Local Amendments` in `.physgate_local/QA_RAW.md` (kept out of Git and off external providers by default).
   - Record all new/revised sanitized physical constraints (e.g., `PC-NEW-01`) in `SPEC.md` Section 6 and implement them as new non-circular automated test functions (never loosening prior `PC-XX` thresholds).
2. **Final Fixes & Mandatory Read-Only Re-Audit**: After updating code and outputs, any modification to solver code, `PC-XX` / `PC-NEW-XX` tests, or `SPEC.md` **must pass another read-only verification** by the user-approved external cross-family reviewers following the exact same disclosure boundary and cross-file impact rules as Stage 6 (stopping at `🛑 GATE 4` if any new file or provider is added; appending verbatim verdicts to `REVIEW_BOARD.md` Section 5).
3. **Final Empirical Closure (No Verbal Sign-Offs)**: **No matter how small the final edit, re-run the entire physics constraint test suite** (all original `PC-XX` + all new `PC-NEW-XX`), save raw logs locally to `.physgate_local/logs/physics_test_final.log`, and **paste the complete passing test output and measured numbers** in the final response until the user confirms completion.
