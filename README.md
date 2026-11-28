# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Trigger: Manual Only](https://img.shields.io/badge/Trigger-%2Fphysgate%20%7C%20%24physgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)

**English** · [简体中文](./README_CN.md)

</div>

---

## 12-Second Animated Story

Watch **Claude**, **Gemini**, and **Codex** turn error-prone "vibe-coding" into a physics-verified research workflow:

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate Conceptual Animated Workflow" />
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
| **`REVIEW_BOARD.md`** | **Independent Cross-Family Review Board** — Main AI (**Claude**) spawns a dedicated non-voting **Clerk Sub-Agent** that quotes every blind auditor's critique verbatim (preserving disagreements, zero watering-down). |

</details>

---

## Quick Install & Manual Wake-Up

```bash
npx skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a antigravity -a codex -y
```

| Example Hosts | Manual Wake-Up Command (`/` in Claude Code & Antigravity · `$` in Codex CLI) |
| :--- | :--- |
| <img src="./assets/icons/claude.png" width="16" align="absmiddle" /> **Claude Code** · <img src="./assets/icons/antigravity.png" width="16" align="absmiddle" /> **Antigravity** · <img src="./assets/icons/codex_badge.png" width="16" align="absmiddle" /> **Codex CLI** | `/physgate Audit 3D AI Atmospheric River moisture & energy conservation on our rollout grid` |

> **Model & Host Agnostic**: The hosts and models shown here are **examples only**—PhysGate supports **MiniMax** (e.g., MiniMax M3), **DeepSeek**, **OpenCode**, **Gemini CLI**, and any other agent CLI/IDE or LLM supporting `SKILL.md`, as long as Main AI and the blind auditors belong to **different base model families**.

<details>
<summary><b>Alternative: Zero-Node Symlink (macOS/Linux) &amp; Windows PowerShell Copy</b></summary>

