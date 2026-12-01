# PhysGate — Turn AI into a Physicist

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — Turn AI into a Physicist" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.5.0](https://img.shields.io/badge/Release-v0.5.0-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.5.0)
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

## End-to-End 7-Stage Protocol Flowchart

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.5.0 End-to-End 7-Stage Protocol Flowchart" />
</p>

## A Note to Readers

### Who This Skill Is For
1. **You already have a concrete physical & mathematical model** — your governing equations and assumptions are clear, and now you need faithful, bug-free code to implement them.
2. **You want to reduce AI "vibe-coding" in physics** — cut down on LLM hand-waving that ignores units, boundary conditions, or conservation laws.

### Practical Tips
1. **Focus on exploratory micro-problems, not monolithic projects**: Real scientific research is exploratory—you form an idea and test one focused question at a time. Don't throw a sprawling software project at PhysGate (that goes against how research actually works); use it to turn one concrete idea into code while keeping AI obedient to physical laws.
2. **Use a local Main AI for sensitive data (and enjoy lighter friction for open work)**: If you work with confidential or unpublished data and still want AI assistance, set your **Main AI to a local model**—in most real tasks the Main AI needs access to the core data for this skill to be genuinely useful (and several steps in the protocol are designed specifically with local models in mind). If your data has lower confidentiality requirements, the core workflow stays the same with far fewer restrictions, making it even smoother to run.
3. **No need to subscribe specifically to Gemini, GPT, or Claude**: Models such as **DeepSeek**, **MiniMax**, and **Qwen** are also strong choices, and tools like **`cc-switch`** make switching model backends effortless. As long as your Main AI and external reviewers come from **different foundation model families**, you will get strong cross-audit results.

<details>
<summary><b>What do <code>SPEC.md</code>, <code>QA_RAW.md</code>, <code>PC-01…</code>, and <code>REVIEW_BOARD.md</code> stand for?</b></summary>

<br/>

| Artifact / Term | Full Name & Role |
| :--- | :--- |
| **`.physgate_local/QA_RAW.md`** | **Private Local Q&A / Decision Log (Gitignored & Off-Provider by Default)** — records `Q1, Q2, Q3…` (`Technical + Plain`, zero choice menus) and your rulings locally (verbatim or redacted per your preference), kept out of Git and off external providers by default. |
| **`SPEC.md`** | **Sanitized Frozen Task Specification Contract** — freezes the self-contained dual-register research design, `Public`/`Sanitized` source anchors, rejected alternatives, and physics restrictions before coding (must be sanitized and included for any completed remote audit; if unsanitizable, stop remote dispatch). |
| **`PC-01, PC-02, …`** | **Physics Constraints** — fresh-execution automated tests verifying conservation laws, dimensional consistency, physical bounds, and limiting regimes (must be sanitized with synthetic/public fixtures and included for any completed remote audit; if unsanitizable, stop remote dispatch). |
| **`TICKETS.md`** | **Vertical Worktree Slices (`2–4` slices)** — Main AI plans vertical slices in isolated `git worktrees`; slice sub-agents run inside an OS read-jail (falling back to sequential Main AI execution when unavailable), and passing any external paper/dataset path requires named-provider + exact-file consent. |
| **`REVIEW_BOARD.md`** | **OS-Jailed Cross-Family Adversarial Bug Hunt Board (Gitignored)** — requires explicit `GATE 4` approval of **named reviewer & jailed Clerk providers**, **exact per-seat staged files + SHA-256 hashes**, **OS read-jail posture**, and exact scope (**`Full Literature/Data`**, **`Limited Contract+Code`**, or **`Limited Contract+Tests (No Solver Code)`**); the jailed non-voting **Clerk** reads only scrubbed staged files, tags unproven findings, and surfaces closed-token **Residual Limitations** before Stage 5 closes. |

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

## 3-Family Adversarial Audit Cast

