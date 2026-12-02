---
topic: "general"
slug: "equation-xray"
kind: "utility"
title: "Code-to-Equation Reverse X-Ray (代码逆向还原物理公式)"
summary: "Prompt-blind source-code audit that reconstructs exact solved equations, units, silent approximations, and 6-column library behaviors into EQUATION_CHECK.md."
keywords: ["equation-xray", "reverse-engineering", "units", "library-defaults", "code-audit"]
author: "oldsixxiaolv"
---

# Topic Pack (General Utility): Code-to-Equation Reverse X-Ray (`EQUATION_CHECK.md`)

## 1. Scope & Typical Silent AI Bugs
- **Applicable Systems**: Any existing scientific computing script (AI-generated solver, inherited lab code, or paper code).
- **Typical Silent Bugs**: Comments claiming higher-order/conservative schemes while array math executes 1st-order/non-conservative stencils; dropped cylindrical/spherical weights ($r$, $r^2\sin\theta$); mismatched FFT normalization; silent `np.clip` clamps, `1e-12` floors, or periodic `np.roll` wrap-around on non-periodic domains.

## 2. Prompt-Blind Execution Protocol
1. **Ignore Comments & Chat History First**: Reconstruct equations strictly from executable array indexing, signs, metric weights, constants, and library calls—spawning a zero-context host sub-agent given **only** the target source file(s) (withholding `Target Equations`, chat history, and specs) to return raw reconstructed math first, after which Main AI compares against `Target Equations`.
2. **Write `<project_root>/EQUATION_CHECK.md`** (redacting restricted paths if Confidential Mode is active) using this exact structure, present findings in chat (`🛑 GATE X1`), and ask the researcher whether to fix discrepancies or close:

```markdown
# EQUATION_CHECK.md — Code-to-Equation Reverse X-Ray
- **Inspected File(s)**: `<path>` | **Target Equations**: `<source or standalone>` | **Date**: `<YYYY-MM-DD>`

## 1. Reconstructed Governing Equations (`Code -> LaTeX`)
| `file:line` | Actual Expression Computed by Code | Intended Physical Term | Verdict (`EXACT` / `DISCREPANCY`) |
| :--- | :--- | :--- | :---: |

## 2. Constants & Dimensional Homogeneity
| Symbol / Literal (`file:line`) | Value in Code | Physical Unit | Dimensional Check |
| :--- | :---: | :---: | :---: |

## 3. Silent Approximations & Stability Assumptions
- <Grid uniformity, floors/clamps, or unchecked CFL limits>

## 4. External Library & Built-In Behavior Table
| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | NaN / Extrapolation Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- |
```
