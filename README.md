# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.9.0](https://img.shields.io/badge/Release-v0.9.0-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.9.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![CLI & Desktop: /physgate-*](https://img.shields.io/badge/CLI%20%26%20Desktop-%2Fphysgate--*-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate-build/SKILL.md)

**English** · [简体中文](./README_CN.md)

</div>

**PhysGate** is a manual-only scientific computing toolkit for **CLI and Desktop apps** (Antigravity, Claude Code, Codex). It keeps **you** in charge of every physical assumption, locks your physics tests with SHA-256 **before** AI writes solver code, audits results with an independent examiner, and closes only after you read the real equations in the code.

---

## 12-Second Story

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 12-Second Animated Story" />
</div>

---

## Why PhysGate?

1. **"Runs Fine, Physics Is Wrong"**: Ordinary AI silently guesses boundary fluxes, sign conventions, coordinate weights ($r$, $r^2\sin\theta$), or units just to output code fast.
2. **Tests Written After Buggy Code**: When AI writes tests *after* the solver—or when tests aren't read line by line—they simply copy the solver's own sign or factor bugs.
3. **Self-Grading Reviews**: Letting the solver-writer invent its own test cases or summarize its own review invites blind spots and confirmation bias.

---

## Quick Install

```bash
npx skills@latest add oldsixxiaolv/PhysGate -g -a claude-code -a antigravity -a codex -y
```

> Requires **Python 3** (and `pytest` for running locked physics tests: `pip install pytest numpy`).

<details>
<summary><b>Alternative: Zero-Node Symlink (macOS/Linux) &amp; Windows PowerShell Copy</b></summary>

```bash
# Use SSH (git@github.com:oldsixxiaolv/PhysGate.git) if HTTPS git clone is restricted on your network:
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills
for root in ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills; do
  rm -f "$root/physgate"
  for s in physgate-init physgate-design physgate-build physgate-audit physgate-packs; do
    dst="$root/$s"
    [ -L "$dst" ] && rm "$dst"
    [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
    ln -s "$HOME/Developer/PhysGate/skills/$s" "$dst"
  done
done
```

```powershell
git clone https://github.com/oldsixxiaolv/PhysGate.git "$HOME\Developer\PhysGate"
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.gemini\config\skills", "$HOME\.agents\skills" | Out-Null
foreach ($s in "physgate-init","physgate-design","physgate-build","physgate-audit","physgate-packs") {
  foreach ($root in "$HOME\.claude\skills", "$HOME\.gemini\config\skills", "$HOME\.agents\skills") {
    $dst = Join-Path $root $s
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\$s" $dst
  }
}
```

</details>

---

## How to Use

Open your **paper folder** and type **`/physgate`** (or **`$physgate`** in Codex). Five commands pop up immediately—pick with **`↑`/`↓` + `Enter`**. Each paper folder is isolated, and inside one paper you can run **many independent small tasks** (`physgate/<task>/`) without overwriting or leaking assumptions between them. Working on unpublished data? Set `Confidential` once in `/physgate-init` or add **`c`** (e.g., `/physgate-build c`) for **Confidential Mode** ([`confidential-mode.md`](./skills/physgate-audit/references/confidential-mode.md)).

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 5 Instant Commands Cheat Sheet" />
</p>

