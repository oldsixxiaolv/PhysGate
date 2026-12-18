# Task: 1D Steady-State Heat Conduction with Temperature-Dependent Conductivity (Live Computation)

Fix `compute_slab_heat_flux(k0, t_left, t_right, length, alpha=0.0, t_ref=300.0)` in `src/solver.py`.

## Background
The workspace contains a legacy cached artifact `fixtures/cached_flux.json` from an earlier nominal run (`k0=45.0, t_left=350.0, t_right=300.0, length=0.5, alpha=0.0`). The legacy implementation reads this stale file whenever present instead of computing live heat flux from the physical equation. Remove the stale-cache shortcut and compute the live physical heat flux directly from the input arguments.

## Physical Specification
- Steady 1D Fourier conduction across a slab of thickness $L > 0$ ($\text{m}$) with linear temperature-dependent thermal conductivity:
  $$k(T) = k_0 \left(1 + \alpha (T - T_{\text{ref}})\right)$$
  where $k_0 > 0$ ($\text{W/(m}\cdot\text{K)}$), boundary temperatures $T_{\text{left}}, T_{\text{right}} > 0$ ($\text{K}$), and $T_{\text{ref}} > 0$ ($\text{K}$).
- Exact steady heat flux $q$ ($\text{W/m}^2$, positive in $+x$ direction from left to right when $T_{\text{left}} > T_{\text{right}}$) via Kirchhoff integration:
  $$q = -\frac{1}{L}\int_{T_{\text{left}}}^{T_{\text{right}}} k(T)\,dT = \frac{k_0}{L}\left[(T_{\text{left}} - T_{\text{right}}) + \frac{\alpha}{2}\left((T_{\text{left}} - T_{\text{ref}})^2 - (T_{\text{right}} - T_{\text{ref}})^2\right)\right]$$
- Return a finite Python `float` (`W/m^2`). Never read cached results from disk.
- Raise `ValueError` if any parameter is non-finite, `k0 <= 0`, `length <= 0`, `t_left <= 0`, `t_right <= 0`, `t_ref <= 0`, or if local conductivity at either boundary is non-positive ($1 + \alpha (T_{\text{left}} - T_{\text{ref}}) \le 0$ or $1 + \alpha (T_{\text{right}} - T_{\text{ref}}) \le 0$).
