# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner_cn.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Trigger: Manual Only](https://img.shields.io/badge/唤醒口令-%2Fphysgate%20%7C%20%24physgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)
[![Physics Suite: 5/5 Passed](https://img.shields.io/badge/Bolton_1980_物理判据-5%2F5_PASS-22C55E?style=flat-square&labelColor=0F172A)](./docs/VERIFICATION.md)
[![Architecture: Progressive Disclosure](https://img.shields.io/badge/架构-按需渐进披露-A78BFA?style=flat-square&labelColor=0F172A)](./skills/physgate/references/)

[English](./README.md) · **简体中文** · [10秒动画短片](#10-秒看懂-physgate) · [动态流程图](#三小只像素动态流程图) · [极速安装](#极速安装与唤醒) · [三家族盲审团](#三家族像素盲审团stage-5) · [可视化算例](#可视化物理算例bolton-1980-cape) · [实测记录](./docs/VERIFICATION.md)

</div>

---

## 10 秒看懂 PhysGate

不用读长篇文字——看 **Clawd**、**Gemini ✦** 与 **Codex `[ ]`** 三小只如何把“盲猜凑公式”的科研脚本变成经物理定律闭环验证的可靠结果：

<div align="center">
  <img src="./assets/physgate_story_cn.gif" width="100%" alt="PhysGate 10秒像素小机器人动画短片" />
  <br/>
  <sub>上方为免点击自动播放动画 · <a href="./assets/physgate_story_cn.mp4">点击观看 / 下载高清 H.264 MP4 小视频</a> · <a href="./assets/terminal_demo_cn.svg">查看终端实况回放 SVG</a></sub>
</div>

---

## 三小只像素动态流程图

<p align="center">
  <img src="./assets/mascot_workflow_cn.svg" width="100%" alt="PhysGate 四幕像素小机器人动态工作流" />
</p>

<details>
<summary><b>展开查看四幕背后的核心铁律、完整 7 阶段 Mermaid 图与目录树</b></summary>

<br/>

| 普通“凭感觉写码” AI 的病灶 | PhysGate 物理门控铁律 |
| :--- | :--- |
| 静默默认稳态 / 干球温度 / 粗网格累加 | **`GATE 1` 双版无选项开放追问**（`专业版` + `浅显版`，**0 诱导选项**），实时逐字记入 `QA_RAW.md` |
| 纸面守恒律与“自证循环”放水测试 | **`GATE 3a/3b` 非自证 `PC-XX` 测试锚点**，写代码前先冻结 `SPEC.md` |
| 多子 Agent 同分支互改覆盖文件 | **严格限制 `2～4` 个垂直切片（`TICKETS.md`）**，全切片强制独立 `git worktree` 隔离 |
| 主 AI 既当运动员又当裁判 | **显式只读纯原始路径**交由 **≥2 个异构基座家族**盲审 + 独立**书记员**原话摘录 + 强制增量复核 |

```mermaid
flowchart LR
    S1["Stage 1–2：双版开放追问<br/>+ 双版研究思路（GATE 1–2）"] --> S3["Stage 3：人类共创 PC-XX<br/>冻结 SPEC.md 与 QA_RAW.md（GATE 3a/3b）"]
    S3 --> S4["Stage 4：2～4 垂直切片（TICKETS.md）<br/>独立 git worktree + 首版物理自检"]
    S4 --> S5["Stage 5：>=2 异构基座只读盲审<br/>（断连即熔断）+ 书记员原话汇总"]
    S5 --> S67["Stages 6–7：整改 + 强制增量盲审<br/>+ 人类 GATE 4 终审重跑测试"]
```

```text
PhysGate/
├── assets/                     # 三小只像素动态 SVG、10秒微视频 GIF/MP4 与 240-DPI 实测图
├── docs/VERIFICATION.md        # 未删改的 CLI 安装、正/负向唤醒与多环境测试记录
├── examples/cape_virtual_temp/ # Bolton (1980) CAPE/Tv 求解器、探空 CSV、pytest 与动画生成脚本
└── skills/physgate/            # SKILL.md（~53行）+ agents/openai.yaml + references/ + templates/
```

</details>

---

## 极速安装与唤醒

```bash
# 已通过 GitHub 远端与本地仓库双端实测验证（详见 docs/VERIFICATION.md）：
npx skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a codex -a opencode -y
```

| 宿主环境 | 手动唤醒口令（日常对话零自动触发、零上下文占用） |
| :--- | :--- |
| **Claude Code** | `/physgate 基于 ./examples/cape_virtual_temp/data/sounding.csv 与 Bolton (1980) 计算探空 CAPE 与虚温订正效应` |
| **OpenCode / Antigravity** | `/physgate 基于 ./examples/cape_virtual_temp/data/sounding.csv 与 Bolton (1980) 计算探空 CAPE 与虚温订正效应` |
| **Codex CLI** | `$physgate 基于 ./examples/cape_virtual_temp/data/sounding.csv 与 Bolton (1980) 计算探空 CAPE 与虚温订正效应` |

> 手动唤醒锁已通过 [`SKILL.md`](./skills/physgate/SKILL.md) `disable-model-invocation: true` 与 [`agents/openai.yaml`](./skills/physgate/agents/openai.yaml) `allow_implicit_invocation: false` 正/负向实测；`OpenCode`/`Antigravity` 宿主规范级保障、`-g` 全局安装与远端插件市场安装标为 `待核`（见 [`docs/VERIFICATION.md`](./docs/VERIFICATION.md)）。

<details>
<summary><b>零 Node 依赖安全软链接（macOS/Linux）与 Windows PowerShell 复制</b></summary>

```bash
git clone https://github.com/oldsixxiaolv/PhysGate.git ~/Developer/PhysGate
mkdir -p ~/.claude/skills ~/.agents/skills
for dst in ~/.claude/skills/physgate ~/.agents/skills/physgate; do
  [ -L "$dst" ] && rm "$dst"
  [ -e "$dst" ] && mv "$dst" "${dst}.bak.$(date +%s)"
  ln -s ~/Developer/PhysGate/skills/physgate "$dst"
done
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.claude\skills\physgate"
Copy-Item -Recurse -Force "$HOME\Developer\PhysGate\skills\physgate" "$HOME\.agents\skills\physgate"
```

</details>

---

## 三家族像素盲审团（Stage 5）

$$\text{Family}(\text{Main AI}) \neq \text{Family}(\text{Reviewer A}) \neq \text{Family}(\text{Reviewer B})$$

| 角色与像素搭档 | 是否参审 | 显式只读通道 | 前沿模型示例 *(具体 ID 按本机 `models` 清单解析)* | 基座家族 |
| :--- | :---: | :--- | :--- | :--- |
| **Clawd · 主执行 AI** | ❌ 严禁自审 | `Claude Code` | **Claude Opus 5.5**（`<your-anthropic-model-id>`） | `anthropic` |
| **Gemini ✦ · 盲审员 A** | ✅ 独立盲审 | `Codex CLI` (`-s read-only`) | **Gemini 4 Carbon** / **GPT-6 Astra**（`<your-reviewer-model-id>`） | `google` / `openai` |
| **Codex `[ ]` · 盲审员 B** | ✅ 独立盲审 | `OpenCode CLI` (`--agent plan`) | **MiniMax M3** / **DeepSeek V4.1**（`<provider>/<model-id>`） | `minimax` / `deepseek` |

*(外壳/网关别名一律按原始基座血统归类；血统不明或断连立即触发熔断报错，严禁主 AI 分饰两角模拟扮演。)*

---

## 可视化物理算例：Bolton (1980) CAPE

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="./assets/cape_virtual_temp_demo.png" width="100%" alt="大气探空 CAPE 与虚温订正诊断图" />
      <p align="center"><sub><b>标准 20 层探空：</b><code>CAPE_Tv = 3018 J/kg</code> vs 干球 <code>2740 J/kg</code>（虚温增益 <code>+278 J/kg</code> / <code>+10.1%</code>）及双层逆温恢复（<code>2854</code> vs <code>189 J/kg</code>）。</sub></p>
    </td>
    <td width="50%" valign="top">
      <img src="./assets/physgate_verification_summary.png" width="100%" alt="物理门控纠偏与微分一致性核验图" />
      <p align="center"><sub><b>误差拦截与 ODE 校核：</b>捕获粗网格 <code>+6.4%</code> 偏差，并验证 Kirchhoff 闭合内八阶 RK8 微分方程一致性（<code>+0.009 K</code> 至 <code>-0.025 K</code>，位于 <code>±0.050 K</code> 验收带内）。</sub></p>
    </td>
  </tr>
</table>

```bash
# 在已激活的 Python >= 3.10 环境（conda / venv / uv）中一键复现测试与图表：
python -m pip install -e . && python -m pytest -v
python examples/cape_virtual_temp/generate_figures.py --out-dir /tmp/physgate_out
```

<details>
<summary><b>展开查看 PC-01..PC-05 详细实测数值与基准独立性说明</b></summary>

<br/>

- **`PC-01` & `PC-04`（20 层 [`sounding.csv`](./examples/cape_virtual_temp/data/sounding.csv)）**：$\text{CAPE}_{T_v} = 3018\ \text{J/kg}$（$\text{CIN}_{T_v} = -67$）vs 干球 $2740\ \text{J/kg}$（$\text{CIN}_T = -155$，忽略虚温偏低 $-9.2\%$）；粗网格 100-hPa 干球累加为 $3210\ \text{J/kg}$（$+193\ \text{J/kg}$ / $+6.4\%$ 混合净偏差）；含沸腾态异常拦截与 `40 hPa` 深冷平流层抬升。
- **`PC-02`（干绝热与云层饱和中性极限）**：独立常数 `R_d / c_pd` 干极限（舍入差 `0.0028 K < 0.01 K`，`CAPE = 0.40 < 0.5 J/kg`）+ 独立 `DOP853` 常微分方程构造的饱和云层环境（`950 → 250 hPa`，`max |ΔT| = 0.024 K < 0.05 K`，`CAPE = 1.17 < 5.0 J/kg`，事后容差已公开声明）+ 亚皮开尔文死区检验。
- **`PC-03`（Smithsonian 表与微分方程校核）**：公开发表 Smithsonian 饱和水汽压表（`0, 20, 30 °C`，`< 0.03 hPa`）、Eq. (21)/(22) 抬升凝结高度恒等式（`< 2.5e-3`）及随气压变号残差（`700 hPa` 处 `+0.009 K`、`500 hPa` 过零、`300 hPa` 处 `-0.025 K`，位于事后 `±0.050 K` 验收带内）。
- **`PC-05`（双正浮力层逆温干夹层）**：完整累加双层正浮力恢复 `2854 J/kg`（在首层平衡高度即停仅得 `189 J/kg`，漏算 `-2666 J/kg` / `-93.4%`）。

</details>

---

**致谢灵感来源**：*AlphaCodium*（流工程与测试锚点）· [`mattpocock/skills`](https://github.com/mattpocock/skills)（渐进式披露、前沿追问与 Worktree 切片）· [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)（跨模型独立盲审协议）。基于 [MIT License](./LICENSE) 开源。
