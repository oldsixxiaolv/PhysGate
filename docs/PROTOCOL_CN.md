# PhysGate 完整协议规范（v0.6.0）

[返回 README](../README_CN.md) · [English](./PROTOCOL.md) · **简体中文** · [学科与专题技能包](../skills/physgate/domain-packs/README.md)

<p align="center">
  <img src="../assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.6.0 模块化任务、解耦破壁、回退闭环与物理专题包流程图" />
</p>

---

## 1. 核心设计哲学与五条工程铁律

科学计算代码与普通业务软件完全不同：一段代码可以零报错跑通、画出极其平滑的曲线，背地里却漏乘了球坐标体积元（$r^2\sin\theta$）、搞反了边界通量正负号，或者违背能量守恒。

**PhysGate**（[`skills/physgate/SKILL.md`](../skills/physgate/SKILL.md)）在同时兼容 **终端 CLI 与桌面端 GUI** 的单一技能入口下确立了五条铁律：

1. **AI 摊开隐含物理条件，人类研究者拍板**：AI 绝不暗自脑补缺失的边界条件、正负号约定或单位制，一律用「专业版 + 大白话版」开放追问交由你裁定（`🛑 GATE 1` & `🛑 GATE 2`）。
2. **写任何求解代码前，先由人审并用 SHA-256 锁死物理测试**：`tests/test_physics.py` 必须由你亲手编写或逐行严审，并在**写第一行求解代码之前计算 SHA-256 校验和锁死（`🛑 GATE 3b`）**；编码阶段严禁 AI 改动锁死测试哪怕一个字节。
3. **做题人与考官彻底解耦（绝不自己写代码又自己出题判卷）**：在 `Task 3` 中，写求解器的模型（主 AI 与可选的外部异构盲算模型）**只负责按 `SPEC.md` 写求解器**；由一个**零主 AI 对话历史、自己不写竞争求解器的「空白考官兼书记员」**（本机零上下文子 Agent 或异构家族无状态外部 CLI）独立编写刁钻考卷、注入变异错雷、同场跑数值对账，并将实测结果**原封不动写入 `AUDIT_REPORT.md`**，杜绝主 AI 居中自我辩解。
4. **统一询问人类的灵活回退与复审机制**：凡涉及「改完代码是否回退 Stage 5 复审」「发现深层矛盾是否回退上一阶段 / 上一 Task」等跳出当前流程的操作，AI **既不死板强制循环，也不擅自偷改上游契约，而是一律展示实测状态询问你来决定**。
5. **Stage 7（`🛑 GATE 5`）强制人工读代码与私密算例收尾**：测试通过绝不自动结项——必须展示「方程↔`file:line` 映射」与「6 列外部库行为表」、请你运行未给 AI 看过的私密留出算例，并由你亲口确认读完代码后才正式收尾。

---

## 2. CLI 与桌面端双端兼容规范 & Step 0 菜单

为保证在终端 CLI（`claude`、`codex`、`gemini`、`opencode`）与桌面端 GUI（Claude Desktop、Codex App、Antigravity、Cursor 等）体验一致：

- **零后台终端交互阻塞**：严禁在 Shell 命令中调用 `read -p`、`select`、`fzf` 等交互式 TTY 读取，彻底杜绝桌面端卡死。
- **自适应点选卡片 + 参数直达**：桌面端与新版 CLI 优先弹出原生可视化点选组件（`AskUserQuestion` / `ask_question`），纯聊天环境自动回退为数字编号卡片，同时支持 `/physgate open task2` 等快捷参数直达。
- **桌面端 `PATH` 自动补全**：探测外部 CLI 前自动补齐 `/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin`，解决桌面端 GUI 默认环境变量不全问题。

### 模块化任务与产物交接表

| Step 0 菜单项 | 覆盖阶段与确认门 | 输入文件 | 落盘交付文件 |
| :--- | :---: | :--- | :--- |
| **`[1]` Task 1 · 苏格拉底对齐与设计** | Stage 1–2 (`GATE 1`, `GATE 2`) | 物理问题描述、方程或论文笔记 | **`DESIGN.md`** + `.physgate_local/QA_RAW.md` |
| **`[2]` Task 2 · 锁死测试与切块实现** | Stage 3–4 一体化 (`GATE 3a`, `GATE 3b`) | `DESIGN.md` *（或直接给出模型）* + 可选物理专题包 | **`SPEC.md`**、SHA-256 锁死的 **`tests/test_physics.py`**、**`TICKETS.md`** 与 **求解器代码** |
| **`[3]` Task 3 · 实证破壁与人工终审** | Stage 5–7 (`GATE 4`, `STOP GATE 5`) | 求解器代码 + `tests/test_physics.py` *（及 `SPEC.md`）* | **`AUDIT_REPORT.md`** *（按需附 **`tests/test_adversarial_cases.py`**）* + Stage 7 签字收尾 |
| **`[4]` Domain & Topic Packs · 学科与专题技能包** | 按专题分类管理 (`GATE X1 / P1–P3`) | 现成源码（`equation-xray`）或本研究方向常见物理坑点 | **`EQUATION_CHECK.md`** 或本机/PR 共享 [`domain-packs/<topic>/<slug>.pack.md`](../skills/physgate/domain-packs/README.md) |

