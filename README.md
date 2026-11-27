# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Trigger: Manual Only](https://img.shields.io/badge/Trigger-%2Fphysgate%20%7C%20%24physgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)
[![Physics Suite: 5/5 Passed](https://img.shields.io/badge/Bolton_1980_Suite-5%2F5_PASS-22C55E?style=flat-square&labelColor=0F172A)](./docs/VERIFICATION.md)
[![Architecture: Progressive Disclosure](https://img.shields.io/badge/Context-Progressive_Disclosure-A78BFA?style=flat-square&labelColor=0F172A)](./skills/physgate/references/)

**English** · [简体中文](./README_CN.md) · [Live Walkthrough](#live-session-walkthrough) · [Why PhysGate](#why-physgate) · [7-Stage Pipeline](#workflow-architecture-stage-1--stage-7) · [Install](#installation--wake-up) · [3-Family Audit](#heterogeneous-external-reviewer-setup-stage-5) · [CAPE Benchmark](#reference-demo-atmospheric-convection-cape--virtual-temperature) · [Verification Logs](./docs/VERIFICATION.md)

</div>

---

## Live Session Walkthrough

Watch what happens from the moment a researcher types `/physgate` to the final verified deliverable—**zero premature code, zero multiple-choice shortcuts, isolated Git worktrees, and cross-family blind peer review**:

<p align="center">
  <img src="./assets/terminal_demo.svg" width="100%" alt="PhysGate Live Terminal Session Walkthrough" />
</p>

---

## Why PhysGate?

When researchers ask AI agents to write numerical diagnostics or physical solvers, four silent failure modes routinely corrupt scientific results behind clean-looking code:

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>1. Zero-Default Socratic Gate (<code>GATE 1</code>)</h3>
      <p><b>Unguided AI:</b> Quietly guesses steady-state, hydrostatic balance, coarse forward-step sums, or unit conventions.</p>
      <p><b>PhysGate:</b> Cross-checks literature equations, units, and grid bounds; flags every conflict or unstated assumption for explicit human ruling, appended verbatim in real time to <code>QA_RAW.md</code>.</p>
    </td>
    <td width="50%" valign="top">
      <h3>2. Open Dual-Register Questions</h3>
      <p><b>Unguided AI:</b> Nudges researchers into rubber-stamping defaults via <i>"Recommended: Option A"</i> or inline <code>(a)/(b)</code> menus.</p>
      <p><b>PhysGate:</b> Pairs a rigorous <b>Technical</b> formulation with a <b>Plain-Language</b> physical intuition on every question—<b>zero recommended answers, zero choice menus</b>.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>3. Non-Circular Physics Anchors (<code>PC-XX</code>)</h3>
      <p><b>Unguided AI:</b> Writes watered-down <code>tol = 10.0</code> checks, vacuous zero assertions, or uses its own buggy output as "ground truth."</p>
      <p><b>PhysGate:</b> Co-designs conservation laws, analytical limits, and published/differential benchmarks at <code>GATE 3a/3b</code>, freezes <code>SPEC.md</code>, and enforces non-circular automated tests.</p>
    </td>
    <td width="50%" valign="top">
      <h3>4. Cross-Family Read-Only Blind Audit</h3>
      <p><b>Unguided AI:</b> Grades its own code or feeds a flattering self-summary to a same-family reviewer.</p>
      <p><b>PhysGate:</b> Feeds <b>pure raw file paths</b> in explicit read-only mode to <b>&ge;2 external models from pairwise-distinct foundation families</b>, quoted verbatim by a non-voting Clerk subagent with mandatory delta review on any post-review edit.</p>
    </td>
  </tr>
</table>

> **Manual-Only Invocation Lock**: Verified via `disable-model-invocation: true` in [`SKILL.md`](./skills/physgate/SKILL.md) (Claude Code) and `policy.allow_implicit_invocation: false` in [`agents/openai.yaml`](./skills/physgate/agents/openai.yaml) (Codex CLI); host-level implicit-suppression specification guarantees on third-party hosts such as OpenCode/Antigravity are marked `待核` (see [`docs/VERIFICATION.md`](./docs/VERIFICATION.md)).

---

## Workflow Architecture (Stage 1 → Stage 7)

<p align="center">
  <img src="./assets/pipeline_architecture.svg" width="100%" alt="PhysGate 3-Phase Progressive-Disclosure Pipeline" />
</p>

<details>
<summary><b>Expand Complete 7-Stage Gate-by-Gate Mermaid State Graph &amp; Progressive Disclosure Layout</b></summary>

<br/>

```mermaid
flowchart TD
    Start(["Invoke /physgate (or $physgate) + Research Micro-Task + Reference Paths"]) --> S1

    subgraph Align ["Phase I: Socratic Alignment & Physics Anchoring"]
        S1["Stage 1: Self-Check Literature Facts + Ask Open Dual-Register Questions<br/>(Real-time verbatim append to QA_RAW.md; NO recommended choices)"]
        G1{"GATE 1: Human Answers One-by-One<br/>Any Literature Conflict or Unstated Assumption?"}
        S1 --> G1
        G1 -- "Conflict / Unstated Assumption (Zero Guessing)" --> S1
        G1 -- "All Decisions Explicitly Ruled by Human" --> S2

        S2["Stage 2: Present Initial Research Design<br/>(Technical + Concise Plain Versions + Rejected Alternatives)"]
        G2{"GATE 2: Human Approves Design?"}
        S2 --> G2
        G2 -- "Revise" --> S1
        G2 -- "Approved" --> S3a

        S3a["Stage 3a: Propose Candidate Physical Constraints (PC-XX) & Tolerances<br/>Ask Human to Refine / Add Underlying Physical Laws"]
        G3a{"GATE 3a: Human Replies on Constraints"}
        S3a --> G3a
        G3a --> S3b["Stage 3b: Present Final Research Design + Physics Constraint Table"]
        G3b{"GATE 3b: Final Human Sign-Off"}
        S3b --> G3b
        G3b -- "Adjust" --> S3a
        G3b -- "Signed Off! Freeze Immediately" --> Freeze["Stage 3c: Freeze & Echo Paths of Baseline Files<br/>1. SPEC.md (Final Contract)<br/>2. QA_RAW.md (Frozen Pre-Implementation Transcript)"]
    end

    subgraph Build ["Phase II: Lightweight Slicing & Isolated Implementation"]
        Freeze --> S4a["Stage 4a: Generate TICKETS.md (Strictly 2-4 Dependent Vertical Slices)"]
        S4a --> S4b["Stage 4b: Commit Frozen Baseline on New Integration Branch<br/>Build Every Slice in Its Own Isolated git worktree & Merge"]
        S4b --> S4c["Stage 4c: Encode PC-XX as Non-Circular Automated Tests<br/>Run V1 Pipeline & Save Verified Test Logs"]
    end

    subgraph Review ["Phase III: Heterogeneous Blind Review & Double Closed-Loop"]
        S4c --> CheckExt{"Preflight Check: All Configured Reviewers (>=2) Online &<br/>Pairwise-Distinct Foundation Model Families"}
        CheckExt -- "Disconnected / Timeout / Same Family" --> Abort(["FAIL-CLOSED ABORT!<br/>Report Exact Error — Roleplay Strictly Forbidden"])
        CheckExt -- "Verified + Logged" --> S5a["Stage 5a: Feed Pure Raw File Paths in Explicit Read-Only Mode<br/>Archive Raw Outputs & Write Verbatim to REVIEW_BOARD.md<br/>(Audits Both Code AND Watered-Down Physics Tests)"]
        S5a --> S5b["Stage 5b: Non-Voting Clerk Subagent Quotes & Categorizes Findings<br/>(Cross-Checks Raw Files, No Softening, Disagreements Verbatim Side-by-Side)"]
        S5b --> S6["Stage 6: Fix Tests & Code (No Tolerance Loosening)<br/>Mandatory External Read-Only Delta Review + Re-run All Physics Tests"]
        S6 --> G4{"GATE 4: Human Reviews Process & Results<br/>Adds Missing / Overlooked Physical Conditions"}
        G4 -- "New Physics Conditions Added" --> S7["Stage 7: Real-Time Verbatim Append to QA_RAW.md + Amend SPEC.md & Tests<br/>Fix Code + External Delta Review + Re-run Full Test Suite & Paste Logs"]
        S7 --> Done(["Verified Scientific Deliverable"])
        G4 -- "Accepted" --> Done
    end
```

### Progressive Disclosure Package Tree (`SKILL.md` ~53 lines)

`SKILL.md` stays compact so the executing agent loads downstream specifications and templates **only when the corresponding Stage Gate unlocks**:

```text
PhysGate/
├── .claude-plugin/                        # Claude Code plugin & marketplace manifests
├── .codex-plugin/                         # Codex CLI plugin manifest ("skills": "./skills/")
├── assets/                                # Animated bilingual SVGs & live-verified 240-DPI PNGs
├── docs/VERIFICATION.md                   # Unedited host, packaging, positive & negative wake-up logs
├── examples/cape_virtual_temp/            # Standalone Bolton (1980) CAPE/Tv solver, CSV, pytest & figure generators
├── skills/
│   └── physgate/                          # Self-contained skill package
│       ├── SKILL.md                       # Entrypoint: disable-model-invocation: true + 7 Stage Gates
│       ├── agents/openai.yaml             # Codex policy: allow_implicit_invocation: false
│       ├── references/
│       │   ├── 01-socratic-questioning.md # Dual-register open Q&A, conflict triggers & real-time QA_RAW
│       │   ├── 02-constraints-spec-tickets.md # 5-axis physics anchors, safe branch baseline & worktrees
│       │   └── 03-independent-review.md   # Read-only raw-path protocol, lineage check, Clerk & delta review
│       └── templates/
│           ├── SPEC.template.md           # Frozen contract template
│           ├── TICKETS.template.md        # 2-4 tracer-bullet slice graph template
│           └── REVIEW_BOARD.template.md   # Unprefilled blind review board & Clerk verbatim synthesis
├── pyproject.toml                         # Setuptools build config & Python >=3.10 dependencies
├── LICENSE                                # MIT License
├── README.md                              # English documentation (default)
└── README_CN.md                           # Chinese documentation (简体中文)
```

</details>

---

## Installation & Wake-Up

See [`docs/VERIFICATION.md`](./docs/VERIFICATION.md) for the dated test matrix and unedited CLI outputs across `Claude Code 2.1.263`, `codex-cli 0.172.0`, `opencode v2.4.2`, and `npx skills`. Pick **one** installation method per agent:

### Option A: Install via `skills` CLI (Links `.agents/skills` & Symlinks Claude Code)

```bash
# 1. From a local clone (empirically verified in docs/VERIFICATION.md):
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
npx skills@latest add ~/Developer/PhysGate -s physgate -a claude-code -a codex -a opencode -y

# 2. Direct GitHub slug or user-global (-g) install
# (remote --list verified; full remote slug & -g install marked 待核 until final release push to origin/main):
npx skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a codex -a opencode -y
npx skills@latest add oldsixxiaolv/PhysGate -g -s physgate -y
```

### Option B: Safe Symlink or Copy (Zero Node/NPM Dependency)

```bash
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate

# macOS / Linux — Safe symlink (backs up any existing non-symlink directory or file instead of deleting it):
mkdir -p ~/.claude/skills ~/.agents/skills
for dst in ~/.claude/skills/physgate ~/.agents/skills/physgate; do
  [ -L "$dst" ] && rm "$dst"
  [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
  ln -s ~/Developer/PhysGate/skills/physgate "$dst"
done
# (Prefer a standalone copy? Replace `ln -s` with `cp -R`.)
```

<details>
<summary><b>Windows PowerShell Installation &amp; Plugin Manifest Notes</b></summary>

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.claude\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.agents\skills\physgate"
```

Plugin manifests in `.claude-plugin/` and `.codex-plugin/` are validated against local schemas; end-to-end remote marketplace installation via `claude plugin marketplace add` / `codex plugin add` is marked `待核` until release push.

</details>

### Manual Wake-Up Syntax

| Agent Host | Skill Discovery Path | Verified Wake-Up Command |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/skills/physgate` | `/physgate Compute parcel CAPE & virtual temperature boost on ./examples/cape_virtual_temp/data/sounding.csv using Bolton (1980)` |
| **OpenCode / Antigravity** | `~/.agents/skills/physgate` | `/physgate Compute parcel CAPE & virtual temperature boost on ./examples/cape_virtual_temp/data/sounding.csv using Bolton (1980)` |
| **Codex CLI** | `~/.agents/skills/physgate` | `$physgate Compute parcel CAPE & virtual temperature boost on ./examples/cape_virtual_temp/data/sounding.csv using Bolton (1980)` |

---

## Heterogeneous External Reviewer Setup (Stage 5)

Stage 5 requires **all configured external reviewers (minimum 2)** to succeed in **explicit read-only mode** and belong to **pairwise-distinct foundation model families** (e.g., `anthropic`, `google`, `minimax`, `openai`, `deepseek`, `xai`, `qwen`, `moonshot`, `zhipu`):

$$\text{Family}(\text{Main AI}) \neq \text{Family}(\text{Reviewer A}), \quad \text{Family}(\text{Main AI}) \neq \text{Family}(\text{Reviewer B}), \quad \text{Family}(\text{Reviewer A}) \neq \text{Family}(\text{Reviewer B})$$

> **Transport ≠ Foundation Family**: CLI wrappers (`OpenCode`, `Codex`, `Claude Code`), API proxies, and fine-tuned/distilled derivatives must be classified by their **underlying base model family**, never by the CLI binary name. Opaque proxies with unverified base lineage count as `unknown` and trigger an immediate **fail-closed abort**—roleplay is strictly forbidden.

*(Frontier model names below are illustrative; resolve exact CLI model IDs and `<provider>/<model>` prefixes against your host's live model inventory.)*

| Role | Audits Code? | Host / Read-Only Transport | Example Frontier Model (Resolve ID via Host Inventory) | Foundation Family |
| :--- | :---: | :--- | :--- | :--- |
| **Main AI (Executor)** | ❌ Excluded | `Claude Code` | **Claude Opus 5.5** (`<your-anthropic-model-id>`) | `anthropic` |
| **Reviewer A** | ✅ Blind Review | `Codex CLI` (`-s read-only`) | **Gemini 4 Carbon** or **GPT-6 Astra** (`<your-reviewer-model-id>`) | `google` or `openai` |
| **Reviewer B** | ✅ Blind Review | `OpenCode CLI` (`--agent plan`) | **MiniMax M3** or **DeepSeek V4.1** (`<provider>/<model-id>`) | `minimax` or `deepseek` |

```bash
# 1. Verify Codex CLI read-only execution & inspect reported model header:
codex exec -s read-only -m <your-reviewer-model-id> "Reply with OK"

# 2. List configured OpenCode models & verify read-only plan-agent execution:
opencode models
opencode run --agent plan -m <provider>/<model-id> "Reply with OK"
```

---

## Reference Demo: Atmospheric Convection (`CAPE` & Virtual Temperature)

[`examples/cape_virtual_temp/`](./examples/cape_virtual_temp/) provides a standalone reference benchmark demonstrating the physics checks PhysGate enforces on an atmospheric thermodynamics micro-task: **computing pseudoadiabatic CAPE/CIN from Bolton (1980) on the canonical 20-level [`data/sounding.csv`](./examples/cape_virtual_temp/data/sounding.csv) profile and quantifying the Virtual Temperature Correction ($T_v$).**

| Physics Anchor | What It Verifies on Disk | Measured Benchmark Result |
| :--- | :--- | :--- |
| **`PC-01` & `PC-04`**<br>20-Level CSV & $T_v$ Boost | Exact rational $T_v$ vs. dry-bulb $T$, supersaturation noise clamping, `e_s >= p` boiling rejection, cold stratospheric ascent to `40 hPa` | **`3018 J/kg`** (`CIN = -67`) vs. dry-bulb **`2740 J/kg`** (`CIN = -155`) → **`+278 J/kg` (`+10.1%`)** boost (`-9.2%` bias vs. $T_v$ when omitted); coarse 100-hPa dry-bulb step sum gives **`3210 J/kg`** (`+193 J/kg` / `+6.4%` net error) |
| **`PC-02`**<br>Dry & Cloud-Layer Neutrality | Fundamental `R_d / c_pd` dry limit + independent `DOP853`-ODE saturated cloud ascent (`950 → 250 hPa`) + sub-picokelvin deadband | Dry `KAPPA_D` rounding gap **`0.0028 K`** (`< 0.01 K`); independent ODE saturated cloud residual **`0.024 K`** (`< 0.05 K`, `CAPE = 1.17 < 5.0 J/kg`, post-hoc bounds disclosed) |
| **`PC-03`**<br>Smithsonian & RK8 ODE | Published Smithsonian Meteorological Tables `e_s(T)` (`0, 20, 30 °C`), Eq. (21)/(22) LCL identity, and Kirchhoff linear-$L_v(T)$ `DOP853` ODE | Smithsonian `|Δe_s| < 0.03 hPa`; LCL `rel_err < 2.5e-3`; sign-changing ODE residual (`+0.009 K` near `700 hPa`, `0 K` near `500 hPa`, `-0.025 K` near `300 hPa`; `max |ΔT| = 0.025 K` within post-hoc `±0.050 K` band) |
| **`PC-05`**<br>Multi-Layer Subsidence Cap | Exact piecewise zero-crossing integral across two positive buoyancy layers separated by an elevated inversion (`590 hPa`) | Full 2-layer integration recovers **`2854 J/kg`** vs. **`189 J/kg`** when naively stopping at the 1st EL (**`-2666 J/kg` / `-93.4%` missed**) |

<p align="center">
  <img src="./assets/cape_virtual_temp_demo.png" width="100%" alt="PhysGate CAPE & Virtual Temperature Diagnostics" />
</p>

<p align="center">
  <img src="./assets/physgate_verification_summary.png" width="100%" alt="PhysGate Verification & Pitfall Audit" />
</p>

Run the physics suite inside an activated **Python >= 3.10** environment (`conda` / `venv` / `uv` — note that stock macOS `/usr/bin/python3` is `3.9.6` and lacks `numpy`, `scipy`, `matplotlib`, `pytest`) and render figures/SVGs to a temporary directory without mutating tracked assets:

```bash
# Inside an activated Python >= 3.10 environment (verify with `python -V`):
python -m pip install -e .
python -m pytest -v
python examples/cape_virtual_temp/generate_figures.py --out-dir /tmp/physgate_figs
python examples/cape_virtual_temp/generate_readme_svgs.py --out-dir /tmp/physgate_figs
```

---

## Inspirations & Acknowledgments

- **AlphaCodium (*Ridnik et al., 2024 — From Prompt Engineering to Flow Engineering*)**: Multi-stage **Flow Engineering** and executable **Test Anchors** grounded in physical invariants.
- **Matt Pocock's Agent Skills ([`mattpocock/skills`](https://github.com/mattpocock/skills))**: **Progressive Disclosure** (`writing-for-agents`), frontier design-tree questioning (`/grill-me`, adapted into open dual-register prompts with zero recommended choices), and **2–4 Tracer-Bullet vertical slices** (`/to-tickets`) built unconditionally in isolated `git worktree` branches (`/implement-spec`).
- **ARIS — Auto-claude-code-research-in-sleep ([`wanshuiyin/Auto-claude-code-research-in-sleep`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep))**: **Reviewer Independence Protocol**, tightened into **Main-AI exclusion + ≥2 pairwise-distinct foundation model families + anti-watering test audit + an independent non-voting Clerk subagent** that quotes findings verbatim and preserves disagreements side-by-side.

---

## License

Released under the [MIT License](./LICENSE).