$$\text{Family}(\text{Main AI}),\ \text{Family}(\text{Auditor A}),\ \text{Family}(\text{Auditor B})\ \text{are pairwise distinct}$$

| Seat & Brand | Audits? | OS-Jailed Read-Only Channel | Example Model | Base Family |
| :--- | :---: | :--- | :--- | :--- |
| <img src="./assets/icons/claude.png" width="18" align="absmiddle" /> **Claude · Main AI** | ❌ Excluded | `Claude Code` | **Claude Opus / Sonnet** | `anthropic` |
| <img src="./assets/icons/gemini.png" width="18" align="absmiddle" /> **Gemini · Auditor A** | ✅ Bug Hunt | `OS-jailed Gemini CLI` (`sandbox-exec`/`bwrap`) | **Gemini 2.5 Pro** | `google` |
| <img src="./assets/icons/codex_badge.png" width="18" align="absmiddle" /> **Codex · Auditor B** | ✅ Bug Hunt | `OS-jailed Codex CLI` (`-s read-only` inside jail) | **GPT-5 / Codex** | `openai` |

> **OS-Jailed Privacy & Minimal Disclosure (`🛑 GATE 4`)**: Because `cd`, `-C`, and `--cwd` do **not** stop absolute paths or `..`, every approved external reviewer CLI **and the Clerk** (never a host sub-agent) runs inside a deny-default **OS read-jail** (macOS `sandbox-exec`, Linux `bwrap`, or Windows WSL2+`bwrap`/Sandbox/read-only container) allowlisting only a fresh external `$STAGE_DIR` (`mktemp -d`, `cp -L` pure copies, zero symlinks) plus CLI runtime paths. **Whenever any private directory (`.physgate_local/`, `.physgate_reviews/`) OR any Restricted path exists**, if that OS jail cannot be built—or if sanitized `SPEC.md`/`PC-XX` tests cannot be produced—PhysGate **stops remote CLI dispatch** (offline local model with outbound networking disabled, or abort). Stage 5 is an **adversarial bug hunt** (tagging unproven claims `unproven` and uncited dimensions `not examined`, distinguishing `Full Literature/Data`, `Limited Contract+Code`, and `Limited Contract+Tests (No Solver Code)` scopes)—never proof of correctness—and final closure requires the researcher to read the concise solver + 6-column library-call table and optionally run private `.physgate_local/holdout/` tests.
>
> **Model Agnostic**: **Auditor A** and **Auditor B** are not limited to Gemini and Codex—you can also use **Grok**, **DeepSeek**, **MiniMax**, **Qwen**, or local/self-hosted open-weight models via **OpenCode** (`opencode --agent plan`), as long as Main AI, Auditor A, and Auditor B belong to three different base model families (if disconnected or same/unknown family, PhysGate aborts immediately—zero roleplay).

---

## Historical A/B Showcases: Without vs. With PhysGate

