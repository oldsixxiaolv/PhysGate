# 02 — Physics Constraint Anchoring, Contract Freeze, Slicing & Worktree Isolation (Stage 3 & Stage 4)

This reference defines the execution protocol for **Stage 3 (Co-Creating Physics Constraints & Freezing the Sanitized Contract)** and **Stage 4 (`TICKETS.md` Vertical Slicing, Git Worktree Isolation & Physics Self-Verification)**.

---

## 1. Stage 3a: Human-in-the-Loop First-Principles Physics Anchoring

After the user approves the Stage 2 initial research design, Main AI **must not write production code yet**. First, distill candidate **first-principles physical constraints (Test Anchors)** grounded in the approved design for the user to review and extend.

### Five Dimensions of Physics Constraints
1. **Dimensional Homogeneity & Unit Consistency**: Every term in every equation is dimensionally consistent; constants and unit conversions are unambiguous; outputs lie in physically realistic orders of magnitude.
2. **Conservation Laws & Budget Closure**: Residuals for mass, energy, momentum, moisture/species moles, or probability normalization over a closed system/domain stay below a specified numerical tolerance $\epsilon$.
3. **Physical Bounds, Positivity & Sentinel Discipline**: Hard physical invariants such as absolute temperature $T > 0\ \text{K}$, pressure $p > 0$, concentration/mixing ratio/optical depth $\ge 0$, and non-negative variance/spectral energy density (never use `0.0` as a sentinel for undefined pressure or absolute temperature; return `None`/`NaN` or raise an explicit exception).
4. **Analytical Limits, Published Benchmarks & Independent Formulations**:
   - When a coupling term vanishes or a canonical stratification is supplied, the numerical solver must converge to the exact analytical limit (assert both pointwise profile error and integrated diagnostics to prevent vacuous all-zero passes).
   - When validating against published literature tables or an independent differential formulation, explicitly document the **benchmark independence tier** in `SPEC.md` (e.g., independent published experimental/tabulated benchmark vs. independent ODE solver sharing the same empirical equation of state) together with the a priori theoretical error bound.
5. **Physical Monotonicity & Perturbation Sign**: Applying controlled physical perturbations (e.g., moistening, warming, doubling damping) must change outputs with the physically required sign and order of magnitude.

### Presentation & Consultation Format (`🛑 GATE 3a`)
- List every candidate constraint item by item (**Constraint ID `PC-01`..., physical meaning in Technical + Plain-Language registers, proposed a priori automated numerical criterion and tolerance**).
- Ask the user explicitly: **"Above are the candidate first-principles physics constraints and a priori tolerances derived from our research design. Please review: which ones should be adjusted or removed, and based on your domain expertise, what additional physical laws, boundary criteria, or literature benchmarks should we include?"**
- Explicitly commit that every finalized constraint will be implemented as an **executable, non-circular automated test** with real passing output verified locally.
- **Stop immediately and wait for the user's reply.**

---

## 2. Stage 3b & 3c: Final Design Sign-Off & Immediate Sanitized Contract Freeze

### Stage 3b: Present Final Research Design + Physics Constraints Table (`🛑 GATE 3b`)
After receiving the user's constraint feedback (opening another dual-register questioning round per `01` if any new threshold or definition is ambiguous), present the unified package:
1. **Final Research Design** (**Technical**, **Concise Plain-Language**, and **Rejected Alternatives**);
2. **Final Executable Physics Constraints Table** (each row containing unique ID `PC-XX`, exact mathematical expression, test case construction, a priori pass tolerance, and benchmark independence tier);
3. **Data Sensitivity Classification** (confirming which references/datasets are `Public / Sanitized` vs. `Restricted — Local-Only, Off-Provider`).

Request final sign-off explicitly: **"Please confirm whether this Final Research Design + Physics Constraints Table is formally approved. Once you confirm, I will freeze the sanitized `SPEC.md` on disk, seal the private local decision log in `.physgate_local/QA_RAW.md` (kept out of Git and off external providers), and proceed to ticket slicing."**
- **Stop immediately and wait for explicit user sign-off.**

