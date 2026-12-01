# REVIEW_BOARD.md — Process-Isolated, User-Approved Blind Review Board & Joint Action Items

- **Linked Sanitized Contract**: [`./SPEC.md`](./SPEC.md)
- **Private Local Log (Gitignored, Off-Provider by Default)**: `.physgate_local/QA_RAW.md` *(excluded from external staging directories unless explicitly sanitized and hashed below)*
- **Pre-Dispatch Approval (`🛑 GATE 4`) Timestamp**: `<YYYY-MM-DD HH:MM:SS — Explicit user approval of named reviewers, Clerk seat, exact file hashes & Audit Scope>`
- **Declared Audit Scope**: `<Full Literature/Data Audit (primary papers + raw data approved) | Limited Contract+Code Audit (explicitly accepted at GATE 4)>`
- **Review Start Timestamp**: `<YYYY-MM-DD HH:MM:SS>`

> **Process-Isolated Minimal-Disclosure & Anti-Fabrication Discipline**:
> 1. **Read-Only != Private**: Every external CLI transmits files it reads to its provider. Dispatch occurs **only** after explicit `🛑 GATE 4` approval of exact named providers (including the Clerk), exact per-seat sanitized files + SHA-256 hashes, and Audit Scope; **confidentiality refusal always overrides completeness and baseline core lists**;
> 2. **Process-Enforced Isolation**: Every reviewer seat (and CLI Clerk, if any) runs inside a fresh **isolated staging directory** containing pure copies (never symlinks) of only its approved files—never `<project_root>`. Provider-bound prompts never name excluded local paths;
> 3. **Main AI (Executor) must never review its own work** or inject summaries, self-praise, or leading questions;
> 4. **All approved external reviewer seats (`>= 2`) must succeed**, with **pairwise distinct underlying foundation model families** distinct from Main AI and each other; any disconnect, timeout, or family collision fails closed immediately—zero roleplay;
> 5. Section 4 (**Joint Action Items & Residual Limitations**) is produced by the `GATE 4`-approved non-voting **Clerk** after verifying byte-for-byte parity with `.physgate_reviews/raw_reviewer_*.md`. Stage 5 is **not complete** until Section 4.4 (**Residual Limitations**) is surfaced to the researcher.

---

## 1. Approved Providers (Reviewers + Clerk), Independence & Preflight Table (Never Pre-Fill PASS!)

| Seat Role | Reviews? | Channel (CLI) & Named Provider | Verified Underlying Model ID (with Base Lineage) | Foundation Model Family | User Approval (`🛑 GATE 4`) | No-Repo Preflight & Echo Evidence (`model:` / `modelUsage`) | Pairwise Independence Verdict |
| :--- | :---: | :--- | :--- | :--- | :---: | :--- | :--- |
| **Main AI (Executor)** | ❌ Recused | `<e.g., Claude Code / Anthropic>` | `<Live host model_id>` | `<e.g., anthropic>` | `N/A (Audited)` | `<Live host session model identifier>` | `Reference Subject` |
| **Reviewer A (Auditor 1)** | ✅ Blind Audit | `<e.g., Gemini CLI / Google or Local>` | `<Live verified model_id>` | `<e.g., google>` | `<Pending / Approved at GATE 4>` | `<Paste raw echoed model header>` | `<Fill after live check: PASS / FAIL>` |
| **Reviewer B (Auditor 2)** | ✅ Blind Audit | `<e.g., Codex CLI / OpenAI or Grok / xAI>` | `<Live verified model_id>` | `<e.g., openai or xai>` | `<Pending / Approved at GATE 4>` | `<Paste raw echoed model header>` | `<Fill after live check: PASS / FAIL>` |
| *(Optional Reviewer C...)* | *(Extend if approved)* | `<...>` | `<...>` | `<...>` | `<Pending / Approved at GATE 4>` | `<...>` | `<Fill after live check: PASS / FAIL>` |
| **Clerk (Non-Voting)** | ❌ Collation Only | `<Isolated fresh sub-agent or approved isolated CLI>` | `<Record honestly>` | `<Non-voting>` | `<Pending / Approved at GATE 4>` | `<Clerk records verified raw_reviewer_*.{md,json} line/byte counts>` | `Non-Voting Clerk` |

---

## 2. User-Approved Minimal Sanitized Staging Manifest (Path + SHA-256)

### 2.1 Approved Staged Files (Copied into Per-Seat Isolated Directories Only)

| File Path (Staged Relative Path) | Category | SHA-256 Content Hash | Approved Seats (`A / B / Clerk`) |
| :--- | :--- | :--- | :---: |
| `<e.g., SPEC.md>` | `<Sanitized Contract>` | `<sha256>` | `<A, B, Clerk>` |
| `<e.g., solver.py>` | `<Solver Code>` | `<sha256>` | `<A, B>` |
| `<e.g., tests/test_physics_constraints.py>` | `<PC-XX Tests>` | `<sha256>` | `<A, B>` |
| `<Optional approved files, e.g., TICKETS.md or synthetic fixtures>` | `<Optional>` | `<sha256>` | `<Approved seats only>` |

