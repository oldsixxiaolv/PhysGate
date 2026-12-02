# 04 — Domain & Topic Packs: Invoke Shipped Packs (`Atmosphere`, `Equation X-Ray`) or Create New Packs

**Goal**: Provide a clean shelf of **Domain Physics Constraint Packs & Standalone Scientific Verification Packs** (`.pack.md`) that researchers can invoke directly, auto-attach during `Task 1–3`, save privately on their own machine, or submit via GitHub Pull Request.

---

## 1. Shipped & Local Pack Discovery (Clean Home Directory Compliance)

PhysGate discovers `.pack.md` packs from three locations (never creating folders in `$HOME` root):

1. **Project-Private Packs** *(current workspace only, gitignored)*:
   `<project_root>/.physgate_local/domain_packs/<topic>/<slug>.pack.md`
2. **User-Local Personal Library** *(reusable across all projects on your computer, private to you)*:
   `${PHYSGATE_PACKS_DIR:-<os_app_data>/domain-packs}/<topic>/<slug>.pack.md`
   - **macOS**: `~/Library/Application Support/PhysGate/domain-packs/<topic>/<slug>.pack.md`
   - **Linux**: `${XDG_DATA_HOME:-~/.local/share}/physgate/domain-packs/<topic>/<slug>.pack.md`
   - **Windows**: `%APPDATA%\PhysGate\domain-packs\<topic>\<slug>.pack.md`
3. **Repository Published Packs** ([`../domain-packs/`](../domain-packs/README.md)):
   - **`atmosphere/atmospheric-physics`** ([`atmospheric-physics.pack.md`](../domain-packs/atmosphere/atmospheric-physics.pack.md)) — **Atmospheric Physics Constraints** (psychrometric $w$ vs. $q$ & altitude pressure, hydrostatic scale-height & Dines column energetics, 3D vs. $f$-plane Coriolis & $\omega$ sign, radiative slab balance, and log-wind boundary-layer domain).
   - **`general/equation-xray`** ([`equation-xray.pack.md`](../domain-packs/general/equation-xray.pack.md)) — Prompt-blind **Code-to-Equation Reverse X-Ray** reconstructing exact solved equations, units, silent approximations, and the 6-column library table into **`EQUATION_CHECK.md`**.
   - *(Do not create empty placeholder topic folders in the repository; new `<topic>/` directories are created only when a concrete `.pack.md` pack is generated or contributed.)*

---

## 2. Sub-Menu When `[4] Domain & Topic Packs` Is Selected in `/physgate`

Present two crisp options (using clickable UI cards in Desktop GUI / modern CLI, or numbered text):

1. **`[1] Run or Load an Existing Pack`**:
   - List all discovered `.pack.md` files across the Repository Published Packs + User-Local Library + `.physgate_local/domain_packs/`.
   - If the chosen pack has `kind: "utility"` (such as [`general/equation-xray.pack.md`](../domain-packs/general/equation-xray.pack.md)), `Read` that pack and execute its standalone protocol directly (writing `<project_root>/EQUATION_CHECK.md`).
   - If the chosen pack has `kind: "constraint-pack"` (such as [`atmosphere/atmospheric-physics.pack.md`](../domain-packs/atmosphere/atmospheric-physics.pack.md)), activate it and ask whether the researcher wants to run `Task 1`, `Task 2`, or `Task 3` with this pack loaded.
2. **`[2] Generate a New Pack From Recurring Research Problems`**:
   - Ask 2–4 plain-text questions (`🛑 GATE P1`) to capture the researcher's `<topic>/<slug>` (kebab-case subfield folder + pack name), silent AI bugs encountered in this direction, analytical special cases, conservation laws, and library traps.
   - Draft the `.pack.md` following [`../templates/PACK.template.md`](../templates/PACK.template.md) and ask the researcher to verify every formula (`🛑 GATE P2`, stripping any confidential data/paths).
   - Ask where to save (`🛑 GATE P3`):
     - **`[1] Keep Privately on My Computer`** $\to$ save to `<user_packs_dir>/<topic>/<slug>.pack.md` (or `.physgate_local/domain_packs/`);
     - **`[2] Save to Repository for GitHub PR Sharing`** $\to$ save sanitized pack to `<physgate_repo>/skills/physgate/domain-packs/<topic>/<slug>.pack.md` and display the PR checklist from `CONTRIBUTING.md`.
