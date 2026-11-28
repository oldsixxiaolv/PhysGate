# TICKETS.md — 轻量垂直切片与并发隔离计划（PhysGate Task Graph）

- **关联契约**：[`./SPEC.md`](./SPEC.md)
- **集成分支（Integration Branch）**：`<如 physgate/ar-moisture-audit>`
- **冻结基准提交（Frozen Baseline Commit）**：`<包含 SPEC.md、QA_RAW.md、TICKETS.md 的 commit SHA>`

> **切片粒度与隔离铁律**：本文件严格按任务实际复杂度拆分为 **2～4 个**（可为 2 个、3 个或 4 个，严禁超过 4 个或拆出琐碎配置票）有清晰阻塞边（`Blocked by`）的垂直切片。每个切片在基于冻结基准提交创建的独立 `git worktree` 与专属分支内实现并验证，完成后按依赖序合并回集成分支。

---

## 切片依赖拓扑（Task Graph — 按实际 2～4 切片填写）

```text
# 示例 A（2 切片极简拓扑）：[Ticket 01: 核心物理算子 + 环境依赖] ──▶ [Ticket 02: PC-01..N 非自证测试集 + 算例实测出图]
# 示例 B（3 切片标准拓扑）：[Ticket 01: 核心算子] & [Ticket 02: 独立物理测试集] ──▶ [Ticket 03: 真实数据管线、图表与自检日志]
<在此绘制本次任务实际的 2～4 切片依赖图>
```

---

## Ticket 01：`<简短切片标题，如：运行环境声明、输入标准化与核心物理求解器>`

- **Blocked by（前置依赖）**：`None（可立即启动）`
- **专属 Worktree 与分支**：`.worktrees/t1-<slug>` / `physgate/t1-<slug>`
- **关联契约条目**：`SPEC.md` 第 `<X>` 节；假设 `<A-01..>`
- **端到端交付行为（What to Deliver）**：
  `<声明可复现依赖文件（如 requirements.txt / pyproject.toml），实现从输入标准化到核心物理量输出的完整可调用切片>`
- **验收判据（Acceptance Criteria）**：
  - [ ] 环境依赖已显式声明，严格按 `SPEC.md` 完成输入单位换算、坐标对齐与异常/无解边界处理（严禁用 `0` 冒充无解物理量）
  - [ ] 核心物理计算模块可独立调用并返回量纲明确的结果结构
  - [ ] 在独立 worktree 内验证通过并干净合入集成分支

---

## Ticket 02：`<简短切片标题，如：PC-01～PC-XX 非自证自动化物理约束测试套件>`

- **Blocked by（前置依赖）**：`<None 或 Ticket 01>`
- **专属 Worktree 与分支**：`.worktrees/t2-<slug>` / `physgate/t2-<slug>`
- **关联契约条目**：`SPEC.md` 第 5 节全部物理约束 `<PC-01 .. PC-XX>`
- **端到端交付行为（What to Deliver）**：
  `<将 SPEC.md 全部底层物理约束转化为非零退出码报错的独立自动化测试脚本 tests/test_physics_constraints.py>`
- **验收判据（Acceptance Criteria）**：
  - [ ] `SPEC.md` 每一条 `PC-XX` 均有对应独立自动化测试函数覆盖，容差与先验契约完全一致
  - [ ] 所有真值源自独立解析极限、守恒律、文献表列真值或独立微分基准，零自证循环、零空洞零值放水

---

## Ticket 03（*按需保留 Ticket 03 / Ticket 04，总数严格 2～4 个*）：`<目标算例运行、动态图表生成与 Stage 4 实测日志固化>`

- **Blocked by（前置依赖）**：`Ticket 01`, `Ticket 02`
- **专属 Worktree 与分支**：`.worktrees/t3-<slug>` / `physgate/t3-<slug>`
- **关联契约条目**：`SPEC.md` 全量闭环
- **端到端交付行为（What to Deliver）**：
  `<运行真实算例产出结果与诊断图（图内测试状态须实时运行测试动态读取，禁硬编码字面量），落盘实测日志并清理临时 worktree>`
- **验收判据（Acceptance Criteria）**：
  - [ ] 生成首版结果数据/图表，全套 `PC-XX` 自动化物理测试实测 `PASS`，完整终端输出已保存至 `results/physics_test_stage4.log`
  - [ ] 所有切片分支已合并回集成分支，`.worktrees/*` 临时目录已全部清理完毕
