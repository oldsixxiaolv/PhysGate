# 01 — Dual-Register Socratic Questioning, Disclosure Triage & Private Local Logging (Stage 1 & Stage 2)

This reference defines the exact execution protocol for **Stage 1 (Disclosure Triage & Dual-Register Socratic Alignment)**, **Stage 2 (Dual-Register Initial Research Design Review)**, and **private local evidence logging under `.physgate_local/`**.

> **Language Adaptation**: Conduct the conversation and write the dual-register questions in the **user's language**, while keeping all structural rules, gate tags, and artifact filenames (`SPEC.md`, `TICKETS.md`, `REVIEW_BOARD.md`, `.physgate_local/QA_RAW.md`, `.physgate_local/withheld.md`, `.physgate_local/holdout/`) intact.

---

## 1. Stage 1 Core Principles: Put the Researcher Back in the Driver's Seat

Inspired by Matt Pocock's `/grill-me` (decision-tree frontier exploration), adapted fundamentally for **rigorous scientific computing**:

1. **No Recommended Answers, No Multiple-Choice, No Inline Binary Menus**:
   - Never provide a "Recommended answer" that lets the user rubber-stamp "yes/agreed", never present A/B/C menus, and **never embed `(a) ... or (b) ...` preset binary choices inside the question stem to nudge the user**.
   - **Correct practice**: Pose direct, focused, open-ended scientific/engineering questions (asking the user to specify a physical definition, approximation, boundary rule, or discretization convention, while objectively explaining which physical terms or truncation accuracy that choice affects), and ask the user to answer **item by item in their own words**.
2. **Classify Disclosure BEFORE Opening Files; AI Reads Approved Facts, Humans Make Decisions**:
   - **Never open workspace PDFs, datasets, or logs before the user classifies their disclosure class** (on a cloud-hosted Main AI, reading a workspace file already uploads its bytes to the host model provider!).
   - Until the user marks a workspace file as `Public` or `Sanitized` (or explicitly approves Main AI's host provider to read it), work **only** from text, equations, or schema the user pasted directly into the chat.
   - Once the user clears a reference/dataset for reading, read its objective facts thoroughly yourself—never quiz the user on surface facts printed in cleared papers. Any scientific judgment (scope boundaries, equation variants, approximations, boundary/initial conditions, unit conventions, resolution matching, missing-data rules) must be put to the user for decision.
3. **Frontier Rounds & Convergence**:
   - Each round asks only independent open questions whose prerequisites are already clear (typically 2–5 questions per round, numbered `Q1`, `Q2`, ...); downstream questions that depend on this round's answers wait for the next round.
   - **Anti-Interrogation Rule**: Only ask about unresolved branches that genuinely change the equations, numerical implementation, disclosure boundaries, or acceptance criteria—never nitpick trivial variable names. A well-scoped micro-task normally converges in **1–3 rounds**. If more than 4 rounds are still unconverged, the initial scope is too broad; help the user carve out the smallest self-contained sub-task first.

---

## 2. Mandatory Question Output Format: Dual Registers (Technical + Plain-Language)

Every single question presented to the user must include both blocks below, with zero omissions:

```markdown
### Q<number>: <Short Question Title>

- **Technical**: Use exact domain terminology, physical symbols, governing equation terms, or numerical discretization concepts to pinpoint the undecided physical/numerical boundary (cite exact paper page, equation number, or table when applicable).
- **Plain-Language**: Restate the exact same question using intuitive physical imagery and concise everyday wording—making "what rule we are deciding and what physical effect it controls" immediately clear for rapid intuition checks.
```

> **Format Self-Check**: (1) Zero recommended answers; (2) objectively describing physical impact (allowed) != listing `(a)/(b)` preset option menus to pick from (forbidden); (3) end each round by asking the user to reply item by item by question number.

---

## 3. Disclosure Triage, Conflict Detection & Hidden-Assumption Probing

### Trigger A: Mandatory Round-1 Disclosure & Host-Provider Boundary Check (Before Any File Read)
In **Stage 1 Round 1**, before calling `Read` on any workspace paper PDF, dataset, or log, explicitly ask the researcher:
1. **Disclosure Classification per File**: Which workspace papers, datasets, scripts, or logs are **`Public`**, **`Sanitized`**, or **`Restricted`**? Clarify honestly that **Main AI's own host provider already sees the active chat** ("off-provider" means never sent to *other* providers; if a file is restricted even from Main AI's cloud host, Main AI must **not** open it—work from researcher-supplied sanitized equations/excerpts or switch to a local model).
2. **Local Decision Log Mode**: Whether to maintain a **private local verbatim log** (`.physgate_local/QA_RAW.md`) or a **redacted local decision log** (recording only numbered questions and sanitized scientific rulings, omitting raw chat prose and local paths).
   - Note: If the researcher later chooses to export an optional redacted summary (`QA_REVIEW.md`), it **never replaces** `.physgate_local/QA_RAW.md` and **never overrides `SPEC.md`** as the governing review authority.

### Trigger B: Potential Conflict with Reference Literature (After Cleared Sources Are Read)
Cross-check every user reply against cleared literature, dimensional analysis, and observed input properties. Open another questioning round whenever you spot:
- **Validity-Regime Conflict**: Cited equations assume a specific validity domain (dimensionless regime, dilute/dense limit, isotropy, hydrostatic balance, liquid-only) that the task may violate.
- **Unit & Dimensional Conflict**: Input units clash with empirical formula coefficients ($^\circ\text{C}$ vs. $\text{K}$, $\text{hPa}$ vs. $\text{Pa}$, $\text{g kg}^{-1}$ vs. $\text{kg kg}^{-1}$, flux sign conventions).
- **Physical Boundary Conflict**: Integration limits, clipping thresholds, or boundary conditions could cause singularities, division by zero, complex roots, or conservation violations.

