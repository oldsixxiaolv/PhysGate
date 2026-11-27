# 02 — 物理约束锚定、契约固化、轻量切片与 Worktree 隔离实现（Stage 3 & Stage 4）

本文档定义 `PhysGate` 在 **Stage 3（物理约束共创与契约落盘）** 与 **Stage 4（`TICKETS.md` 切片、Git Worktree 并发实现与物理约束自检）** 的执行规范。

---

## 1. Stage 3a：底层物理约束条件共创（Human-in-the-Loop Physics Anchoring）

在用户确认 Stage 2 初始研究思路后，主 AI **不得立刻写代码**，而必须先围绕该研究思路提炼**候选底层物理约束条件（Physical Constraints / Test Anchors）**，交由人类审阅与补充。

### 物理约束提炼的五大维度
主 AI 应结合具体学科任务，从以下维度梳理可量化的底层物理判据：
1. **量纲齐次性与单位基准（Dimensional & Unit Consistency）**：方程各项量纲严格一致，关键常数与输入输出单位转换零歧义（可通过单位扰动/缩放不变量检验）。
2. **守恒律与收支闭合（Conservation & Budget Closure）**：质量、能量、动量、水汽/化学物质摩尔数或概率归一化在闭合系统/积分域内的残差小于给定数值容差 $\epsilon$。
3. **物理上下界与非负性/正定性（Physical Bounds & Positivity）**：绝对温度 $T > 0\ \text{K}$、浓度/比湿/光学厚度 $\ge 0$、相对湿度/反照率有界、方差/能量谱密度非负等硬边界。
4. **解析极限、退化基准与对称性（Analytical Limits & Degenerate Benchmarks）**：当某物理耦合项置零（如无水汽时虚温退化为干球温度、等温/中性层结下浮力积分为零、均匀场梯度为零）或给定教科书/文献标准算例时，数值解必须精确退化至已知解析值或文献基准值。
5. **物理单调性与定性响应方向（Monotonicity & Perturbation Sign）**：对输入施加强制物理微扰（如增湿、增温、加倍阻尼系数），输出量的变化符号与量级须符合明确物理定律。

### 向用户展示与征询格式（`🛑 GATE 3a`）
- 将候选物理约束逐条列出（每条包含：**约束编号 `PC-01`...、物理含义（专业 + 直白简述）、拟定的自动化数值判据与容差阈值**）。
- 明确向用户提问：**“以上是我根据当前研究思路梳理的候选底层物理约束判据。请您审阅：哪些需要调整阈值或剔除？结合您的专业经验，还有哪些必须满足的物理约束、边界判据或文献基准算例需要补充？”**
- **硬性警告承诺**：在展示时明确声明——所有最终敲定的物理约束绝不只停留在纸面，后续实现与每次整改后都必须编写为**可自动运行的测试脚本**并贴出实测通过日志。
- **立即停止输出，等待用户回复物理约束意见**。

---

## 2. Stage 3b & 3c：最终版研究思路拍板与双基准文件当场落盘

### Stage 3b：展示最终版研究思路 + 物理约束清单（`🛑 GATE 3b`）
收到用户对物理约束的回复后（若用户提出的约束本身存在阈值或定义歧义，先用双版问题追问清楚），主 AI 整合输出：
1. **最终版研究思路**（同样包含**【专业版】**与**【浅显精悍版】**两版，以及被排除的备选路线说明，已完整融入物理约束带来的任何流程微调）；
2. **最终版可检验物理约束总表**（每条含唯一 ID `PC-XX`、精确数学/逻辑表达式、测试输入构造方式、通过容差阈值）。

向用户发出最终拍板请求：**“请确认以上【最终版研究思路 + 物理约束清单】是否正式定稿拍板？您一旦确认，我将立即原原本本固化为 `SPEC.md` 与 `QA_RAW.md` 并进入切片开发。”**
- **立即停止输出，等待用户明确拍板确认**！

### Stage 3c：拍板那一刻当场固化 `SPEC.md` 与 `QA_RAW.md`
一旦收到用户明确拍板确认，**在同一回合立刻落盘以下两份基准契约文件**（严禁延后或边写代码边补）：
1. **`SPEC.md`（最终任务契约文件）**：读取 [`../templates/SPEC.template.md`](../templates/SPEC.template.md)，将敲定的研究目标、原始参考文献清单、所有拍板假设与参数、双版最终研究思路、被排除备选路线、以及全部 `PC-XX` 物理约束判据**原原本本写入项目根目录 `SPEC.md`**。此后未经人类在 Stage 7 明确授权补充，主 AI 严禁私自篡改或放宽 `SPEC.md` 中的任何指标！
2. **`QA_RAW.md`（全部原始问答逐字记录）**：将从初始任务输入到 Stage 3b 用户拍板确认为止的**全部原始问答逐字原封不动写入项目根目录 `QA_RAW.md`**（严禁删减、摘要、润色或重排）。

---

## 3. Stage 4a：轻量垂直切片规划（`TICKETS.md`）

参照 Matt Pocock `/to-tickets` 的 **Tracer-Bullet（曳光弹垂直切片）** 与阻塞依赖图（`Blocked by`）思想，读取 [`../templates/TICKETS.template.md`](../templates/TICKETS.template.md)，根据 `SPEC.md` 在项目根目录生成 `TICKETS.md`。

