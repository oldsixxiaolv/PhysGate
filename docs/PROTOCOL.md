# PhysGate Protocol Reference (v0.6.0)

[Back to README](../README.md) · **English** · [简体中文](./PROTOCOL_CN.md) · [Domain & Topic Packs](../skills/physgate/domain-packs/README.md)

<p align="center">
  <img src="../assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.6.0 Tasks 1-3, Decoupled Breaker, Rollbacks & Domain Packs" />
</p>

---

## 1. Core Architecture & Five Iron Rules

Scientific computing code can run cleanly, pass line-coverage checks, and produce smooth plots while silently dropping a spherical volume element ($r^2\sin\theta$), reversing a boundary flux sign, or violating conservation laws.

**PhysGate** ([`skills/physgate/SKILL.md`](../skills/physgate/SKILL.md)) enforces five structural rules across **both CLI and Desktop GUI environments**:

1. **AI Surfaces Physics; Humans Rule**: AI never silently invents missing boundary conditions, sign conventions, or units. Every unstated assumption is surfaced in `Technical + Plain` form (`🛑 GATE 1` & `🛑 GATE 2`).
2. **Human-Locked Physics Tests *Before* Solver Code**: `tests/test_physics.py` is written by the researcher or audited **line by line** by the researcher and **SHA-256 hash-locked (`🛑 GATE 3b`) before a single line of solver code is written**. AI is forbidden to edit a single byte of locked tests during solver coding.
3. **Solver-Writers Never Write or Grade the Exam**: In `Task 3`, solver-writers (`Main AI` and optional blind external family models) **only** solve `SPEC.md`. A **Neutral Blank Examiner-Clerk** (host zero-context Sub-Agent or distinct-family stateless CLI) independently authors tricky exam inputs, injects code mutations, runs head-to-head solver comparisons, and writes `AUDIT_REPORT.md` verbatim without Main AI filtering.
4. **Ask the Human on Every Rollback or Re-Audit**: Across the entire skill, AI never forces a rigid re-audit loop on trivial fixes and never silently edits upstream `DESIGN.md`, `SPEC.md`, or locked tests—it always shows the measured diff/evidence and **asks the researcher whether to roll back / re-audit or pass straight forward**.
5. **Stage 7 (`🛑 GATE 5`) Mandatory Human Code-Reading Closure**: Automated tests and AI audits are bug hunts, never proof of correctness. `Task 3` cannot close until the researcher inspects the Equation $\leftrightarrow$ `file:line` map and 6-column library behavior table (and runs any private `.physgate_local/holdout/` tests) and confirms in their own words.

---

## 2. Dual-Environment UX (CLI & Desktop GUI) & Step 0 Menu

To guarantee identical usability in terminal CLIs (`claude`, `codex`, `gemini`, `opencode`) and Desktop GUI / IDE apps (Claude Desktop, Codex App, Antigravity, Cursor):

- **Zero Shell TTY Prompts**: Never executes blocking `read -p`, `select`, or `fzf` inside shell commands (which hang Desktop GUI apps).
- **Adaptive Selection Cards**: Uses native clickable question widgets (`AskUserQuestion` / `ask_question`) when available in Desktop GUI or modern CLI, or clean numbered Markdown options (`1`, `2`, ... or CLI arguments such as `/physgate open task2`) in plain chat.
- **Desktop `PATH` Resolution**: Prepends `/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin` before probing external CLIs so Desktop GUI launches find installed binaries reliably.

### Deliverable Handoff Matrix

| Step 0 Choice | Stages & Hard Gates | Accepted Inputs | Saved Deliverables |
| :--- | :---: | :--- | :--- |
| **`[1]` Task 1 · Design Alignment** | Stages 1–2 (`GATE 1`, `GATE 2`) | Research problem, equations, or paper notes | **`DESIGN.md`** + `.physgate_local/QA_RAW.md` |
| **`[2]` Task 2 · Lock Tests & Build** | Stages 3–4 Integrated (`GATE 3a`, `GATE 3b`) | `DESIGN.md` *(or direct mathematical model)* + optional Domain Pack | **`SPEC.md`**, SHA-256 locked **`tests/test_physics.py`**, **`TICKETS.md`**, and **Verified Solver** |
| **`[3]` Task 3 · Breaker Audit & Closure** | Stages 5–7 (`GATE 4`, `STOP GATE 5`) | Solver + `tests/test_physics.py` *(+ `SPEC.md`)* | **`AUDIT_REPORT.md`** *(+ **`tests/test_adversarial_cases.py`**)* + Stage 7 Human Closure |
| **`[4]` Domain & Topic Packs** | Topic-Organized Shelf (`GATE X1 / P1–P3`) | Existing script (`equation-xray`) or recurring subfield pitfalls | **`EQUATION_CHECK.md`** or local/PR [`domain-packs/<topic>/<slug>.pack.md`](../skills/physgate/domain-packs/README.md) |

