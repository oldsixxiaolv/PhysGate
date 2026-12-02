# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.6.0](https://img.shields.io/badge/Release-v0.6.0-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.6.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![CLI & Desktop: /physgate](https://img.shields.io/badge/CLI%20%26%20Desktop-%2Fphysgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)

**English** · [简体中文](./README_CN.md) · [Protocol Reference](./docs/PROTOCOL.md) · [Domain & Topic Packs](./skills/physgate/domain-packs/README.md)

</div>

**PhysGate** is a single, modular, manual-only agent skill (`/physgate` in Claude Code & Antigravity · `$physgate` in Codex) built to work identically in **both terminal CLIs and Desktop GUI apps**. Instead of letting AI silently guess physical assumptions, write self-congratulatory tests *after* coding, or grade its own code, PhysGate enforces **human-locked physical tests before solver code, strictly decoupled empirical breaker exams, human-decided rollbacks, mandatory human code-reading closure, and extensible Domain & Topic Packs**.

---

## 12-Second Animated Story

Watch **Claude**, **Gemini**, and **Codex** turn error-prone "vibe-coding" into a physics-verified research workflow:

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate Conceptual Animated Workflow" />
</div>

---

## Why PhysGate? Three Pitfalls in Scientific Coding with AI

1. **"Runs Fine, Physics Is Wrong"**: Given a terse equation, ordinary AI silently guesses boundary fluxes, sign conventions, coordinate volume weights ($r$, $r^2\sin\theta$), or SI/non-dimensional scaling to output 500 lines immediately.
2. **Self-Passing Tests Written After Buggy Code**: If AI writes tests *after* writing the solver—or if humans approve AI-drafted tests without line-by-line inspection—the tests copy the solver's own sign or factor mistakes (`PASSED` on wrong physics).
3. **Self-Grading & Pure-Chat "Reviews"**: Letting a solver-writer design its own test inputs or summarize critiques of its own code invites confirmation bias and misses weak assertions.

---

## Quick Install (CLI & Desktop GUI Compatible)

```bash
npx skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a antigravity -a codex -y
```

<details>
<summary><b>Alternative: Zero-Node Symlink (macOS/Linux) &amp; Windows PowerShell Copy</b></summary>

```bash
# Use SSH (git@github.com:oldsixxiaolv/PhysGate.git) if HTTPS git clone is restricted on your network:
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills
for root in ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills; do
  dst="$root/physgate"
  [ -L "$dst" ] && rm "$dst"
  [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
  ln -s ~/Developer/PhysGate/skills/physgate "$dst"
done
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.gemini\config\skills", "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.claude\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.gemini\config\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.agents\skills\physgate"
```

</details>

---

## One Skill (`/physgate`): Tasks 1–3 & Unified Domain/Topic Packs

Type **`/physgate`** (or **`$physgate`** in Codex). Step 0 renders clickable selection cards in Desktop GUI / modern CLIs (or clean numbered options in plain chat—zero blocking terminal `read` prompts!) and saves **standalone, reusable files** at every step:

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate Modular Tasks & Domain Packs Overview" />
</p>

### 1. Choose Confidentiality Mode First
- **`[1]` Open Research Mode *(Default)*** — Fast path for public equations, textbook benchmarks, and non-sensitive code.
- **`[2]` Confidential Protection Mode** — For unpublished manuscripts, restricted datasets, or proprietary solvers: `Private` files stay strictly local; any external CLI runs only on human-approved SHA-256 staged files (`🛑 GATE 4`) inside a container / `bwrap` read-only sandbox (fail-closed).

### 2. Pick `Task 1 / 2 / 3` or `Domain & Topic Packs`

| Menu Choice | Stages & Hard Gates | What It Does | Saved Deliverables |
| :--- | :---: | :--- | :--- |
| **`[1]` Task 1 · Design Alignment** | Stages 1–2<br>*(`GATE 1`, `GATE 2`)* | Surfaces unstated modeling, boundary, & unit ambiguities via `Technical + Plain` open Q&A (**zero solver code**). | **`DESIGN.md`** |
| **`[2]` Task 2 · Lock Tests & Build** | Stages 3–4 Integrated<br>*(`GATE 3a`, `GATE 3b`)* | AI surfaces bounds, conservation laws ($E, p, Q, \int\|\psi\|^2 dV=1$), **simple special-case checks**, & **nudge-input direction checks** (+ matching **Domain Packs**) for your decision; **you write or line-by-line audit `tests/test_physics.py` and SHA-256 lock it BEFORE coding** (+ optional off-AI `.physgate_local/holdout/`); AI builds the solver in `git worktree` slices. | **`SPEC.md`** + locked **`tests/test_physics.py`** + **`TICKETS.md`** + **Verified Solver** |
| **`[3]` Task 3 · Breaker Audit & Closure** | Stages 5–7<br>*(`GATE 4`, `STOP GATE 5`)* | Runs **strictly decoupled** empirical breaker checks, fixes bugs in Stage 6 and **asks you whether to re-audit in Stage 5 or pass directly forward**, then closes at **Stage 7 (`🛑 GATE 5`)** only after you inspect the Equation $\leftrightarrow$ `file:line` & 6-col library table and run private holdouts. | **`AUDIT_REPORT.md`** *(+ **`tests/test_adversarial_cases.py`**)* |
| **`[4]` Domain & Topic Packs** | Topic-Organized Shelf | • **Invoke built-in packs**: [`general/equation-xray`](./skills/physgate/domain-packs/general/equation-xray.pack.md) (prompt-blind code-to-equation audit $\to$ **`EQUATION_CHECK.md`**) & [`atmosphere/atmospheric-physics`](./skills/physgate/domain-packs/atmosphere/atmospheric-physics.pack.md);<br/>• **Create new packs**: distill recurring pitfalls in your research direction—**keep privately on your computer** or **share via GitHub PR**! | **`EQUATION_CHECK.md`** or [`domain-packs/<topic>/<slug>.pack.md`](./skills/physgate/domain-packs/README.md) |