### Stage 3c: Freeze Sanitized `SPEC.md` & Seal Private Local Log Immediately Upon Sign-Off
In the very same turn that the user grants sign-off, **write/seal both files on disk and echo their paths to the user**:
1. **`SPEC.md` (Sanitized Frozen Task Contract)**: `Read` [`../templates/SPEC.template.md`](../templates/SPEC.template.md) and write the task scope, literature/data anchors (marking disclosure restrictions explicitly), all approved assumptions (`A-01..N`), dual-register final research design, rejected alternatives, and every `PC-XX` constraint into `<project_root>/SPEC.md`. Make `SPEC.md` **self-contained and sanitized** (no raw personal chat dumps, credentials, or confidential data payloads) so external auditors can review the scientific contract without needing access to `.physgate_local/QA_RAW.md`. Without explicit human authorization in Stage 7, never alter the scope or loosen any a priori tolerance after seeing runtime numbers.
2. **`.physgate_local/QA_RAW.md` (Sealed Private Local Log — Out of Git, Off-Provider by Default)**: Verify the local log reflects every turn from `Round 0` onward (verbatim or redacted per user choice), append the Stage 3b sign-off ruling, and append `--- [SEALED LOCAL PRE-IMPLEMENTATION LOG AT STAGE 3c] ---`. Do **not** stage or commit `.physgate_local/QA_RAW.md` to Git by default.

---

## 3. Stage 4a: Lightweight Vertical Slicing (`TICKETS.md`)

Following Matt Pocock's `/to-tickets` **Tracer-Bullet Vertical Slicing** and explicit dependency graph (`Blocked by`), `Read` [`../templates/TICKETS.template.md`](../templates/TICKETS.template.md) and create `<project_root>/TICKETS.md` from `SPEC.md`:

1. **Strictly 2–4 Slices**: Keep scientific micro-tasks to **2–4 dependency-ordered vertical slices**—never fragment a small scientific workflow into 8+ trivial tickets.
2. **End-to-End Independently Verifiable**: Each slice delivers an executable, testable vertical capability; explicitly declare runtime dependencies (`requirements.txt` or `pyproject.toml`) in the first slice so any clean environment can reproduce results. Include synthetic/public test fixtures for `PC-XX` verification so tests run cleanly without disclosing restricted real datasets.
3. **Explicit Blocking Edges (`Blocked by`)**: Mark which slices have `None` prerequisites (eligible for parallel execution) and which must wait for upstream slices to merge.

---

## 4. Stage 4b: Git Baseline Commit & `git worktree` Isolation Protocol

Whether the workspace is brand-new or an existing Git repository, **commit ONLY the sanitized contract baseline (`SPEC.md` and `TICKETS.md`) on a new integration branch before creating worktrees**, keeping private transcripts, raw logs, and restricted datasets strictly out of Git:

### Step 1: Repository Hygiene, Git Identity & `.gitignore` Safety Preflight
1. **Initialize Git if Needed**: If `git rev-parse --is-inside-work-tree` fails, run `git init -b main` at `<project_root>`.
2. **Dirty Worktree Protection**: On an existing repo, run `git status --porcelain` first. If unrelated uncommitted user edits exist, **never run `git add -A` and never reset/overwrite user work**—ask the user how to proceed (e.g., user commits/`git stash`, or confirm staging only `SPEC.md` and `TICKETS.md`).
3. **Git Commit Identity Check**: Verify `git config user.name` and `git config user.email` are non-empty; if unset, abort and ask the user to configure Git identity—never forge an identity or skip the baseline commit.
4. **Ignore Private Local Evidence & Ephemeral Directories Safely**:
   - Ensure `__pycache__/`, `.pytest_cache/`, `.venv/`, `.worktrees/`, `.physgate_local/`, and `.physgate_reviews/` are ignored so private transcripts, raw logs, and reviewer outputs are never accidentally committed:
     - If no `.gitignore` exists, create one with those entries and stage it in Step 2.
     - If `.gitignore` exists and is clean (`git diff --quiet -- .gitignore && git diff --cached --quiet -- .gitignore`), append missing entries and stage it in Step 2.
     - If `.gitignore` already has uncommitted user edits, **do not touch or `git add .gitignore`**; write `.worktrees/`, `.physgate_local/`, and `.physgate_reviews/` to `.git/info/exclude` instead.