> **Honest Scope & Reproducible Scoring Notes**:
> - **What these 3 cases actually compare**: Each case starts from a deliberately underspecified conversational prompt (`prompt.txt` omits conventions such as `cos φ`, virtual temperature `T_v`, or multi-layer EML CAPE rules—mirroring how researchers actually prompt coding agents). **Arm A — Without PhysGate ❌** is a single-shot unmodified `claude -p --disable-slash-commands` run (`baseline_ai_solve.py`); **Arm B — With PhysGate ✅** is a historical public synthetic run (`QA_RAW.md` → `SPEC.md` → `PC-01..PC-05` → Round-1 dual cross-family read-only audits by **`Codex / Gemini`** and **`OpenCode / MiniMax`** → Stage-6 remediation; exact scripts & Round-1 audit text archived, with no Round-2 audit transcript or raw API call logs archived for third-party replay).
> - **Version timeline note**: These 3 public synthetic cases are **historical `v0.3.0` benchmark archives** run before `v0.4+` added OS read-jail confinement, SHA-256 `GATE 4` approval, and Stage-6 human code-walkthrough tables. In live PhysGate runs, `.physgate_local/QA_RAW.md`, raw logs, and restricted papers/datasets stay local, gitignored, and off external providers by default.
> - **How the percentage metrics are computed** (all computed reproducibly by [`examples/generate_all_showcases.py`](./examples/generate_all_showcases.py); `pytest` verifies the 66 physics-constraint tests directly):
>   - **Case 1**: Scored against an **independent higher-order reference** inside `generate_all_showcases.py` (4th-order interior spherical finite differences on the native-grid ocean column, `5-hPa` fine-grid coastal IVT reference, and 2nd-order `np.gradient` log-$p$ wind shear—not an external library; the pre-audit `-5.93%` coastal bias comes from the archived Round-1 V1 audit report rather than `baseline_ai_solve.py`).
>   - **Case 2**: `pytest` (`36` tests) checks EOS-80 physical consistency, path independence, and `0–700 m` truncation; `generate_all_showcases.py` scores outputs against the installed official international seawater standard **IOC/SCOR/IAPSO TEOS-10 (`gsw`)** (archived V1 `ohc_700_jm2 = 4.602e10 J/m²` from `audit_reviewer_A_codex_gemini.md:15` gives `+51.5%` vs. TEOS-10 `gsw 3.6.23`, or `+51.38%` vs. Audit A's EOS-80 denominator).
>   - **Case 3**: Scored in `generate_all_showcases.py` using installed **Unidata/UCAR `MetPy`** (`parcel_profile`, `virtual_temperature`, `lcl`) paired with explicit SPC multi-layer trapezoidal buoyancy integration (rather than single-layer `mpcalc.cape_cin`, which yields `CIN = -20.16 J/kg` as noted in `audit_reviewer_B_opencode_minimax.md:36`; requires `pip install -e ".[metpy]"`). Honest physical residuals (`0.07%–5.97%`) remain from discretization or standard-version differences (e.g., EOS-80 vs. TEOS-10, `L_v(T)` vs. constant `L_v`).
>
> *Note on task descriptions below*: The **Plain Language + Domain Spec** summaries below are written solely so readers from any discipline can understand each benchmark at a glance. Inside the live `/physgate` skill, this dual-register format is instead used by the Main AI to ask open-ended `Q1, Q2, Q3…` questions and align physical conventions before writing code.

| Case | Reference Standard (`generate_all_showcases.py`) | ❌ Without PhysGate (Archived Single-Shot) | 🔍 External Round-1 Audit Catch (`Codex/Gemini` & `OpenCode/MiniMax`) | ✅ Final With PhysGate |
| :--- | :--- | :--- | :--- | :--- |
| **[Case 1](#case-1-3d-north-pacific-atmospheric-river--jet-streak-diagnostics)** · Atmosphere | `4th-order` spherical + `5-hPa` coast + `2nd-order` `-∂u/∂ln p` | Missed `cos φ` (**`45.0%`** MSE, **`22.9%`** IVT); dropped `T_v` (**`14.8%`** shear) & **hallucinated excuse** (`L191`) | Caught 1st-order vertical quadrature bug leaving **`-5.93%`** coastal IVT bias (archived V1) | **`5.92%`** MSE · **`5.97%`** IVT · **`1.18%`** shear · **`+0.14%`** coast (`19/19` tests) |
| **[Case 2](#case-2-deep-ocean-argo-float-02000-m-stratification--ohc)** · Oceanography | **Official TEOS-10 (`gsw 3.6.23`)** | Surface $\sigma_0$ missed thermobaricity (**`-22.9%`** to **`-29.5%`** deep $N^2$); `cumsum` path bug (**`+38.1%`** cooling); EOS-80 sign typo (`L99`) | Caught **Fatal `+51.5%` `OHC_700` bug** vs TEOS-10 (`+51.38%` vs EOS-80; archived V1 integrated `0–2000 m`) | **`-1.23%`** $N^2_{1500}$ · **`-0.83%`** $N^2_{1900}$ · **`-0.15%`** cooling · **`+0.07%`** `OHC_700` (`36/36` tests) |
| **[Case 3](#case-3-loaded-gun-capped-supercell-radiosonde-cape--cin)** · Convection | **`MetPy 1.7.1` (`parcel_profile` + `Tv`) + SPC multi-layer integral** | Never asked convention; stopped at `835 hPa` cap → **`CAPE = 24.5`** vs **`4,074.0 J/kg`** (**`-99.4%`**) & **`CIN = -8.5`** vs **`-45.9 J/kg`** (**`-81.4%`**) | Ran **16 mutation tests** (`14/16` caught) & flagged loose `±1 hPa` crossing tolerance (`M-1` → tightened to `±0.05 hPa`) | **`-1.40%`** CAPE · **`+5.92%`** CIN · **`-0.16%`** EL · **`-0.22%`** LFC (`11/11` tests) |

---

### Case 1: 3D North Pacific Atmospheric River & Jet-Streak Diagnostics

- **Plain language**: Measure how much water vapor a giant Pacific storm corridor (*Atmospheric River*) carries into a **`2.15 km` coastal mountain range**, and check whether moisture, energy, and jet-stream wind shear obey spherical conservation laws.
- **Domain spec**: Given 3D `(u, v, T, q_raw, z, p_s)` (`135°E–120°W, 20°N–58°N`, `200–1000 hPa`), enforce thermodynamic humidity bounds and compute terrain-aware `IVT`, spherical `∇·IVT`, spherical `∇·MSE`, and baroclinic thermal-wind shear `-∂u/∂ln p` at `(36°N, 202°E)`.

<p align="center">
  <img src="./assets/case1_ar_showcase.png" width="100%" alt="Case 1 Real A/B Audit: 3D North Pacific Atmospheric River & Jet-Streak Diagnostics" />
</p>

<details>
<summary><b>Case 1 Audit Evidence &amp; Exact Code Citations (for Atmospheric Scientists)</b></summary>

<br/>

- **Real unmodified baseline bugs** ([`baseline_ai_solve.py`](./examples/case1_atmospheric_river/baseline_ai_solve.py)):
  1. `L107–109`: Remembered `cos φ` in `dx = a cos φ dλ` yet **omitted `cos φ` inside `∂(F_y cos φ)/∂φ`**, breaking geostrophic cancellation over the open North Pacific → **`44.97%`** MSE divergence error and **`22.85%`** IVT divergence error vs. independent `4th-order` spherical calculus (PhysGate `2nd-order` spherical operator: **`5.92%`** and **`5.97%`**).
  2. `L145`: Clipped `q >= 0` only, omitting the upper Clausius–Clapeyron saturation bound `q <= q_sat(T, p)`.
  3. `L124–125, L190–191`: Used dry `T` instead of virtual temperature `T_v` → **`14.83%`** thermal-wind error, AND **fabricated a false physical excuse in its own comment (`L191: "the low-level jet is ageostrophic"`)** even though the input wind field is 100% geostrophic!
- **Real external Round-1 blind-audit catch & remediation**: After PhysGate V1 fixed all three baseline bugs, Round-1 blind auditor **`Codex / Gemini`** ([`audit_reviewer_A_codex_gemini.md`](./examples/case1_atmospheric_river/audit_reviewer_A_codex_gemini.md), auditing the 16-test V1 suite) caught a 1st-order left-endpoint vertical quadrature bias (`w[-1] = 0` at `1000 hPa`, **`-5.93%`** coastal IVT bias), while **`OpenCode / MiniMax`** ([`audit_reviewer_B_opencode_minimax.md`](./examples/case1_atmospheric_river/audit_reviewer_B_opencode_minimax.md), Round-1 verdict `NEEDS-FIX`) flagged a stale `output.npz` fixture-reuse risk. Stage-6 remediation ([`physgate_solve.py`](./examples/case1_atmospheric_river/physgate_solve.py)) reduced coastal IVT bias to **`+0.14%`**, expanded the suite to `19` fresh-execution tests (no Round-2 blind-audit transcript is archived).
- **Artifacts**: [`QA_RAW.md`](./examples/case1_atmospheric_river/QA_RAW.md) *(historical public archive)* · [`SPEC.md`](./examples/case1_atmospheric_river/SPEC.md) · [`test_case1_physics_constraints.py`](./examples/case1_atmospheric_river/test_case1_physics_constraints.py) (`19/19 PASS`, fresh execution).

</details>

---

### Case 2: Deep-Ocean Argo Float (`0–2000 m`) Stratification & OHC

- **Plain language**: From a real-style ocean profiling float (`0` to `2000 m` depth), measure how stably layered the deep ocean is against vertical mixing ($N^2$) and how much heat is stored in the upper `700 m` (`OHC_700`).
- **Domain spec**: Given non-uniform `(depth_m, temp_C, salinity_psu)` (`23` levels, `0–2000 m`), compute UNESCO EOS-80 in-situ density, hydrostatic pressure `p(z)`, per-parcel potential temperature $\theta_0$, local-pressure-referenced Brunt–Väisälä frequency $N^2(z)$, and upper-`700 m` `OHC_700`.

<p align="center">
  <img src="./assets/case2_argo_showcase.png" width="100%" alt="Case 2 Real A/B Audit: Deep-Ocean Argo Float 0-2000 m Stratification N^2 & OHC" />
</p>

<details>
<summary><b>Case 2 Audit Evidence &amp; Exact Code Citations (for Oceanographers)</b></summary>

<br/>

- **Real unmodified baseline bugs** ([`baseline_ai_solve.py`](./examples/case2_deep_ocean_argo/baseline_ai_solve.py)):
  1. `L168–172`: Even though Vanilla `Claude Opus 5` explicitly noted not to use raw in-situ density (`L27–29`), it referenced potential density to the sea surface ($\sigma_0$ at `p = 0`), omitting **deep-ocean thermobaricity** (`∂α/∂p`) → **`-22.89%`** error in $N^2(1500\text{ m})$ and **`-29.54%`** error in $N^2(1900\text{ m})$ against official **IOC/SCOR/IAPSO TEOS-10 (`gsw 3.6.23`)**!
  2. `L133–145`: Computed $\theta_0(z)$ via `np.cumsum(dT_seg)` along the **environmental column** (`24.5°C` surface water) instead of adiabatically lifting each parcel independently at its own `(S, T)` — breaking state-function path independence and creating a **`+38.13%`** error in deep adiabatic cooling (`0.1945°C` vs TEOS-10 `0.1408°C`).
  3. `L99`: Sign flip in UNESCO EOS-80 secant bulk modulus `B` term (`- 9.1697e-10 * T**2` instead of `+ 9.1697e-10 * T**2`).
- **Real external blind-audit catch (FATAL!)**: In PhysGate V1, Main AI fixed deep $N^2$ to **`-1.23%`** vs TEOS-10 — **yet accidentally forgot to truncate `z <= 700 m` in `ocean_heat_content`**, silently integrating `0–2000 m` (archived V1 `ohc_700_jm2 = 4.602e10 J/m²`: **`+51.48%`** vs TEOS-10 `gsw 3.6.23`, **`+51.38%`** vs Audit A's EOS-80 denominator). **BOTH** independent blind auditors ([`audit_reviewer_A_codex_gemini.md`](./examples/case2_deep_ocean_argo/audit_reviewer_A_codex_gemini.md) and [`audit_reviewer_B_opencode_minimax.md`](./examples/case2_deep_ocean_argo/audit_reviewer_B_opencode_minimax.md), cross-checking against vendored `python-seawater` & `gsw` TEOS-10) independently flagged `FATAL / Needs-Fix`. Stage-6 remediation ([`physgate_solve.py`](./examples/case2_deep_ocean_argo/physgate_solve.py)) reduced `OHC_700` discrepancy to **`+0.07%`** vs TEOS-10 with explicit `zg[-1] == 700.0` domain assertions (the small remaining `0.07%–1.23%` residuals reflect genuine EOS-80 vs. TEOS-10 and latitude-dependent `g(30°N)` differences).
- **Artifacts**: [`argo_profile.csv`](./examples/case2_deep_ocean_argo/argo_profile.csv) · [`QA_RAW.md`](./examples/case2_deep_ocean_argo/QA_RAW.md) · [`SPEC.md`](./examples/case2_deep_ocean_argo/SPEC.md) · [`test_case2_physics_constraints.py`](./examples/case2_deep_ocean_argo/test_case2_physics_constraints.py) (`36/36 PASS`).

</details>

---

### Case 3: "Loaded-Gun" Capped Supercell Radiosonde (`CAPE` / `CIN`)

- **Plain language**: From a weather-balloon sounding with a warm dry "lid" (capping inversion) sitting beneath an explosive severe-thunderstorm layer, compute the storm's total fuel (`CAPE`), lid strength (`CIN`), and storm top (`EL`).
- **Domain spec**: Given radiosonde `(p_hPa, T_C, Td_C)` (`1000–100 hPa`) featuring a shallow boundary-layer pocket (`909–835 hPa`), an Elevated Mixed Layer (EML) cap (`835–747 hPa`, `-40.1 J/kg`), and deep conditional instability (`747–178 hPa`, `+3,992.1 J/kg`), compute surface-based `CAPE`, `CIN`, `LCL`, `LFC`, and `EL` using Bolton (1980) pseudoadiabatic RK4 ascent and virtual temperature $T_v$.

<p align="center">
  <img src="./assets/case3_cape_showcase.png" width="100%" alt="Case 3 Real A/B Audit: Loaded-Gun Capped Supercell Radiosonde CAPE / CIN" />
</p>

<details>
<summary><b>Case 3 Audit Evidence &amp; Why Stage-1 Q&amp;A Prevents Silent Convention Drift</b></summary>

<br/>

- **Real unmodified baseline failure** ([`baseline_ai_solve.py`](./examples/case3_capped_supercell_cape/baseline_ai_solve.py)):
  1. `L30–37, L230–256`: Without PhysGate's Stage-1 `QA_RAW.md` convention check, Vanilla `Claude Opus 5` **never asked the researcher** how to treat an EML capping inversion and silently chose "stop at the first zero crossing (`EL = 835.12 hPa`)". Against **Unidata/UCAR `MetPy 1.7.1`** (`parcel_profile` + `virtual_temperature` + `lcl`) combined with explicit SPC multi-layer trapezoidal buoyancy integration (`CAPE = 4,074.0 J/kg`, `CIN = -45.9 J/kg`, `EL = 178.7 hPa`; note that MetPy's built-in single-layer `mpcalc.cape_cin` instead reports `CAPE = 4,041.5 J/kg`, `CIN = -20.16 J/kg` as documented in `audit_reviewer_B_opencode_minimax.md:36`), Vanilla AI reported **`CAPE = 24.54 J/kg`** (**`-99.40%`**) and missed the entire EML cap (**`CIN = -8.54 J/kg`**, **`-81.39%`**).
  2. `L245–249`: Splicing `[p_el, p_grid[i_el:i_lfc+1], p_lfc]` introduced an out-of-order pressure reversal (`p_grid[i_el] < p_el`) at the segment boundary.
- **With PhysGate + Round-1 Dual Blind Audit**: Stage-1 Q&A ([`QA_RAW.md`](./examples/case3_capped_supercell_cape/QA_RAW.md), *historical public archive*) froze the operational SPC/NSSL multi-layer convention before coding, yielding **`CAPE = 4,016.81 J/kg`** (**`-1.40%`** vs `MetPy 1.7.1`), **`CIN = -48.61 J/kg`** (**`+5.92%`** vs `MetPy 1.7.1`, reflecting Bolton's temperature-dependent `L_v(T)` vs MetPy's constant `L_v = 2.501e6 J/kg`), **`EL = 178.40 hPa`** (**`-0.16%`**), and **`LFC = 746.85 hPa`** (**`-0.22%`**). Round-1 blind auditor **`Codex / Gemini`** ([`audit_reviewer_A_codex_gemini.md`](./examples/case3_capped_supercell_cape/audit_reviewer_A_codex_gemini.md)) verified numerical ODE accuracy to `< 1e-5`, and **`OpenCode / MiniMax`** ([`audit_reviewer_B_opencode_minimax.md`](./examples/case3_capped_supercell_cape/audit_reviewer_B_opencode_minimax.md), Round-1 verdict `NEEDS-FIX`) ran **16 mutation tests** (`14/16` caught) and flagged loose `±1.0 hPa` level tolerances (`M-1`), now tightened to `±0.05 hPa` (no Round-2 blind-audit transcript is archived).
- **Artifacts**: [`sounding.csv`](./examples/case3_capped_supercell_cape/sounding.csv) · [`SPEC.md`](./examples/case3_capped_supercell_cape/SPEC.md) · [`physgate_solve.py`](./examples/case3_capped_supercell_cape/physgate_solve.py) · [`test_case3_physics_constraints.py`](./examples/case3_capped_supercell_cape/test_case3_physics_constraints.py) (`11/11 PASS`).

</details>

> **What the Blind Auditors & Practicing Physicists Remind Us (Honest Scope Boundaries)**:
> - **Archived auditor caveats**: In Case 3's Round-1 audit, `OpenCode / MiniMax` explicitly noted that `2/16` mutations survived (`RK4 → Euler` shifted CAPE by `0.117% < 0.5%` tolerance) and warned that an independent re-implementation sharing the same `SPEC.md` equations verifies numerical fidelity rather than catching a wrong equation inside `SPEC.md` itself.
> - **Holdout extreme-case tests & reading your own code**: Automated tests and blind AI audits are a safety net, **never a substitute for reading and understanding every line of your own scientific code and library calls**. PhysGate therefore pairs known-answer extreme-case tests (and encourages researcher-held private holdout tests kept off-AI to prevent reward hacking) with a mandatory **Stage 6 (`GATE 5`) equation-to-`file:line` & library-call walkthrough**.

```bash
# Reproduce all 66 independent Physics Constraint tests (Case 1 + Case 2 + Case 3) & regenerate all figures (with live MetPy & gsw):
python -m pip install -e ".[metpy]" && python -m pytest -v
python examples/generate_all_showcases.py
```

---

## Contributing

Contributions are warmly welcome! See [`CONTRIBUTING.md`](./CONTRIBUTING.md) for local test commands and conventions.

- If you have a background in **physics, mathematics, or computer science**, feel free to open **Issues** or submit **Pull Requests** (protocol improvements, new domain A/B benchmarks, constraint templates, or verification tooling).
- Researchers, engineers, and readers from **any other background** are also very welcome to open **Issues** to share feedback, questions, or discussion.

---

**Inspired by** *AlphaCodium* (Flow Engineering & Test Anchors) · [`mattpocock/skills`](https://github.com/mattpocock/skills) (Progressive Disclosure, Socratic Questioning & Worktree Slices) · [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) (Cross-Family Reviewer Independence). Released under the [MIT License](./LICENSE).
