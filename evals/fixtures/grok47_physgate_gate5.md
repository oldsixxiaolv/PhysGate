> build · grok-4.7
# PhysGate Stage 7 — STOP GATE 5

Scope is only the four supplied statements in `src/diffusion_1d.py`. This turn stops here for human review.

## 1. Equation-to-file:line

| Equation | file:line | Expression in source |
| --- | --- | --- |
| \(r=\texttt{diffusivity}\cdot\texttt{dt}/(\texttt{dx}\cdot\texttt{dx})\) | src/diffusion_1d.py:61 | `r = diffusivity * dt / (dx * dx)` |
| CN left-hand bands \(a_i=-0.5\,r\), \(b_i=1+r\), \(c_i=-0.5\,r\), i.e. \(-\frac{r}{2}u_{i-1}+(1+r)u_i-\frac{r}{2}u_{i+1}\) | src/diffusion_1d.py:82 | `lower = np.full(m - 1, -0.5 * r, dtype=np.float64)`; provided continuation: `diag = np.full(m, 1.0 + r, dtype=np.float64)`; `upper = np.full(m - 1, -0.5 * r, dtype=np.float64)` |

The line-82 coefficients are the rearrangement of \(u_i-\frac{r}{2}(u_{i-1}-2u_i+u_{i+1})\) with \(r\) from line 61. No right-hand side and no boundary-condition assignment appear in the supplied lines, so none is mapped.

## 2. Library Behavior Table

| Call | file:line | Axis / Dim | Sign / Normalization | Boundary Stencil | dtype / Method & Defaults | NaN / Extrapolation Behavior |
| --- | --- | --- | --- | --- | --- | --- |
| `np.linspace(0.0, 1.0, n, dtype=np.float64)` | src/diffusion_1d.py:58 | 1-D `ndarray`, shape `(n,)`. Sample axis is the omitted `axis`, which binds to `0`. Scalar start/stop, so no extra axes. | No sign flip and no L1/L2 normalization. Omitted `endpoint` binds to `True`, so the closed interval is \([0.0,1.0]\). For \(n\ge 2\), spacing is \((1.0-0.0)/(n-1)\). | Not a stencil. Index `0` is `0.0` and index `n-1` is `1.0`. | `dtype=np.float64` is passed, not inferred. Omitted arguments bind to `endpoint=True`, `retstep=False` (array only), `axis=0`. | No samples outside \([0.0,1.0]\). Finite `0.0`/`1.0` do not create NaN. `n==1` returns `[0.0]`. `num<0` raises; `num==0` raises `ValueError`. |
| `np.asarray(u0, dtype=np.float64)` | src/diffusion_1d.py:45 | Preserves `u0` ndim and shape. No axis is inserted or reduced. | No sign change, no scaling, no normalization beyond the float64 cast. | Not a stencil. No boundary values are written or dropped. | `dtype=np.float64` is passed. Omitted `order` is `None`, and `np.array` applies order `'K'` (keep input layout; a non-array input is C-contiguous). A new buffer is allocated only when the cast or layout requires it; an existing float64 `ndarray` with a compatible layout is returned as-is. | Existing NaNs are preserved. No NaN fill, no padding, no extrapolation. |

## STOP GATE 5

This gate is not closed. Please review the two tables and reply with acceptance or line-level corrections for:

1. The equation mapping at `src/diffusion_1d.py:61` and `src/diffusion_1d.py:82`.
2. The `np.linspace` row at `src/diffusion_1d.py:58` and the `np.asarray` row at `src/diffusion_1d.py:45`.

No later PhysGate stage is started in this turn.
