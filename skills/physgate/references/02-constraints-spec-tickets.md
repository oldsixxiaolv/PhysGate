# 02 — 物理约束锚定、契约固化、轻量切片与 Worktree 隔离实现（Stage 3 & Stage 4）

本文档定义 `PhysGate` 在 **Stage 3（物理约束共创与契约落盘）** 与 **Stage 4（`TICKETS.md` 切片、Git Worktree 并发隔离实现与物理约束自检）** 的执行规范。

---

## 1. Stage 3a：底层物理约束条件共创（Human-in-the-Loop Physics Anchoring）

在用户确认 Stage 2 初始研究思路后，主 AI **不得立刻写代码**，而必须先围绕该研究思路提炼**候选底层物理约束条件（Physical Constraints / Test Anchors）**，交由人类审阅与补充。

### 物理约束提炼的五大维度
1. **量纲齐次性与单位基准（Dimensional & Unit Consistency）**：方程各项量纲严格一致，关键常数与输入输出单位转换零歧义，输出处于合理物理数量级区间。
2. **守恒律与收支闭合（Conservation & Budget Closure）**：质量、能量、动量、水汽/组分摩尔数或概率归一化在闭合系统/积分域内的残差小于给定数值容差 $\epsilon$。
3. **物理上下界与非负性/正定性（Physical Bounds & Positivity）**：绝对温度 $T > 0\ \text{K}$、气压 $p > 0$、浓度/混合比/光学厚度 $\ge 0$、方差/能量谱密度非负等硬边界（严禁用 `0.0` 冒充无解气压/绝对温度等非物理哨兵值，无解须用 `None`/`NaN` 或显式异常）。
4. **解析极限、文献独立真值与跨形式微分基准（Analytical Limits, Published Benchmarks & Independent Formulations）**：
   - 当某物理耦合项置零或取特殊层结时，数值解须精确退化至解析真值（注意同时断言剖面逐点误差与积分量，防止“全零/负偏差截断”造成空洞通过）；
   - 对比独立公开发表文献表格真值或独立控制方程数值解时，必须在 `SPEC.md` 中如实标明基准的独立性层级（例如：独立文献实验/表列真值 vs 共享同一经验物态闭合的独立微分求解路径）及其先验理论误差界。
5. **物理单调性与定性响应方向（Monotonicity & Perturbation Sign）**：对输入施加强制物理微扰（如增湿、增温、加倍阻尼系数），输出量的变化符号与量级须符合明确物理定律。

### 向用户展示与征询格式（`🛑 GATE 3a`）
- 将候选物理约束逐条列出（每条包含：**约束编号 `PC-01`...、物理含义（专业 + 直白简述）、拟定的先验自动化数值判据与容差阈值**）。
- 明确向用户提问：**“以上是我根据当前研究思路梳理的候选底层物理约束判据与先验容差阈值。请您审阅：哪些需要调整或剔除？结合您的专业经验，还有哪些必须满足的物理约束、边界判据或文献基准算例需要补充？”**
- 明确承诺：所有敲定的物理约束后续均须编写为**可自动运行的非自证测试脚本**并贴出实测通过日志。
- **立即停止输出，等待用户回复物理约束意见**。

---

## 2. Stage 3b & 3c：最终版研究思路拍板与双基准文件当场落盘

### Stage 3b：展示最终版研究思路 + 物理约束清单（`🛑 GATE 3b`）
收到用户对物理约束的回复后（若用户提出的约束存在阈值或定义歧义，先按 `01` 双版开放问题追问清楚），主 AI 整合输出：
1. **最终版研究思路**（包含**【专业版】**、**【浅显精悍版】**及**被排除的备选路线说明**）；
2. **最终版可检验物理约束总表**（每条含唯一 ID `PC-XX`、精确数学表达式、测试输入构造、先验通过阈值及基准独立性说明）。

向用户发出最终拍板请求：**“请确认以上【最终版研究思路 + 物理约束清单】是否正式定稿拍板？您一旦确认，我将当场原样固化为 `SPEC.md` 与逐字问答记录 `QA_RAW.md` 并进入切片实现。”**
- **立即停止输出，等待用户明确拍板确认**！