### Step 2: Create Integration Branch & Commit Sanitized Baseline (Never Commit Private Transcripts by Default)
Check whether `physgate/<task-slug>` already exists (`git show-ref --verify --quiet refs/heads/physgate/<task-slug>`): if so, ask the user or choose a versioned suffix (e.g., `physgate/<task-slug>-v2`)—**never run `git checkout -B` to silently clobber an existing branch**. Then branch cleanly, stage **only `SPEC.md` and `TICKETS.md`** (plus `.gitignore` only if newly created or safely updated above; **never stage `.physgate_local/QA_RAW.md`** unless the user explicitly asks to commit a sanitized/redacted copy), and verify `HEAD`:
```bash
git switch -c physgate/<task-slug>
git add SPEC.md TICKETS.md
# Only if Step 1.4 created or safely updated a clean .gitignore: git add .gitignore
git commit -m "chore(physgate): freeze sanitized SPEC.md and TICKETS.md baseline"
git rev-parse --verify HEAD
```

### Step 3: Mandatory Per-Slice `git worktree` Isolation & Local Untracked Inputs
- **Every slice must be implemented in its own dedicated branch and `git worktree`** (whether parallel Ready Frontier slices or sequential slices, strictly one worktree per ticket for clean isolation and rollback):
  ```bash
  git worktree add -b physgate/t1-<slug> .worktrees/t1-<slug> physgate/<task-slug>
  ```
- **Local Untracked / Restricted Data & Sub-Agent Provider Disclosure**: Because `git worktree` only checks out committed tracked files, local untracked datasets (`data/`) or reference PDFs (`refs/*.pdf`) remain outside the worktree. **Before passing any local paper or dataset path to an implementation sub-agent, explicitly identify which model/provider executes that sub-agent and obtain the user's consent** (since a sub-agent reading a local file can transmit its contents to that provider prior to Stage 5). If a file is restricted, do **not** pass its path to any unapproved provider—supply only sanitized equations/schema via `SPEC.md` and synthetic test fixtures, never commit confidential data into Git, and require each slice sub-agent to write code and tests **only inside its assigned worktree** and commit to its slice branch.
- Merge completed slice branches back into `physgate/<task-slug>` in `TICKETS.md` dependency order, resolve any conflicts cleanly, and remove temporary worktrees (`git worktree remove .worktrees/t1-<slug>`).

---

## 5. Stage 4c: Non-Circular Physics Constraint Tests & Local Empirical Self-Check

1. **Codify Every `PC-XX`**: Every single `PC-XX` constraint frozen in `SPEC.md` must be implemented in an automated test script (e.g., `tests/test_physics_constraints.py`, returning a non-zero exit code on failure). Prefer synthetic, analytical, or public benchmark fixtures for automated tests so the test suite can be reviewed safely without exposing restricted datasets.
2. **Anti-Rubber-Stamp Discipline**: Assertion tolerances must strictly match `SPEC.md`'s a priori values. Reference truths must come from independent analytical limits, conservation identities, physical inequalities, published benchmarks, or independent differential solvers—**never compare the solver against its own output**. Any test pass counts or error metrics rendered on diagnostic plots must be **computed dynamically from live test/solver execution**, never hardcoded `"PASS"` string literals.
3. **Run First Pass & Store Complete Logs Locally**: Execute the solver and test suite (`python -m pytest -v`) inside the declared runtime environment (e.g., Python `>= 3.10` `conda`/`venv`/`uv`), saving full raw terminal logs locally under `.physgate_local/logs/physics_test_stage4.log` (gitignored, off-provider by default), and generate a concise **sanitized test summary** (test names, pass/fail status, measured `PC-XX` metrics, with local user paths/secrets scrubbed). Only after all tests empirically `PASS` may you `Read` [`../references/03-independent-review.md`](../references/03-independent-review.md) to enter **Stage 5 (starting with `🛑 GATE 4` Pre-Dispatch Approval)**.
