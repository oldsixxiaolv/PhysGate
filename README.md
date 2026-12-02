# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.7.0](https://img.shields.io/badge/Release-v0.7.0-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.7.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Instant Slash: /physgate-*](https://img.shields.io/badge/CLI%20%26%20Desktop-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

**English** · [简体中文](./README_CN.md) · [`gate.py` Engine](./skills/physgate-build/scripts/gate.py) · [Domain & Topic Packs](./skills/physgate-packs/SKILL.md)

</div>

**PhysGate** is a lean, manual-only scientific computing toolkit for **CLI and Desktop GUI apps** (Antigravity, Claude Code, Codex). Type **`/physgate`** (or **`$physgate`** in Codex) and your client's native dropdown **pops up in 0ms**—pick with `↑`/`↓` + `Enter` across four zero-ceremony commands backed by a zero-dependency stdlib Python helper ([`gate.py`](./skills/physgate-build/scripts/gate.py)) that mechanically enforces **SHA-256 test locking before coding, role-isolated blind staging, parallel multi-family cross-solves, human-decided rollbacks, persisted Stage 7 human closure, and portable Domain Packs**.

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
npx skills@latest add oldsixxiaolv/PhysGate -a claude-code -a antigravity -a codex -y
```

<details>
<summary><b>Alternative: Zero-Node Symlink (macOS/Linux) &amp; Windows PowerShell Copy</b></summary>

```bash
# Use SSH (git@github.com:oldsixxiaolv/PhysGate.git) if HTTPS git clone is restricted on your network:
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills
for root in ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills; do
  rm -f "$root/physgate"
  for s in physgate-design physgate-build physgate-audit physgate-packs; do
    dst="$root/$s"
    [ -L "$dst" ] && rm "$dst"
    [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
    ln -s "$HOME/Developer/PhysGate/skills/$s" "$dst"
  done
done
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.gemini\config\skills", "$HOME\.agents\skills" | Out-Null
foreach ($s in "physgate-design","physgate-build","physgate-audit","physgate-packs") {
  Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\$s" "$HOME\.claude\skills\$s"
  Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\$s" "$HOME\.gemini\config\skills\$s"
  Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\$s" "$HOME\.agents\skills\$s"
}
```

</details>

---

## 0ms Instant Dropdown (`/physgate`): 4 Prefix Commands & `gate.py`

Type **`/physgate`** (or **`$physgate`** in Codex) to open the instant `↑`/`↓` + `Enter` dropdown—zero LLM menu round-trips, zero blocking shell TTY prompts, and add **`c`** (e.g., `/physgate-build c`) whenever working on unpublished/restricted data ([`confidential-mode.md`](./skills/physgate-audit/references/confidential-mode.md)):

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate Instant /physgate-* Commands Overview" />
</p>

| Instant Command | Stages & Gates | What It Does | Saved Deliverables |
| :--- | :---: | :--- | :--- |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | Stages 1–2<br>*(`GATE 1`, `GATE 2`)* | Surfaces unstated modeling, boundary, & unit ambiguities via `Technical + Plain` open Q&A (**zero solver code**). | **`DESIGN.md`** |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | Stages 3–4<br>*(`GATE 3a`, `GATE 3b`)* | Surfaces bounds, conservation laws ($E, p, Q, \int\|\psi\|^2 dV=1$), **simple special-case checks**, & **nudge-input direction checks** (+ matching packs); **you write or line-by-line audit `tests/test_physics.py` and lock its SHA-256 via `gate.py lock` BEFORE coding**; directly builds a concise solver (no disposable `TICKETS.md` or forced single-file worktrees!) and proves zero test tampering via `gate.py verify`. | **`SPEC.md`** + locked **`tests/test_physics.py`** + **Verified Solver** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | Stages 5–7<br>*(`GATE 4`, `STOP GATE 5`)* | Uses `gate.py stage` to **mechanically enforce solver vs. examiner isolation**, runs parallel blind solvers + Blank Examiner, asks you after Stage 6 fixes whether to re-audit or pass forward, and persists the **Stage 7 (`🛑 STOP GATE 5`)** Equation $\leftrightarrow$ `file:line` & 6-col library table into `AUDIT_REPORT.md`. | **`AUDIT_REPORT.md`** *(+ **`tests/test_adversarial_cases.py`**)* |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | Portable Packs<br>*(`GATE X1 / P1–P3`)* | • **Shipped packs**: [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md) (prompt-blind code-to-equation audit $\to$ **`EQUATION_CHECK.md`**) & [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md);<br/>• **Custom `.pack.md`**: auto-discovered & validated by `gate.py packs`—**keep privately** (`~/Library/Application Support/PhysGate/domain-packs/` on macOS, `~/.local/share/physgate/domain-packs/` on Linux, `%APPDATA%\PhysGate\domain-packs\` on Windows) or **share via PR** ([`CONTRIBUTING.md`](./CONTRIBUTING.md)). | **`EQUATION_CHECK.md`** or portable `<topic>/<slug>.pack.md` |

> **Unified Human-Decided Rollback Rule**: Every rollback, Stage 5 re-audit after edits, or cross-task jump **asks you first**—re-run when needed, or pass straight through on clear `pytest`-verified fixes.

### Decoupled Solver vs. Neutral Examiner (`/physgate-audit`)

| Breaker Engine | Who Writes Solvers? | Who Runs the Neutral Blank Examiner-Clerk? |
| :--- | :--- | :--- |
| **`[1]` Host Blank Examiner** *(Default · 0 Setup)* | Main AI (`<solver_module>`) | **Host client's native zero-context Sub-Agent** (zero Main AI chat history): injects mutants to test `tests/test_physics.py`, authors tricky legal exam inputs (`exam_tricky_cases.py`), and writes `AUDIT_REPORT.md` **verbatim**. |
| **`[2]` Multi-Family Parallel Blind Solve + Blank Examiner** *(Enhanced · 1–N Rounds)* | Main AI **+** `>= 1` distinct-family external model dispatched **in parallel** on `gate.py stage --for blind` (**mechanically refuses `<solver_module>`, zero exam authoring**) to output `ref_solver_<i>.py`. | **Separate distinct-family external CLI** when $\ge 2$ external families exist (or **host zero-context Sub-Agent** if 1 external family exists / solver is restricted): runs Mutant Check + head-to-head `<solver_module>` vs. `ref_solver_1..K.py` on newly authored tricky cases, writing `AUDIT_REPORT.md` **verbatim**. |

---

## End-to-End 7-Stage Protocol & Rollback Flowchart

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.7.0 Instant /physgate-* Commands, gate.py Lock, Decoupled Breaker & Domain Packs Flowchart" />
</p>

---

## Practical Tips

1. **Keep scope to a single readable scientific module**: Target self-contained scientific computing micro-tasks readable in one sitting—not sprawling software monorepos.
2. **Audit `tests/test_physics.py` line by line & keep 1–2 private holdouts**: Verify every formula and tolerance before `gate.py lock` freezes its SHA-256, and optionally keep 1–2 unseen tests in `.physgate_local/holdout/` for Stage 7 (`🛑 STOP GATE 5`).
3. **Zero extra subscription cost in Multi-Family Mode**: **DeepSeek**, **MiniMax**, and **Qwen** (via **`cc-switch`**) or **OpenCode's free models** (`opencode/*-free`) work directly as parallel blind solver or examiner seats.
4. **Never skip Stage 7 (`🛑 STOP GATE 5`) reading your own code**: Automated tests and AI audits hunt bugs; final sign-off requires verifying the Equation-to-`file:line` map and 6-column library behavior table yourself.

---

**Inspired by** *AlphaCodium* (Flow Engineering & Test Anchors) · [`mattpocock/skills`](https://github.com/mattpocock/skills) (Progressive Disclosure & Socratic Alignment) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) (Cross-Family Reviewer Independence). Released under the [MIT License](./LICENSE).
