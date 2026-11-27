# PhysGate — 科研小任务物理门控工作流（Agent Skill）

> **先苏格拉底双版追问对齐、再锚定可执行底层物理判据、后轻量切片并发实现与异构多智能体无污染盲审闭环。**  
> *Physics-gated research micro-task workflow for AI coding agents: Dual-register Socratic alignment, executable physics test anchors, lightweight vertical slicing, and zero-contamination cross-family multi-agent blind review.*

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Invocation: Manual /physgate](https://img.shields.io/badge/Invocation-%2Fphysgate%20only-orange.svg)](./skills/physgate/SKILL.md)
[![Progressive Disclosure](https://img.shields.io/badge/Architecture-Progressive%20Disclosure-success.svg)](./skills/physgate/references/)

---

## English Abstract

**PhysGate** (`name: physgate`) is a discipline-enforcing open-source Agent Skill tailored for **scientific computing and quantitative research micro-tasks**. Instead of letting an LLM hallucinate silent physical approximations, offer lazy multiple-choice defaults, write tautological ("watered-down") unit tests, or grade its own homework, **PhysGate** enforces a strict, stage-gated pipeline:

1. **Manual-Only Invocation (`disable-model-invocation: true`)**: Zero context window overhead in everyday conversations; triggered strictly when you type `/physgate`.
2. **Dual-Register Socratic Questioning (No Pre-packaged Choices)**: Every question is presented in both **Technical** and **Plain-Language** versions without recommended answers. Any conflict with reference literature (units, domain validity, boundary conditions) or unstated assumption (steady-state, hydrostatic approximation, grid resolution/interpolation) triggers mandatory follow-up rounds for human sign-off.
3. **Executable Physics Test Anchors & Frozen Contracts**: Before a single line of scientific code is written, human and AI co-design underlying physical constraints (conservation laws, dimensional homogeneity, analytical limits, perturbation monotonicity). Upon final human approval, the workflow freezes `SPEC.md` and the verbatim Q&A transcript `QA_RAW.md`.
4. **2–4 Tracer-Bullet Slices & `git worktree` Isolation**: Work is decomposed into 2–4 dependent slices (`TICKETS.md`), executed safely across isolated `git worktree` branches (with automatic `git init` fallback), and verified against automated physics tests.
5. **Zero-Contamination Heterogeneous Blind Review + Non-Voting Clerk**: Raw file paths (`references` + `QA_RAW.md` + `SPEC.md` + `code/tests/results`) are fed **without executor summaries** to ≥2 external agents from **pairwise-distinct model families** (e.g., OpenAI via Codex + Gemini/DeepSeek via OpenCode when the main AI is Claude; **hard fail-closed abort if offline—roleplay is strictly forbidden**). Reviewers audit both the code and the physics tests themselves for watered-down tolerances or circular assertions in `REVIEW_BOARD.md`. An independent non-reviewing Clerk subagent synthesizes findings verbatim (preserving reviewer disagreements side-by-side), followed by test-verified remediation and a final human physics-amendment loop.

---

## 一、项目背景与科研 AI 核心痛点

科研工作者在用 AI 辅助写数值分析、物理诊断或数据处理代码时，最容易栽在两件事上：**一是把过大的课题直接甩给 AI 包办，二是让 AI 在沉默中替你做完了科学假设。**

即便把目标收敛到一个明确的**科研小任务**，常规 Agent 工作流依然普遍存在四大顽疾：

1. **隐含假设静默脑补**：文献公式往往绑定特定前提（如静力平衡、伪绝热假定、特定坐标插值或单位制）。普通 AI 遇到未说明的细节会直接“按默认惯例脑补”，代码跑得飞快，物理前提却早已偏离你的真实意图。
2. **预设选项诱导人类偷懒**：部分提问类工具会直接给出“推荐选 A，回复 yes 即可”。科研探索中，一旦顺着 AI 的预设选项走，研究者就失去了亲自推敲边界条件的机会。
3. **纸面物理约束与“放水测试”**：AI 声称做了验证，点开测试脚本却发现容差设成 `tol = 10.0`、漏掉奇异边界，甚至直接拿被测函数自己的输出粘贴成期望真值（自证循环）。
4. **同源盲区与审查污染**：让主 AI 自己检查自己，或者由主 AI 写一段“我已完美实现……”的总结喂给另一个模型审阅，本质上是在审阅主 AI 的修饰性叙事，而非审阅原始科学产物。

**PhysGate** 正是为根治上述四大痛点而设计的**硬门控（Stage-Gated）科研小任务技能包**：只针对你拆解好的具体科研小任务，用制度化的阶段门控把科学裁决权牢牢留给人类，用可执行物理判据与跨厂商盲审锁死工程质量。

---

## 二、设计灵感与开源致谢（Inspirations & Acknowledgments）

PhysGate 站在以下三项优秀方法论与开源工作的肩膀上，并针对自然科学与严谨数值计算场景进行了深度重构：

- **AlphaCodium（*Ridnik et al., 2024 — From Prompt Engineering to Flow Engineering*）**  
  借鉴其 **Flow Engineering（多阶段流工程）** 与 **Test Anchors（测试锚点）** 核心思想：将单次脆弱的代码生成改造为多阶段可验证管线，并把底层物理守恒律、退化解析极限与量纲一致性转化为不可绕过的自动化测试锚点。
- **Matt Pocock's Agent Skills（[`mattpocock/skills`](https://github.com/mattpocock/skills)）**  
  借鉴其 `writing-for-agents` 的**渐进式披露（Progressive Disclosure，防 AI 看到后文提前抢跑）**、`/grill-me` 的设计树前沿探索、以及 `/to-spec`、`/to-tickets`、`/implement-spec` 的契约化开发、**2～4 个 Tracer-Bullet 轻量垂直切片**与 `git worktree` 并发分支隔离机制。针对科研场景，PhysGate 刻意移除了 `/grill-me` 中的“推荐答案”，强制采用**【专业版】+【浅显易懂版】双段无选项追问**，要求研究者逐题亲自拍板。
- **ARIS — Auto-claude-code-research-in-sleep（[`wanshuiyin/Auto-claude-code-research-in-sleep`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)）**  
  借鉴其 **Reviewer Independence Protocol（无过滤原始产物跨模型审查协议）**，并进一步强化为：**主 AI 严格回避审查 + 至少 2 个与主 AI 及彼此两两不同厂商家族的外部模型并行独立盲审 + 专项审计物理测试脚本是否存在“放水测试” + 独立不参审“书记员（Clerk）”子 Agent 原话并列汇总《联合整改意见》**。

---

## 三、完整工作流全景图（Stage 1 → Stage 7）

```mermaid
flowchart TD
    Start(["用户输入 /physgate + 科研小任务 + 参考文献路径"]) --> S1

    subgraph Align ["第一部分：双版问答对齐与物理锚定"]
        S1["Stage 1：阅读文献与双版开放追问<br/>每题含【专业版 + 浅显版】，禁给推荐选项"]
        G1{"GATE 1：人类逐题作答<br/>与文献冲突或隐含假设未明？"}
        S1 --> G1
        G1 -- "有冲突或隐含假设未决（禁脑补）" --> S1
        G1 -- "全部由人类亲自拍板" --> S2

        S2["Stage 2：展示初始完整研究思路<br/>【专业版 + 浅显精悍版】+ 被排除备选路线"]
        G2{"GATE 2：人类审定思路<br/>是否准确无误？"}
        S2 --> G2
        G2 -- "需调整修改" --> S1
        G2 -- "确认方向正确" --> S3a

        S3a["Stage 3a：AI 提炼候选底层物理约束判据<br/>向人类展示并征询增删修正"]
        G3a{"GATE 3a：人类回复物理约束"}
        S3a --> G3a
        G3a --> S3b["Stage 3b：整合输出【最终版研究思路 + 物理约束总表】"]
        G3b{"GATE 3b：人类最终拍板确认"}
        S3b --> G3b
        G3b -- "继续微调" --> S3a
        G3b -- "拍板定稿！当场原样固化" --> Freeze["Stage 3c：当场落盘两份不可篡改基准<br/>1. SPEC.md（最终任务契约）<br/>2. QA_RAW.md（全部原始问答逐字记录）"]
    end

    subgraph Build ["第二部分：轻量切片、Worktree 隔离与物理自检"]
        Freeze --> S4a["Stage 4a：生成 TICKETS.md（严格 2~4 个依赖切片）"]
        S4a --> S4b["Stage 4b：无 Git 则先 git init 建初始提交<br/>子 Agent 在独立 git worktree / 分支并发开发后合并"]
        S4b --> S4c["Stage 4c：将物理约束写成自动化测试脚本<br/>跑通第一版结果 + 全量物理约束自检日志"]
    end

    subgraph Review ["第三部分：异构多智能体盲审与双闭环整改"]
        S4c --> CheckExt{"外部异构智能体连通性 &<br/>三方两两不同家族核验"}
        CheckExt -- "未连接 / 失败 / 同家族" --> Abort(["立即中断并如实报错！<br/>严禁主 AI 模拟扮演审查方"])
        CheckExt -- "核验通过" --> S5a["Stage 5a：机械投喂纯原始文件路径清单（零总结/零引导）<br/>各外部智能体并行独立盲审写入 REVIEW_BOARD.md<br/>（同时核查实现代码 + 物理测试脚本有无放水）"]
        S5a --> S5b["Stage 5b：独立不参审【书记员子 Agent】读取 REVIEW_BOARD.md<br/>客观归类《联合整改意见》（禁删减/禁辩护/分歧原话并列）"]
        S5b --> S6["Stage 6：主 AI 修复测试与代码<br/>强制重跑全部物理约束测试并贴出实测输出"]
        S6 --> G4{"GATE 4：人类审阅过程与结果<br/>补充此前漏掉或未讲清的物理条件"}
        G4 -- "提出补充物理条件 / 修改意见" --> S7["Stage 7：更新 SPEC.md + 增补物理测试脚本 + 整改代码<br/>再次重跑全套物理约束测试并贴出实测输出（禁口头交差）"]
        S7 --> Done(["交付最终科研小任务结果与完整实测证据链"])
        G4 -- "确认完全满足要求" --> Done
    end
```

---

## 四、渐进式披露目录结构（Repository Layout）

PhysGate 严格遵循 **Progressive Disclosure（按阶段渐进披露）** 工程规范：`SKILL.md` 仅充当轻量门控状态机，后序阶段细节与长模板按阶段拆分存放于 `references/` 与 `templates/`，执行 AI 走到哪一阶段才读取对应文件，从源头避免上下文膨胀与“看到模板就提前抢跑写代码”。

```text
PhysGate/
├── .claude-plugin/                        # Claude Code 插件清单支持
│   ├── marketplace.json
│   └── plugin.json
├── .codex-plugin/                         # Codex CLI 插件清单支持
│   └── plugin.json
├── skills/
│   └── physgate/                          # 核心独立技能包（可直接整体复制或软链）
│       ├── SKILL.md                       # 总控入口：disable-model-invocation: true + 7 阶段硬门控
│       ├── references/                    # 渐进式披露阶段细则（按阶段即时读取）
│       │   ├── 01-socratic-questioning.md # 双版无选项追问、文献冲突/隐含假设触发器、QA_RAW 规范
│       │   ├── 02-constraints-spec-tickets.md # 物理判据五维提炼、SPEC/QA_RAW 落盘、2~4 切片与 git worktree
│       │   └── 03-independent-review.md   # 纯路径零污染投喂、两两异构核验、盲审看板、书记员汇总与复测闭环
│       └── templates/                     # 干净结构化交付物模板
│           ├── SPEC.template.md           # 《最终任务契约文件》模板
│           ├── TICKETS.template.md        # 2~4 垂直切片与 Worktree 规划模板
│           └── REVIEW_BOARD.template.md   # 异构盲审原话看板与《联合整改意见》模板
├── .gitignore
├── LICENSE                                # MIT 开源协议
└── README.md
```

---

## 五、安装与唤醒方式（Installation & Usage）

### 1. 安装 Skill

任选以下一种方式安装（切勿对同一智能体同时用多种方式重复安装）：

#### 方式 A：直接复制或软链接到智能体全局/项目技能目录（最直观、零依赖）

```bash
# 克隆仓库到本地（如 ~/Developer/PhysGate）
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate

# 安装到 Claude Code 全局技能目录（推荐软链接，方便 git pull 同步更新）：
mkdir -p ~/.claude/skills
ln -s ~/Developer/PhysGate/skills/physgate ~/.claude/skills/physgate
# （若偏好拷贝独立副本，也可执行：cp -r ~/Developer/PhysGate/skills/physgate ~/.claude/skills/physgate）

# 安装到跨智能体通用技能目录（支持 Codex CLI / OpenCode / Gemini CLI / Antigravity 等）：
mkdir -p ~/.agents/skills
ln -s ~/Developer/PhysGate/skills/physgate ~/.agents/skills/physgate
```

#### 方式 B：通过 `skills` CLI 工具安装

```bash
npx skills@latest add oldsixxiaolv/PhysGate
```

#### 方式 C：仅在单个科研项目内局部启用

```bash
mkdir -p /path/to/your-research-project/.claude/skills
cp -r ~/Developer/PhysGate/skills/physgate /path/to/your-research-project/.claude/skills/physgate
```

### 2. 手动唤醒方式（严禁自动触发）

由于 `SKILL.md` 已强制设置 `disable-model-invocation: true`，PhysGate 在日常普通聊天中**绝对不会自动触发，也不会占用常驻上下文**。当你需要攻克一个科研小任务时，在终端智能体中手动输入 `/physgate` 唤醒：

```text
/physgate 我想根据 ./refs/Bolton1980.pdf 和探空样本 ./data/sounding_00z.csv，写一个计算 CAPE 和 CIN 并对比虚温订正前后差异的诊断脚本。
```

---

## 六、外部异构审查工具前置配置（Codex / OpenCode 等）

PhysGate 的 **Stage 5（独立联合审查）** 强制要求至少 **2 个外部审查智能体**参与盲审，且必须满足**三方两两异构**：

$$\text{Family}(\text{Main AI}) \neq \text{Family}(\text{Reviewer A}), \quad \text{Family}(\text{Main AI}) \neq \text{Family}(\text{Reviewer B}), \quad \text{Family}(\text{Reviewer A}) \neq \text{Family}(\text{Reviewer B})$$

> ⚠️ **注意区分“调用外壳”与“底层模型家族”**：`OpenCode`、API 网关等只是调用工具外壳；必须按实际底层模型（`anthropic` / `openai` / `google` / `deepseek` / `xai` / `qwen` 等）核验异构性！若外部工具未连接或报错，PhysGate 会**立即熔断报错**，绝不允许主 AI 自行模拟扮演审稿人。

### 推荐异构配置组合示例（以 Claude Code 作为主 AI 为例）

| 席位 | 角色 | 推荐工具通道 | 底层模型示例 | 模型家族 |
| :--- | :--- | :--- | :--- | :--- |
| **Main AI** | 执行与编排（回避审查） | `Claude Code` | `claude-opus-4-6` / `claude-sonnet-4-6` | `anthropic` |
| **Reviewer A** | 独立盲审审稿人 1 | `Codex CLI`（或 `codex` MCP） | `gpt-5.4` / `o3` | `openai` |
| **Reviewer B** | 独立盲审审稿人 2 | `OpenCode CLI` | `google/gemini-2.5-pro` 或 `deepseek/deepseek-reasoner` | `google` 或 `deepseek` |

### 前置安装与连通性自检步骤

1. **配置 Codex CLI（提供 OpenAI 家族模型审查）**：
   ```bash
   codex --version
   codex login                                  # 完成一次性账号或 API Key 登录鉴权
   codex exec "Reply with OK"                   # 验证非交互调用正常返回
   ```
   *(可选：若你同时安装了 [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) 的 `codex` MCP Server，主 AI 也可直接通过 `mcp__codex__codex` 调用。)*

2. **配置 OpenCode CLI（提供第三厂商异构模型审查，如 Gemini / DeepSeek / Grok / Qwen）**：
   ```bash
   opencode --version
   opencode auth                                # 配置 Google / DeepSeek / xAI 等第三方模型凭证
   opencode models                              # 查看当前可用 provider/model 列表，确认非 Anthropic 且非 OpenAI
   opencode run -m google/gemini-2.5-pro "Reply with OK"
   ```

3. **（推荐）在科研项目 `CLAUDE.md` 或 `AGENTS.md` 中固定审查路由**：  
   你可以在研究项目根目录的 `CLAUDE.md` 中写明本机偏好的两个异构审查命令，避免每次询问：
   ```markdown
   ## PhysGate External Reviewers
   - Reviewer A (openai): `codex exec -C "$PWD" -m gpt-5.4`
   - Reviewer B (google): `opencode run -m google/gemini-2.5-pro`
   ```

---

## 七、简明实战示例（大气科学场景）

下面以大气热力学中一个典型且极易踩隐含物理坑的小任务为例，演示 `/physgate` 的完整工作流闭环。

### 0. 唤醒输入
```text
/physgate 我想参考 ./refs/Bolton_1980_MWR.pdf，基于单站探空数据 ./data/era5_profile.csv（含气压 p、温度 T、露点 Td），计算气块的 CAPE 和 CIN，并定量对比“开启虚温订正”与“仅用干球温度”时的浮力积分差异。
```

### 1. Stage 1：双版开放追问与冲突预警（节选）
主 AI 先自行读完 `Bolton_1980_MWR.pdf` 与 `era5_profile.csv` 表头（发现气压层为 `1000, 975, 950, ..., 100 hPa` 共 27 层，$T$ 单位为 $\text{K}$，但某几层存在 $T_d > T$ 的微量超饱和观测噪声），随后抛出**无推荐选项**的双版问题：

- **Q1：抬升起始气块定义（Parcel Origin）**
  - **【专业版】**：本次诊断采用表面气块（SB-CAPE，直接取最低模式面/地面层 $p_0, T_0, T_{d0}$）、混合层平均气块（ML-CAPE，如近地面 $\Delta p = 50\ \text{hPa}$ 或 $100\ \text{hPa}$ 质量加权平均位温与比湿），还是最不稳定气块（MU-CAPE，$\max \theta_e$ 所在层）？
  - **【浅显易懂版】**：我们要放飞的这团测试空气，是直接抓贴地皮那一层的空气往上抬，还是把近地面几百米混合均匀后的平均空气往上抬，还是在低空挑一团能量最足的空气往上抬？三种选法算出来的 CAPE 数值可能差出几百 $\text{J kg}^{-1}$。
- **Q2：湿绝热抬升与水凝物加载假设 + 文献公式适用域核对**
  - **【专业版】**：Bolton (1980) Eq. (10)/(43) 给出了抬升凝结高度温度 $T_L$ 与相当位温 $\theta_e$ 的高精经验关系，其推导基于**纯液相伪绝热过程（凝结水立即脱离气块、不计冰相潜热与水凝物重力拖曳）**。您是否严格采用该纯液相伪绝热假设通过非线性求根反解湿绝热线 $T_p(p)$，且不引入冰相修正？
  - **【浅显易懂版】**：气块升到云底以上水汽凝结放热时，是按 Bolton 原文那样“雨水一凝结就掉走、且高空结冰多放的那部分热量不算”来算气块温度，还是需要额外加冰晶过程或雨水重量拖累？
- **Q3：粗糙气压层（25–50 hPa 间距）上 LCL / LFC / EL 交点与数值积分冲突预警**
  - **【专业版】**：实测看到 `era5_profile.csv` 垂直分辨率仅 25–50 $\text{hPa}$。静力平衡下浮力积分核为 $-R_d \int (T_{vp} - T_{ve})\, d\ln p$。若直接在原始离散格点上硬截断而不对浮力零点（LFC、EL）在对数气压 $\ln p$ 坐标下求精确交点，会产生高达数十至上百 $\text{J kg}^{-1}$ 的梯形截断偏差，掩盖虚温订正本身的量级。请明确：环境廓线与零浮力交点采用何种坐标插值格式？遇到观测噪声 $T_d > T$ 层如何预处理？
  - **【浅显易懂版】**：你的探空数据每隔几百米才有一个点，云底、开始加速上升的高度（LFC）和停止上升的高度（EL）几乎肯定落在两个数据点中间。如果不把中间交点精确算出来就直接按粗格子累加，算出来的误差可能比你要研究的“虚温订正差异”本身还要大；另外数据里有两层露点比气温还高一点点，是先钳制拉平（令 $T_d = T$）还是报错？

*(研究者逐题亲自回答后，主 AI 确认无残留未决假设，进入 Stage 2 展示双版研究思路与排除直接调用黑盒库的原因；经研究者确认后进入 Stage 3。)*

### 2. Stage 3：物理约束共创与落盘 `SPEC.md` + `QA_RAW.md`
双方共同敲定 4 条可自动检验的底层物理判据，并在最终拍板那一刻当场落盘 `SPEC.md` 与一字未改的 `QA_RAW.md`：
- `PC-01`（符号与热力学边界）：任意有效廓线下 $\text{CAPE} \ge 0\ \text{J kg}^{-1}$，$\text{CIN} \le 0\ \text{J kg}^{-1}$，LCL 气压满足 $0 < p_{\text{LCL}} \le p_{\text{start}}$。
- `PC-02`（中性干绝热退化极限）：构造严格干绝热中性且未饱和环境廓线 $T_e(p) = T_0 (p/p_0)^{R_d/c_{pd}}$，必有 $\text{CAPE} = 0$（容差 $< 10^{-8}\ \text{J kg}^{-1}$）。
- `PC-03`（Bolton 1980 原文基准精度）：对标准测试点（如 $p=1000\ \text{hPa}, T=300\ \text{K}, T_d=295\ \text{K}$），饱和水汽压 $e_s$ 与 $T_{\text{LCL}}$ 相对独立热力学方程数值真值误差 $< 0.05\ \text{K}$。
- `PC-04`（暖湿浮力虚温单调性）：在典型低层暖湿（$q_p > q_e$）不稳定探空算例中，开启虚温订正后的正浮力核在湿下层严格增大，满足 $\text{CAPE}_{T_v} > \text{CAPE}_T$。

### 3. Stage 4 → Stage 7：切片隔离、异构盲审抓出“放水测试”与双闭环交付
1. **Stage 4**：拆分为 `T1`（Bolton 热力学算子与 $\ln p$ 交点积分器）、`T2`（`tests/test_physics_constraints.py` 自动化测试套件）、`T3`（ERA5 探空对比诊断与出图）共 3 个切片写入 `TICKETS.md`，自动 `git init` 后通过独立 `git worktree` 实现并跑通首版自检。
2. **Stage 5**：主 AI 将原始 PDF、`QA_RAW.md`、`SPEC.md`、代码、测试脚本及结果日志的纯路径发给 **Codex（OpenAI `gpt-5.4`）** 与 **OpenCode（Google `gemini-2.5-pro`）** 并行盲审并原样写入 `REVIEW_BOARD.md`：
   - **Reviewer A** 发现：计算环境虚温 $T_{ve}$ 时，高层缺测露点层未按 `SPEC.md` 拍板规则处理，且在 LFC 跨层插值处漏乘了子区间 $\Delta \ln p$ 权重；
   - **Reviewer B** 在专项审计测试脚本时揪出一处**“放水测试”**：`test_pc03_bolton_lcl` 直接调用了被测模块内部的辅助函数生成参考值（自证循环），而非使用独立 Clausius–Clapeyron 数值积分真值！
   - **独立书记员子 Agent** 将两份盲审意见无删减归类为《联合整改意见》（两审稿人关于湿绝热线常微分方程步长的不同建议被原话并列保留）。
3. **Stage 6 & Stage 7**：主 AI 先换用独立热力学积分真值重写 `PC-03` 测试使其变红，再修复代码并重跑 `pytest -v`，将完整实测日志贴给研究者审阅。研究者审阅后补充了一条此前漏讲的物理条件：**“当探空存在逆温干夹层导致出现多个正浮力区间（Multiple LFC–EL layers）时，需累加最低 LFC 至最高 EL 之间的全部正浮力段而非只取第一段”**。主 AI 将该条件增补为 `PC-05` 写入 `SPEC.md` 与测试脚本，整改代码后**再次重跑全套 `PC-01`～`PC-05` 自动化物理测试并贴出实测通过日志**，完成高质量闭环交付。

---

## 八、开源协议（License）

本项目基于 [MIT License](./LICENSE) 开源发布。欢迎各学科科研工作者自由使用、Fork 与定制扩展。
