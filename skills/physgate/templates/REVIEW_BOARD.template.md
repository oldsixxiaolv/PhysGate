# REVIEW_BOARD.md — OS-Jailed Cross-Family Adversarial Bug Hunt & Synthesis

> **Scrubbed Staging Rule**: Keep this board gitignored locally. Never place private directory paths or withheld filenames anywhere in this file (store withheld filenames in a separate local-only withheld log that is never staged). Use ONLY closed category tokens (`private-log`, `raw-dataset`, `primary-paper`, `raw-logs`, `solver-code`, `none`) in Section 4.4.

- **Linked Sanitized Contract**: [`./SPEC.md`](./SPEC.md)
- **Pre-Dispatch Approval (`🛑 GATE 4`) Timestamp**: `<YYYY-MM-DD HH:MM:SS — Explicit user approval of named reviewers, jailed Clerk seat, exact file SHA-256 hashes, OS jail posture & exact Audit Scope>`
- **Declared Audit Scope**: `<Full Literature/Data Audit | Limited Contract+Code Audit | Limited Contract+Tests Audit (No Solver Code)>`
- **Review Start Timestamp**: `<YYYY-MM-DD HH:MM:SS>`

> **OS-Jailed Minimal-Disclosure & Anti-Sycophancy Discipline**:
> 1. **OS Read-Jail Required**: `cd`, `-C`, and `--cwd` do not block absolute paths or `..`. Every external reviewer seat AND the Clerk run inside a deny-default OS read-jail (macOS `sandbox-exec`, Linux `bwrap`, or Windows WSL2+`bwrap`/Sandbox/container) allowlisting only a fresh external `$STAGE_DIR` (`mktemp -d`, `cp -L` pure copies, zero symlinks) plus CLI runtime paths. Whenever any private directory or Restricted path exists and an OS jail is unavailable, abort remote dispatch (offline local model with networking off, or stop);
> 2. **Sanitized Core Required or Stop**: Dispatch occurs only after explicit `🛑 GATE 4` approval; sanitized `SPEC.md` and sanitized `PC-XX` tests are required for any completed remote audit—if either cannot be sanitized, stop remote dispatch (never transmit restricted bytes and never mark review complete without them);
> 3. **Adversarial Bug Hunt (Not Proof)**: Main AI never reviews its own work and never hints suspected bugs or expected verdicts. Fatal/Major claims without counterexamples or line-level derivations are tagged `unproven`; uncited clean dimensions are tagged `not examined`;
> 4. **All approved external reviewer seats (`>= 2`) must succeed**, with pairwise distinct underlying foundation model families distinct from Main AI and each other—any failure/collision fails closed immediately (zero roleplay);
> 5. **Stage 5 Completion**: Not complete until Section 4.4 (**Residual Limitations**) is explicitly surfaced to the researcher.

---

## 1. Approved Providers (Reviewers + Jailed Clerk), OS Jail & Preflight Table (Never Pre-Fill PASS!)

| Seat Role | Reviews? | Channel (CLI) & Named Provider | OS Read-Jail Active? | Verified Model ID (with Base Lineage) | Foundation Family | User Approval (`🛑 GATE 4`) | No-Repo Preflight & Echo Evidence | Pairwise Independence Verdict |
| :--- | :---: | :--- | :---: | :--- | :--- | :---: | :--- | :--- |
| **Main AI (Executor)** | ❌ Recused | `<e.g., Claude Code / Anthropic>` | `N/A` | `<Live host model_id>` | `<e.g., anthropic>` | `N/A (Audited)` | `<Host session model ID>` | `Reference Subject` |
| **Reviewer A (Auditor 1)** | ✅ Bug Hunt | `<e.g., Gemini CLI / Google or Local>` | `<Yes: sandbox-exec/bwrap | Local>` | `<Live verified model_id>` | `<e.g., google>` | `<Pending / Approved>` | `<Paste raw echoed model header>` | `<Fill after live check: PASS / FAIL>` |
| **Reviewer B (Auditor 2)** | ✅ Bug Hunt | `<e.g., Codex / OpenAI or Grok / xAI>` | `<Yes: sandbox-exec/bwrap | Local>` | `<Live verified model_id>` | `<e.g., openai or xai>` | `<Pending / Approved>` | `<Paste raw echoed model header>` | `<Fill after live check: PASS / FAIL>` |
| *(Optional Reviewer C...)* | *(Extend if approved)* | `<...>` | `<Yes / Local>` | `<...>` | `<...>` | `<Pending / Approved>` | `<...>` | `<Fill after live check: PASS / FAIL>` |
| **Clerk (Non-Voting Jailed)** | ❌ Collation Only | `<Approved OS-jailed CLI / Local>` | `<Yes: sandbox-exec/bwrap | Local>` | `<Record honestly>` | `<Non-voting>` | `<Pending / Approved>` | `<Clerk fills verified raw_reviewer_*.{md,json} line/byte counts>` | `Non-Voting Jailed Clerk` |

---

## 2. User-Approved Minimal Sanitized Staging Manifest (Path + SHA-256)

Only the following approved, sanitized files were copied (`cp -L`, zero symlinks) into each seat's external OS-jailed `$STAGE_DIR`:

