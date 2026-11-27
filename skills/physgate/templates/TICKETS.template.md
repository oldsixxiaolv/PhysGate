# TICKETS.md — 轻量垂直切片与并发隔离计划（PhysGate Task Graph）

- **关联契约**：[`./SPEC.md`](./SPEC.md)
- **集成分支（Integration Branch）**：`<如 main 或 physgate/integration>`
- **基准初始提交（Baseline Commit）**：`<git short SHA，若原目录无 Git 须先 git init 并提交基准文件>`

> **切片粒度铁律**：本文件严格控制在 **2～4 个**有清晰前后依赖关系的垂直切片（Tracer-Bullet Vertical Slices），严禁将一个小型科研计算任务拆解得过于零碎。所有并发子 Agent **必须**运行在各自独立的 `git worktree` 与独立分支上，完成后按依赖序合并回集成分支。

---

## 切片依赖拓扑（Task Graph）

```text
[Ticket 01: <核心算子/数据预处理>] ──▶ [Ticket 02: <全量物理约束自动化测试集>] ──▶ [Ticket 03: <真实算例运行、诊断产出与自检闭环>]
```
*(注：若 Ticket 01 与 Ticket 02 仅共享 `SPEC.md` 接口契约而互不阻塞，也可设为并行 Frontier 各自在独立 worktree 开发后合入集成分支。)*

---

## Ticket 01：`<简短切片标题，如：数据读取、单位标准化与核心物理求解器>`

- **Blocked by（前置依赖）**：`None（可立即启动）`
- **专属 Worktree 与分支**：`.worktrees/t1-<slug>` / `physgate/t1-<slug>`
- **关联契约条目**：`SPEC.md` 第 `<X>` 节；假设 `<A-01, A-02>`
- **端到端交付行为（What to Deliver）**：
  `<从输入到输出的完整可验证垂直切片描述，而非按文件逐行罗列琐碎操作>`
- **验收判据（Acceptance Criteria）**：
  - [ ] 严格按 `SPEC.md` 完成输入单位换算、坐标对齐与异常/缺测边界处理
  - [ ] 核心物理计算模块可独立调用并返回量纲明确的结果结构
  - [ ] 在独立 worktree 内完成基础冒烟验证并无冲突合入集成分支

---

## Ticket 02：`<简短切片标题，如：PC-01～PC-XX 自动化物理约束测试套件>`

- **Blocked by（前置依赖）**：`Ticket 01` *(或若基于接口契约先行编写测试则填 `None`)*
- **专属 Worktree 与分支**：`.worktrees/t2-<slug>` / `physgate/t2-<slug>`
- **关联契约条目**：`SPEC.md` 第 5 节全部物理约束 `<PC-01 .. PC-XX>`
- **端到端交付行为（What to Deliver）**：
  `<将 SPEC.md 中每一条敲定的底层物理约束转化为可自动执行、非零退出码报错的独立测试脚本，杜绝自证循环与宽容差放水>`
- **验收判据（Acceptance Criteria）**：
  - [ ] `SPEC.md` 中每一条 `PC-XX` 均有至少一个对应的独立自动化测试函数覆盖
  - [ ] 所有测试真值源自解析极限、守恒恒等式或文献标准值，零自证循环、零宽阈值放水
  - [ ] 测试命令可一键非交互运行并输出各项物理判据的实测数值对比

---

## Ticket 03：`<简短切片标题，如：目标算例管线运行、结果产出与 Stage 4 物理自检日志固化>`

- **Blocked by（前置依赖）**：`Ticket 01`, `Ticket 02`
- **专属 Worktree 与分支**：`.worktrees/t3-<slug>` / `physgate/t3-<slug>`
- **关联契约条目**：`SPEC.md` 第 1、4、5 节全量闭环
- **端到端交付行为（What to Deliver）**：
  `<驱动真实研究数据/算例生成第一版科研结果与图表，运行全套物理约束自动化测试并落盘实测日志，清理全部临时 worktree>`
- **验收判据（Acceptance Criteria）**：
  - [ ] 生成完整的第一版结果数据/图表文件并保存至指定结果目录
  - [ ] 全量运行物理约束测试脚本，全部 `PC-XX` 实测 `PASS`，完整终端输出已持久化至日志文件（如 `results/physics_test_stage4.log`）
  - [ ] 所有切片分支已干净合并回集成分支，临时 `.worktrees/*` 已全部清理完毕
