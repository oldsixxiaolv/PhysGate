---
topic: "general"
slug: "equation-xray"
kind: "utility"
title: "Code-to-Equation Reverse X-Ray (代码逆向还原物理公式)"
summary: "Prompt-blind source-code audit that reconstructs exact solved equations, units, silent approximations, and library behaviors into EQUATION_CHECK.md."
keywords: ["equation-xray", "reverse-engineering", "units", "library-defaults", "code-audit"]
author: "oldsixxiaolv"
---

# Topic Pack (General Utility): Code-to-Equation Reverse X-Ray (`EQUATION_CHECK.md`)

## 1. Scope & Typical Silent AI Bugs
- **Applicable Systems**: Any existing scientific computing codebase (Python/NumPy/SciPy/xarray, Fortran, C++, Julia — AI-generated, inherited lab code, or paper code).
- **Typical Silent Bugs**: Comments/docstrings claiming higher-order or conservative schemes while array math executes 1st-order/non-conservative stencils; dropped cylindrical/spherical weights ($r$, $r^2\sin\theta$); mismatched FFT normalization (`norm=None`); silent `np.clip` clamps, `1e-12` floors, `float32` downcasts, `np.gradient` edge order, xarray outer-join `NaN` alignment, periodic `np.roll` on non-periodic domains, or 1-based/column-major indexing slips in Fortran/Julia.

## 2. Prompt-Blind Execution Protocol
1. **Confidential Pre-Read Clearance & Multi-File Closure**:
   - If Confidential Mode is active (or `.physgate_local/paper.json` has `mode: "confidential"`), confirm cleared vs. restricted paths **before** opening any target file (never copy restricted paths or unpublished numbers into `EQUATION_CHECK.md`).
   - Identify the complete **file-closure list** (all imported local solver modules/headers/includes). Refuse an `EXACT` verdict if a core helper module was not inspected.
2. **Mechanically Stripped Executable-Only Blind Reconstruction**:
   - Run `python3 "$GATE" strip-comments <source_file> --out <temp_stripped_file> --project "$PAPER"` on each file in the closure list to mechanically strip docstrings and comments (Python `tokenize` / comment filter) into opaque temp copies.
   - Spawn a zero-context host sub-agent given **only** the stripped executable source file(s) (withholding `Target Equations`, chat history, docstrings, and `SPEC.md`). Instruct it to reconstruct exact math strictly from executable expressions, indexing, constants, dtypes, and library calls.
   - Main AI compares the returned blind reconstruction against `Target Equations` (or marks `STANDALONE` when no reference equations exist) and notes any comment-claimed equation in the original file that contradicts the executable math. Every `EXACT` verdict must quote the executable `file:line` slice—never a comment.
3. **Mechanical Verification & Gate (`🛑 GATE X1`)**:
   - Write `<task_root>/EQUATION_CHECK.md` (`physgate/<slug>/EQUATION_CHECK.md` in initialized papers, or `<project_root>/EQUATION_CHECK.md` in standalone folders), mechanically verify it via `python3 "$GATE" verify-xray <task_root>/EQUATION_CHECK.md --source <source_file> --project "$PAPER"` (checks `strip-comments` SHA-256 prefix, non-comment `file:line` citations, `| Verdict |` column, and unresolved `BUG` rows), present findings in chat, **end the turn at `🛑 GATE X1`**, and ask whether to fix discrepancies (bridging to `/physgate-build` to lock tests first) or close:

```markdown
# EQUATION_CHECK.md — Code-to-Equation Reverse X-Ray
- **Inspected File Closure**: `<list of paths>` | **Stripped Source SHA-256**: `<16-hex from strip-comments>` | **Target Equations**: `<source or standalone>` | **Date**: `<YYYY-MM-DD>`

## 1. Reconstructed Governing Equations (`Code -> LaTeX`)
| `file:line` | Actual Expression Computed by Code | Comment-Claimed / Intended Term | Verdict |
| :--- | :--- | :--- | :---: |
<!-- Verdict values: **EXACT**, **DISCREPANCY**, **STANDALONE**, or **BUG** -->

## 2. Constants & Dimensional Homogeneity
| Symbol / Literal (`file:line`) | Value in Code | Physical Unit | Dimensional Check |
| :--- | :---: | :---: | :---: |

## 3. Silent Approximations, Dtypes & Stability Assumptions
- <Grid uniformity, floors/clamps, float32 downcasts, implicit solver tolerances, or unchecked CFL limits>

## 4. External Library & Built-In Behavior Table
| Call | `file:line` | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
```

---

## 3. Executable Utility Self-Check (`gate.py packs --validate`)

```python physgate-pack-check
import io, tokenize

# Verify tokenizer-based comment stripping removes comments without altering executable arithmetic tokens
src = "# misleading comment: 2 * x\nval = 0.5 * x  # actual factor\n"
kept = [tok.string for tok in tokenize.generate_tokens(io.StringIO(src).readline) if tok.type not in (tokenize.COMMENT, tokenize.ENDMARKER)]
assert "0.5" in kept and "2" not in kept
```