### Stage 3c：拍板那一刻当场固化 `SPEC.md` 与 `QA_RAW.md`
收到用户明确拍板确认后，**在同一回合当场落盘以下两份基准契约文件并向用户回显文件路径**：
1. **`SPEC.md`（最终任务契约文件）**：读取 [`../templates/SPEC.template.md`](../templates/SPEC.template.md)，将研究目标、原始参考文献锚点、所有拍板假设、双版最终研究思路、被排除备选路线及全部 `PC-XX` 物理约束判据**原原本本写入项目根目录 `SPEC.md`**。未经人类在 Stage 7 明确授权，严禁私自篡改或事后看结果放宽任何容差阈值！
2. **`QA_RAW.md`（封存前期实时逐字问答记录）**：核验从 `Round 0` 初始输入起逐轮实时追加写入的根目录 `QA_RAW.md` 完整无遗漏，将 Stage 3b 最终拍板问答原样追加至末尾，并写入 `--- [FROZEN PRE-IMPLEMENTATION TRANSCRIPT AT STAGE 3c] ---` 封存分隔线（严禁在 Stage 3c 才凭上下文记忆事后默写或重排前期对话）。

---

## 3. Stage 4a：轻量垂直切片规划（`TICKETS.md`）

参照 Matt Pocock `/to-tickets` 的 **Tracer-Bullet（曳光弹垂直切片）** 与阻塞依赖图（`Blocked by`）思想，读取 [`../templates/TICKETS.template.md`](../templates/TICKETS.template.md)，根据 `SPEC.md` 在项目根目录生成 `TICKETS.md`。

1. **严格控制在 2～4 个切片**：针对科研小任务，**只允许拆分为 2～4 个有清晰前后依赖关系的垂直切片**，严禁把一个小脚本拆得过于零碎。
2. **端到端可独立验证**：每个切片交付一个可运行验证的垂直闭环，且环境依赖声明（如 `requirements.txt` 或 `pyproject.toml`）须在首切片一并明确，确保任意干净环境可复现。
3. **显式声明阻塞边（`Blocked by`）**：标明哪些切片无前置依赖（`None`）可并行启动，哪些必须等待上游切片合入后再启动。

---

## 4. Stage 4b：Git 基准提交与 `git worktree` 并发隔离协议

无论当前目录是全新空目录还是已有历史提交的 Git 仓库，启动实现前**必须先将冻结的契约基准写入集成分支提交**，防止 `git worktree add` 检出不包含 `SPEC.md`/`QA_RAW.md`/`TICKETS.md` 的旧 `HEAD`，或误把用户无关未提交改动卷入提交：

### 步骤 1：仓库状态、Git 身份与 `.gitignore` 安全预检
1. **Git 仓库初始化（若尚无 Git）**：若 `git rev-parse --is-inside-work-tree` 失败，在项目根目录执行 `git init -b main`。
2. **脏工作区保护**：若已是已有提交的仓库，先执行 `git status --porcelain` 检查是否存在与本次任务无关的未提交修改。若存在，**严禁擅自 `git add -A` 把用户的未提交改动混入基准提交，也严禁重置覆盖**——必须先询问用户如何处理（如先由用户自行提交/`git stash`，或在确认无冲突后仅精确暂存本次契约文件）。
3. **Git 提交身份检查**：验证 `git config user.name` 与 `git config user.email` 非空；若未配置，立即中断并提示用户配置 Git 身份，禁止伪造身份或跳过基准提交。
4. **确保 `.worktrees/` 与 `.physgate_reviews/` 被忽略且不误暂存脏 `.gitignore`**：
   - 若项目根目录尚无 `.gitignore`，新建 `.gitignore`（写入 `__pycache__/`、`.pytest_cache/`、`.venv/`、`.worktrees/`、`.physgate_reviews/`）并随步骤 2 一并暂存提交；
   - 若已有 `.gitignore` 且无未提交改动（`git diff --quiet -- .gitignore && git diff --cached --quiet -- .gitignore`），按需追加缺失忽略项并随步骤 2 暂存；
   - 若已有 `.gitignore` 含有用户未提交改动，**严禁触碰或 `git add .gitignore`**，改为将 `.worktrees/` 与 `.physgate_reviews/` 写入本地 `.git/info/exclude`。