> **Unified Human-Decided Rollback & Re-Audit Rule**: Across the entire skill, **every rollback, Stage 5 re-audit after edits, or cross-task jump asks you first**—if you want a fresh re-audit or upstream revision, PhysGate rolls back cleanly; if your fix is straightforward and passes `pytest`, you pass straight through without rigid bureaucracy.

---

### 3. How `Task 3` Decouples Solver-Writers from the Neutral Examiner

| Breaker Engine | Who Writes Solvers? | Who Runs the Neutral Blank Examiner-Clerk? |
| :--- | :--- | :--- |
| **`[1]` Host Blank Examiner** *(Default · 0 Setup)* | Main AI (`solver.py` from `Task 2`) | **The host client's native zero-context Sub-Agent** (e.g., Claude Code `Task` sub-agent, Antigravity `invoke_subagent`, Codex isolated sub-session—zero Main AI chat history):<br/>① Injects physics bugs into temp copies of `solver.py` to test whether `tests/test_physics.py` fails loudly (`Mutant Check`);<br/>② Independently authors tricky legal exam inputs (`exam_tricky_cases.py`) to check invariants;<br/>③ Writes `AUDIT_REPORT.md` **verbatim** without Main AI filtering. |
| **`[2]` Multi-Family Blind Solve + Blank Examiner** *(Enhanced · 1–N Rounds)* | Main AI (`solver.py`) **+** `>= 1` distinct-family external model (e.g., Gemini, Codex, DeepSeek, Qwen, or OpenCode free models) seeing **only** `SPEC.md` + `tests/test_physics.py` (**never `solver.py`, never writing exam inputs!**) to submit `ref_solver_<i>.py`. | **A separate distinct-family external CLI process** when $\ge 2$ external families are configured (e.g., Gemini writes `ref_solver`, Codex acts as Neutral Examiner—or the **host zero-context Sub-Agent** if only 1 external family is configured):<br/>① Runs the Mutant Alarm Check;<br/>② Independently authors tricky exam inputs where no closed-form formula exists, and runs **`solver.py` head-to-head against `ref_solver_<i>.py` on the exact same exam**;<br/>③ Writes `AUDIT_REPORT.md` **verbatim** directly for your ruling. |

## End-to-End 7-Stage Protocol & Rollback Flowchart

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.6.0 Tasks 1-3, Decoupled Breaker, Rollbacks & Domain Packs Flowchart" />
</p>

For the detailed stage-by-stage specification, 5 general-physics condition axes, Domain Pack architecture, and Confidential Mode sandboxing rules, see **[`docs/PROTOCOL.md`](./docs/PROTOCOL.md)**.

---

## Domain & Topic Packs: Shipped Starter Packs & Community PRs

PhysGate ships with two starter packs inside [`skills/physgate/domain-packs/`](./skills/physgate/domain-packs/README.md):
- **[`general/equation-xray.pack.md`](./skills/physgate/domain-packs/general/equation-xray.pack.md)** — Standalone prompt-blind **Code-to-Equation Reverse X-Ray** (`EQUATION_CHECK.md`).
- **[`atmosphere/atmospheric-physics.pack.md`](./skills/physgate/domain-packs/atmosphere/atmospheric-physics.pack.md)** — **Atmospheric Physics Constraints** (psychrometric $w$ vs. $q$ & altitude pressure, hydrostatic scale-height & Dines column energetics, 3D vs. $f$-plane Coriolis & $\omega$ sign, radiative slab balance, and log-wind roughness domain).

Run **`/physgate` → `[4] Domain & Topic Packs`** anytime to distill recurring pitfalls from your own research direction: **keep it privately on your machine** (`~/Library/Application Support/PhysGate/domain-packs/` on macOS, `~/.local/share/physgate/domain-packs/` on Linux, `%APPDATA%\PhysGate\domain-packs\` on Windows) or **open a GitHub PR**—currently we ship the `atmosphere/` and `general/` modules (zero empty placeholder folders), and we create new subfield folders as contributors from other branches of physics submit real packs! See [`CONTRIBUTING.md`](./CONTRIBUTING.md).

---

## Practical Tips

1. **Keep scope to a single readable scientific module**: Use PhysGate on self-contained scientific computing micro-tasks you can read in one sitting—not sprawling software engineering monorepos.
2. **Audit `tests/test_physics.py` line by line & keep 1–2 private holdouts**: Verify every formula and tolerance before Stage 3 locks its SHA-256 hash, and optionally drop 1–2 unseen edge tests in `.physgate_local/holdout/` for Stage 7 (`🛑 GATE 5`).
3. **No need for paid extra subscriptions in Multi-Family Mode**: **DeepSeek**, **MiniMax**, and **Qwen** (via **`cc-switch`**) or **OpenCode's built-in free models** (`opencode/*-free` across distinct foundation families) work great as zero-cost blind solver or examiner seats.
4. **Never skip Stage 7 (`🛑 GATE 5`) reading your own code**: Automated tests and AI audits are bug hunts, never substitutes for verifying the Equation-to-`file:line` map and 6-column library behavior table yourself.

---

**Inspired by** *AlphaCodium* (Flow Engineering & Test Anchors) · [`mattpocock/skills`](https://github.com/mattpocock/skills) (Progressive Disclosure & Socratic Alignment) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) (Cross-Family Reviewer Independence). Released under the [MIT License](./LICENSE).