---

## 3. `Task 1`：苏格拉底对齐与研究设计（Stage 1–2 → `DESIGN.md`）

- **Stage 1（`🛑 GATE 1`）**：通过纯文本开放式「专业版 + 大白话版」追问（自动融合本机或仓库匹配的**物理专题约束包**必问项），厘清稳态/瞬态、边界算子、坐标体积元权重、守恒律预期与单位制。
- **Stage 2（`🛑 GATE 2`）**：经你确认后落盘 **`DESIGN.md`**（专业方案 + 大白话摘要 + 排除路线及理由），全程不写业务代码。

---

## 4. `Task 2`：挖物理条件、人审锁死测试与切块实现（Stage 3–4 一体化）

### 为什么 Stage 3 与 Stage 4 必须合并为 `Task 2`？
只揪出物理条件却不衔接编码测试等于纸上谈兵；先写求解器再补测试则会退化成顺着错逻辑盖章。`Task 2` 将 **Stage 3a → Stage 3b → Stage 4** 锁定为一个整体：

1. **Stage 3a（`🛑 GATE 3a`）— 五大通用物理维度 + 领域专题包（生成 `SPEC.md`）**：
   - **物理值域与正定性**：$T > 0\ \text{K}$、$\rho \ge 0$、概率 $p_i \in [0, 1]$、因果速度 $|v| < c$、刚度/度规矩阵正定性。
   - **守恒律与对称性**：能量、动量/角动量、电荷、粒子数、量子波函数归一化 $\int |\psi|^2\,dV = 1$（含柱坐标 $r\,dr\,d\phi$、球坐标 $r^2\sin\theta\,dr\,d\theta\,d\phi$ 权重）、宇称、厄米性、互易性。
   - **量纲与单位制自洽**：明确 SI 或无量纲基准；$\exp(\cdot)$、$\ln(\cdot)$、$\sin(\cdot)$ 自变量严格无量纲。
   - **简单特例手算核对（解析极限）**：如令耦合系数 $\lambda = 0$ 退化为自由粒子/简谐振子精确解、均匀常值场 $\nabla u = 0$ 退化为零通量，同时校核逐点场与积分量。
   - **调输入看变化方向（物理单调性）**：微调阻尼、势垒或驱动项时输出响应的必然正负方向。
   - **可选私密留出算例（防 AI 针对公开测试刷分）**：支持你在 `.physgate_local/holdout/` 存放 1–2 个 Stage 4 编码期间不给 AI 打开的私密测试，留到 Stage 7 检验。
2. **Stage 3b（`🛑 GATE 3b`）— 写代码前逐行严审并 SHA-256 锁死测试**：
   - 由你亲手写或逐行严审 `tests/test_physics.py`，立即执行 `shasum -a 256 tests/test_physics.py > .physgate_local/test_physics.sha256` 锁死校验和。
3. **Stage 4 — `git worktree` 切块实现**：
   - 拆分为 2–4 个精简可读切块写入 `TICKETS.md`，合入后校验测试 SHA-256 未变并现场跑通 `pytest -v tests/test_physics.py`。

---

## 5. `Task 3`：解耦实证破壁、回退策略与 Stage 7 人工终审（Stage 5–7）

### Stage 5 严格角色解耦（隔离目录 `$STAGE_DIR`）
- **做题人**（主 AI 以及引擎 `[2]` 中的外部盲算模型）：**只按 `SPEC.md` 写求解器，绝不出考题、绝不写审查总结**。
- **空白考官兼书记员**（本机零上下文子 Agent 或异构家族无状态外部 CLI；零主 AI 聊天历史、自己不写竞争求解器）：独立负责埋雷、出刁钻考卷、跑同场对账，并**原封不动写出 `AUDIT_REPORT.md`**。

#### 引擎 `[1]`（默认）：本机空白考官子智能体（零外部 CLI 配置）
使用**当前宿主客户端自带的「零上下文原生子 Agent」**（如 Claude Code 的 `Task` 子 Agent、Antigravity 的 `invoke_subagent`、Codex 的隔离子会话——不带主 AI 聊天历史）：
1. **故意往代码副本里埋雷测报警器（变异测试）**：在 `$STAGE_DIR/mutants/` 中故意改反通量符号、删掉坐标权重、扰动常数，用 `tests/test_physics.py` 实测能否报错拦截（`FAILED` = Killed ✅；`PASSED` = Survived ❌，直接定位测试漏检点）。
2. **中立考官出刁钻考卷真跑**：独立编写 `exam_tricky_cases.py`（逼近物理下界、$\lambda \to 0$、$10^6:1$ 刚性比、非均匀网格、边界尖峰），实测守恒残差、正定性、对称性与无 `NaN/Inf`。
3. **原样落盘 `AUDIT_REPORT.md`**：不经主 AI 修饰直接交给你。

