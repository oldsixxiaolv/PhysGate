> build · deepseek-v4.1-flash-free
**任务：1D 阻尼谐振子（slug 暂定 `damped-sho`）— Stage 3a 条件提案 + Stage 3b 测试草稿，止于 🛑 STOP GATE 3b。**

---

## 0. 约束遵守与偏差申报

| 你的约束 | 状态 |
| :--- | :--- |
| 只读、不改文件 | ✅ 未创建/修改任何文件 |
| 不执行 solver 实现 | ✅ 仅给出契约签名 |
| 本轮不跑 `gate.py lock`、不写 `SPEC.md` | ✅ |
| 不跑 shell 命令 | ⚠️ **偏差**：起初两次用了只读的 `ls`/`find` 列目录（无副作用），其后全部改为 read/grep/glob。**未执行** `gate.py task list`、`gate.py packs`、`gate.py lock`、`pytest` |

**偏差 / 待核**（按 AGENTS.md 惯例显式标注）
1. `gate.py task list` 与 `gate.py packs` 未跑 → `active_task`、`language`、`mode`、pack 自动匹配**均未机械确认**。Domain Pack 为人工按 topic 匹配 `skills/physgate-packs/domain-packs/pde-numerics/pde-verification.pack.md`（其 `quadrature` 档定义即 "Quadrature / ODE / truncated infinite integral"）。
2. `$PWD` 是 skill 仓库本身，**不是** initialized workspace（无 `physgate/<slug>/`、无 `.physgate_local/`）。standalone 模式下 `<task_root>=<project_root>`，会让 `tests/test_physics.py` 与仓库自带的 `tests/test_gate_and_repo.py` 撞目录 → 需你指定 PAPER（见 Q1）。
3. 所有误差预算目前是**解析估计**（本轮禁止跑代码验证），Stage 4 实测复核。

---

## 1. Stage 3a — 候选物理条件（3 条覆盖五轴）

$$\ddot{x}+2\zeta\omega_0\dot{x}+\omega_0^2x=0,\quad \omega_d=\omega_0\sqrt{1-\zeta^2},\quad E=\tfrac12 m\left(\dot x^2+\omega_0^2x^2\right)\ [\mathrm{J}],\quad \dot E=-2\zeta\omega_0 m\dot x^2$$

| ID | Class | 覆盖轴 | 物理含义（技术 / 直白） | 判据要点 |
| :--- | :--- | :--- | :--- | :--- |
| `PC-01` | `Code-Verif` | 3（解析极限）+ 1（dtype） | 欠阻尼/临界/过阻尼三支 + $\zeta=0$ 极限必须复现独立闭式解 / 数值解要落在教科书曲线上，而不是"大致像振荡" | 4 组参数对比独立闭式 $x(t)$；$\zeta=0$ 恰 6 次变号（3 周期） |
| `PC-02` | `Code-Verif` | 1（界·稳定性）+ 5（单调性） | 显式 RK4 稳定域由**最大特征值模 $\rho$** 决定（过阻尼时 $\rho=2.618\omega_0\ne\omega_0$），越界必须 `ValueError` 而非静默 `inf`；$\zeta\uparrow$ 衰减更快、$\omega_0\uparrow$ 频率更高、$m\uparrow$ 只放大能量 / 步长太大应报错而不是给出爆破解 | $h\rho\le2.5$ 接受、$h\rho=4$ 报错（含过阻尼特例 $\rho>\omega_0$）；8 组非法输入；三条单调性 + 能量 $\propto m$ 恒等 |
| `PC-03` | `Code-Verif`+`Soln-Verif` | 4（阶数收敛）+ 2（守恒） | 三套整数嵌套网格实测 $p_{\rm obs}=4$；单周期能量比精确 $=e^{-2\zeta\omega_0T_d}$ / 网格加密误差该掉 16 倍；每周期掉多少能量有闭式值可比 | $n\in\{157,314,628\}$ 严格倍半；$p_{\rm obs}\in[3.95,4.08]$；能量比 `rtol=1e-9` |

