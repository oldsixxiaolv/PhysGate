# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.7.2](https://img.shields.io/badge/Release-v0.7.2-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.7.2)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Instant Slash: /physgate-*](https://img.shields.io/badge/CLI%20%26%20Desktop-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

**English** · [简体中文](./README_CN.md)

</div>

**PhysGate** is a manual-only scientific computing toolkit for **both CLI and Desktop apps** (Antigravity, Claude Code, Codex). Instead of letting AI silently guess physical assumptions, write self-passing tests *after* coding, or grade its own code, PhysGate puts **you in charge of every physical decision, locks your physics tests with SHA-256 before coding, checks the solver with an independent examiner, and closes only after you read the equations in the code**.

---

## 12-Second Animated Story

Watch **Claude**, **Gemini**, and **Codex** turn error-prone "vibe-coding" into a physics-verified research workflow:

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate Conceptual Animated Workflow" />
</div>

---

## Why PhysGate? Three Pitfalls in Scientific Coding with AI

1. **"Runs Fine, Physics Is Wrong"**: Given a terse equation, ordinary AI silently guesses boundary fluxes, sign conventions, coordinate volume weights ($r$, $r^2\sin\theta$), or unit scaling to output 500 lines immediately.
2. **Self-Passing Tests Written After Buggy Code**: If AI writes tests *after* writing the solver—or if you approve AI-drafted tests without reading them line by line—the tests simply copy the solver's own sign or factor mistakes (`PASSED` on wrong physics).
3. **Self-Grading & Pure-Chat "Reviews"**: Letting the same AI that wrote the solver invent its own test cases or summarize its own review invites confirmation bias and misses real bugs.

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

## How to Use

Just type **`/physgate`** (or **`$physgate`** in Codex). Four commands pop up immediately—use **`↑`/`↓` + `Enter`** to pick the step you need. Working on an unpublished paper or private data? Add **`c`** after any command (for example `/physgate-build c`) to turn on **Confidential Mode** ([`confidential-mode.md`](./skills/physgate-audit/references/confidential-mode.md)).

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate Four Commands Overview" />
</p>

| Command | Stages & Stop Gates | What You Actually Do (Plain English) | Files Saved |
| :--- | :---: | :--- | :--- |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | Stages 1–2<br>*(`STOP GATE 1 & 2`)* | **Clarify the physics before writing any code.** AI asks plain + technical questions about units, boundary conditions, coordinate weights, and approximations—you make every call. | **`DESIGN.md`** |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | Stages 3–4<br>*(`STOP GATE 3a`, `3b`)* | **Lock your physics tests first, then let AI build the solver.** Together you list the physical checks (bounds, conservation laws, simple hand-checkable special cases, nudge-input signs, plus any matching subfield pack). You write or inspect `tests/test_physics.py` line by line and lock its SHA-256 fingerprint via [`gate.py`](./skills/physgate-build/scripts/gate.py) **before** any solver code exists. Then AI writes a concise solver and proves the tests were untouched (`gate.py verify`). | **`SPEC.md`** + locked **`tests/test_physics.py`** + **Solver** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | Stages 5–7<br>*(`STOP GATE 4`, `STOP GATE 5`)* | **Try to break your solver & sign off by reading the code.** An independent Blank Examiner (never the solver writer) injects fake bugs to check if your tests catch them, runs tricky new test cases (plus optional parallel blind solvers from other AI families, gated by `STOP GATE 4` if confidential), asks you after fixes whether to re-audit or move on, and closes at **`STOP GATE 5`** only after you review the Equation $\leftrightarrow$ `file:line` & 6-column library table saved in `AUDIT_REPORT.md` and run any private holdout tests. | **`AUDIT_REPORT.md`** *(+ **`tests/test_adversarial_cases.py`**)* |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | Run Anytime<br>*(`GATE X1 / P1–P3`)* | **Plug in subfield physics checks or audit existing scripts.** Run built-in [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md) (reads any code backwards to reveal the exact equations it computes $\to$ **`EQUATION_CHECK.md`**) or [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md), or save recurring pitfalls from your own field as a `.pack.md` privately on your computer (`~/Library/Application Support/PhysGate/domain-packs/` on macOS, `~/.local/share/physgate/domain-packs/` on Linux, `%APPDATA%\PhysGate\domain-packs\` on Windows) or share via PR ([`CONTRIBUTING.md`](./CONTRIBUTING.md)). | **`EQUATION_CHECK.md`** or portable `<topic>/<slug>.pack.md` |

> **No rigid loops — you always decide when to roll back**: Whenever a bug is fixed in Stage 6 or a deeper flaw appears in any stage, AI shows you the exact diff/evidence and **asks whether to re-audit, roll back, or pass straight forward**.

### Who Does What in `/physgate-audit`? (Solvers Never Grade Themselves)

| Mode | Who Writes Solvers? | Who Runs the Independent Examiner? |
| :--- | :--- | :--- |
| **`[1]` Default *(0 Extra Setup)*** | Main AI (`<solver_module>`) | **A blank Sub-Agent with zero chat history**: injects bugs into temporary solver copies to see if `tests/test_physics.py` catches them, writes tricky legal test cases, and writes `AUDIT_REPORT.md` verbatim. |
| **`[2]` Multi-Family *(Optional · 1–N Rounds)*** | Main AI **+** 1 or more other AI families running **in parallel** (`gate.py stage --for blind` blocks them from ever seeing your solver; they only read `SPEC.md` + tests and never write exam cases). | **A separate AI family CLI** when $\ge 2$ external families are available (or the blank Sub-Agent if 1 external family is available / code is confidential): runs the bug-injection check + compares your solver head-to-head against the blind reference solvers on tricky cases, writing `AUDIT_REPORT.md` verbatim. *(In Confidential Mode, stops at **`STOP GATE 4`** for your SHA-256 & sandbox approval before calling any external AI.)* |

---

## End-to-End 7-Stage Protocol & Rollback Flowchart

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.7.2 End-to-End 7-Stage Protocol Flowchart (STOP GATE 1-5)" />
</p>

---

## Practical Tips

1. **Keep scope to a single readable scientific module**: Target self-contained scientific computing tasks you can read in one sitting—not sprawling software monorepos.
2. **Audit `tests/test_physics.py` line by line & keep 1–2 private holdouts**: Verify every formula and tolerance before `gate.py lock` freezes its SHA-256, and optionally keep 1–2 unseen tests in `.physgate_local/holdout/` for **`STOP GATE 5`**.
3. **Zero extra subscription cost in Multi-Family Mode**: **DeepSeek**, **MiniMax**, and **Qwen** (via **`cc-switch`**) or **OpenCode's free models** (`opencode/*-free`) work directly as parallel blind solver or examiner seats.
4. **Never skip Stage 7 (`🛑 STOP GATE 5`) reading your own code**: Automated tests and AI audits hunt bugs; final sign-off requires checking the Equation-to-`file:line` map and 6-column library behavior table yourself.

---

**Inspired by** *AlphaCodium* (Flow Engineering & Test Anchors) · [`mattpocock/skills`](https://github.com/mattpocock/skills) (Progressive Disclosure & Socratic Alignment) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) (Cross-Family Reviewer Independence). Released under the [MIT License](./LICENSE).
