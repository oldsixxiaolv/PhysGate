---
name: physgate
description: "Modular physics-gated scientific computing skill (/physgate or $physgate) for CLI and Desktop apps: Task 1 (Socratic alignment & DESIGN.md), Task 2 (human-locked physics tests before git worktree build), Task 3 (decoupled empirical breaker audit & Stage 7 human closure), and extensible Topic & Domain Packs (including Equation X-Ray & Atmosphere)."
disable-model-invocation: true
argument-hint: "[optional: open|confidential] [task1|task2|task3|packs] [target files]"
---

# PhysGate — Turn AI into a Physicist

> **Core Mission & Iron Rules**:
> 1. **Manual Wake-Up Only**: Implicit auto-invocation is locked off (`disable-model-invocation: true` and `allow_implicit_invocation: false` in [`./agents/openai.yaml`](./agents/openai.yaml)).
> 2. **AI Surfaces Physics, Human Rules**: AI surfaces hidden physical conditions, approximations, and coordinate/unit traps—**the human researcher makes every modeling and constraint decision**.
> 3. **Human-Locked Tests Precede Solver Code**: In `Task 2`, **`tests/test_physics.py` must be written by the human or audited line-by-line by the human and SHA-256 locked BEFORE any solver code is written**; AI is forbidden to alter locked tests while coding.
> 4. **Solver-Writers Never Write or Grade the Exam**: In `Task 3`, solver-writers (Main AI and any optional blind external models) **never** design the adversarial exam or summarize their own audit; an isolated **Neutral Blank Examiner-Clerk** authors tricky inputs, injects mutations, runs comparisons, and writes `AUDIT_REPORT.md` verbatim.
> 5. **Ask the Human on Every Rollback or Re-Audit**: Whenever code changes in Stage 6 or a deeper flaw surfaces in any stage, AI **never** forces a rigid loop and **never** silently edits upstream files—**always present the state and ask the human researcher whether to re-audit / roll back or proceed directly**.

---

## Cross-Platform UX Rule: Works Identically in CLI & Desktop GUI Apps

`/physgate` (Claude Code CLI & Desktop, Antigravity IDE, Cursor) and `$physgate` (Codex CLI & Desktop App) must work seamlessly in both terminal and graphical environments:

- **NEVER Run Blocking Shell Prompts**: Never execute `read -p`, `select`, `fzf`, or interactive TTY commands inside shell tools—Desktop GUI apps run shell commands without an interactive TTY and will hang indefinitely.
- **Adaptive Menu Rendering**:
  - **If the host provides a native interactive question/choice card tool** (e.g., `AskUserQuestion` / `ask_question` in Desktop GUI or modern CLI): invoke that clickable UI widget for **Step 0** menu selections so Desktop users can click and CLI users can arrow-select.
  - **Otherwise (plain chat fallback)**: print the concise numbered Markdown menu below so the user can reply with numbers (e.g., `1` then `2`, or shorthand `1-2`).
  - **Argument Shortcut**: If the user passed explicit arguments (e.g., `/physgate open task2` or `$physgate packs`), honor them directly without redundant menu round-trips.
  - *(Note: Inside `Task 1` Stage 1 Socratic Q&A, always use open-ended plain-text questions—never multiple-choice menus.)*
- **Desktop GUI `PATH` Discovery**: Before probing external CLIs in `Task 3`, prepend common binary paths (`export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"`).

---

## Step 0: Mandatory Startup Menu (Run Immediately on `/physgate` Invocation)

Before opening workspace datasets/manuscripts (in case the project is confidential) and before loading reference files, present this cascading selector in the **user's language** and **stop for the user's choice**:

### 1. Confidentiality Mode *(Session-Wide)*
- **`[1] Open Research Mode (Default)`** — Public equations, benchmarks, and non-sensitive code; zero sandbox ceremony.
- **`[2] Confidential Protection Mode`** — Unpublished manuscripts, restricted datasets, or proprietary code; **immediately `Read` [`./references/05-confidential-mode.md`](./references/05-confidential-mode.md)** and enforce `Public / Sanitized / Private` classification + sandboxed egress (`🛑 GATE 4`) across all steps.

### 2. Select Modular Task or Topic/Domain Pack *(Every Option Saves Reusable Files)*
- **`[1] Task 1 · Socratic Alignment & Research Design (Stages 1–2)`** — Uncover unstated modeling, boundary, & unit assumptions via `Technical + Plain` open Q&A (`🛑 GATE 1` & `🛑 GATE 2`) $\to$ saves **`DESIGN.md`**.
- **`[2] Task 2 · Physics Conditions, Human-Locked Tests & Worktree Build (Stages 3–4 Integrated)`** — Surface physical conditions (+ matching **Domain Packs**) for human decision (`🛑 GATE 3a`), human writes or line-by-line audits **`tests/test_physics.py`** and SHA-256 locks it **before** solver code (`🛑 GATE 3b`), then AI builds the solver in `git worktree` slices $\to$ saves **`SPEC.md`**, **`tests/test_physics.py`**, **`TICKETS.md`**, and **Verified Solver**.
- **`[3] Task 3 · Decoupled Breaker Audit & Human Closure (Stages 5–7)`** — Decoupled empirical breaker audit (`AUDIT_REPORT.md`), Stage 6 fix with **human-decided optional Stage 5 re-audit**, and **Stage 7 (`🛑 GATE 5`) mandatory human code-reading walkthrough + private holdout check + sign-off** $\to$ saves **`AUDIT_REPORT.md`** (+ **`tests/test_adversarial_cases.py`**).
- **`[4] Domain & Topic Packs · Invoke or Create Subfield Physics & Verification Packs`** —
  - Run or attach built-in packs (including **`general/equation-xray`** $\to$ **`EQUATION_CHECK.md`** prompt-blind code-to-equation audit, and **`atmosphere/atmospheric-physics`** atmospheric constraints);
  - Or distill recurring pitfalls from your own research direction into a new `.pack.md` (**keep privately on your computer** or **share to this repo via GitHub PR**!).

