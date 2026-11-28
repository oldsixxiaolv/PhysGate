# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Trigger: Manual Only](https://img.shields.io/badge/Trigger-%2Fphysgate%20%7C%20%24physgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)
[![Physics Constraints: Automated](https://img.shields.io/badge/Physics_Constraints-Automated_Pytest-22C55E?style=flat-square&labelColor=0F172A)](./examples/ar_ai_physics_audit/test_ar_physics_constraints.py)

**English** · [简体中文](./README_CN.md)

</div>

---

## 12-Second Animated Story

Watch **Claude**, **Gemini**, and **Codex** turn error-prone "vibe-coding" into a physics-verified research workflow:

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate Conceptual Animated Workflow" />
  <br/>
  <sub>Autoplay GIF above · <a href="./assets/physgate_story.mp4">Watch / Download HD H.264 MP4 Video</a></sub>
</div>

---

## 4-Act Visual Workflow

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 4-Act Mascot Workflow" />
</p>

<details>
<summary><b>What do <code>SPEC.md</code>, <code>QA_RAW.md</code>, <code>PC-01…</code>, and <code>REVIEW_BOARD.md</code> stand for?</b></summary>

<br/>

| Artifact / Term | Full Name & Role |
| :--- | :--- |
| **`QA_RAW.md`** | **Raw Verbatim Question & Answer Log** — records every `Q1, Q2, Q3…` (`Technical + Plain` versions, zero multiple-choice options) and your answers word-for-word without AI summarization. |
| **`SPEC.md`** | **Final Task Specification Contract** — freezes the dual-register research design, rejected alternatives, and physical red lines before any implementation code is written. |
| **`PC-01, PC-02, …`** | **Physics Constraints** — executable automated tests verifying conservation laws, dimensional consistency, physical positivity/bounds, and limiting regimes (never paper-only promises). |
| **`TICKETS.md`** | **Vertical Worktree Slices (`2–4` slices)** — Main AI (**Claude**) dispatches its **Claude Sub-Agents** in isolated `git worktrees` so parallel agents never overwrite each other's files. |
| **`REVIEW_BOARD.md`** | **Independent Cross-Family Review Board** — a non-voting **Clerk** sub-agent quotes every blind auditor's critique verbatim (preserving disagreements, zero watering-down). |

</details>

---

## Quick Install & Manual Wake-Up

```bash
npx skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a codex -a opencode -y
```

| Host | Manual Wake-Up Command (`disable-model-invocation: true` — zero auto-trigger) |
| :--- | :--- |
| <img src="./assets/icons/claude.png" width="16" align="absmiddle" /> **Claude Code** | `/physgate Audit 3D AI Atmospheric River moisture & energy conservation on our rollout grid` |
| **OpenCode / Antigravity** | `/physgate Audit 3D AI Atmospheric River moisture & energy conservation on our rollout grid` |
| <img src="./assets/icons/codex_badge.png" width="16" align="absmiddle" /> **Codex CLI** | `$physgate Audit 3D AI Atmospheric River moisture & energy conservation on our rollout grid` |

<details>
<summary><b>Alternative: Zero-Node Symlink (macOS/Linux) &amp; Windows PowerShell Copy</b></summary>

```bash
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.agents/skills
for dst in ~/.claude/skills/physgate ~/.agents/skills/physgate; do
  [ -L "$dst" ] && rm "$dst"
  [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
  ln -s ~/Developer/PhysGate/skills/physgate "$dst"
done
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.claude\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.agents\skills\physgate"
```

</details>

---

## 3-Family Blind Review Cast

$$\text{Family}(\text{Main AI}) \neq \text{Family}(\text{Auditor A}) \neq \text{Family}(\text{Auditor B})$$

| Seat & Brand | Audits? | Read-Only Channel | Example Frontier Model | Base Family |
| :--- | :---: | :--- | :--- | :--- |
| <img src="./assets/icons/claude.png" width="18" align="absmiddle" /> **Claude · Main AI** | ❌ Excluded | `Claude Code` | **Claude Opus 5.5** | `anthropic` |
| <img src="./assets/icons/gemini.png" width="18" align="absmiddle" /> **Gemini · Auditor A** | ✅ Blind Audit | `Codex CLI` (`-s read-only`) | **Gemini 4 Carbon** / **GPT-6 Astra** | `google` / `openai` |
| <img src="./assets/icons/codex_badge.png" width="18" align="absmiddle" /> **Codex · Auditor B** | ✅ Blind Audit | `OpenCode CLI` (`--agent plan`) | **MiniMax M3** / **DeepSeek V4.1** | `minimax` / `deepseek` |

*(If any external auditor is disconnected, times out, or shares a base model family, PhysGate aborts immediately—Main AI is strictly forbidden from roleplaying reviewers.)*

---

## Showcase: Physics-Gating a 3D AI Atmospheric River Rollout

Unconstrained neural weather rollouts and naive AI diagnostic scripts routinely introduce **negative-humidity spectral ringing ($q < 0$)**, **flat-Earth Cartesian divergence errors (omitting $\cos\phi$)**, and **subterranean pressure integration over coastal mountains**. Below is PhysGate's full-width audit on a 3D North Pacific Atmospheric River & 300-hPa jet-streak rollout ([`examples/ar_ai_physics_audit/`](./examples/ar_ai_physics_audit/)):

<p align="center">
  <img src="./assets/ar_physics_showcase.png" width="100%" alt="PhysGate Showcase: 3D AI Atmospheric River & Jet-Streak Physics Audit" />
</p>

```bash
# Reproduce all Physics Constraint tests & regenerate the full-width figure:
python -m pip install -e . && python -m pytest -v
python examples/ar_ai_physics_audit/generate_ar_showcase.py
```

---

**Inspired by** *AlphaCodium* (Flow Engineering & Test Anchors) · [`mattpocock/skills`](https://github.com/mattpocock/skills) (Progressive Disclosure, Socratic Questioning & Worktree Slices) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) (Cross-Family Reviewer Independence). Released under the [MIT License](./LICENSE).
