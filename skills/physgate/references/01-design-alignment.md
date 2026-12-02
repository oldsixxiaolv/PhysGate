# 01 — Task 1: Socratic Alignment & Research Design (Stages 1–2)

**Goal**: Help the researcher uncover modeling ambiguities, literature conflicts, and implicit approximations—letting **the human decide every physical convention**—and save a clean, reusable **`DESIGN.md`** on disk. **Write zero solver or test code in Task 1.**

> **Language, Domain-Neutral & Dual-UX Rule**: Conduct the conversation in the **user's language**. Derive every question strictly from the user's specific branch of physics/science. In Stage 1 Socratic Q&A, always present open-ended plain-text Markdown questions (works identically in CLI and Desktop GUI; never force physics questions into multiple-choice menus).

---

## 1. Local Ignore Hygiene & Optional Domain Pack Check

1. If inside a Git repository (`git rev-parse --is-inside-work-tree`), ensure `.physgate_local/`, `.physgate_reviews/`, and `.worktrees/` are ignored before writing `.physgate_local/QA_RAW.md` (append to `.gitignore` if absent/clean; otherwise append to `.git/info/exclude`). *(If Confidential Mode `[2]` was chosen in Step 0, enforce [`./05-confidential-mode.md`](./05-confidential-mode.md) before reading workspace files.)*
2. **Optional Domain Physics Pack Discovery**: Check whether any `.pack.md` exists under `${PHYSGATE_PACKS_DIR}` (defaulting to `~/Library/Application Support/PhysGate/domain-packs` on macOS, `${XDG_DATA_HOME:-~/.local/share}/physgate/domain-packs` on Linux, `%APPDATA%\PhysGate\domain-packs` on Windows), `<project_root>/.physgate_local/domain_packs/`, or [`../domain-packs/`](../domain-packs/README.md) matching the user's research subfield. If a match exists, briefly mention its name and incorporate its *Must-Ask Socratic Questions* into Stage 1.

---

## 2. Stage 1: Dual-Register Open Questioning (`🛑 GATE 1`)

1. **AI Surfaces Candidates, Human Makes the Final Call**:
   - Actively surface subtle modeling ambiguities, conflicting conventions in cited papers, and regime boundaries—explaining the **physical meaning and consequence** of each possibility objectively.
   - **Never decide on the researcher's behalf and never nudge with a "Recommended default"**.
2. **Mandatory Dual-Register Format (`Technical` + `Plain-Language`)**:
   ```markdown
   ### Q<number>: <Short Question Title>

   - **Technical**: Pinpoint the undecided physical convention, equation variant, coordinate metric/Jacobian, or boundary regime in exact domain notation (citing paper equation/page when applicable).
   - **Plain-Language**: Restate the same decision in intuitive physical terms—what physical mechanism it represents and how different choices change the behavior.
   ```
3. **What to Probe (Converge in 1–3 Rounds, 2–5 Questions per Round)**:
   - **Literature & Unit Consistency**: Input units vs. formula constants (SI vs. CGS/natural/atomic units, radians vs. degrees, Fourier/phase/sign conventions) and regime validity.
   - **Governing Closure & Approximations**: Steady-state vs. transient evolution, linearized perturbation vs. full nonlinear dynamics, isolated/conservative vs. open/dissipative system.
   - **Geometry, Boundaries & Singularities**: Curvilinear coordinate Jacobians (e.g., cylindrical $r$, spherical $r^2\sin\theta$), boundary conditions (Dirichlet/Neumann/periodic/open), discretization grid, and undefined/singularity behavior (`None`/`NaN` or exceptions—never `0.0` as a fake sentinel).
4. **Stop & Log**: Append each round and user reply to `.physgate_local/QA_RAW.md`. **Stop immediately after each round (`🛑 GATE 1`)** until all branches are resolved by the user.

---

## 3. Stage 2: Approve & Save `DESIGN.md` (`🛑 GATE 2`)

1. Present the draft **Research Design** in chat containing:
   - **Technical Specification** (inputs & units $\to$ governing equations $\to$ approximations & coordinate conventions $\to$ numerical discretization outline $\to$ target outputs);
   - **Plain-Language Summary** (intuitive physical flow from inputs to outputs);
   - **Rejected Alternatives & Rationale** (why competing approximations or numerical shortcuts were ruled out).
2. **Stop at `🛑 GATE 2`** and ask the researcher to approve or revise.
3. **Write Deliverable Upon Approval**: Read [`../templates/DESIGN.template.md`](../templates/DESIGN.template.md), write `<project_root>/DESIGN.md` (sanitized per `05` if in Confidential Mode), and echo its path so the researcher can inspect, keep, or feed `DESIGN.md` directly into **`Task 2`**.