### 3. Breaker Engine *(Ask Only When `[3] Task 3` Is Selected)*
- **`[1] Host Blank Examiner Sub-Agent (Default · Zero External CLI Setup)`** — Uses the **host client's native zero-context Sub-Agent** (zero Main AI chat history) to run **Mutation Alarm Checks** + **Tricky Physical Exam Cases** + verbatim `AUDIT_REPORT.md`.
- **`[2] Multi-Family Blind Solve + Neutral Examiner Comparison (Enhanced · 1–N Rounds)`** —
  1. **Blind Solvers (`>= 1` distinct external model family)**: receive **only** `SPEC.md` + `tests/test_physics.py` (never `solver.py`, never writing exam inputs!) to submit `ref_solver_<i>.py`;
  2. **Neutral Blank Examiner-Clerk**: runs on a **separate distinct-family external CLI process** when $\ge 2$ external families are available (or on the **host client's zero-context Sub-Agent** if only 1 external family is configured)—authors tricky exam inputs + code mutants, runs `solver.py` head-to-head against `ref_solver_<i>.py`, and writes `AUDIT_REPORT.md` verbatim.

---

## Modular Routing & Human-Decided Rollback Policy

Load **only** the reference & template files for the chosen item:

| Choice | Stages & Hard Gates | Load On Demand | Saved Deliverables |
| :--- | :---: | :--- | :--- |
| **`Task 1`** | Stages 1–2 (`GATE 1`, `GATE 2`) | [`./references/01-design-alignment.md`](./references/01-design-alignment.md)<br>[`./templates/DESIGN.template.md`](./templates/DESIGN.template.md) | **`DESIGN.md`** + `.physgate_local/QA_RAW.md` |
| **`Task 2`** | Stages 3–4 (`GATE 3a`, `GATE 3b`) | [`./references/02-locked-tests-and-build.md`](./references/02-locked-tests-and-build.md)<br>[`./templates/SPEC.template.md`](./templates/SPEC.template.md)<br>[`./templates/TICKETS.template.md`](./templates/TICKETS.template.md) | **`SPEC.md`** + locked **`tests/test_physics.py`** + **`TICKETS.md`** + **Solver** |
| **`Task 3`** | Stages 5–7 (`GATE 4`, `STOP GATE 5`) | [`./references/03-breaker-audit.md`](./references/03-breaker-audit.md)<br>[`./templates/AUDIT_REPORT.template.md`](./templates/AUDIT_REPORT.template.md) | **`AUDIT_REPORT.md`** (+ **`tests/test_adversarial_cases.py`**) + Stage 7 Closure |
| **`Domain & Topic Packs`** | Topic Shelf (`GATE X1 / P1–P3`) | [`./references/04-domain-packs.md`](./references/04-domain-packs.md)<br>[`./domain-packs/README.md`](./domain-packs/README.md)<br>[`./templates/PACK.template.md`](./templates/PACK.template.md) | **`EQUATION_CHECK.md`** *(via `equation-xray`)* or local/PR `<topic>/<slug>.pack.md` |

### Unified Human-Decided Rollback & Re-Audit Rule (Always Ask the Human First!)
Whenever any stage hits a reason to jump backward or re-audit—**never auto-loop rigidly and never auto-edit upstream contracts; always ask the researcher to decide**:
- **In `Task 2` (Stage 3/4)**: If equations appear ill-posed or locked `tests/test_physics.py` appears to have a typo/tolerance issue $\to$ show the evidence and **ask the researcher** whether to roll back (`Task 1` / `Stage 3b`) or adjust within current Stage 4.
- **In `Task 3` (Stage 6 after fixing code)**: Show the `git diff` summary + fresh `pytest` pass and **ask the researcher**: **`[1]` Pass directly to Stage 7 (`🛑 GATE 5`)**, **`[2]` Roll back to Stage 5 for a fresh re-audit**, or **`[3]` Roll back to `Task 2` / `Task 1`**.
- **In `Task 3` (Stage 7 `🛑 GATE 5` code reading / holdouts)**: If a question or holdout discrepancy surfaces $\to$ **ask the researcher** whether to loop back to Stage 6 to fix it or record it under Residual Limitations and close.
