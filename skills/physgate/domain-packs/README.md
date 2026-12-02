# PhysGate Domain & Topic Packs (`domain-packs/`)

This directory hosts **published Domain Physics Constraint Packs and Verification Packs** (`.pack.md`) that plug directly into `/physgate`. Only topics with real, verified packs are created here—new subfield folders are added as researchers contribute them.

## Currently Published Packs

| Topic Folder | Pack File | Kind | Purpose |
| :--- | :--- | :---: | :--- |
| `atmosphere/` | [`atmosphere/atmospheric-physics.pack.md`](./atmosphere/atmospheric-physics.pack.md) | `constraint-pack` | **Atmospheric Physics Constraints**: psychrometric $w$ vs. $q$ & pressure dependence, hydrostatic scale-height & Dines column energetics, 3D vs. $f$-plane Coriolis & $\omega$ sign, grey radiative slab limits, and log-wind roughness bounds. |
| `general/` | [`general/equation-xray.pack.md`](./general/equation-xray.pack.md) | `utility` | **Code-to-Equation Reverse X-Ray**: prompt-blind source audit reconstructing exact solved equations, units, silent approximations & 6-col library behavior table into `EQUATION_CHECK.md`. |

---

## Create Local Packs or Submit a New Subfield PR

Running **`/physgate` → `[4] Domain & Topic Packs` → `[2] Generate a New Pack`** lets you distill recurring pitfalls in your own research direction using [`../templates/PACK.template.md`](../templates/PACK.template.md) and choose:

1. **Keep Privately on Your Computer**: Saved cleanly under your OS application-data folder (`~/Library/Application Support/PhysGate/domain-packs/<topic>/` on macOS, `${XDG_DATA_HOME:-~/.local/share}/physgate/domain-packs/` on Linux, `%APPDATA%\PhysGate\domain-packs\` on Windows) or `.physgate_local/domain_packs/`.
2. **Contribute a New Physics Subfield via GitHub PR**: Improve an existing pack under `atmosphere/` or propose a new `<your-subfield>/<slug>.pack.md` via Pull Request—new topic folders are created in the repository once a real pack is contributed and reviewed!