| Staged Relative Path | Category | SHA-256 Content Hash | Approved Seats (`A / B / Clerk`) |
| :--- | :--- | :--- | :---: |
| `<e.g., SPEC.md>` | `<Sanitized Contract>` | `<sha256>` | `<A, B, Clerk>` |
| `<e.g., solver.py>` | `<Solver Code>` | `<sha256>` | `<A, B>` |
| `<e.g., tests/test_physics_constraints.py>` | `<PC-XX Tests>` | `<sha256>` | `<A, B>` |
| `<Optional approved files only>` | `<Optional>` | `<sha256>` | `<Approved seats only>` |

---

## 3. Round-1 Parallel Blind Bug Hunts (Verbatim Raw Records)

> ⚠️ **Read-Only Protected Zone**: Content below must match the archived raw reviewer outputs byte-for-byte with zero truncation, annotations, or rewrites (add `3.3`, `3.4`, ... when 3+ seats are approved).

### 3.1 Reviewer A (`<Channel / Named Provider / Verified Model ID / Family>`) Raw Initial Report (Source: `raw_reviewer_A.md`)

```markdown
<Paste Reviewer A's complete unmodified raw output verbatim here>
```

---

### 3.2 Reviewer B (`<Channel / Named Provider / Verified Model ID / Family>`) Raw Initial Report (Source: `raw_reviewer_B.md`)

```markdown
<Paste Reviewer B's complete unmodified raw output verbatim here>
```

---

## 4. Jailed Clerk's Verbatim Synthesis: Joint Action Items & Residual Limitations

- **Clerk Dual-Source Integrity Receipt (Never Pre-Fill; Filled by Approved Jailed Clerk)**: `<Clerk records exact list of raw_reviewer_*.{md,json} files checked, measured line/byte counts per seat, and byte-level diff check against Section 3 (abort and flag if any mismatch exists)>`

> **Anti-Sycophancy Collation Rule**: Quote each reviewer's original severity grade, exact `file:line`, and verbatim critique with zero dilution. Tag any Fatal/Major lacking a counterexample or line-level derivation as `unproven` (preserve verbatim without promoting to mandatory fix). Tag any clean dimension lacking `file:line` citations as `not examined`.

### 4.1 Mandatory Physics Test Suite Fixes (Anti-Rubber-Stamp, Freshness & Coverage — Verbatim Quotes)
1. `[Original Grade | Source: Reviewer X | Location: <test_file:line>]` "`<Verbatim reviewer critique and required fix>`"

### 4.2 Mandatory Scientific Code, Equation & Numerical Logic Fixes (Verbatim Quotes)
- **Fatal**:
  1. `[Source: Reviewer X | Location: <file:line>]` "`<Verbatim critique + reproducible counterexample/derivation>`"
- **Major**:
  1. `[Source: Reviewer X | Location: <file:line>]` "`<Verbatim critique + reproducible counterexample/derivation>`"
- **Minor**:
  1. `[Source: Reviewer X | Location: <file:line>]` "`<Verbatim critique>`"
- **Unproven Claims / Not-Examined Dimensions (Preserved Verbatim, Non-Mandatory)**:
  1. `[unproven / not examined | Source: Reviewer X]` "`<Verbatim quote>`"

### 4.3 Disagreements Between Reviewers (Verbatim Side-by-Side)

| Disagreement Topic | Reviewer A Verbatim Position | Reviewer B Verbatim Position | Relevant Contract Clause for Human Ruling |
| :--- | :--- | :--- | :--- |
| `<Topic 1 (write None if no disagreements)>` | "`<Verbatim quote from Reviewer A>`" | "`<Verbatim quote from Reviewer B>`" | `<Objective reference to equation / SPEC clause>` |

### 4.4 Residual Limitations & Unverified Scope (Mandatory Before Stage 5 Completes)

> **Honesty Rule**: Closing summaries may state **ONLY** the exact scope label approved at `GATE 4`—never label a Limited Audit as "Full Literature/Data Physics Audit Passed", and never include `"Code"` in the label when solver code is withheld. Stage 5 is not complete until every residual limitation below is explicitly surfaced to the researcher.

- **Declared Audit Scope**: `<Full Literature/Data Audit | Limited Contract+Code Audit | Limited Contract+Tests Audit (No Solver Code)>`
- **Withheld Material Tokens** *(closed enum ONLY — `private-log`, `raw-dataset`, `primary-paper`, `raw-logs`, `solver-code`, `none`; zero filenames!)*: `<e.g., private-log, raw-dataset, raw-logs>`
- **Verification Boundaries Remaining Human-Checked**: `<Explicitly state what external reviewers could NOT verify directly vs. what WAS verified inside the OS-jailed staging directory>`

---

## 5. Stage 6 / Stage 7 Hash-Gated OS-Jailed Re-Audit Log

> *Any byte change to an approved file, newly added file, or provider/scope change re-triggers `🛑 GATE 4` with updated SHA-256 hashes (including diff hash) before dispatch. Copy fresh `cp -L` copies of every approved file into a clean OS-jailed `$STAGE_DIR` (attaching sanitized `git diff <prev>..<head> -- <approved paths>` ONLY if none of those paths ever contained restricted bytes), and instruct reviewers to re-read every approved file in staging to trace cross-file impacts. Append each reviewer's verbatim verdict below.*