| Command | Stop Gates | What You Do | Output |
| :--- | :---: | :--- | :--- |
| **[`/physgate-init`](./skills/physgate-init/SKILL.md)** | Setup | Pick language (`中文`/`English`), beginner guide or skip, and Open/Confidential default; automatically **default-mutes non-PhysGate skills** from auto-interrupting (still usable when you explicitly invoke them) and manages isolated tasks. | `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` guardrails + `.physgate_local/paper.json` |
| **[`/physgate-design`](./skills/physgate-design/SKILL.md)** | `STOP GATE 1 & 2` | Create a new isolated small task (`physgate/<task>/`) or pick an existing task *(shown with live progress)*, then answer plain + technical questions on units, boundary conditions, and models (**zero code**). | **`DESIGN.md`** |
| **[`/physgate-build`](./skills/physgate-build/SKILL.md)** | `STOP GATE 3a / 3b` | Pick your physics checks, write or check `tests/test_physics.py` line by line, and lock its per-task SHA-256 via [`gate.py`](./skills/physgate-build/scripts/gate.py) **before** AI builds the solver. | **`SPEC.md`** + locked **`tests/test_physics.py`** + **Solver** |
| **[`/physgate-audit`](./skills/physgate-audit/SKILL.md)** | `STOP GATE 4 / 5` | Run an independent Blank Examiner (never the solver writer) + optional parallel blind solvers from other AI families, decide after fixes whether to re-audit, and sign off only after reading the equations in code. | **`AUDIT_REPORT.md`** *(+ **`tests/test_adversarial_cases.py`**)* |
| **[`/physgate-packs`](./skills/physgate-packs/SKILL.md)** | Anytime | Run [`general/equation-xray`](./skills/physgate-packs/domain-packs/general/equation-xray.pack.md) or [`atmosphere/atmospheric-physics`](./skills/physgate-packs/domain-packs/atmosphere/atmospheric-physics.pack.md), or manually distill verified pitfalls from your work into a local or PR `.pack.md` ([`CONTRIBUTING.md`](./CONTRIBUTING.md)). | **`EQUATION_CHECK.md`** or portable `.pack.md` |

- **Solvers never grade themselves**: By default (`/physgate-audit`), a blank Sub-Agent with zero chat history injects fake bugs and authors tricky test cases. Optionally, enable **Multi-Family Mode** so other AI families solve `SPEC.md` blindly in parallel (`gate.py` blocks them from seeing your solver) while a separate neutral examiner compares them head-to-head. *(Confidential Mode stops at **`STOP GATE 4`** before calling any external AI.)*
- **You decide every rollback**: Nothing loops automatically—if a fix is simple and passes `gate.py verify` + `pytest`, move straight forward; if you want a fresh re-audit or upstream edit, tell PhysGate to roll back.
- **See a real end-to-end worked example**: Inspect [`examples/grey-slab/`](./examples/grey-slab/physgate/grey-slab/AUDIT_REPORT.md) (`DESIGN.md`, `SPEC.md`, locked `tests/test_physics.py`, `src/radiative_slab.py`, and `AUDIT_REPORT.md` with swapped-solver mutation diffs and Stage 7 closure).

---

## Protocol Blueprint (7 Stages · 5 Stop Gates)

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.9.0 7-Stage Protocol & 5 Human Stop Gates" />
</p>

---

## A Note to Readers

PhysGate was built for researchers and students who already know their equations and want AI to speed up scientific coding **without** quietly breaking the physics. A few honest thoughts to get the most out of it:

1. **One paper folder, many isolated small tasks**: Open your paper folder, run `/physgate-init` once to mute unrelated skills from interrupting, and use `/physgate-design` to spin up an isolated `physgate/<task>/` for each readable physics module—keeping your paper's `src/` and `data/` untouched and ensuring sibling tasks never overwrite each other or leak units/assumptions.
2. **Grow an AI that truly learns your field over time**: PhysGate will **never** silently record casual chat or carry stale assumptions across papers. Instead, through long-term work with PhysGate, as you manually distill verified pitfalls, analytical limits, and conventions from your research into your local pack library via `/physgate-packs`, your AI genuinely learns your discipline and ongoing research direction—remembering only the real physics you personally approved.
3. **Your own eyes are still the final gate**: Spend a few minutes auditing `tests/test_physics.py` before locking its SHA-256 (and optionally keep 1–2 unseen edge tests in `.physgate_local/holdout/`). Never skip **`STOP GATE 5`**—reading the saved Equation $\leftrightarrow$ `file:line` map and 7-column library table is what turns "tests passed" into real scientific confidence.
4. **No paid extra subscriptions needed for Multi-Family audits**: Pair your main assistant with **DeepSeek**, **MiniMax**, **Qwen** (via `cc-switch`), or **OpenCode's free models** (`opencode/*-free`) at zero extra cost—and if AI keeps tripping over classic traps in *your* branch of physics, feel free to open a PR ([`CONTRIBUTING.md`](./CONTRIBUTING.md)) so fellow researchers don't hit the same bug twice.

---

**Inspired by** *AlphaCodium* · [`mattpocock/skills`](https://github.com/mattpocock/skills) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep). Released under the [MIT License](./LICENSE).
