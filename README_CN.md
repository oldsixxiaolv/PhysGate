# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner_cn.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Trigger: Manual Only](https://img.shields.io/badge/唤醒口令-%2Fphysgate%20%7C%20%24physgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)
[![Physics Suite: 5/5 Passed](https://img.shields.io/badge/Bolton_1980_物理判据-5%2F5_PASS-22C55E?style=flat-square&labelColor=0F172A)](./docs/VERIFICATION.md)
[![Architecture: Progressive Disclosure](https://img.shields.io/badge/架构-按需渐进披露-A78BFA?style=flat-square&labelColor=0F172A)](./skills/physgate/references/)

[English](./README.md) · **简体中文** · [实况演示](#一终端实况全流程演示) · [核心痛点](#二为什么需要-physgate) · [7 阶段架构](#三完整工作流架构stage-1--stage-7) · [安装唤醒](#四安装与唤醒指南) · [跨家族盲审](#五外部异构审查工具前置配置stage-5) · [大气对流算例](#六可视化参考算例大气对流能量cape--cin与虚温订正) · [真机实测记录](./docs/VERIFICATION.md)

</div>

---

## 一、终端实况全流程演示

直观查看科研工作者输入 `/physgate` 后的完整物理门控闭环——**零抢跑写码、零预设诱导选项、全切片独立 Git Worktree 隔离、跨厂商三家族只读盲审与自动化物理判据实测**：

<p align="center">
  <img src="./assets/terminal_demo_cn.svg" width="100%" alt="PhysGate 终端实况全流程演示" />
</p>

---

## 二、为什么需要 PhysGate？

科研工作者让 AI 编写数值诊断、物理求解或数据处理脚本时，最危险的往往不是程序报错，而是**代码表面跑通、底层物理全错**的四大顽疾：

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>1. 零脑补冲突追问门控（<code>GATE 1</code>）</h3>
      <p><b>无门控 AI 病灶：</b>擅自默认稳态、静力平衡、粗网格前向步长累加或单位制，静默偏离文献适用域。</p>
      <p><b>PhysGate 纪律：</b>交叉比对文献公式、量纲与分辨率边界，所有未决假设追问至人类亲自拍板，并逐轮实时原样写入 <code>QA_RAW.md</code>。</p>
    </td>
    <td width="50%" valign="top">
      <h3>2. 双版无选项开放追问</h3>
      <p><b>无门控 AI 病灶：</b>抛出“推荐选 A”或题干内嵌 <code>(a)/(b)</code> 二选一菜单，诱导研究者顺手勾选默认项。</p>
      <p><b>PhysGate 纪律：</b>每题同步给出<b>【专业版】</b>学术表述与<b>【浅显易懂版】</b>物理直觉，<b>严禁给推荐答案或任何形式的选项菜单</b>。</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>3. 非自证可执行物理锚点（<code>PC-XX</code>）</h3>
      <p><b>无门控 AI 病灶：</b>设宽容差 <code>tol = 10</code>、空洞零值断言，或拿被测函数自身输出当测试真值（自证循环）。</p>
      <p><b>PhysGate 纪律：</b>在 <code>GATE 3a/3b</code> 由人类共创守恒律、解析极限与文献/微分基准，当场冻结 <code>SPEC.md</code> 并转化为非自证自动化测试。</p>
    </td>
    <td width="50%" valign="top">
      <h3>4. 跨家族显式只读独立盲审</h3>
      <p><b>无门控 AI 病灶：</b>主 AI 既当运动员又当裁判，或把自我美化的二手总结喂给同源模型。</p>
      <p><b>PhysGate 纪律：</b>显式只读模式下仅投喂<b>纯原始文件路径</b>，由 <b>&ge;2 个两两不同基座家族</b>模型并行盲审，独立书记员逐条原话摘录，后续任何修改均须增量盲审复核。</p>
    </td>
  </tr>
</table>

> **手动唤醒门控说明**：已通过 [`SKILL.md`](./skills/physgate/SKILL.md) 的 `disable-model-invocation: true`（Claude Code）与 [`agents/openai.yaml`](./skills/physgate/agents/openai.yaml) 的 `policy.allow_implicit_invocation: false`（Codex CLI）完成正/负向真机验证；`OpenCode` 与 `Antigravity` 对隐式抑制字段的宿主规范级保障标为 `待核`（详见 [`docs/VERIFICATION.md`](./docs/VERIFICATION.md)）。

---

## 三、完整工作流架构（Stage 1 → Stage 7）

<p align="center">
  <img src="./assets/pipeline_architecture_cn.svg" width="100%" alt="PhysGate 3 阶段群按需渐进披露架构图" />
</p>

<details>
<summary><b>展开查看完整 7 阶段门控 Mermaid 状态转移图与渐进披露目录树</b></summary>

<br/>

```mermaid
flowchart TD
    Start(["手动输入 /physgate（或 $physgate）+ 科研小任务 + 参考文献路径"]) --> S1

    subgraph Align ["第一阶段群：双版问答对齐与物理锚定"]
        S1["Stage 1：自查文献客观事实 + 抛出双版开放问题<br/>（逐轮实时原样写入 QA_RAW.md；严禁给推荐选项或二选一菜单）"]
        G1{"GATE 1：人类逐题亲自作答<br/>存在文献冲突或隐含假设未明？"}
        S1 --> G1
        G1 -- "有冲突或隐含假设未决（禁脑补）" --> S1
        G1 -- "全部由人类拍板定音" --> S2

        S2["Stage 2：展示初始完整研究思路<br/>【专业版 + 浅显精悍版】+ 被排除备选路线与原因"]
        G2{"GATE 2：人类确认研究思路？"}
        S2 --> G2
        G2 -- "需调整修改" --> S1
        G2 -- "确认无误" --> S3a

        S3a["Stage 3a：提炼候选底层物理约束判据（PC-XX）与容差<br/>请人类审阅、修正与补充"]
        G3a{"GATE 3a：人类回复物理约束"}
        S3a --> G3a
        G3a --> S3b["Stage 3b：整合输出【最终版研究思路 + 物理约束总表】"]
        G3b{"GATE 3b：人类最终拍板确认"}
        S3b --> G3b
        G3b -- "继续微调" --> S3a
        G3b -- "拍板定稿！当场固化" --> Freeze["Stage 3c：当场冻结并回显两份基准文件<br/>1. SPEC.md（最终任务契约）<br/>2. QA_RAW.md（封存前期逐字问答记录）"]
    end

    subgraph Build ["第二阶段群：轻量切片、Worktree 隔离与物理自检"]
        Freeze --> S4a["Stage 4a：生成 TICKETS.md（严格限制 2~4 个依赖切片）"]
        S4a --> S4b["Stage 4b：在新建集成分支提交冻结契约基准<br/>每个切片均在各自独立 git worktree 开发并按依赖序合并"]
        S4b --> S4c["Stage 4c：将 PC-XX 写成非自证自动化测试脚本<br/>跑通首版结果并保存物理自检通过日志"]
    end

    subgraph Review ["第三阶段群：异构多智能体盲审与双闭环整改"]
        S4c --> CheckExt{"预检取证：全部配置审查席位（>=2）连通 &<br/>三方基座模型家族两两异构"}
        CheckExt -- "未连接 / 超时 / 同家族" --> Abort(["触发断连熔断报错！<br/>如实报告错误，严禁主 AI 模拟扮演"])
        CheckExt -- "核验通过并记录证据" --> S5a["Stage 5a：显式只读模式下机械转发纯原始文件路径清单<br/>强制归档原始输出并一字不改写入 REVIEW_BOARD.md<br/>（同步核查业务代码 + 物理测试脚本有无放水）"]
        S5a --> S5b["Stage 5b：独立不参审【书记员子 Agent】逐条原话摘录归类<br/>（交叉校验原始文件、禁弱化批评、分歧意见原话并列）"]
        S5b --> S6["Stage 6：修复测试与代码（禁放宽容差）<br/>强制外部只读增量盲审复核 + 重跑全部物理测试并贴实测日志"]
        S6 --> G4{"GATE 4：人类综合审阅过程与结果<br/>补充此前漏掉或未讲清的物理条件"}
        G4 -- "补充新物理条件 / 修改意见" --> S7["Stage 7：实时逐字追加问答至 QA_RAW.md + 更新 SPEC.md 与测试<br/>代码整改 + 外部增量盲审复核 + 再次重跑全套物理测试并贴日志"]
        S7 --> Done(["交付经物理实测闭环验证的最终结果"])
        G4 -- "满意通过" --> Done
    end
```

### 按需渐进披露目录结构（`SKILL.md` 约 53 行）

`SKILL.md` 保持精简，执行智能体仅在解锁对应阶段门控时才按需读取下游细则与模板：

```text
PhysGate/
├── .claude-plugin/                        # Claude Code 插件与 Marketplace 清单
├── .codex-plugin/                         # Codex CLI 插件清单（"skills": "./skills/"）
├── assets/                                # 中英双语动态 SVG 资产与实时生成的 240-DPI 诊断图
├── docs/VERIFICATION.md                   # 未删改的宿主版本、打包、正/负向唤醒与多环境实测记录
├── examples/cape_virtual_temp/            # Bolton (1980) CAPE/Tv 求解器、探空 CSV、pytest 套件与图表生成脚本
├── skills/
│   └── physgate/                          # 自包含技能包目录
│       ├── SKILL.md                       # 总控入口：disable-model-invocation: true + 7 道门控
│       ├── agents/openai.yaml             # Codex 策略：allow_implicit_invocation: false
│       ├── references/
│       │   ├── 01-socratic-questioning.md # 双版无选项追问、文献冲突触发器与逐轮实时 QA_RAW 规范
│       │   ├── 02-constraints-spec-tickets.md # 五维物理锚点、安全集成分支基准提交与全切片 worktree 隔离
│       │   └── 03-independent-review.md   # 显式只读纯路径投喂、基座血统溯源、书记员原话归类与强制增量复核
│       └── templates/
│           ├── SPEC.template.md           # 《最终任务契约文件》模板
│           ├── TICKETS.template.md        # 2~4 垂直切片依赖拓扑模板
│           └── REVIEW_BOARD.template.md   # 禁预填结论的盲审看板与书记员原话汇总模板
├── pyproject.toml                         # Setuptools 构建配置与 Python >=3.10 最小依赖声明
├── LICENSE                                # MIT 开源协议
├── README.md                              # 英文主文档（默认主页）
└── README_CN.md                           # 简体中文文档
```

</details>

---

## 四、安装与唤醒指南

完整的版本矩阵与未删改终端实测摘录（`Claude Code 2.1.263`、`codex-cli 0.172.0`、`opencode v2.4.2`、`npx skills`）见 [`docs/VERIFICATION.md`](./docs/VERIFICATION.md)。对同一智能体任选一种安装方式：

### 方式 A：通过 `skills` CLI 安装（自动配置 `.agents/skills` 并软链 Claude Code）

```bash
# 1. 从本地克隆仓库安装（已在 docs/VERIFICATION.md 完成真机实测）：
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
npx skills@latest add ~/Developer/PhysGate -s physgate -a claude-code -a codex -a opencode -y

# 2. 直接通过 GitHub 仓库标识或用户全局（-g）安装
# （远端 --list 已实测通过；完整远端标识与 -g 全局安装在最终推送至 origin/main 前标为 待核）：
npx skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a codex -a opencode -y
npx skills@latest add oldsixxiaolv/PhysGate -g -s physgate -y
```

### 方式 B：安全软链接或复制（零 Node/NPM 依赖）

```bash
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate

# macOS / Linux —— 安全软链接（若已存在非软链目录或文件则自动备份，绝不盲目 rm -rf 误删本地修改）：
mkdir -p ~/.claude/skills ~/.agents/skills
for dst in ~/.claude/skills/physgate ~/.agents/skills/physgate; do
  [ -L "$dst" ] && rm "$dst"
  [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
  ln -s ~/Developer/PhysGate/skills/physgate "$dst"
done
# （若偏好独立拷贝副本，将 `ln -s` 替换为 `cp -R` 即可。）
```

<details>
<summary><b>Windows PowerShell 安装命令与插件清单说明</b></summary>

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.claude\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.agents\skills\physgate"
```

仓库内的 `.claude-plugin/` 与 `.codex-plugin/` 清单已通过本地 schema 校验；远端 Marketplace 命名空间插件安装命令在最终推送发布前标为 `待核`。

</details>

### 各宿主环境手动唤醒口令

| 宿主智能体环境 | 技能读取路径 | 已验证唤醒口令 |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/skills/physgate` | `/physgate 基于 ./examples/cape_virtual_temp/data/sounding.csv 与 Bolton (1980) 计算探空 CAPE/CIN 并量化虚温订正效应` |
| **OpenCode / Antigravity** | `~/.agents/skills/physgate` | `/physgate 基于 ./examples/cape_virtual_temp/data/sounding.csv 与 Bolton (1980) 计算探空 CAPE/CIN 并量化虚温订正效应` |
| **Codex CLI** | `~/.agents/skills/physgate` | `$physgate 基于 ./examples/cape_virtual_temp/data/sounding.csv 与 Bolton (1980) 计算探空 CAPE/CIN 并量化虚温订正效应` |

---

## 五、外部异构审查工具前置配置（Stage 5）

Stage 5 要求**所有已配置的外部审查席位（至少 2 个）**在**显式只读模式**下全部成功返回，且按**底层基座模型家族**（如 `anthropic`、`google`、`minimax`、`openai`、`deepseek`、`xai`、`qwen`、`moonshot`、`zhipu`）严格满足两两异构：

$$\text{Family}(\text{Main AI}) \neq \text{Family}(\text{Reviewer A}), \quad \text{Family}(\text{Main AI}) \neq \text{Family}(\text{Reviewer B}), \quad \text{Family}(\text{Reviewer A}) \neq \text{Family}(\text{Reviewer B})$$

> **严防“调用外壳/代理别名”与“基座模型家族”混淆**：CLI 工具（`OpenCode`、`Codex`、`Claude Code`）、API 网关及微调/蒸馏衍生模型一律按**原始基座模型家族**归类；若使用不透明代理且无法核实真实基座血统，一律按 `unknown` 触发**断连熔断报错**，严禁主 AI 模拟扮演。

*(下表前沿模型名称仅作示意，实际执行时请按本机宿主 `models` 清单解析真实模型 ID 与 `<provider>/<model>` 前缀。)*

| 席位角色 | 是否参审 | 推荐只读调用通道 | 前沿模型示例（具体 ID 以宿主实测清单为准） | 基座模型家族 |
| :--- | :---: | :--- | :--- | :--- |
| **Main AI（执行方）** | ❌ 严禁参审 | `Claude Code` | **Claude Opus 5.5**（`<your-anthropic-model-id>`） | `anthropic` |
| **Reviewer A** | ✅ 独立盲审 | `Codex CLI`（`-s read-only`） | **Gemini 4 Carbon** 或 **GPT-6 Astra**（`<your-reviewer-model-id>`） | `google` 或 `openai` |
| **Reviewer B** | ✅ 独立盲审 | `OpenCode CLI`（`--agent plan`） | **MiniMax M3** 或 **DeepSeek V4.1**（`<provider>/<model-id>`） | `minimax` 或 `deepseek` |

```bash
# 1. 验证 Codex CLI 显式只读模式调用并核实返回头中的真实模型标识：
codex exec -s read-only -m <your-reviewer-model-id> "Reply with OK"

# 2. 查看本机已配置的 OpenCode 模型列表并验证只读 plan 模式调用：
opencode models
opencode run --agent plan -m <provider>/<model-id> "Reply with OK"
```

---

## 六、可视化参考算例：大气对流能量（`CAPE` / `CIN`）与虚温订正

[`examples/cape_virtual_temp/`](./examples/cape_virtual_temp/) 提供了一个独立参考算例，演示 PhysGate 物理判据体系在标准 20 层探空廓线 [`data/sounding.csv`](./examples/cape_virtual_temp/data/sounding.csv) 上的定量核验效果：

| 物理约束编号 | 自动化核验内容 | 实测基准数值结论 |
| :--- | :--- | :--- |
| **`PC-01` & `PC-04`**<br>标准 20 层探空与虚温订正 | 精确有理式虚温 $T_v$ vs 干球温度 $T$、微量超饱和观测噪声钳制、`e_s >= p` 沸腾态异常拦截、`40 hPa` 平流层深冷抬升 | $\text{CAPE}_{T_v} = \mathbf{3018\ \text{J kg}^{-1}}$（$\text{CIN}_{T_v} = -67$）vs 干球 $\mathbf{2740\ \text{J kg}^{-1}}$（$\text{CIN}_T = -155$）→ 正浮力增益 **`+278 J/kg`（`+10.1%`，忽略虚温偏低 `-9.2%`）**；粗网格 100-hPa 前向干球累加为 **`3210 J/kg`**（`+193 J/kg` / `+6.4%` 混合净偏差） |
| **`PC-02`**<br>干绝热与云层饱和中性极限 | 独立基础常数 `R_d / c_pd` 干极限 + 独立 `DOP853` 常微分方程构造的饱和云层中性廓线（`950 → 250 hPa`）+ 亚皮开尔文死区去噪 | `KAPPA_D` 相对 `0.2854` 舍入差 **`0.0028 K`**（`< 0.01 K`）；独立 ODE 饱和云层最大温差 **`0.024 K`**（`< 0.05 K`，`CAPE = 1.17 < 5.0 J/kg`，事后容差已公开声明） |
| **`PC-03`**<br>Smithsonian 标准表与微分校核 | 公开发表 Smithsonian 气象表 `e_s(T)`（`0, 20, 30 °C`）、Eq. (21)/(22) 抬升凝结高度恒等式、Kirchhoff 线性潜热闭合内 `DOP853` 微分方程对比 | 饱和水汽压误差 `< 0.03 hPa`；LCL 混合比自洽误差 `< 2.5e-3`；ODE 残差随气压变号（`700 hPa` 附近 `+0.009 K`、`500 hPa` 过零、`300 hPa` 达 `-0.025 K`，`max |ΔT| = 0.025 K` 位于事后 `±0.050 K` 验收带内） |
| **`PC-05`**<br>双正浮力层逆温干夹层（示意） | 360 层逆温干夹层（`590 hPa` 短暂负浮力）分段零点插值闭合积分 | 完整累加双正浮力层恢复 **`2854 J/kg`**；若在首个平衡高度即停止积分仅得 **`189 J/kg`**（漏算 **`-2666 J/kg` / `-93.4%`**） |

<p align="center">
  <img src="./assets/cape_virtual_temp_demo.png" width="100%" alt="PhysGate 大气探空 CAPE 与虚温订正诊断图" />
</p>

<p align="center">
  <img src="./assets/physgate_verification_summary.png" width="100%" alt="PhysGate 物理门控纠偏与形式一致性核验图" />
</p>

在已激活的 **Python >= 3.10** 环境（如 `conda` / `venv` / `uv`，包含 `numpy`、`scipy`、`matplotlib`、`pytest`；注意 macOS 系统自带 `/usr/bin/python3` 为 `3.9.6`，需先切换至 `>= 3.10` 环境）中运行测试套件并将诊断图与动态 SVG 渲染至临时目录（不污染已追踪资产）：

```bash
# 在已激活的 Python >= 3.10 环境中执行（先通过 `python -V` 确认版本）：
python -m pip install -e .
python -m pytest -v
python examples/cape_virtual_temp/generate_figures.py --out-dir /tmp/physgate_figs
python examples/cape_virtual_temp/generate_readme_svgs.py --out-dir /tmp/physgate_figs
```

---

## 七、设计灵感与开源致谢

- **AlphaCodium（*Ridnik et al., 2024 — From Prompt Engineering to Flow Engineering*）**：多阶段 **Flow Engineering（流工程）** 与基于物理不变量的 **Test Anchors（可执行测试锚点）**。
- **Matt Pocock's Agent Skills（[`mattpocock/skills`](https://github.com/mattpocock/skills)）**：`writing-for-agents` 的**渐进式披露**、`/grill-me` 的设计树前沿探索（针对科研改造为无推荐答案的双版开放追问）、以及 `/to-tickets` 的 **2～4 个 Tracer-Bullet 轻量垂直切片**与全切片强制 `git worktree` 隔离。
- **ARIS — Auto-claude-code-research-in-sleep（[`wanshuiyin/Auto-claude-code-research-in-sleep`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)）**：**Reviewer Independence Protocol**，进一步收紧为 **主 AI 完全回避 + ≥2 个两两异构基座家族模型只读并行盲审 + 专项审计“放水测试” + 不参审独立书记员原话摘录并保留分歧并列呈现**。

---

## 八、开源协议

本项目基于 [MIT License](./LICENSE) 开源发布。
