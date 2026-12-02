---
topic: "general"
slug: "equation-xray"
kind: "utility"
title: "Code-to-Equation Reverse X-Ray (代码逆向还原物理公式)"
summary: "Prompt-blind source-code audit that reconstructs the exact mathematical equations, units, silent approximations, and 6-column external library behaviors actually computed by any script."
keywords: ["equation-xray", "reverse-engineering", "units", "library-defaults", "code-audit"]
author: "oldsixxiaolv"
---

# Topic Pack (General Utility): Code-to-Equation Reverse X-Ray (`EQUATION_CHECK.md`)

## 1. Scope & Recurring AI Failure Modes
- **Applicable Systems**: Any existing scientific computing script (AI-generated solver, inherited lab code, or open-source paper code) across all branches of physics and applied mathematics.
- **Typical Silent AI Bugs**:
  1. Docstrings/comments claim "conservative 2nd-order scheme" while array arithmetic executes non-conservative 1st-order differencing.
  2. Dropped coordinate metric weights ($r$, $r^2\sin\theta$) or mismatched Fourier normalization ($1/N$ vs. $1/\sqrt{N}$ vs. $2\pi$).
  3. Silent `np.clip` clamps, `1e-12` floors, periodic `np.roll` wrap-around at non-periodic boundaries, or unstated library defaults (`ddof`, `rtol`/`atol`).

---

## 2. Prompt-Blind Execution Protocol
1. **Read Code Arithmetic First, Ignore Claims in Comments**:
   - Reconstruct every mathematical expression strictly from **executable array operations, loop indices, signs, coordinate weights, constants, and library calls**—ignoring chat history, `DESIGN.md`, `SPEC.md`, and code comments.
   - When sub-agents are available, spawn a **zero-context host blank sub-agent** (or distinct-family CLI process) to reconstruct the equations from the source file **alone** first, then compare against the researcher's intended paper/model equations.
2. **Four Mandatory Inspection Lenses**:
   - **Reconstructed Governing Equations (`Code -> LaTeX`)** mapped to exact `file:line` spans;
   - **Constants & Dimensional Homogeneity Table** checking every sum/equality and transcendental argument;
   - **Implicit Physical & Numerical Approximations** (grid uniformity assumptions, floors/clamps, explicit stability limits);
   - **6-Column External Library & Built-In Behavior Table**:
     `| Call | file:line | Axis / Dim | Sign / Normalization | Boundary Stencil | NaN / Extrapolation Behavior |`

---

## 3. Deliverable & Human Sign-Off (`🛑 GATE X1`)
- Read [`../../templates/EQUATION_CHECK.template.md`](../../templates/EQUATION_CHECK.template.md) and write **`<project_root>/EQUATION_CHECK.md`** (sanitized per [`../../references/05-confidential-mode.md`](../../references/05-confidential-mode.md) if Confidential Mode is active).
- Present reconstructed equations vs. intended equations in chat, echo `<project_root>/EQUATION_CHECK.md`, and **ask the researcher** whether any discrepancy requires fixes or whether to close cleanly.