---

## 3. `Task 1`: Socratic Alignment & Research Design (Stages 1–2 → `DESIGN.md`)

- **Stage 1 (`🛑 GATE 1`)**: Surfaces unstated physics—steady-state vs. transient closure, boundary operators, coordinate metric weights, conservation expectations, stiffness/discontinuity regimes, and SI vs. non-dimensional units—via open-ended `Technical + Plain` questions (incorporating any matching **Domain Physics Pack**).
- **Stage 2 (`🛑 GATE 2`)**: Synthesizes **`DESIGN.md`** (Technical Specification + Plain Summary + Rejected Alternatives). Zero solver code is written in `Task 1`.

---

## 4. `Task 2`: Integrated Physics Conditions, Locked Tests & Worktree Build (Stages 3–4)

### Why Stages 3 and 4 Are Inseparable
Uncovering physical conditions (`SPEC.md`) without building against locked tests leaves the constraints unused; writing solver code first and generating tests afterward turns tests into circular rubber stamps. `Task 2` binds **Stage 3a → Stage 3b → Stage 4** into one indivisible workflow:

1. **Stage 3a (`🛑 GATE 3a`) — Five General-Physics Axes + Domain Packs (`SPEC.md`)**:
   - **Physical Bounds & Positivity**: $T > 0\ \text{K}$, $\rho \ge 0$, probabilities $p_i \in [0, 1]$, causal speed $|v| < c$, positive-definite stiffness/metric tensors.
   - **Conservation Laws & Symmetries**: Energy, momentum, angular momentum, charge, particle count, quantum norm $\int |\psi|^2\,dV = 1$ with exact coordinate weights ($r\,dr\,d\phi$, $r^2\sin\theta\,dr\,d\theta\,d\phi$), parity, Hermiticity, reciprocity.
   - **Dimensional & Unit Consistency**: Explicit SI or dimensionless scaling; transcendental arguments $\exp(\cdot)$, $\ln(\cdot)$, $\sin(\cdot)$ strictly dimensionless.
   - **Simple Special-Case Checks *(Analytical Limits)***: Exact closed-form reductions (e.g., $\lambda = 0$ free-particle / harmonic-oscillator limit; uniform field $\nabla u = 0 \Rightarrow$ zero flux), checking both pointwise fields and integrals.
   - **Nudge-Input Direction Checks *(Physical Monotonicity)***: Required directional response under small parameter nudges (e.g., higher damping lowers amplitude; higher barrier lowers transmission).
   - **Optional Private Off-AI Holdouts**: Researchers may keep 1–2 unseen test scripts in `.physgate_local/holdout/` (never opened by AI during Stage 4 coding) to prevent test overfitting.
2. **Stage 3b (`🛑 GATE 3b`) — Human-Authored or Line-by-Line Audited Test Lock**:
   - Researcher writes `tests/test_physics.py` directly **or** audits AI's draft line by line; `shasum -a 256 tests/test_physics.py` is recorded in `.physgate_local/test_physics.sha256` and `SPEC.md` **before** solver implementation begins.
3. **Stage 4 — `git worktree` Solver Build**:
   - Decomposes implementation into 2–4 concise slices in `TICKETS.md`, merges isolated `.worktrees/` branches, verifies `shasum -a 256 -c` is untouched, and runs fresh `pytest -v tests/test_physics.py`.

---

## 5. `Task 3`: Decoupled Empirical Breaker, Rollbacks & Stage 7 Closure (Stages 5–7)

### Strict Role Separation in Stage 5 (`$STAGE_DIR` Scratch)
- **Solver-Writers** (`Main AI` and, in Engine `[2]`, external blind models) **only write solvers from `SPEC.md`**—they never design exam inputs and never summarize audit findings.
- **Neutral Blank Examiner-Clerk** (host zero-context Sub-Agent or distinct-family stateless CLI; zero Main AI chat history; wrote none of the solvers) designs mutations & tricky exam inputs, executes all runs, and writes **`AUDIT_REPORT.md` verbatim**.

#### Engine `[1]` (Default): Host Blank Examiner-Clerk (`0` External CLI Setup)
Uses the **host client's native zero-context Sub-Agent** (e.g., Claude Code `Task` sub-agent, Antigravity `invoke_subagent`, Codex isolated sub-session—zero Main AI chat history):
1. **Mutation Alarm Check**: Injects 3–5 realistic physics defects into temp copies of `solver.py` in `$STAGE_DIR/mutants/` and runs `pytest tests/test_physics.py` (`FAILED` = Killed ✅; `PASSED` = Survived ❌, exposing a weak test).
2. **Neutral Tricky Exam**: Authors `exam_tricky_cases.py` (near-zero bounds, $\lambda \to 0$, $10^6:1$ stiff ratios, non-uniform grids, sharp boundary pulses) and checks conservation, positivity, symmetry, and `NaN`/`Inf` freedom.
3. **Verbatim `AUDIT_REPORT.md`**: Written directly by the Blank Examiner-Clerk.