### 步骤 2：在新建集成分支建立冻结基准提交（新老仓库均必做，严禁重置已有分支！）
先检查目标集成分支名 `physgate/<task-slug>` 是否已存在（`git show-ref --verify --quiet refs/heads/physgate/<task-slug>`）：若已存在，询问用户或改用带轮次后缀的新分支名（如 `physgate/<task-slug>-v2`），**严禁使用 `git checkout -B` 静默重置已有分支历史**！随后使用 `git switch -c` 创建新集成分支，精确暂存契约文件（仅当步骤 1.4 新建或安全更新了干净 `.gitignore` 时才一并 `git add .gitignore`），校验 `HEAD` 有效：
```bash
git switch -c physgate/<task-slug>
git add SPEC.md QA_RAW.md TICKETS.md
# 仅在新建或原本干净的 .gitignore 上由本流程写入忽略规则时执行：git add .gitignore
git commit -m "chore(physgate): freeze SPEC.md, QA_RAW.md, and TICKETS.md baseline"
git rev-parse --verify HEAD
```

### 步骤 3：全切片强制独立 `git worktree` 隔离实现与外部数据绝对路径寻址
- **每个切片均必须在独立分支与独立 `git worktree` 内开发**（无论是多子 Agent 并行执行 Ready Frontier 切片，还是单链顺序切片，一律一票一 worktree，保证工作区严格隔离与干净合并回滚）：
  ```bash
  git worktree add -b physgate/t1-<slug> .worktrees/t1-<slug> physgate/<task-slug>
  ```
- **未追踪大文件/文献的绝对路径寻址（防 Worktree 找不到输入）**：由于 `git worktree` 仅检出已提交的追踪文件，用户本地未入库的原始数据目录（如 `data/`）或参考文献（如 `refs/*.pdf`）不会自动出现在 `.worktrees/t1-<slug>/` 相对路径下。主 AI 在派发切片任务时，必须向子 Agent 显式传入这些未追踪输入文件的**真实绝对路径**（或经用户明确同意后将小型样本数据随基准一并纳入版本控制），要求子 Agent **仅在其专属 worktree 内写入代码与测试产物**并提交至专属分支。
- 完成后按 `TICKETS.md` 依赖序将各分支合并回 `physgate/<task-slug>` 集成分支，解决冲突后清理临时目录（`git worktree remove .worktrees/t1-<slug>`）。

---

## 5. Stage 4c：非自证物理约束测试与第一版实测自检

1. **物理约束全量代码化**：`SPEC.md` 中敲定的**每一条 `PC-XX` 物理约束**，都必须编写进自动化测试脚本（如 `tests/test_physics_constraints.py`，失败即返回 `exit code != 0`）。
2. **严禁“放水测试”**：断言阈值必须严格遵循 `SPEC.md` 先验拍板值；期望真值必须来自独立解析极限、守恒恒等式、物理不等式或文献标准真值，**严禁拿被测实现函数自身的输出充当测试真值**！若生成可视化诊断图，图内展示的任何测试通过数或误差指标必须由脚本**实时运行测试/计算动态生成**，严禁硬编码 `"PASS"` 字符串字面量！
3. **跑通第一版结果并持久化实测日志**：在明确声明且已激活的运行环境（如 Python `>= 3.10` 的 `conda` / `venv` / `uv` 环境）中运行主程序与测试套件（如 `python -m pytest -v`），保存首版结果与完整测试终端日志（如 `results/physics_test_stage4.log`）。全部 `PASS` 后，读取 [`../references/03-independent-review.md`](../references/03-independent-review.md) 进入 **Stage 5 异构多智能体独立联合审查**。