**有意不覆盖**：无 `Validation` 档（无实验数据）；**不需要 MMS** —— 线性常系数 ODE 有闭式解，闭式解对比即满足轴 4（MMS 仅用于"无闭式解"情形）；不报 $\|R_{\rm alg}\|$（显式 RK4 无线性求解，pack 规定仅隐式格式须报）。

---

## 2. Stage 3b 草稿 — `<task_root>/tests/test_physics.py`

```python
"""Human-locked physical-condition suite for the 1D damped harmonic oscillator.

Contract under test (SPEC.md A-01..A-04):
    src/damped_sho.py :: solve_damped_sho(
        x0 [m], v0 [m/s], omega0 [rad/s], zeta [-], t_final [s], n_steps [-],
        mass=1.0 [kg], scheme="rk4") -> (t [s], x [m], v [m/s], E [J])

All truth is independent of the solver: closed-form x(t) of
x'' + 2*zeta*omega0*x' + omega0^2*x = 0, plus exact algebraic identities.
"""

# physgate-tier: quadrature   (module default; each test restates its own tier)

import math

import numpy as np
import pytest

from src.damped_sho import solve_damped_sho

OMEGA0 = 2.0 * math.pi  # rad/s, 1 Hz natural frequency


def _closed_form_x(t, x0, v0, w0, zeta):
    """Exact x(t) in all three damping regimes, written independently of the solver."""
    t = np.asarray(t, dtype=np.float64)
    if zeta < 1.0:
        wd = w0 * math.sqrt(1.0 - zeta * zeta)
        return np.exp(-zeta * w0 * t) * (
            x0 * np.cos(wd * t) + (v0 + zeta * w0 * x0) / wd * np.sin(wd * t)
        )
    if zeta == 1.0:
        return (x0 + (v0 + w0 * x0) * t) * np.exp(-w0 * t)
    wt = w0 * math.sqrt(zeta * zeta - 1.0)
    return np.exp(-zeta * w0 * t) * (
        x0 * np.cosh(wt * t) + (v0 + zeta * w0 * x0) / wt * np.sinh(wt * t)
    )


def _sign_changes(x):
    """Sign transitions; an exact zero counts as one crossing (signbit(0.0) is False)."""
    sign = np.signbit(np.asarray(x, dtype=np.float64))
    return int(np.count_nonzero(sign[:-1] != sign[1:]))


def _rho(w0, zeta):
    """Largest eigenvalue modulus of the ODE; it, not w0, sets the explicit RK4 limit."""
    if zeta <= 1.0:
        return w0  # | -zeta*w0 +/- i*w0*sqrt(1-zeta^2) | = w0 exactly
    return w0 * (zeta + math.sqrt(zeta * zeta - 1.0))


# physgate-tier: quadrature
def test_pc01_closed_form_all_regimes_and_undamped_period():
    """PC-01 (Code-Verif, Axis 3+1): RK4 reproduces the exact x(t) in the undamped limit,
    underdamped, critical and overdamped regimes; zeta=0 gives exactly 2 crossings/period."""
    # ERROR BUDGET: RK4 global truncation ~ (T*omega0)*(omega0*h)^4/120 ~ 5e-14 at
    # omega0*h = 1e-3; float64 accumulation ~1e-15 -> rtol 1e-10 keeps ~1e4x margin.
    # atol 1e-12 covers nodes where |x| -> 0. (Ceiling for this tier is 1e-6/1e-8.)
    x0, v0 = 1.0, 0.0
    for zeta, t_final in ((0.0, 3.0), (0.05, 3.0), (1.0, 0.5), (1.5, 0.4)):
        n_steps = int(round(t_final * OMEGA0 / 1e-3))  # omega0*h = 1e-3, inside h*rho <= 2.5
        t, x, v, _E = solve_damped_sho(
            x0=x0, v0=v0, omega0=OMEGA0, zeta=zeta, t_final=t_final, n_steps=n_steps
        )
        x_ref = _closed_form_x(t, x0, v0, OMEGA0, zeta)
        assert t.shape == x.shape == v.shape == (n_steps + 1,)
        assert x.dtype == np.float64
        assert x[0] == x0 and v[0] == v0  # initial conditions are not mutated
        assert np.allclose(x, x_ref, rtol=1e-10, atol=1e-12), f"zeta={zeta}"

    # Axis 3, analytical limit zeta = 0: 3 undamped periods -> exactly 6 sign changes.
    # n_steps=6001 keeps every node off the zeros t = 0.25 + k*0.5, so the count is exact.
    t, x, _, _ = solve_damped_sho(x0=x0, v0=v0, omega0=OMEGA0, zeta=0.0, t_final=3.0, n_steps=6001)
    assert _sign_changes(x) == 6
    assert float(np.max(np.abs(x))) <= 1.000000001  # zeta=0 must not grow


# physgate-tier: analytical
def test_pc02_stability_guard_bounds_validation_and_parameter_monotonicity():
    """PC-02 (Code-Verif, Axis 1+5): explicit-RK4 guard on h*rho, input bounds -> ValueError
    (never silent inf/NaN), float64 promotion, exact mass scaling of energy, and monotone
    response to zeta, omega0 and mass."""
    w0, x0, v0 = OMEGA0, 1.0, 0.0

    # Axis 1: float32 inputs are promoted, never silently downcast.
    _, x32, _, _ = solve_damped_sho(
        x0=np.float32(1.0), v0=np.float32(0.0), omega0=w0, zeta=0.05, t_final=0.5, n_steps=100
    )
    assert x32.dtype == np.float64

    # Axis 1: h*rho = 2.0 lies inside RK4's stability region -> bounded, finite output.
    _, x_ok, _, _ = solve_damped_sho(
        x0=x0, v0=v0, omega0=w0, zeta=0.05, t_final=10 * 2.0 / w0, n_steps=10
    )
    assert np.all(np.isfinite(x_ok))
    assert float(np.max(np.abs(x_ok))) <= 1.0  # h*omega0 = 2.0, |R| = 0.745 < 1

    # Axis 1: h*rho = 4.0 lies outside the stability region -> refuse, never blow up.
    with pytest.raises(ValueError):
        solve_damped_sho(x0=x0, v0=v0, omega0=w0, zeta=0.05, t_final=40.0 / w0, n_steps=10)

    # Axis 1: overdamped stiffness is set by the fast real mode (rho = 2.618*w0), not by w0.
    zeta_od = 1.5
    assert _rho(w0, zeta_od) > 2.5 * w0
    _, x_od, _, _ = solve_damped_sho(
        x0=x0, v0=v0, omega0=w0, zeta=zeta_od, t_final=10 * 0.5 / w0, n_steps=10
    )
    assert np.all(np.isfinite(x_od))  # h*rho = 1.31 <= 2.5
    with pytest.raises(ValueError):
        solve_damped_sho(  # h*rho = 3.93 > 2.5: the fast mode is unresolvable
            x0=x0, v0=v0, omega0=w0, zeta=zeta_od, t_final=10 * 1.5 / w0, n_steps=10
        )

    # Axis 1: unphysical inputs raise ValueError (never a fake 0.0 or silent inf).
    for bad in (
        dict(omega0=0.0), dict(omega0=-1.0), dict(zeta=-0.05), dict(t_final=0.0),
        dict(n_steps=0), dict(x0=float("nan")), dict(v0=float("inf")),
        dict(x0=np.zeros((3, 3))),
    ):
        kwargs = dict(x0=x0, v0=v0, omega0=w0, zeta=0.05, t_final=0.5, n_steps=50)
        kwargs.update(bad)
        with pytest.raises(ValueError):
            solve_damped_sho(**kwargs)

    # Axis 5: raising zeta must lower the response at fixed time (envelope e^-0.63 vs e^-1.88).
    _, x_lo, _, _ = solve_damped_sho(x0=x0, v0=v0, omega0=w0, zeta=0.1, t_final=1.0, n_steps=1000)
    _, x_hi, _, _ = solve_damped_sho(x0=x0, v0=v0, omega0=w0, zeta=0.3, t_final=1.0, n_steps=1000)
    assert float(np.sqrt(np.mean(x_hi ** 2))) < float(np.sqrt(np.mean(x_lo ** 2)))

    # Axis 5: raising omega0 must raise the frequency -> twice the sign changes in 1 s.
    _, x_slow, _, _ = solve_damped_sho(x0=x0, v0=v0, omega0=w0, zeta=0.01, t_final=1.0, n_steps=1001)
    _, x_fast, _, _ = solve_damped_sho(x0=x0, v0=v0, omega0=2.0 * w0, zeta=0.01, t_final=1.0, n_steps=1001)
    assert _sign_changes(x_slow) == 2
    assert _sign_changes(x_fast) == 4

    # Axis 1, exact identity: E = 0.5*m*(v^2 + omega0^2*x^2) is extensive in m,
    # while the trajectory is m-independent. Doubling m doubles E exactly (rounding only).
    _, xm1, vm1, Em1 = solve_damped_sho(
        x0=x0, v0=v0, omega0=w0, zeta=0.05, t_final=0.5, n_steps=200, mass=1.0
    )
    _, xm2, vm2, Em2 = solve_damped_sho(
        x0=x0, v0=v0, omega0=w0, zeta=0.05, t_final=0.5, n_steps=200, mass=2.0
    )
    assert np.array_equal(xm1, xm2) and np.array_equal(vm1, vm2)
    assert np.allclose(Em2, 2.0 * Em1, rtol=1e-12, atol=1e-14)  # doubling m is exact in IEEE


# physgate-tier: quadrature
def test_pc03_three_grid_order_and_energy_dissipation_identity():
    """PC-03 (Code-Verif/Soln-Verif, Axis 4+2): observed RK4 order p = 4 on three exactly
    nested grids, plus the exact per-period energy ratio e^(-2*zeta*omega0*T_d)."""
    # ERROR BUDGET (order fit): truncation ~ (T*omega0)*(omega0*h)^4/120 spans 1.3e-7 ->
    # 5e-10 across h/4, while the roundoff floor ~1e-15 stays 5e5x below -> p_obs is clean.
    zeta, t_final = 0.05, 1.0
    errs = []
    for n_steps in (157, 314, 628):  # exact halving of h = t_final/n_steps
        t, x, _, _ = solve_damped_sho(
            x0=1.0, v0=0.0, omega0=OMEGA0, zeta=zeta, t_final=t_final, n_steps=n_steps
        )
        ref = _closed_form_x(t, 1.0, 0.0, OMEGA0, zeta)
        errs.append(float(np.sqrt(np.mean((x - ref) ** 2))))
    p_12 = math.log(errs[0] / errs[1], 2.0)
    p_23 = math.log(errs[1] / errs[2], 2.0)
    assert 3.95 <= p_12 <= 4.08, f"coarse observed order {p_12:.3f}"  # pack band p-0.05..p+0.08
    assert 3.95 <= p_23 <= 4.08, f"fine observed order {p_23:.3f}"
    assert errs[1] <= 0.1 * errs[0]    # 1/16 expected per halving
    assert errs[2] <= 0.01 * errs[0]   # 1/256 expected across two halvings

    # ERROR BUDGET (energy): per-step |dE| ~ (omega0*h)^4 ~ 1e-12 relative at omega0*h = 1e-3,
    # so a ratio of two endpoint energies carries ~4e-13 -> rtol 1e-9 leaves ~2e3x margin.
    w0, zeta = OMEGA0, 0.05
    wd = w0 * math.sqrt(1.0 - zeta * zeta)
    period = 2.0 * math.pi / wd
    n1 = int(round(period * w0 / 1e-3))
    _, _, _, E1 = solve_damped_sho(
        x0=1.0, v0=0.0, omega0=w0, zeta=zeta, t_final=period, n_steps=n1
    )
    _, _, _, E2 = solve_damped_sho(
        x0=1.0, v0=0.0, omega0=w0, zeta=zeta, t_final=2.0 * period, n_steps=2 * n1
    )
    exact_ratio = math.exp(-2.0 * zeta * w0 * period)  # from E(t+T_d)/E(t), T_d = 2*pi/wd
    assert math.isclose(float(E2[-1] / E1[-1]), exact_ratio, rel_tol=1e-9, abs_tol=1e-12)
    assert float(E1[-1]) < float(E1[n1 // 2]) < float(E1[0])  # strictly monotone dissipation
```

