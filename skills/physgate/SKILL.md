---
name: physgate
description: "Use when explicitly invoked via /physgate or $physgate for a rigorous scientific computing or physics modeling micro-task that requires aligning physical assumptions and units against literature, freezing a SPEC.md contract with non-circular automated physics tests, and passing cross-family read-only blind review. Do not use for quick exploratory plots or general non-scientific software tasks."
disable-model-invocation: true
argument-hint: "[scientific micro-task + reference literature / data paths]"
---

# PhysGate — Turn AI into a Physicist

> **Iron Rule (Zero Exceptions)**: Violating the letter of this protocol violates its spirit. Implicit auto-invocation is locked off via `disable-model-invocation: true` (Claude Code) and `allow_implicit_invocation: false` in `agents/openai.yaml` (Codex CLI). At every human sign-off checkpoint marked `🛑 STAGE GATE`, **never advance to the next stage, never write production scientific code early, and never invoke review agents early until the user replies explicitly**.

## Scope & Progressive Disclosure

- **Focus on Scientific Micro-Tasks**: Researchers should not hand an entire project to an AI in one shot; decompose clear, bounded micro-tasks for tight human–AI collaboration. If the user's initial request is overly broad, help narrow Stage 1 down to the single core verifiable micro-task first.
- **On-Demand Progressive Disclosure (Anti-Premature Coding)**: To prevent context pollution and premature coding, **only `Read` the `references/` and `templates/` files for the exact stage you are entering**—never preload all reference documents and templates upfront.

---

## Stage Overview & Hard Gates

| Stage | Core Actions | On-Demand Reference | Hard Stage Gate & Completion Criteria |
| :--- | :--- | :--- | :--- |
| **Stage 1**<br>Dual-Register Socratic Questioning | Inspect reference literature and objective workspace facts; ask open-ended questions (**no recommended answers, no multiple-choice or binary `(a)/(b)` menus**; every question has **Technical + Plain-Language** registers); **append every turn verbatim to `QA_RAW.md` in real time**; probe literature conflicts and hidden assumptions | [`./references/01-socratic-questioning.md`](./references/01-socratic-questioning.md) | `🛑 GATE 1`: **Stop immediately after each round of questions** and wait for the user to answer item by item.<br>**Done when**: Every task boundary, literature conflict, and hidden physical/numerical assumption has been decided by the user and logged verbatim in `QA_RAW.md`. |
| **Stage 2**<br>Initial Research Design Review | Present the complete initial research design in **both Technical and Concise Plain-Language** registers, plus **rejected alternatives and why** (appended verbatim to `QA_RAW.md`) | Same (`01`, Section 4) | `🛑 GATE 2`: **Stop immediately after presenting** and wait for user approval or revisions.<br>**Done when**: The user explicitly approves the research design direction (or revisions have been re-reviewed and approved). |
| **Stage 3**<br>Physics Constraints & Contract Freeze | **3a** Propose candidate first-principles physics constraints (`PC-01..N`) and ask the user to edit/supplement;<br>**3b** After user feedback, present the **final research design + physics constraints table** for final sign-off;<br>**3c** Immediately freeze `SPEC.md`, seal the pre-implementation `QA_RAW.md`, and echo both file paths to the user | [`./references/02-constraints-spec-tickets.md`](./references/02-constraints-spec-tickets.md)<br>[`./templates/SPEC.template.md`](./templates/SPEC.template.md) | `🛑 GATE 3a`: **Stop after presenting candidate constraints** and wait for user feedback.<br>`🛑 GATE 3b`: **Stop after presenting final design + constraints** and wait for explicit sign-off.<br>**Done when**: Upon sign-off, `SPEC.md` and verbatim `QA_RAW.md` are frozen on disk and echoed to the user. |
| **Stage 4**<br>Lightweight Slicing, Worktree Implementation & Self-Check | Generate `TICKETS.md` (**2–4 sequential/parallel vertical slices**); commit the frozen contract baseline on a new integration branch; **implement each slice in an isolated `git worktree` + dedicated branch**, then merge; code every `PC-XX` into non-circular automated tests and run the first empirical test log | Same (`02`, Sections 3–5)<br>[`./templates/TICKETS.template.md`](./templates/TICKETS.template.md) | **Internal Verification Gate**:<br>**Done when**: All `TICKETS.md` slices are merged into the integration branch, first-pass results exist, and **all automated physics constraint tests empirically PASS with full logs saved**. |
| **Stage 5**<br>Cross-Family Blind Review & Clerk Synthesis | Initialize `REVIEW_BOARD.md`; dispatch **explicitly read-only** parallel blind audits to all configured `>= 2` external reviewers from **pairwise distinct foundation model families**, feeding **raw file paths only** (auditing both solver code and **anti-rubber-stamp tests**) and archiving verbatim raw outputs; spawn an independent non-voting **Clerk sub-agent** to synthesize verbatim joint action items | [`./references/03-independent-review.md`](./references/03-independent-review.md)<br>[`./templates/REVIEW_BOARD.template.md`](./templates/REVIEW_BOARD.template.md) | **Fail-Closed Circuit Breaker**: If any configured reviewer is disconnected, fails, times out, or has a duplicate/unknown base family, **abort immediately and report honestly—never roleplay**.<br>**Done when**: Raw blind audits and `REVIEW_BOARD.md` are archived byte-for-byte, and the Clerk produces a zero-omission verbatim synthesis preserving all disagreements. |
| **Stage 6**<br>First Remediation, Delta Re-Audit & Human Review | Fix tests and implementation per the joint action items (never relax `SPEC.md` tolerances; **any change to code, tests, or contract requires a read-only delta blind re-audit by the original external reviewers**); **re-run all physics constraint tests and paste real output logs**; submit to the user for review | Same (`03`, Section 5) | `🛑 GATE 4`: **Stop immediately after submitting** fixes, delta audit receipts, and real test logs; wait for user review.<br>**Done when**: The user provides supplementary physical conditions, revisions, or final sign-off. |
| **Stage 7**<br>Human Amendments & Final Verified Delivery | Append all Stage 6–7 user Q&A verbatim to `QA_RAW.md` in real time; amend `SPEC.md` and add automated tests; apply final code fixes and pass read-only delta re-audit by the original external reviewers; **re-run the entire physics test suite and paste full passing logs** before final delivery | Same (`03`, Section 6) | **Final Closure Criteria**: Every user-added physical condition is enforced by automated tests, all changes pass delta blind review, and **the complete physics test suite empirically passes with logs pasted**. |