### 2.2 Withheld Local-Only Categories (Human Record Only — Never Named in Provider Prompts)
- **Private Local Q&A / Decision Log**: withheld by default (`Off-Provider`, gitignored)
- **Restricted / Proprietary Datasets & Unpublished Papers**: `<category summary or "None">`
- **Complete Raw Execution Logs**: withheld by default (`Off-Provider`, gitignored)

---

## 3. Round-1 Parallel Blind Audits (Verbatim Raw Records)

> ⚠️ **Read-Only Protected Zone**: Content below must match `.physgate_reviews/raw_reviewer_*.md` byte-for-byte with zero truncation, annotations, or rewrites (add `3.3`, `3.4`, ... when 3+ seats are approved).

### 3.1 Reviewer A (`<Channel / Named Provider / Verified Model ID / Family>`) Raw Initial Audit (Source: `raw_reviewer_A.md`)

```markdown
<Paste Reviewer A's complete unmodified raw output verbatim here>
```

---

### 3.2 Reviewer B (`<Channel / Named Provider / Verified Model ID / Family>`) Raw Initial Audit (Source: `raw_reviewer_B.md`)

```markdown
<Paste Reviewer B's complete unmodified raw output verbatim here>
```

---

## 4. Independent Clerk's Verbatim Synthesis: Joint Action Items & Residual Limitations

- **Clerk Dual-Source Integrity Receipt (Never Pre-Fill; Filled by Approved Clerk)**: `<Clerk records exact list of .physgate_reviews/raw_reviewer_*.{md,json} files checked, measured line/byte counts per seat, and byte-level diff check against Section 3 (abort and flag if any mismatch exists)>`

> **Collation Rule**: Every item below must quote the reviewer's original severity grade, exact `file:line`, and verbatim critique—zero watering-down and zero dropping of single-reviewer findings.

### 4.1 Mandatory Physics Test Suite Fixes (Anti-Rubber-Stamp, Freshness & Coverage Gaps — Verbatim Quotes)
1. `[Original Grade | Source: Reviewer X | Location: <test_file:line>]` "`<Verbatim reviewer critique and required fix>`"

### 4.2 Mandatory Scientific Code, Equation & Numerical Logic Fixes (Verbatim Quotes)
- **Fatal**:
  1. `[Source: Reviewer X | Location: <file:line>]` "`<Verbatim critique and concrete fix requirement>`"
- **Major**:
  1. `[Source: Reviewer X | Location: <file:line>]` "`<Verbatim critique and concrete fix requirement>`"
- **Minor**:
  1. `[Source: Reviewer X | Location: <file:line>]` "`<Verbatim critique and concrete fix requirement>`"

### 4.3 Disagreements Between Reviewers (Verbatim Side-by-Side)

| Disagreement Topic | Reviewer A Verbatim Position | Reviewer B Verbatim Position | Relevant Contract Clause for Human Ruling |
| :--- | :--- | :--- | :--- |
| `<Topic 1 (write None if no disagreements)>` | "`<Verbatim quote from Reviewer A>`" | "`<Verbatim quote from Reviewer B>`" | `<Objective reference to equation / SPEC clause>` |

### 4.4 Residual Limitations & Unverified Scope (Mandatory Before Stage 5 Completes)

> **Honesty Rule**: Closing summaries may state **ONLY** the exact scope label approved at `GATE 4`—never label a `Limited Contract+Code Audit` as "Full Literature/Data Physics Audit Passed". Stage 5 is not complete until every residual limitation below is explicitly surfaced to the researcher.

- **Declared Audit Scope**: `<Full Literature/Data Audit | Limited Contract+Code Audit>`
- **Withheld / Off-Provider Material Categories**: `<e.g., private local Q&A log, restricted dataset, unpublished paper, raw full logs — or "None">`
- **Verification Boundaries Remaining Human-Checked**: `<Explicitly state what external reviewers could NOT verify directly vs. what WAS verified inside the isolated staging directory>`

---

## 5. Stage 6 / Stage 7 Hash-Gated Isolated Re-Audit Log

> *Any byte change to an approved file, newly added file, or provider/scope change re-triggers `🛑 GATE 4` with updated SHA-256 hashes before dispatch. Stage fresh pure copies of all approved files plus a sanitized path-scoped diff (`git diff <prev_sha>..<head_sha> -- <approved paths>` saved as `approved_changes.diff`) into a clean isolated staging directory, instructing reviewers to re-read every approved file in staging to trace cross-file impacts. Append each reviewer's verbatim verdict below.*