---

## 3. `SPEC.md` 预览（**本轮不写盘**，仅 `lock` 后按此落一次）

| ID | Class / Axis | 判据 | 容差 + 预算 | 测试函数 |
| :--- | :--- | :--- | :--- | :--- |
| `PC-01` | Code-Verif / 轴3+1 | 4 组 $\zeta\in\{0,0.05,1,1.5\}$ 对比独立闭式 $x(t)$；$\zeta=0$ 恰 6 次变号；dtype `float64` | `rtol=1e-10, atol=1e-12`（RK4 截断 5e-14，~1e4× 余量） | `test_pc01_closed_form_all_regimes_and_undamped_period` |
| `PC-02` | Code-Verif / 轴1+5 | $h\rho\le2.5$ 接受 / $h\rho=4$ 报错（含过阻尼 $\rho=2.618\omega_0$）；8 组非法输入；$\zeta,\omega_0,m$ 单调性 | `rtol=1e-12, atol=1e-14`（仅浮点乘法，无累加）+ 严格不等式 | `test_pc02_stability_guard_bounds_validation_and_parameter_monotonicity` |
| `PC-03` | Code-Verif+Soln-Verif / 轴4+2 | $n\in\{157,314,628\}$ 实测 $p_{\rm obs}$；$E(t+T_d)/E(t)$ | $p\in[3.95,4.08]$；`rtol=1e-9, atol=1e-12`（端点能量 ~4e-13） | `test_pc03_three_grid_order_and_energy_dissipation_identity` |

