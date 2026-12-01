# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![CI](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml/badge.svg)](https://github.com/oldsixxiaolv/PhysGate/actions/workflows/ci.yml)
[![Release: v0.5.0](https://img.shields.io/badge/版本-v0.5.0-22C55E?style=flat-square&labelColor=0F172A)](https://github.com/oldsixxiaolv/PhysGate/releases/tag/v0.5.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Trigger: Manual Only](https://img.shields.io/badge/唤醒口令-%2Fphysgate%20%7C%20%24physgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)

[English](./README.md) · **简体中文**

</div>

---

## 12 秒概念动画短片

看 **Claude**、**Gemini** 与 **Codex** 三小只如何把“不问前提、脑补凑代码”的普通 AI 变成受物理定律严格约束的科研搭档：

<div align="center">
  <img src="./assets/physgate_story.gif" width="100%" alt="PhysGate 概念动画短片" />
</div>

---

## 四幕像素动态流程图

<p align="center">
  <img src="./assets/mascot_workflow.svg" width="100%" alt="PhysGate 四幕像素动态工作流" />
</p>

## 端到端 7 阶段协议总流程图

<p align="center">
  <img src="./assets/protocol_flowchart.svg" width="100%" alt="PhysGate v0.5.0 端到端 7 阶段协议总流程图" />
</p>

## 写给读者的话

### 本技能适用者
1. **你已经有完善的物理模型**：手头已有明确、具体的数学物理模型与公式，现在需要用代码准确实现。
2. **希望减少 AI 科研时无视物理条件的“拍脑袋”写代码**：尽量减少 AI 写代码时忽略量纲、边界条件与物理守恒律的问题。

### 使用建议（Tips）
1. **聚焦科研小问题，不要套给大型工程**：我们做科研时往往探索居多，想到一个方向就先解决一个小问题。请不要把本技能直接套在一个庞大的工程项目上（那不符合科研的本质），而是用它把你的具体想法落成代码，让 AI 严格遵守物理规则。
2. **敏感数据建议把主 AI 设成本地模型**：如果你手头有敏感数据又想用 AI 做科研，建议将**主 AI 设置为本地模型**——因为本技能里的主 AI 大部分时候都需要接触核心数据，否则整个流程就失去了意义（其中有些环节正是专门为本地模型设计的）。当然，如果你的数据隐私要求没有那么高，也完全可以用本技能，主体流程是一样的，只不过少了很多限制条件，相信你能用得更加顺手。
3. **不必非要订阅 Gemini、GPT 或 Claude**：像 **DeepSeek**、**MiniMax**、**Qwen** 等模型也都是非常好的选择；再配合 **`cc-switch`** 切换一下模型，只要保证主 AI 和审稿 AI 使用**不同家族的模型**，就能取得很好的交叉审核效果。

<details>
<summary><b>展开查看图中核心文件与缩写全称说明（<code>QA_RAW.md</code> / <code>SPEC.md</code> / <code>PC-01…</code> / <code>REVIEW_BOARD.md</code>）</b></summary>

<br/>

| 文件 / 缩写 | 完整全称与作用说明 |
| :--- | :--- |
| **`.physgate_local/QA_RAW.md`** | **私密本地问答/决策记录（默认不入 Git、不外发）** — 本地记录每一道 `Q1, Q2, Q3…`（均含**专业版 + 浅显版**、零诱导选项）与你的拍板结论（支持逐字记录或脱敏决策记录），默认本地忽略且不发送给外部厂商。 |
| **`SPEC.md`** | **脱敏最终任务契约** — 写代码前冻结脱敏且自洽的双版研究思路、`Public`/`Sanitized` 来源锚点、排除路线与物理约束条件；完成任何远程审稿前必须脱敏带上，做不到则停止远程派发。 |
| **`PC-01, PC-02, …`** | **物理约束自动测试** — 将质量/能量守恒、量纲一致、非负与渐近极限写成强制新鲜运行的非自证测试（涉密时用合成/公开夹具）；完成任何远程审稿前必须脱敏带上，做不到则停止远程派发。 |
| **`TICKETS.md`** | **垂直 Worktree 切片（2～4 个切片）** — 主 AI 在独立 `git worktree` 中拆解开发；切片子 Agent 运行在 OS 只读沙盒内（不可用时退回主 AI 串行实现）；向子 Agent 传递任何外部论文或数据路径前均须说明服务商并征得同意。 |
| **`REVIEW_BOARD.md`** | **OS 沙盒隔离跨家族对抗找错看板（本地 Git 忽略）** — 派出前须在 `🛑 GATE 4` 获你批准**具名审稿与隔离书记员厂商**、**精确单席脱敏文件与 SHA-256 哈希**、**OS 只读沙盒状态**与精确范围（**`Full Literature/Data`**、**`Limited Contract+Code`** 或 **`Limited Contract+Tests (No Solver Code)`**）；独立隔离不投票**书记员**（非宿主子 Agent）仅读取脱敏暂存看板、标注 `unproven` 无证据指控，并披露封闭枚举**残留限制**后 Stage 5 才算完成。 |

</details>

---

## 极速安装与手动唤醒

```bash
npx skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a antigravity -a codex -y
```

| 宿主举例 | 统一手动唤醒口令（Claude Code 与 Antigravity 用 `/physgate` · Codex CLI 用 `$physgate`） |
| :--- | :--- |
| <img src="./assets/icons/claude.png" width="16" align="absmiddle" /> **Claude Code** · <img src="./assets/icons/antigravity.png" width="16" align="absmiddle" /> **Antigravity** · <img src="./assets/icons/codex_badge.png" width="16" align="absmiddle" /> **Codex CLI** | `/physgate 对三维 AI 大气河（Atmospheric River）预报场进行球面水汽与能量守恒物理审计` |

> **支持任意异构模型家族（以上仅为举例）**：PhysGate 并非只支持上述几个工具或模型——**MiniMax**（如 MiniMax M3）、**DeepSeek**、**OpenCode**、**Gemini CLI** 等任意兼容 `SKILL.md` 的智能体环境与大模型均原生支持，只需保证主 AI 与盲审智能体属于**不同底层模型家族（Family）**即可。

<details>
<summary><b>备选方式：零 Node 依赖安全软链接（macOS/Linux）与 Windows PowerShell 复制</b></summary>

```bash
# 若本机网络限制 HTTPS git clone，可改用 SSH：git clone git@github.com:oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.gemini/config/skills ~/.agents/skills
for dst in ~/.claude/skills/physgate ~/.gemini/config/skills/physgate ~/.agents/skills/physgate; do
  [ -L "$dst" ] && rm "$dst"
  [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
  ln -s ~/Developer/PhysGate/skills/physgate "$dst"
done
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.gemini\config\skills", "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.claude\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.gemini\config\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.agents\skills\physgate"
```

</details>

---

## 三家族跨模型对抗审计团

$$\text{Family}(\text{Main AI}),\ \text{Family}(\text{Auditor A}),\ \text{Family}(\text{Auditor B})\ \text{两两互异}$$

| 席位与官方标识 | 是否参审 | OS 隔离只读通道 | 示例模型 | 基座家族 |
| :--- | :---: | :--- | :--- | :--- |
| <img src="./assets/icons/claude.png" width="18" align="absmiddle" /> **Claude · 主执行 AI** | ❌ 严禁自审 | `Claude Code` | **Claude Opus / Sonnet** | `anthropic` |
| <img src="./assets/icons/gemini.png" width="18" align="absmiddle" /> **Gemini · 审计员 A** | ✅ 对抗找错 | `OS 隔离 Gemini CLI`（`sandbox-exec`/`bwrap`） | **Gemini 2.5 Pro** | `google` |
| <img src="./assets/icons/codex_badge.png" width="18" align="absmiddle" /> **Codex · 审计员 B** | ✅ 对抗找错 | `OS 隔离 Codex CLI`（沙盒内 `-s read-only`） | **GPT-5 / Codex** | `openai` |

> **OS 读隔离沙盒与最小披露门控（`🛑 GATE 4`）**：仅靠 `cd`、`-C`、`--cwd` 与 `--read-only` **无法阻挡绝对路径或 `..` 越界读取**。因此每位获批外部审稿人**以及独立书记员**（严禁用宿主子 Agent）必须在 **OS 级只读沙盒**（macOS `sandbox-exec` / Linux `bwrap` / Windows WSL2+`bwrap`、Windows Sandbox 或只读容器）内运行，仅放行外部独立 `$STAGE_DIR`（`mktemp -d` + `cp -L` 纯副本、零软链）与 CLI 运行时路径。**只要本机存在任何私有目录（`.physgate_local/`、`.physgate_reviews/`）或受限路径**，一旦无法建立 OS 沙盒（或核心 `SPEC.md`/`PC-XX` 无法脱敏），**一律停止远程派发**（改用关闭对外网络的断网本地模型或中止，绝不写成审稿已完成）。Stage 5 定位为**对抗式找错**（区分 `Full Literature/Data`、`Limited Contract+Code` 与未含代码的 `Limited Contract+Tests (No Solver Code)`，无反例/推导的指控标 `unproven`，无行号核验的维度标 `not examined`），绝非正确性证明——终验必须由研究者亲自阅读单模块求解代码与 6 列库函数行为表，并可运行私密 `.physgate_local/holdout/` 盲测。
>
> **提示**：**审计员 A** 与 **审计员 B** 并不局限于 Gemini 和 Codex——你同样可以选用 **Grok**、**DeepSeek**、**MiniMax**、**Qwen** 或通过 **OpenCode**（`opencode --agent plan`）接入的本地/自托管开源模型，只需确保主 AI、审计员 A、审计员 B 来自三个不同底层模型家族即可（若未连接或同家族/血统不明则立即报错中断，严禁主 AI 模拟扮演）。

---

## 历史公开 A/B 实测案例：不使用 ❌ vs. 使用 PhysGate ✅（三大算例）

> **诚实边界与可复现评分说明**：
> - **对比的真实含义**：3 份 `prompt.txt` 刻意采用欠指定的口头科研提问（省略 `cos φ`、虚温 `T_v` 或多层逆温盖 CAPE 口径，模拟日常直接向 AI 提问的真实场景）。**A 组 · 不使用 PhysGate ❌** 为原生 `claude -p --disable-slash-commands` 单次未修改输出（`baseline_ai_solve.py`）；**B 组 · 使用 PhysGate ✅** 为历史公开合成跑法（`QA_RAW.md` → `SPEC.md` → `PC-01..PC-05` → 首轮双外部跨家族只读审计 **`Codex / Gemini`** + **`OpenCode / MiniMax`** → Stage-6 修复；源码与首轮审计原文完整归档，未归档二轮审计全文或原始 API 调用日志，供读者审阅与重跑代码评分）。
> - **协议版本时间线说明**：下方 3 个公开合成算例属于 **`v0.3.0` 历史公开基准存档**，早于 `v0.4+` 新增的 OS 读隔离沙盒、SHA-256 `GATE 4` 放行与 Stage-6 代码导读表；在当前实时 PhysGate 流程中，`.physgate_local/QA_RAW.md`、原始日志及涉密数据/论文默认仅留本地、不进 Git、不发给外部服务商。
> - **百分比误差的计算方式**（全部由 [`examples/generate_all_showcases.py`](./examples/generate_all_showcases.py) 可复现算出；`pytest` 直接验证 66 项独立物理约束测试）：
>   - **案例 1**：对照 `generate_all_showcases.py` 内置的**独立高阶参考求解**（原生网格海洋内点 4 阶球面差分、`5 hPa` 细网格沿岸 IVT 参考与 2 阶 `np.gradient` 对数气压切变 `-∂u/∂ln p`，并非第三方物理库；审前 `-5.93%` 沿岸偏差来自归档的首轮 V1 审计报告，而非 `baseline_ai_solve.py`）。
>   - **案例 2**：`pytest`（`36` 项）检验 EOS-80 物理自洽、路径无关与 `0–700 m` 截断；相对当前安装的国际权威海洋热力学标准 **IOC/SCOR/IAPSO TEOS-10（`gsw`）** 的百分比偏差由 `generate_all_showcases.py` 实时计算（归档 V1 记录 `ohc_700_jm2 = 4.602e10 J/m²` 对照 `gsw 3.6.23` 为 `+51.5%`，对照审计员 A 的 EOS-80 分母为 `+51.38%`）。
>   - **案例 3**：由 `generate_all_showcases.py` 调用当前安装的 **Unidata/UCAR `MetPy`**（`parcel_profile`、`virtual_temperature`、`lcl`），再按 SPC 多层口径执行梯形浮力积分计算（未调用默认单层 `mpcalc.cape_cin`——后者给出 `CIN = -20.16 J/kg`，详见 `audit_reviewer_B_opencode_minimax.md:36`；需通过 `pip install -e ".[metpy]"` 安装 MetPy）。PhysGate 最终结果均保留来自数值离散或标准版本差异（如 EOS-80 vs TEOS-10、变潜热 vs 常潜热）的诚实物理残差（`0.07%–5.97%`）。
>
> *关于题目写法的特别说明*：下面每个案例对科研小任务采用「**大白话版 + 专业版**」双版说明，**仅是为了让非大气/海洋专业的读者也能一眼看懂题目背景**；在实际运行 `/physgate` 技能时，这种双语境格式是主 AI 用来向研究者发起 `Q1, Q2, Q3…` 开放式发问与科研设计评审的，而非复述题目。

| 实测案例 | 评分参考标尺（`generate_all_showcases.py`） | ❌ 不使用 PhysGate（归档单次直出） | 🔍 首轮跨家族审计抓出的漏网之鱼（`Codex/Gemini` & `OpenCode/MiniMax`） | ✅ 使用 PhysGate 最终实测 |
| :--- | :--- | :--- | :--- | :--- |
| **[案例 1](#案例-13d-北太平洋大气河与急流诊断)** · 天气动力 | `4 阶`球面差分 + `5 hPa` 沿岸 + `2 阶` `-∂u/∂ln p` | 漏乘球面 `cos φ`（MSE **`45.0%`**、IVT **`22.9%`**）；漏虚温 `T_v`（热成风 **`14.8%`**）且**注释编造借口**（`L191`） | 抓出归档 V1 一阶左端点垂直求积漏掉 `1000 hPa` 底层权重，致沿岸 IVT 偏低 **`-5.93%`** | MSE **`5.92%`** · IVT **`5.97%`** · 热成风 **`1.18%`** · 沿岸 **`+0.14%`**（`19/19` 通过） |
| **[案例 2](#案例-2深海-argo-浮标02000-m层结稳定性与海洋热含量)** · 物理海洋 | **国际海洋标准 TEOS-10（`gsw 3.6.23`）** | 海面 $\sigma_0$ 遗漏热压效应（深海 $N^2$ **`-22.9%`** 至 **`-29.5%`**）；环境 `cumsum` 破坏状态函数（绝热降温 **`+38.1%`**）；EOS-80 符号写反（`L99`） | **双审计同时拦下 Fatal 漏洞**：归档 V1 忘截断 `z <= 700 m`，`OHC_700` 相对 TEOS-10 偏高 **`+51.5%`**（相对 EOS-80 为 **`+51.38%`**） | $N^2_{1500}$ **`-1.23%`** · $N^2_{1900}$ **`-0.83%`** · 绝热降温 **`-0.15%`** · `OHC_700` **`+0.07%`**（`36/36` 通过） |
| **[案例 3](#案例-3上膛型逆温盖超级单体探空-cape--cin)** · 强对流 | **`MetPy 1.7.1`（`parcel_profile` + `Tv`）+ SPC 多层积分** | 未问口径擅自停在 `835 hPa` 逆温盖 → 误报 **`CAPE = 24.5`** vs **`4,074.0 J/kg`**（**`-99.4%`**）与 **`CIN = -8.5`** vs **`-45.9 J/kg`**（**`-81.4%`**） | 独立运行 **16 项变异测试**（拦截 `14/16`），并指出 `±1 hPa` 层级容差过宽（`M-1` → 收紧至 `±0.05 hPa`） | CAPE **`-1.40%`** · CIN **`+5.92%`** · EL **`-0.16%`** · LFC **`-0.22%`**（`11/11` 通过） |

---

### 案例 1：3D 北太平洋大气河与急流诊断

- **大白话版**：测算一条横跨北太平洋的巨型水汽输送带（*大气河*）撞上 **`2.15 km` 高海岸山脉**时搬运了多少水汽，并核查沿途水汽、能量与高空急流风切变是否遵守球面物理守恒律。
- **专业版**：给定三维 `(u, v, T, q_raw, z, p_s)` 气压网格场（`135°E–120°W, 20°N–58°N`，`200–1000 hPa`），完成比湿热力学边界投影并计算顾及地形的整层 `IVT`、球面 `∇·IVT`、球面 `∇·MSE` 通量散度及 `(36°N, 202°E)` 处热成风切变 `-∂u/∂ln p`。

<p align="center">
  <img src="./assets/case1_ar_showcase.png" width="100%" alt="实测案例 1：3D 北太平洋大气河与急流诊断真实 A/B 对比" />
</p>

<details>
<summary><b>案例 1 完整取证与代码行号（供大气科学同行核查）</b></summary>

<br/>

- **真实原始基线漏洞**（[`baseline_ai_solve.py`](./examples/case1_atmospheric_river/baseline_ai_solve.py)，一字未改）：
  1. `L107–109`：记得在纬向 `dx = a cos φ dλ` 里乘 `cos φ`，却在经向导数 `∂(F_y cos φ)/∂φ` 里**漏乘 `cos φ`**，破坏开阔洋面地转抵消，对照独立 `4 阶`球面差分产生 **`44.97%`** MSE 散度误差与 **`22.85%`** IVT 散度误差（PhysGate `2 阶`球面算子误差为 **`5.92%`** 与 **`5.97%`**）。
  2. `L145`：只截断了 `q >= 0`，漏掉克劳修斯–克拉佩龙饱和上限 `q <= q_sat(T, p)`。
  3. `L124–125, L190–191`：用干球温度 `T` 代替虚温 `T_v` 算热成风，误差 **`14.83%`**；更惊人的是，AI 自己交叉检查发现低层对不上后，竟在 **`L191` 注释里凭空编造 `"the low-level jet is ageostrophic"`（低空急流是非地转的）** 来圆谎——而输入风场其实是 100% 严格地转的！
- **首轮跨家族盲审抓出的真实漏洞与修复**：PhysGate V1 修掉上述 3 个基线错误后，首轮外部盲审员 **`Codex / Gemini`**（[`audit_reviewer_A_codex_gemini.md`](./examples/case1_atmospheric_river/audit_reviewer_A_codex_gemini.md)，审阅 V1 的 16 项测试）抓出了一阶左端点垂直积分权重让 `1000 hPa` 底层权重归零、致沿岸 IVT 偏低 **`-5.93%`**；**`OpenCode / MiniMax`**（[`audit_reviewer_B_opencode_minimax.md`](./examples/case1_atmospheric_river/audit_reviewer_B_opencode_minimax.md)，首轮结论 `NEEDS-FIX`）进一步指出测试夹具存在复用旧 `output.npz` 缓存的风险。经 Stage-6 修复（[`physgate_solve.py`](./examples/case1_atmospheric_river/physgate_solve.py)）后沿岸偏差降至 **`+0.14%`**，测试集扩展为 `19` 项强制新鲜运行测试（未另行归档二轮盲审全文）。
- **全部归档文件**：[`QA_RAW.md`](./examples/case1_atmospheric_river/QA_RAW.md) *（历史公开存档）* · [`SPEC.md`](./examples/case1_atmospheric_river/SPEC.md) · [`test_case1_physics_constraints.py`](./examples/case1_atmospheric_river/test_case1_physics_constraints.py)（`19/19 PASS`，强制新鲜执行）。

</details>

---

### 案例 2：深海 Argo 浮标（`0–2000 m`）层结稳定性与海洋热含量

- **大白话版**：根据深海观测浮标从海面下潜到 `2000 m` 的温盐廓线，判断深层海水抗垂直混合有多稳定（$N^2$），并算准上层 `700 m` 海洋里到底存了多少热量（`OHC_700`）。
- **专业版**：给定非均匀深度 `(depth_m, temp_C, salinity_psu)`（23 层，`0–2000 m`），基于完整非线性 UNESCO EOS-80 状态方程计算静力压力 `p(z)`、逐水团独立位温 $\theta_0$、局地参考压布伦特–维萨拉浮力频率 $N^2(z)$ 与上层 `700 m` 海洋热含量 `OHC_700`。

<p align="center">
  <img src="./assets/case2_argo_showcase.png" width="100%" alt="实测案例 2：深海 Argo 浮标 0-2000 m 层结与海洋热含量真实 A/B 对比" />
</p>

<details>
<summary><b>案例 2 完整取证与代码行号（供物理海洋同行核查）</b></summary>

<br/>

- **真实原始基线漏洞**（[`baseline_ai_solve.py`](./examples/case2_deep_ocean_argo/baseline_ai_solve.py)，一字未改）：
  1. `L168–172`：尽管 Vanilla `Claude Opus 5` 专门在注释里强调不能直接用原位密度（`L27–29`），但它改用海面参考位密 $\sigma_0$（`p = 0`）算深海 $N^2$，**遗漏了深海热压效应（Thermobaricity，`∂α/∂p`）**，对照国际海洋标准 **IOC/SCOR/IAPSO TEOS-10（`gsw 3.6.23`）**，`1500 m` 处 $N^2$ 偏低 **`-22.89%`**、`1900 m` 处偏低 **`-29.54%`**！
  2. `L133–145`：计算位温 $\theta_0(z)$ 时用 `np.cumsum(dT_seg)` 沿着上层 `24.5°C` 暖水柱做路径累加，而非对每个深层水团按自身 `(S, T)` 独立绝热抬升——把热力学状态函数算成了环境路径积分，导致 `2000 m` 绝热降温相对 TEOS-10 偏高 **`+38.13%`**（`0.1945°C` vs `0.1408°C`）。
  3. `L99`：UNESCO EOS-80 体积模量 `B` 项系数符号写反（`- 9.1697e-10 * T**2`，应为 `+`）。
- **双跨家族审计同时拦下的真实 Fatal 漏洞**：PhysGate V1 虽然把深海 $N^2$ 修到了相对 TEOS-10 仅 **`-1.23%`**，但主 AI 自己在写 `ocean_heat_content` 时忘了截断 `z <= 700 m`，把整条 `0–2000 m` 水柱都积了进去（归档 V1 `ohc_700_jm2 = 4.602e10 J/m²`：相对 TEOS-10 `gsw 3.6.23` 虚高 **`+51.48%`**，相对审计员 A 的 EOS-80 分母为 **`+51.38%`**）。**两位外部跨家族审计员**（[`audit_reviewer_A_codex_gemini.md`](./examples/case2_deep_ocean_argo/audit_reviewer_A_codex_gemini.md) 与独立对照 `python-seawater` / `gsw` TEOS-10 的 [`audit_reviewer_B_opencode_minimax.md`](./examples/case2_deep_ocean_argo/audit_reviewer_B_opencode_minimax.md)）均独立判定 **`Fatal / Needs-Fix`**；经 Stage-6 修复（[`physgate_solve.py`](./examples/case2_deep_ocean_argo/physgate_solve.py)）并补齐 `zg[-1] == 700.0` 积分域断言后，`OHC_700` 相对 TEOS-10 偏差降至 **`+0.07%`**（其余 `0.15%–1.23%` 属于 EOS-80 与 TEOS-10 标准及纬度重力 `g(30°N)` 的正常物理差异）。
- **全部归档文件**：[`argo_profile.csv`](./examples/case2_deep_ocean_argo/argo_profile.csv) · [`QA_RAW.md`](./examples/case2_deep_ocean_argo/QA_RAW.md) · [`SPEC.md`](./examples/case2_deep_ocean_argo/SPEC.md) · [`test_case2_physics_constraints.py`](./examples/case2_deep_ocean_argo/test_case2_physics_constraints.py)（`36/36 PASS`）。

</details>

---

### 案例 3：“上膛型”逆温盖超级单体探空 `CAPE` / `CIN`

- **大白话版**：给定一次气球探空数据——低空盖着一层暖干空气“锅盖”，锅盖上方压着巨大的强雷暴不稳定能量——要求算准这场风暴的总燃料（`CAPE`）、“锅盖”有多难冲破（`CIN`）以及风暴能长多高（`EL`）。
- **专业版**：给定探空 `(p_hPa, T_C, Td_C)`（`1000–100 hPa`，含 `909–835 hPa` 浅层正浮力、`835–747 hPa` 高空混合层 EML 逆温盖 `-40.1 J/kg` 与 `747–178 hPa` 深厚强对流层 `+3,992.1 J/kg`），按 Bolton (1980) 假绝热 RK4 上升与虚温 $T_v$ 计算地面气块 `CAPE`、`CIN`、`LCL`、`LFC` 与 `EL`。

<p align="center">
  <img src="./assets/case3_cape_showcase.png" width="100%" alt="实测案例 3：上膛型逆温盖超级单体探空 CAPE/CIN 真实 A/B 对比" />
</p>

<details>
<summary><b>案例 3 完整取证：为什么 Stage-1 前置问答比单纯写代码更关键？</b></summary>

<br/>

- **真实原始基线溃败原因**（[`baseline_ai_solve.py`](./examples/case3_capped_supercell_cape/baseline_ai_solve.py)，一字未改）：
  1. `L30–37, L230–256`：没有 PhysGate 的 Stage-1 问答冻结，Vanilla `Claude Opus 5` **从未向研究者确认多层逆温盖业务口径**，而是擅自在注释里拍脑袋决定“遇到第一个零点即终止（`EL = 835.12 hPa`）”。对照 **Unidata/UCAR `MetPy 1.7.1`**（`parcel_profile` + `virtual_temperature` + `lcl`）加 SPC 多层梯形浮力积分（`CAPE = 4,074.0 J/kg`、`CIN = -45.9 J/kg`、`EL = 178.7 hPa`；注：MetPy 默认单层 `mpcalc.cape_cin` 给出 `CAPE = 4,041.5 J/kg`、`CIN = -20.16 J/kg`，详见 `audit_reviewer_B_opencode_minimax.md:36`），无 PhysGate 误报 **`CAPE = 24.54 J/kg`**（漏算 **`-99.40%`**，相当于告诉预报员“万里无云无雷暴风险”！），且把主逆温盖全漏掉（**`CIN = -8.54 J/kg`**，漏算 **`-81.39%`**）。
  2. `L245–249`：边界拼接 `[p_el, p_grid[i_el:i_lfc+1], p_lfc]` 时把 `p_el` 与相邻格点顺序拼反，产生负 `dz` 折返漏洞。
- **使用 PhysGate + 首轮双跨家族盲审**：Stage-1 双语境提问（[`QA_RAW.md`](./examples/case3_capped_supercell_cape/QA_RAW.md)，*历史公开存档*）在写代码前锁定了 SPC/NSSL 多层业务口径，实测算出 **`CAPE = 4,016.81 J/kg`**（相对 `MetPy 1.7.1` 仅 **`-1.40%`**）、**`CIN = -48.61 J/kg`**（相对 `MetPy 1.7.1` 为 **`+5.92%`**，来自 Bolton 随温潜热 $L_v(T)$ 与 MetPy 常数潜热 $L_v=2.501\times 10^6\text{ J/kg}$ 的真实热力学公式差异）、**`EL = 178.40 hPa`**（**`-0.16%`**）与 **`LFC = 746.85 hPa`**（**`-0.22%`**）。首轮外部盲审员 **`Codex / Gemini`**（[`audit_reviewer_A_codex_gemini.md`](./examples/case3_capped_supercell_cape/audit_reviewer_A_codex_gemini.md)）确认数值求解精度优于 `1e-5`；**`OpenCode / MiniMax`**（[`audit_reviewer_B_opencode_minimax.md`](./examples/case3_capped_supercell_cape/audit_reviewer_B_opencode_minimax.md)，首轮结论 `NEEDS-FIX`）运行了 **16 项真实变异测试**（拦截 `14/16`）并抓出测试套件层级容差 `±1.0 hPa` 过宽（`M-1`），现已收紧至 `±0.05 hPa`（未另行归档二轮盲审全文）。
- **全部归档文件**：[`sounding.csv`](./examples/case3_capped_supercell_cape/sounding.csv) · [`SPEC.md`](./examples/case3_capped_supercell_cape/SPEC.md) · [`physgate_solve.py`](./examples/case3_capped_supercell_cape/physgate_solve.py) · [`test_case3_physics_constraints.py`](./examples/case3_capped_supercell_cape/test_case3_physics_constraints.py)（`11/11 PASS`）。

</details>

> **盲审员与物理学家提醒的真实边界（诚实声明）**：
> - **盲审原话记录的局限**：案例 3 首轮盲审中，`OpenCode / MiniMax` 明确指出仍有 `2/16` 变异逃逸（`RK4 → Euler` 导致 CAPE 仅偏移 `0.117% < 0.5%` 容差），并提醒“与求解器共享同一份 `SPEC.md` 方程的独立测试验证的是数值保真度，无法自动纠正 `SPEC.md` 自身写错的物理方程”。
> - **私密盲测用例与亲自读代码不可替代**：任何自动化测试与 AI 盲审都只是安全网，**永远不能替代科研人员逐行读懂自己的求解代码和所调库函数的数学行为**。因此 PhysGate 在 Stage 3 鼓励研究者自己保留 1–2 个不给 AI 看的**已知解析解/极端工况私密盲测用例**（防 reward hacking），并在 Stage 6（`GATE 5`）强制交付**方程→代码行号与关键库函数调用导读**。

```bash
# 一键复现全部 3 大案例的 66 项独立物理约束测试，并真实重跑 6 份 AI 脚本生成全部对比图（含实时 MetPy 与 gsw）：
python -m pip install -e ".[metpy]" && python -m pytest -v
python examples/generate_all_showcases.py
```

---

## 参与贡献（Contributing）

非常欢迎大家一起完善 PhysGate！本地测试与贡献约定详见 [`CONTRIBUTING.md`](./CONTRIBUTING.md)。

- 如果你有**物理、数学或计算机背景**，欢迎随时提交 **Issues** 和 **Pull Requests**（包括协议改进、各学科实测案例、物理约束模板或验证工具）。
- 也同样欢迎**其他任何背景**的朋友提交 **Issues** 一起讨论、提问和分享使用体验。

---

**设计灵感致谢**：*AlphaCodium*（流工程与测试锚点）· [`mattpocock/skills`](https://github.com/mattpocock/skills)（渐进式披露、结构化提问与 Worktree 垂直切片）· [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)（跨模型家族独立盲审协议）。基于 [MIT License](./LICENSE) 开源。