#### Engine `[2]` (Enhanced · `1–N` Rounds): Multi-Family Blind Solve + Neutral Blank Examiner
1. **Phase 5a — Blind Solving Only**: `>= 1` external CLI from a foundation model family distinct from Main AI (e.g., Gemini, Codex, DeepSeek, Qwen, or OpenCode free `opencode/*-free` models; gated by `🛑 GATE 4` SHA-256 sandbox approval if Confidential) receives **only** `SPEC.md` + `tests/test_physics.py` (**never `solver.py`!**) and submits `ref_solver_<i>.py`—writing **zero** exam questions.
2. **Phase 5b — Neutral Head-to-Head Exam & Verbatim Report**: Run on a **separate distinct-family external CLI process** when $\ge 2$ external families are configured (or on the **host client's zero-context Sub-Agent** if only 1 external family is configured), the **Blank Examiner-Clerk** runs the Mutation Alarm Check, independently authors `exam_tricky_cases.py`, executes **Main AI's `solver.py` alongside every `ref_solver_1..K.py` on the exact same standard + tricky exam**, and writes `AUDIT_REPORT.md` verbatim.

### Stage 6, Stage 7 (`🛑 GATE 5`) & Human-Decided Rollback Policy
- **Stage 6 — Ask Human Whether to Re-Audit or Pass Forward**: After Stage 6 fixes pass local `pytest`, AI shows the `git diff` summary and **asks the researcher**: **`[1]` Pass directly to Stage 7 (`🛑 GATE 5`)** (no forced Stage 5 re-run on clear fixes), **`[2]` Roll back to Stage 5 for a fresh re-audit**, or **`[3]` Roll back to `Task 2` / `Task 1`**.
- **Stage 7 (`🛑 GATE 5`) Human Closure**: Presents the **Equation $\leftrightarrow$ `file:line` Map** and **6-Column Library Behavior Table** directly in chat and invites the researcher to run `.physgate_local/holdout/` tests off-AI. If an issue surfaces, AI **asks whether to loop back to Stage 6 or note it under Residual Limitations**; `Task 3` closes **only** when the researcher confirms reading the code and library table.
- **Unified Cross-Task Rollback Rule**: Whenever any stage uncovers an upstream issue in `DESIGN.md`, `tests/test_physics.py`, or `SPEC.md`, AI **presents the measured evidence and asks the researcher whether to roll back or stay in the current stage**.

---

## 6. Domain & Topic Packs (`[4]` — Including `Equation X-Ray` & `Atmosphere`)

Managed by [`04-domain-packs.md`](../skills/physgate/references/04-domain-packs.md) and [`PACK.template.md`](../skills/physgate/templates/PACK.template.md), [`skills/physgate/domain-packs/`](../skills/physgate/domain-packs/README.md) organizes both cross-cutting verification packs and subfield constraint packs by topic:
- **[`general/equation-xray.pack.md`](../skills/physgate/domain-packs/general/equation-xray.pack.md)**: Prompt-blind source audit reconstructing literal discretized equations, dimensional homogeneity, silent approximations, and the 6-column library behavior table into **`EQUATION_CHECK.md`**.
- **[`atmosphere/atmospheric-physics.pack.md`](../skills/physgate/domain-packs/atmosphere/atmospheric-physics.pack.md)**: Atmospheric physics constraints (psychrometric $w$ vs. $q$ & altitude pressure, hydrostatic scale-height & Dines column energetics, 3D vs. $f$-plane Coriolis & $\omega$ sign, radiative slab balance, and log-wind roughness bounds).
- **Custom Local or PR Packs**: Researchers can generate new `<topic>/<slug>.pack.md` packs privately in their OS app-data folder (`~/Library/Application Support/PhysGate/domain-packs/` on macOS, `~/.local/share/physgate/domain-packs/` on Linux, `%APPDATA%\PhysGate\domain-packs\` on Windows) or submit a PR to `skills/physgate/domain-packs/<topic>/` (checked automatically for frontmatter & links by the pure-Python script in [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)).

---

## 7. Confidential Protection Mode Rules

See [`05-confidential-mode.md`](../skills/physgate/references/05-confidential-mode.md): enforces `Public / Sanitized / Private` classification, keeps `Private` files strictly local, requires `🛑 GATE 4` SHA-256 manifest approval before any external CLI call, mounts `$STAGE_DIR` read-only inside rootless Docker/Podman/Apptainer or Linux `bwrap`, and enforces a mandatory `/bin/cat` fail-closed leak probe on deprecated macOS `sandbox-exec`.
