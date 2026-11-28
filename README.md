# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Trigger: Manual Only](https://img.shields.io/badge/Trigger-%2Fphysgate%20%7C%20%24physgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)
[![Physics Suite: 5/5 Passed](https://img.shields.io/badge/Bolton_1980_Suite-5%2F5_PASS-22C55E?style=flat-square&labelColor=0F172A)](./docs/VERIFICATION.md)
[![Architecture: Progressive Disclosure](https://img.shields.io/badge/Context-Progressive_Disclosure-A78BFA?style=flat-square&labelColor=0F172A)](./skills/physgate/references/)

**English** · [简体中文](./README_CN.md) · [10s Story](#10-second-story) · [Visual Workflow](#visual-workflow) · [Quick Install](#quick-install) · [3-Family Cast](#3-family-blind-review-cast) · [Visual Proof](#visual-physics-proof-bolton-1980-cape) · [Logs](./docs/VERIFICATION.md)

</div>

---

## 10-Second Story

No walls of text—watch **Clawd**, **Gemini ✦**, and **Codex `[ ]`** turn an error-prone "vibe-coded" atmospheric script into a physics-verified deliverable:

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 10-Second Cute Animated Story" />
  <br/>
  <sub>Autoplay GIF above · <a href="./assets/physgate_story.mp4">Download / Watch Crisp H.264 MP4 Video</a> · <a href="./assets/terminal_demo.svg">View Raw Terminal Replay SVG</a></sub>
</div>

---

## Visual Workflow

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 4-Act Mascot Workflow" />
</p>

<details>
<summary><b>Why these 4 acts? + Full 7-Stage Mermaid Graph &amp; Package Tree</b></summary>

<br/>

| Vibe-Coding Failure | PhysGate Rule |
| :--- | :--- |
| Guesses steady-state / dry-bulb / grid steps | **`GATE 1` Open Dual-Register Q&A** (`Technical` + `Plain`, **0 choice menus**), logged live to `QA_RAW.md` |
| Paper-only invariants & circular self-tests | **`GATE 3a/3b` Non-Circular `PC-XX` Tests**, frozen in `SPEC.md` before coding |
| Subagents overwrite files on one branch | **Strictly `2–4` slices (`TICKETS.md`)**, every slice built in its own `git worktree` |
| Executor grades its own code | **Read-only raw file paths** audited by **≥2 distinct base model families** + non-voting verbatim **Clerk** + mandatory delta review |

```mermaid
flowchart LR
    S1["Stage 1–2: Open Dual-Register Q&A<br/>+ Dual Design (GATE 1–2)"] --> S3["Stage 3: Co-Design PC-XX<br/>Freeze SPEC.md & QA_RAW.md (GATE 3a/3b)"]
    S3 --> S4["Stage 4: 2–4 Slices (TICKETS.md)<br/>Isolated git worktrees + Pytest V1"]
    S4 --> S5["Stage 5: >=2 Read-Only Reviewers<br/>(Distinct Base Families; Fail-Closed)<br/>+ Verbatim Clerk -> REVIEW_BOARD.md"]
    S5 --> S67["Stages 6–7: Fix + Mandatory Delta Review<br/>+ Human GATE 4 + Full Pytest Re-Run"]
```

```text
PhysGate/
├── assets/                     # Mascot SVGs, 10s story GIF/MP4 & live 240-DPI benchmark plots
├── docs/VERIFICATION.md        # Unedited CLI install, wake-up & multi-Python test records
├── examples/cape_virtual_temp/ # Bolton (1980) CAPE/Tv solver, CSV, pytest & visual generators
└── skills/physgate/            # SKILL.md (~53 lines) + agents/openai.yaml + references/ + templates/
```

</details>

---

## Quick Install

```bash
# Verified end-to-end from GitHub & local clone (see docs/VERIFICATION.md):
npx skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a codex -a opencode -y
```

| Host | Wake-Up Command (Manual-Only Lock Enabled) |
| :--- | :--- |
| **Claude Code** | `/physgate Compute parcel CAPE & Tv boost on ./examples/cape_virtual_temp/data/sounding.csv using Bolton (1980)` |
| **OpenCode / Antigravity** | `/physgate Compute parcel CAPE & Tv boost on ./examples/cape_virtual_temp/data/sounding.csv using Bolton (1980)` |
| **Codex CLI** | `$physgate Compute parcel CAPE & Tv boost on ./examples/cape_virtual_temp/data/sounding.csv using Bolton (1980)` |

> Manual-only lock verified via `disable-model-invocation: true` ([`SKILL.md`](./skills/physgate/SKILL.md)) and `allow_implicit_invocation: false` ([`agents/openai.yaml`](./skills/physgate/agents/openai.yaml)); host-level implicit-suppression spec on OpenCode/Antigravity, `-g` global install, and marketplace plugin install are marked `待核` in [`docs/VERIFICATION.md`](./docs/VERIFICATION.md).

<details>
<summary><b>Zero-Node Safe Symlink (macOS/Linux) &amp; Windows PowerShell Copy</b></summary>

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

$$\text{Family}(\text{Main AI}) \neq \text{Family}(\text{Reviewer A}) \neq \text{Family}(\text{Reviewer B})$$

| Mascot & Seat | Audits? | Read-Only CLI | Example Frontier Model *(resolve ID via host `models`)* | Base Family |
| :--- | :---: | :--- | :--- | :--- |
| **Clawd · Main AI** | ❌ Excluded | `Claude Code` | **Claude Opus 5.5** (`<your-anthropic-model-id>`) | `anthropic` |
| **Gemini ✦ · Reviewer A** | ✅ Blind Audit | `Codex CLI` (`-s read-only`) | **Gemini 4 Carbon** / **GPT-6 Astra** (`<your-reviewer-model-id>`) | `google` / `openai` |
| **Codex `[ ]` · Reviewer B** | ✅ Blind Audit | `OpenCode CLI` (`--agent plan`) | **MiniMax M3** / **DeepSeek V4.1** (`<provider>/<model-id>`) | `minimax` / `deepseek` |

*(Wrappers/proxies are classified strictly by underlying base lineage; unknown lineage or disconnect triggers an immediate fail-closed abort—zero roleplay.)*

---

## Visual Physics Proof: Bolton (1980) CAPE

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="./assets/cape_virtual_temp_demo.png" width="100%" alt="CAPE & Virtual Temperature Sounding" />
      <p align="center"><sub><b>20-Level CSV Sounding:</b> <code>CAPE_Tv = 3018 J/kg</code> vs. dry-bulb <code>2740 J/kg</code> (<code>+278 J/kg</code> / <code>+10.1%</code> boost) &amp; 2-layer cap recovery (<code>2854</code> vs. <code>189 J/kg</code>).</sub></p>
    </td>
    <td width="50%" valign="top">
      <img src="./assets/physgate_verification_summary.png" width="100%" alt="PhysGate Pitfall & RK8 ODE Audit" />
      <p align="center"><sub><b>Pitfall &amp; ODE Check:</b> Catches <code>+6.4%</code> coarse-step error &amp; verifies Kirchhoff <code>DOP853</code> ODE consistency (<code>+0.009 K</code> to <code>-0.025 K</code> within <code>±0.050 K</code>).</sub></p>
    </td>
  </tr>
</table>

```bash
# Reproduce in an activated Python >= 3.10 environment (conda / venv / uv):
python -m pip install -e . && python -m pytest -v
python examples/cape_virtual_temp/generate_figures.py --out-dir /tmp/physgate_out
```

<details>
<summary><b>Expand Exact PC-01..PC-05 Benchmark Numbers &amp; Independence Disclosures</b></summary>

<br/>

- **`PC-01` & `PC-04` (20-Level [`sounding.csv`](./examples/cape_virtual_temp/data/sounding.csv))**: $\text{CAPE}_{T_v} = 3018\ \text{J/kg}$ ($\text{CIN}_{T_v} = -67$) vs. dry-bulb $2740\ \text{J/kg}$ ($\text{CIN}_T = -155$, $-9.2\%$ bias vs. $T_v$); coarse 100-hPa dry-bulb step sum gives $3210\ \text{J/kg}$ ($+193\ \text{J/kg}$ / $+6.4\%$ net error); includes `e_s >= p` boiling rejection and `40 hPa` cold stratospheric ascent.
- **`PC-02` (Dry & Cloud Neutrality)**: Fundamental `R_d / c_pd` dry limit (`0.0028 K < 0.01 K`, `CAPE = 0.40 < 0.5 J/kg`) + independent `DOP853`-ODE saturated cloud environment (`950 → 250 hPa`, `max |ΔT| = 0.024 K < 0.05 K`, `CAPE = 1.17 < 5.0 J/kg`, post-hoc bounds disclosed) + sub-picokelvin deadband check.
- **`PC-03` (Smithsonian & Differential ODE)**: Published Smithsonian `e_s(T)` (`0, 20, 30 °C`, `< 0.03 hPa`), Eq. (21)/(22) LCL identity (`rel_err < 2.5e-3`), and sign-changing residual (`+0.009 K` near `700 hPa`, `0 K` near `500 hPa`, `-0.025 K` near `300 hPa` inside post-hoc `±0.050 K` band).
- **`PC-05` (Elevated Cap)**: Full 2-layer positive buoyancy recovers `2854 J/kg` vs. `189 J/kg` (`-2666 J/kg` / `-93.4%` missed at 1st EL).

</details>

---

**Inspired by** *AlphaCodium* (Flow Engineering & Test Anchors) · [`mattpocock/skills`](https://github.com/mattpocock/skills) (Progressive Disclosure, Socratic Frontier & Worktree Slices) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) (Cross-Family Reviewer Independence). Released under the [MIT License](./LICENSE).