**How to Probe Conflicts (Open Ruling, No Binary Menu)**: Objectively state how `[quote user's exact words]` conflicts mathematically or physically with `[paper, Eq./page]`'s `[premise/units/validity domain]`, explain the concrete physical consequences of each, and ask in **Technical + Plain-Language** format for the exact convention to adopt.

### Trigger C: Unspecified Hidden Assumptions
Actively probe these high-frequency "silent assumptions" whenever relevant and undecided:
- **Temporal Evolution**: Steady-state ($\partial/\partial t = 0$) or transient evolution? Relationship between time step and physical relaxation timescale?
- **Mechanical / Thermodynamic Approximations**: Hydrostatic vs. non-hydrostatic? Adiabatic vs. diabatic (pseudoadiabatic vs. reversible)? Linearized perturbation vs. full nonlinear terms? Ideal gas / incompressible / Boussinesq approximation?
- **Spatiotemporal Resolution & Discretization**: Temporal cadence, horizontal/vertical grid spacings, sub-grid interface interpolation (e.g., buoyancy zero-crossings, phase boundaries), quadrature/differentiation stencils?
- **Missing Values, Singularities & Extreme Regimes**: How should NaNs, supersaturation noise, no-solution regimes, or multi-layer inversions be clamped, segmented, or signaled?

**Stage 1 Completion Criteria (`🛑 GATE 1`)**: Advance to Stage 2 only when every branch of the design tree is resolved and every disclosure boundary, literature conflict, and hidden assumption has an explicit user decision. **Stop immediately after every round of questions and wait for the user's reply.**

---

## 4. Stage 2: Dual-Register Initial Research Design & Rejected Alternatives Review

Once Main AI fully understands the user's intent with zero unresolved hidden assumptions, present the **Initial Research Design** for human review. The output must strictly contain all three sections below:

```markdown
## Initial Research Design Draft

### 1. Technical Research Design
(Rigorous domain specification covering: input variables & units -> core governing equations / cited formula numbers -> coordinate/unit standardization & preprocessing -> numerical discretization & solver steps -> boundary & edge-case handling -> target output quantities & diagnostics.)

### 2. Concise Plain-Language Research Design
(Crisp, intuition-first summary stripping away heavy notation: "what inputs go in -> what core physical steps we compute -> what outputs come out", so the researcher can verify the backbone logic at a glance.)

### 3. Rejected Alternatives & Rationale
- **Alternative 1**: <brief description of another common algorithm/approximation/library route> — **Why rejected**: <one-sentence explanation tied to the user's approved premises, accuracy needs, or transparency requirements>.
- **Alternative 2** (if applicable): ...
```

**Stage 2 Hard Gate (`🛑 GATE 2`)**:
- After presenting the draft, explicitly ask: **"Does this research design accurately reflect your intent? What needs to be adjusted, added, or overturned?"**
- **Stop immediately and wait for the user's reply.** If the user requests changes, revise accordingly (and open another dual-register questioning round if new ambiguities arise) and re-present until the user explicitly approves. Only after explicit approval may you `Read` `./references/02-constraints-spec-tickets.md` to enter Stage 3.

---

## 5. Stage-1 Ignore Hygiene & Private Local Evidence Logging (Out of Git & Off-Provider by Default)

To prevent accidental commits by `git add -A`, `git commit -a`, or IDE auto-staging **between Stage 1 and Stage 4**, ignore rules MUST be installed in **Stage 1 before the very first log write**:

1. **Install Ignore Protection BEFORE Writing Round 0**:
   - If the workspace is inside a Git repository (`git rev-parse --is-inside-work-tree`), immediately ensure `.physgate_local/`, `.physgate_reviews/`, `.worktrees/`, and `REVIEW_BOARD.md` are ignored **before** creating `.physgate_local/QA_RAW.md`:
     - If `.gitignore` is absent or clean (`git diff --quiet -- .gitignore && git diff --cached --quiet -- .gitignore`), append missing entries to `.gitignore`;
     - If `.gitignore` already has uncommitted user edits, do **not** touch `.gitignore`—append those entries to `.git/info/exclude` instead.
   - As soon as the researcher identifies any `Restricted` paths in Round 1 (e.g., restricted `data/` or `refs/`), immediately record their filenames ONLY in `.physgate_local/withheld.md` (never in `SPEC.md` or staged boards!) and add those paths to `.gitignore` or `.git/info/exclude` (never touching a dirty `.gitignore`) so they can never be staged accidentally.
2. **Private Local Append-Only Discipline**:
   - Write `.physgate_local/QA_RAW.md` immediately on each turn from `Round 0` onward (verbatim or redacted decision log per user choice) rather than reconstructing decisions from memory at Stage 3c. Never silently alter prior approved scientific rulings.
3. **Stage 3c Sealing & Path Echo**:
   - Upon explicit user sign-off at Stage 3b, append the final approval decision to `.physgate_local/QA_RAW.md`, add `--- [SEALED LOCAL PRE-IMPLEMENTATION LOG AT STAGE 3c] ---`, write the self-contained sanitized `SPEC.md` (containing only `Public`/`Sanitized` rows), and echo both file paths to the user (confirming `.physgate_local/` is gitignored and off-provider).
4. **Stage 6–7 Amendments**:
   - Any new Q&A or supplementary instructions during Stage 6 human review or Stage 7 remediation are likewise appended locally under `## Stage 6–7 Local Amendments` in `.physgate_local/QA_RAW.md` (out of Git and off-provider by default), while sanitized scientific requirements are recorded in `SPEC.md` Section 6.