```bash
# Use SSH (git@github.com:oldsixxiaolv/PhysGate.git) if HTTPS git clone is restricted on your network:
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills
for dst in ~/.claude/skills/physgate ~/.gemini/config/skills/physgate ~/.agents/skills/physgate; do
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

## 3-Family Blind Review Cast

$$\text{Family}(\text{Main AI}) \neq \text{Family}(\text{Auditor A}) \neq \text{Family}(\text{Auditor B})$$

| Seat & Brand | Audits? | Read-Only Channel | Example Frontier Model | Base Family |
| :--- | :---: | :--- | :--- | :--- |
| <img src="./assets/icons/claude.png" width="18" align="absmiddle" /> **Claude · Main AI** | ❌ Excluded | `Claude Code` | **Claude Opus 5.5** | `anthropic` |
| <img src="./assets/icons/gemini.png" width="18" align="absmiddle" /> **Gemini · Auditor A** | ✅ Blind Audit | `Gemini CLI` (read-only) | **Gemini 4 Carbon** | `google` |
| <img src="./assets/icons/codex_badge.png" width="18" align="absmiddle" /> **Codex · Auditor B** | ✅ Blind Audit | `Codex CLI` (`-s read-only`) | **GPT-6 / Codex** | `openai` |

> **Tip**: **Auditor A** and **Auditor B** are not limited to Gemini and Codex—you can also plug in heterogeneous models from other distinct families such as **MiniMax** (e.g., **MiniMax M3**), **DeepSeek**, or models invoked via **OpenCode** (`opencode --agent plan`), as long as Main AI, Auditor A, and Auditor B belong to three different base model families (if disconnected or from the same family, PhysGate aborts immediately—zero roleplay).

---

## Showcase: Without vs. With PhysGate (3D Atmospheric River Benchmark)

### The Task (Plain Language + Domain Spec)
- **In plain words**: Measure how much water vapor a giant ocean storm corridor (*Atmospheric River*) carries into a **`2.15 km` coastal mountain range**, and verify that water, energy, and upper-level wind shear obey basic physical conservation laws.
- **Domain spec**: Given a 3D latitude–longitude–pressure dataset `(u, v, T, q, z, p_s)` (`135°E–120°W, 20°N–58°N`, `200–1000 hPa`, coastal ridge `p_s ≈ 765 hPa`), compute **(1) Integrated Vapor Transport (`IVT`)**, **(2) spherical moisture & Moist Static Energy (`MSE`) flux divergence**, and **(3) baroclinic jet thermal-wind shear**.

### Result Gap: Without PhysGate ❌ vs. With PhysGate ✅

| Physical Check | ❌ Without PhysGate (Unconstrained AI) | ✅ With PhysGate (`PC-01..PC-05`) | Why It Matters (Plain Language) |
| :--- | :--- | :--- | :--- |
| **Water cannot be negative** (`q`) | **`-1.5 g/kg`** & `>100%` humidity | **`0 <= q <= q_sat(T, p)`** | AI blindly integrated unphysical negative water vapor |
| **Don't count air inside mountains** (`IVT`) | **`+132.3%` inflated** | **`0.11%` error** | AI ignored the `2.15 km` mountain and integrated underground |
| **Earth is a sphere, not flat** (`∇·IVT`) | **`110.0%` RMS error** | **`2.93%` error** | AI used flat-map `dx, dy`, omitting polar convergence `cos φ` |
| **Energy budget on a sphere** (`∇·MSE`) | **`113.9%` RMS error** | **`0.66%` error** | Same missing `cos φ` metric creates huge phantom energy sinks |
| **Humid air & real latitude** (Thermal Wind) | **`13.0%` error** | **`0.08%` error** | AI silently hardcoded constant `f₀ = 1e-4` and ignored water vapor `T_v` |

<p align="center">
  <img src="./assets/ar_physics_showcase.png" width="100%" alt="Before vs. After PhysGate: Idealized 3D Atmospheric River Diagnostic Benchmark" />
</p>

- **Panel A**: Physics-gated water-vapor river (`Peak IVT = 1135 kg/(m·s)`) + `300-hPa` jet stream, pinpointing where unconstrained AI leaves negative water (`-1.5 g/kg`, red dashed) and overcounts underground mountain air (`+132.3%`, amber oval).
- **Panel B**: Relative errors against independent high-resolution ground truth (red = without PhysGate, green = with PhysGate).
- **Panel C**: Vertical `950–250 hPa` wind-shear profile across the jet core (`36°N, 158°W`) — PhysGate (`0.08%`, green dots) matches hydrostatic truth (white), while unconstrained AI (`13.0%`, red dashed) drifts off due to hardcoded `f₀` and dry `T`.

<details>
<summary><b>For Atmospheric Scientists: Exact Equations, Geostrophic Cancellation &amp; Non-Circular Verification</b></summary>

<br/>

- **Why is the flat-Earth divergence error `>100%` when `1 - cos(40°) ≈ 23%`?** In synoptic-scale geostrophic flow, $\partial_x u_g$ and $\partial_y v_g$ are large and nearly cancel ($\nabla\cdot\mathbf{v}_g = -(\beta/f) v_g$). Omitting the spherical $\cos\phi$ metric in $\nabla\cdot\mathbf{F} = \frac{1}{a\cos\phi}[\partial_\lambda F_\lambda + \partial_\phi(F_\phi\cos\phi)]$ breaks this cancellation, inflating $\nabla\cdot\mathbf{IVT}$ and $\nabla\cdot\mathbf{F}_{\text{MSE}}$ errors to **`110.0%`** and **`113.9%`** — a classic failure mode in LLM-written atmospheric diagnostics.
- **Why `+132.3%` over the coastal ridge?** Without masking levels where $p > p_s(\lambda,\phi)$ (`p_s ≈ 765 hPa` over the `2.15 km` ridge), naive uniform `200–1000 hPa` integration sums the moisture-rich `800–1000 hPa` subterranean levels; exact hydrostatic `dp/g` clipping at $p_s$ reduces the error to **`0.11%`**.
- **Why `13.0%` thermal-wind bias?** At `36°N`, $f(\phi) = 2\Omega\sin\phi = 8.57\times 10^{-5}\ \text{s}^{-1}$ (not the hardcoded textbook $f_0 = 10^{-4}\ \text{s}^{-1}$), and sharp AR moisture gradients make $\partial T_v/\partial y$ materially different from dry $\partial T/\partial y$ in `750–950 hPa`.
- **Non-circular benchmark transparency**: [`examples/ar_ai_physics_audit/`](./examples/ar_ai_physics_audit/) constructs an idealized, hydrostatically & geostrophically balanced 3D field (`1.0°×0.5°`, 33 pressure levels) and evaluates all reference truths **independently** on a `2×`-refined horizontal / `5-hPa` vertical fine grid (zero circular self-checks; reproduces in `~2 s`).

</details>

```bash
# Reproduce all 5 non-circular Physics Constraint tests & regenerate the figure:
python -m pip install -e . && python -m pytest -v
python examples/ar_ai_physics_audit/generate_ar_showcase.py
```

---

**Inspired by** *AlphaCodium* (Flow Engineering & Test Anchors) · [`mattpocock/skills`](https://github.com/mattpocock/skills) (Progressive Disclosure, Socratic Questioning & Worktree Slices) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) (Cross-Family Reviewer Independence). Released under the [MIT License](./LICENSE).