### 切片铁律
1. **严格控制在 2～4 个切片**：针对科研小任务，**只允许拆分为 2～4 个有清晰前后依赖关系的切片**，严禁把一个小脚本拆成七八个琐碎步骤（如“新建文件夹”“写 import 语句”绝不允许单独成切片）。
2. **端到端可独立验证**：每个切片交付一个可运行验证的垂直闭环（例如：`T1` 数据读取/单位标准化与核心物理算子实现 → `T2` 独立自动化物理约束测试集 `PC-01..PC-N` 构建与解析极限验证 → `T3` 实际数据/算例管线批跑、图表/数值结果输出与全量自检）。
3. **显式声明阻塞边（`Blocked by`）**：标明哪些切片无前置依赖（`None`）或并行前沿（Frontier）可同时启动，哪些必须等待上游切片合入后再启动。

---

## 4. Stage 4b：Git 初始化兜底与 `git worktree` 并发隔离实现

在启动任何代码实现或派发实现子 Agent 之前，必须严格执行以下 Git 隔离协议，**严禁多个 Agent 在同一目录下直接修改文件造成互相覆盖**：

### 步骤 1：Git 仓库检查与 `git init` 兜底
检查当前工作目录是否已是拥有至少一次提交的 Git 仓库（`git rev-parse --is-inside-work-tree` 且 `git rev-parse --verify HEAD` 成功）：
- **若当前目录尚未初始化 Git，或尚无任何提交**：
  1. 先确认存在合理的 `.gitignore`（忽略虚拟环境、临时缓存、`__pycache__/`、`.worktrees/` 等，但保留契约与核心代码/可复现实验小结果）；
  2. 由主 AI 执行 `git init`，并将基准文件（`SPEC.md`、`QA_RAW.md`、`TICKETS.md`、`.gitignore` 等）提交为初始提交：
     ```bash
     git init
     git add SPEC.md QA_RAW.md TICKETS.md .gitignore
     git commit -m "chore(physgate): freeze SPEC.md, QA_RAW.md, and TICKETS.md baseline"
     ```
  3. 只有在初始提交建立完毕后，才能执行 `git worktree add`（空仓库无 `HEAD` 时 `git worktree` 会报错）。

### 步骤 2：子 Agent 独立 `git worktree` 与分支并发协作
- 对当前依赖已满足（Ready Frontier）的切片，若分配子 Agent 协同实现：
  - 为每个切片创建独立的分支与独立的 `git worktree` 目录（例如放在 `.worktrees/ticket-01` 或仓库平级临时 worktree 目录）：
    ```bash
    git worktree add -b physgate/t1-<slug> .worktrees/t1-<slug> HEAD
    ```
  - 向实现子 Agent 传递清晰的上下文指针（`SPEC.md`、`TICKETS.md` 中所属切片编号及其 worktree 绝对路径），要求子 Agent **仅在其专属 worktree 内读写与测试**，完成后提交到其专属分支。
  - 上游或并行子 Agent 完成后，由主 AI（或专门合并 Agent）按 `TICKETS.md` 依赖序将各分支合并回主集成分支，解决潜在冲突，随后清理临时 worktree（`git worktree remove .worktrees/t1-<slug>`），再基于最新集成分支启动下游被阻塞的切片 worktree。
- 若某个单链切片由主 AI 顺序执行，同样保持清晰的切片级 Git 提交边界，确保每次变更可追溯。

---

## 5. Stage 4c：可自动检验的物理约束测试与第一版实测自检

1. **物理约束全量代码化**：`SPEC.md` 中敲定的**每一条 `PC-XX` 物理约束**，都必须编写进自动化测试脚本（例如 Python 的 `tests/test_physics_constraints.py` 配合 `pytest`，或 R/Julia/MATLAB/Fortran 对应的非交互式断言检验脚本，运行失败时返回非零退出码 `exit code != 0`）。
2. **禁止在自检中“放水”**：
   - 断言阈值必须严格等于或严于 `SPEC.md` 拍板的容差；
   - 测试基准值必须来自独立解析公式、守恒律恒等式、物理不等式或文献标准真值，**严禁把被测实现函数自身的输出复制粘贴为期望真值（自证循环）**！
3. **跑通第一版结果并保存实测日志**：
   - 运行主程序产出第一版科研结果文件（数据表、统计量、诊断图像等）；
   - 运行自动化物理约束测试脚本，将完整终端标准输出/标准错误与各项 `PC-XX` 实测数值持久化保存为日志文件（例如 `results/physics_test_stage4.log`），确保全部 `PASS`；
   - 若自检未通过，在 Stage 4 内部定位并修复实现问题（不得私自调宽 `SPEC.md` 阈值蒙混过关！若发现 `SPEC.md` 物理约束本身与真实数据存在科学矛盾，必须停下向用户如实汇报请求裁定）。
   - 全部自检实测通过且文件齐备后，读取 [`./03-independent-review.md`](./03-independent-review.md) 进入 **Stage 5 异构多智能体独立联合审查**。