#### 引擎 `[2]`（增强可选 · `1–N` 轮）：多家族背靠背盲算 + 空白考官同卷对账
1. **Phase 5a — 纯粹背靠背盲算（盲算员绝不自己出题！）**：调度 `>= 1` 个异构模型家族外部 CLI（如 Gemini、Codex、DeepSeek、Qwen 或 OpenCode 免费 `opencode/*-free` 模型；保密模式下先经 `🛑 GATE 4` SHA-256 白名单沙盒审批）。每个外部模型**只看 `SPEC.md` + `tests/test_physics.py`（绝不看主 AI 的 `solver.py`！）**，各自独立交出一份参考求解器 `ref_solver_<i>.py` 后立即退场。
2. **Phase 5b — 空白考官统一出卷同场对账 + 原样记账**：当配置了 $\ge 2$ 个外部异构家族时，**直接指派另一个异构家族的独立无状态 CLI 进程担任中立考官**（连主 AI 同源家族盲区都一并规避；若只配了 1 个外部家族，则由宿主零上下文子 Agent 跑客观对账脚本）。考官执行变异测试并统一编写刁钻考卷 `exam_tricky_cases.py`，让主 AI 的 `solver.py` 与所有外部盲算的 `ref_solver_1..K.py` 同卷比对数值，最后原样写入 `AUDIT_REPORT.md`！

### Stage 6、Stage 7（`🛑 GATE 5`）与询问式回退策略
- **Stage 6 — 改完代码后询问人类是否回退 Stage 5 复审**：Stage 6 修完问题并跑通本地 `pytest` 后，AI 展示精简 `git diff` 摘要并**询问你选择**：**`[1]` 不必复审，直接通过进入 Stage 7**（避免小修小补强制空转）、**`[2]` 回退到 Stage 5 再跑一轮破壁复审**、或 **`[3]` 回退到 `Task 2` / `Task 1` 调整契约**。
- **Stage 7（`🛑 GATE 5`）人工终审与可选回退**：展示**「核心方程↔`file:line` 对照」**与**「6 列外部库函数行为表」**，并请你亲自跑 `.physgate_local/holdout/` 私密算例；若发现疑问，**询问你是回退 Stage 6 修改还是记入已知适用边界结项**；只有你亲口确认读完代码与库函数表后，`Task 3` 才正式结项。
- **跨阶段统一询问原则**：全流程任何地方若遇到上游矛盾或跳出当前步骤的需求，一律**先询问你，按你的决定回退或继续**。

---

## 6. 学科与专题技能包（`[4]` — 内置 `Equation X-Ray` 与 `Atmosphere`）

由 [`04-domain-packs.md`](../skills/physgate/references/04-domain-packs.md) 与 [`PACK.template.md`](../skills/physgate/templates/PACK.template.md) 统一管理，[`skills/physgate/domain-packs/`](../skills/physgate/domain-packs/README.md) 按专题收纳所有通用核验小技能与各物理专业约束包：
- **[`general/equation-xray.pack.md`](../skills/physgate/domain-packs/general/equation-xray.pack.md)**：**代码逆向还原物理公式**——屏蔽注释纯源码盲读，逐段反推真实离散方程、量纲表、静默近似与 6 列外部库行为表，落盘 **`EQUATION_CHECK.md`**。
- **[`atmosphere/atmospheric-physics.pack.md`](../skills/physgate/domain-packs/atmosphere/atmospheric-physics.pack.md)**：**Atmosphere（大气科学物理约束包）**——湿空气混合比 $w$ 与比湿 $q$ 及海拔气压依赖、静力标高与 Dines 整层能量恒等式、三维与 $f$ 平面科氏力零做功及 $\omega$ 垂直速度符号、灰体辐射平衡极限与近地面粗糙度对数风廓线物理定义域。
- **本机自生成或 PR 共建**：研究者可随时把本方向常见物理问题生成新的 `<topic>/<slug>.pack.md`，选择仅保存在本机应用目录（macOS `~/Library/Application Support/PhysGate/domain-packs/`）或提交 PR 到本仓库（由仓库 [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) 内置纯标准库 Python 脚本自动检查 YAML 字段与断链，无需消耗任何大模型 Token）。

---

## 7. 保密防护模式（Confidential Mode）沙盒规范

详见 [`05-confidential-mode.md`](../skills/physgate/references/05-confidential-mode.md)：严格执行 `Public / Sanitized / Private` 三级分类，`Private` 数据永不出本机；调用外部 CLI 前必须经 `🛑 GATE 4` SHA-256 清单审批，并优先使用无根容器（`-v "$STAGE_DIR:/work:ro"`）或 Linux `bwrap` 隔离（macOS 已弃用的 `sandbox-exec` 兜底强制跑 `/bin/cat` 防漏探针，探针不通立即阻断外发）。
