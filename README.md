# PhysGate — Turn AI into a Physicist

**English** | [简体中文](./README_CN.md)

> **Stop vibe-coding equations.** Force AI coding agents to question unstated approximations, anchor conservation laws in non-circular tests, isolate every slice in its own Git worktree, and pass blind cross-family peer review.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Invocation: Manual Only](https://img.shields.io/badge/Trigger-%2Fphysgate%20%7C%20%24physgate-orange.svg)](./skills/physgate/SKILL.md)
[![Architecture: Progressive Disclosure](https://img.shields.io/badge/Architecture-Progressive%20Disclosure-success.svg)](./skills/physgate/references/)

---

## Why PhysGate?

When researchers ask AI to write numerical diagnostics or physical solvers, four failure modes routinely corrupt results behind clean-looking code:

| Failure Mode in Unguided AI | What PhysGate Enforces Instead |
| :--- | :--- |
| **1. Silent Approximations** — AI quietly guesses steady-state, hydrostatic balance, coarse grid step sums, or unit conventions. | **Zero-Default Socratic Gate (`GATE 1`)**: Flags every conflict with reference equations/units and every unstated physical assumption for explicit human ruling, logged verbatim in real time to `QA_RAW.md`. |
| **2. Multiple-Choice Laziness** — Pre-packaged *"Recommended: Option A"* prompts or inline `(a)/(b)` menus nudge researchers into rubber-stamping AI defaults. | **Open Dual-Register Questions**: Every question pairs a **Technical** formulation with a **Plain-Language** physical intuition—**zero recommended answers, zero choice menus**. |
| **3. Paper-Only Physics & Watered-Down Tests** — AI writes `tol = 10.0` assertions, vacuous zero checks, or copies its own buggy output as "ground truth." | **Executable Non-Circular Physics Anchors (`PC-XX`)**: Conservation laws, analytical limits, and published/differential benchmarks must pass in code with pasted logs. |
| **4. Echo-Chamber Self-Review** — The executor grades its own code or feeds a polished summary to a same-family reviewer. | **Zero-Contamination Blind Review (`REVIEW_BOARD.md`)**: Raw file paths only—audited in read-only mode by **≥2 external models from pairwise-distinct foundation families**, quoted verbatim by a non-voting Clerk subagent, with mandatory delta review on any post-review edits. |

> **Manual-Only Invocation**: Verified via `disable-model-invocation: true` in [`SKILL.md`](./skills/physgate/SKILL.md) (Claude Code) and `policy.allow_implicit_invocation: false` in [`agents/openai.yaml`](./skills/physgate/agents/openai.yaml) (Codex CLI); implicit-suppression semantics on third-party hosts such as OpenCode/Antigravity are marked `待核` (see [`docs/VERIFICATION.md`](./docs/VERIFICATION.md)).

---

## Inspirations & Acknowledgments

PhysGate synthesizes three proven paradigms and adapts them for quantitative physical sciences:

- **AlphaCodium (*Ridnik et al., 2024 — From Prompt Engineering to Flow Engineering*)**: Replaces single-shot code generation with multi-stage **Flow Engineering** and executable **Test Anchors** grounded in physical invariants.
- **Matt Pocock's Agent Skills ([`mattpocock/skills`](https://github.com/mattpocock/skills))**: Adopts **Progressive Disclosure** (`writing-for-agents`, preventing premature code generation), design-tree frontier questioning (`/grill-me`, redesigned here to remove recommended choices and add dual-register technical/plain prompts), and **2–4 Tracer-Bullet vertical slices** (`/to-tickets`) built unconditionally in isolated `git worktree` branches (`/implement-spec`).
- **ARIS — Auto-claude-code-research-in-sleep ([`wanshuiyin/Auto-claude-code-research-in-sleep`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep))**: Adapts the **Reviewer Independence Protocol** (unfiltered raw artifact paths) and tightens it into **Main-AI exclusion + ≥2 pairwise-distinct foundation model families + dedicated anti-watering test audit + an independent non-voting Clerk subagent** that quotes every finding verbatim and preserves disagreements side-by-side.

---

## Workflow Architecture (Stage 1 → Stage 7)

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

---

## Progressive Disclosure Repository Layout

`SKILL.md` stays compact (~55 lines) so the executing agent loads downstream specifications and templates **only when the corresponding Stage Gate unlocks**:

```text
PhysGate/
├── .claude-plugin/                        # Claude Code plugin & marketplace manifests
├── .codex-plugin/                         # Codex CLI plugin manifest ("skills": "./skills/")
├── assets/                                # High-DPI diagnostic figures generated by live checks
├── docs/VERIFICATION.md                   # Dated host, CLI version, positive & negative wake-up logs
├── examples/cape_virtual_temp/            # Standalone Bolton (1980) CAPE/Tv demo, CSV & pytest suite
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
├── pyproject.toml                         # Declared minimal Python >=3.10 dependencies & pytest config
├── LICENSE                                # MIT License
├── README.md                              # English documentation (default)
└── README_CN.md                           # Chinese documentation (简体中文)
```

---

## Installation & Wake-Up

See [`docs/VERIFICATION.md`](./docs/VERIFICATION.md) for the dated test matrix and verbatim CLI excerpts across `Claude Code 2.1.263`, `codex-cli 0.172.0`, `opencode v2.4.2`, and `npx skills`. Pick **one** installation method per agent:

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

```powershell
# Windows PowerShell — Standalone copy:
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.claude\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.agents\skills\physgate"
```

*(Plugin manifests in `.claude-plugin/` and `.codex-plugin/` are validated against local schemas; end-to-end remote marketplace installation via `claude plugin marketplace add` / `codex plugin add` is marked `待核` until release push.)*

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

### Example Pairwise-Distinct Frontier Triad

*(Model IDs below are illustrative; resolve exact model IDs and `<provider>/<model>` prefixes against your host's live model inventory.)*

| Role | Audits Code? | Host / Read-Only Transport | Example Frontier Model (Resolve ID via Host Inventory) | Foundation Family |
| :--- | :---: | :--- | :--- | :--- |
| **Main AI (Executor)** | ❌ Excluded | `Claude Code` | **Claude Opus 5.5** (`<your-anthropic-model-id>`) | `anthropic` |
| **Reviewer A** | ✅ Blind Review | `Codex CLI` (`-s read-only`) | **Gemini 4 Carbon** or **GPT-6 Astra** (`<your-reviewer-model-id>`) | `google` or `openai` |
| **Reviewer B** | ✅ Blind Review | `OpenCode CLI` (`--agent plan`) | **MiniMax M3** or **DeepSeek V4.1** (`<provider>/<model-id>`) | `minimax` or `deepseek` |

Preflight read-only connectivity check:

```bash
# 1. Verify Codex CLI read-only execution & inspect reported model header:
codex exec -s read-only -m <your-reviewer-model-id> "Reply with OK"

# 2. List configured OpenCode models & verify read-only plan-agent execution:
opencode models
opencode run --agent plan -m <provider>/<model-id> "Reply with OK"
```

---

## Reference Demo: Atmospheric Convection (`CAPE` & Virtual Temperature)

[`examples/cape_virtual_temp/`](./examples/cape_virtual_temp/) provides a standalone reference benchmark illustrating the physics checks PhysGate enforces on an atmospheric thermodynamics micro-task: **computing pseudoadiabatic CAPE/CIN from Bolton (1980) on the canonical 20-level [`data/sounding.csv`](./examples/cape_virtual_temp/data/sounding.csv) profile and quantifying the Virtual Temperature Correction ($T_v$).**

- **Canonical 20-Level CSV Diagnostics (`PC-01`, `PC-02`, `PC-04`)**: Verified CAPE with exact virtual temperature is **`3018 J/kg`** (`CIN = -67 J/kg`) vs. **`2740 J/kg`** (`CIN = -155 J/kg`) with dry-bulb temperature—a **`+278 J/kg` (`+10.1%`)** buoyancy boost (`-9.2%` bias relative to $T_v$ when omitted). Naive 100-hPa forward-step summation with dry-bulb $T$ yields **`3210 J/kg`** (`+193 J/kg` / `+6.4%` net combined error relative to $T_v$), while `PC-02` checks the fundamental `R_d / c_pd` dry limit (`0.0028 K` rounding gap vs. `0.2854`), independent `DOP853`-ODE saturated cloud-layer neutrality up to `250 hPa` (`max |ΔT| = 0.024 K`), sub-picokelvin deadband behavior, and cold stratospheric ascent to `40 hPa`.
- **Smithsonian Reference & Differential-ODE Consistency (`PC-03`)**: Cross-checks `e_s(T)` against **published Smithsonian Meteorological Tables values** (`0, 20, 30 °C`, `< 0.03 hPa`), verifies the Eq. (21)/(22) LCL saturation-crossing identity (`rel_err < 2.5e-3`), and checks formulation consistency inside the Kirchhoff linear-$L_v(T)$ closure against an RK8 (`DOP853`) pseudoadiabatic lapse-rate ODE (observed sign-changing residual from `+0.009 K` near `700 hPa` through `0 K` near `500 hPa` to `-0.025 K` near `300 hPa`; `max |ΔT| = 0.025 K` within the post-hoc `±0.050 K` acceptance band).
- **Illustrative Multi-Layer Subsidence Cap (`PC-05`)**: On a 360-level elevated-cap profile, integrating across both positive buoyancy layers recovers **`2854 J/kg`** vs. **`189 J/kg`** (`-2666 J/kg` / `-93.4%` missed) when naively stopping at the first equilibrium level.

![PhysGate CAPE & Virtual Temperature Diagnostics](./assets/cape_virtual_temp_demo.png)

![PhysGate Verification & Pitfall Audit](./assets/physgate_verification_summary.png)

Run the physics suite inside an activated **Python >= 3.10** environment (`conda` / `venv` / `uv` — note that stock macOS `/usr/bin/python3` is `3.9.6` and lacks `numpy`, `scipy`, `matplotlib`, `pytest`) and render figures to a temporary directory without mutating tracked assets:

```bash
# Inside an activated Python >= 3.10 environment (verify with `python -V`):
python -m pip install -e .
python -m pytest -v
python examples/cape_virtual_temp/generate_figures.py --out-dir /tmp/physgate_figs
```

---

## License

Released under the [MIT License](./LICENSE).