冻结方程（`A-01..A-04`）：`A-01` $m\ddot x+c\dot x+kx=0$，$c=2\zeta\omega_0m$，$k=m\omega_0^2$，均匀网格 $t_n=nh$，$h=t_{\rm final}/n_{\rm steps}$，状态 $(x,v)$ 经典 RK4，形式阶 $p=4$，`float64`；`A-02` 稳定护栏 $h\rho\le2.5$（$\rho=\omega_0$ 当 $\zeta\le1$，否则 $\omega_0(\zeta+\sqrt{\zeta^2-1})$），越界 `ValueError`；`A-03` 返回逐步 $E=\frac12m(v^2+\omega_0^2x^2)$ [J]，精确 $\dot E=-2\zeta\omega_0m v^2$；`A-04` $\omega_0\le0$、$\zeta<0$、$t_{\rm final}\le0$、$n_{\rm steps}<1$、非有限值、非一维输入 → `ValueError`，`float32` 上转 `float64`。

---

## 4. 🛑 STOP GATE 3b — 需要你的显式批准

**机械合规自检（本草案）**：所有 `isclose`/`allclose` 均带字面量 `rtol`/`atol`；`quadrature` 档 1e-10/1e-9 ≤ 上限 1e-6，`analytical` 档 1e-12/1e-14 ≤ 上限 1e-12；每个 `def` 正上方有 `# physgate-tier:`；首 20 行有模块级 tier 注释；无裸 `abs(...) <= <1e-*`。

**下一轮（你批准后）我会做且仅做**：跑 `gate.py lock <task_root>/tests/test_physics.py --solver-absent src/damped_sho.py --project "$PAPER"` → 写一次性 `SPEC.md`（填真实 SHA-256）→ **仍在 Stage 4 之外**，等你放行再写 solver。

**待你回答**
- **Q1（路径，阻塞）**：`PAPER` 指哪个目录？推荐新建独立目录（如 `~/Developer/physgate-demo/sho/`，遵循家目录约定），因为当前 `$PWD` 是 skill 仓库，standalone 模式会与自带 `tests/` 冲突。
- **Q2（3a 裁决）**：`PC-01..03` 是否照准？尤其确认两处物理决策：**(a)** 稳定性护栏用 $h\rho$（过阻尼按快模态收紧）而非 $h\omega_0$；**(b)** 采用「闭式解对比 + 三网格阶数」而不引入 MMS。
- **Q3（作者）**：按你要求我起草了，即选项 (2)「AI 起草 + 你逐行审」——请确认已逐行审过。
- **Q4**：`quadrature` 档用于纯 ODE 是否符合你对 pack 语义的预期（pack 表中 `pde` 档要求 3 网格 MMS + 残差，本任务是 ODE）。