---

## Execution Protocol (Mandatory for Main AI)

1. **On Invocation (`/physgate` or `$physgate`)**: Inspect objective facts in the user's referenced papers and workspace first; **`Read` ONLY** [`./references/01-socratic-questioning.md`](./references/01-socratic-questioning.md); log the initial prompt in `QA_RAW.md` under `Round 0`; post **Stage 1** Round 1 dual-register open questions (simultaneously logged to `QA_RAW.md`), then **stop immediately and wait for the user to answer item by item**.
2. **On Every Subsequent User Reply**: Append the user's exact words verbatim to `QA_RAW.md` first; check the current stage's **Done when** criteria in the table above—if unmet, stay in the current stage and keep aligning; if met, announce the transition to the next stage, `Read` only that stage's referenced files, and stop immediately at every `🛑 STAGE GATE`.

---

## High-Risk Red Flags & Anti-Rationalization Checklist

| Common Rationalization | PhysGate Iron Rule (Reality) |
| :--- | :--- |
| "Adding a recommended default or `(a)/(b)` binary choice saves the user time." | **Never offer recommended answers or any option menu.** Ask dual-register open-ended questions so the researcher decides in their own words. |
| "The paper probably assumes steady-state / hydrostatic / linear interpolation—I'll decide for them." | **Never silently invent hidden assumptions.** Any literature conflict or unspecified premise requires another open questioning round. |
| "The user just replied on physics constraints; I'll write `SPEC.md` and start coding right away." | **Never skip `GATE 3b`.** Present the final research design + physics constraints table and obtain explicit sign-off before freezing `SPEC.md`. |
| "I'll reconstruct `QA_RAW.md` from memory at Stage 3c and tidy up the wording." | **`QA_RAW.md` must be append-only verbatim from Round 0 onward** (protecting against context compaction). Never reconstruct, summarize, polish, or edit past turns. |
| "Splitting this 200-line script into 8 micro-tickets looks more disciplined." | **Never over-fragment.** Keep `TICKETS.md` strictly to **2–4** dependency-ordered vertical slices. |
| "The user is in a rush for tomorrow's group meeting—let's skip Stage 5 blind review or delta re-audit." | **Never skip cross-family blind review, delta re-audits, or any stage gate under time pressure.** |
| "External reviewer CLI failed or shares a model family—I'll spawn local sub-agents to roleplay." | **Roleplaying reviewers is strictly forbidden.** If an external reviewer fails, times out, or has a duplicate/unknown family, **abort immediately and report honestly**. |
| "I'll attach a brief summary explaining how careful my implementation is when sending to reviewers." | **Never contaminate blind review inputs.** Send raw file paths + neutral audit prompt only—zero summaries, self-praise, or leading questions. |
| "I only tweaked one constant / boundary line per user feedback—no need to re-run tests." | **Every code or constraint change requires re-running the entire physics test suite and pasting real output logs**, and relaxing tolerances to force green tests is forbidden. |
