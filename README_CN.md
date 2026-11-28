# PhysGate — 让 AI 变成一个物理学家

<div align="center">

<img src="./assets/hero_banner_cn.svg" width="100%" alt="PhysGate — 让 AI 变成一个物理学家" />

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-0EA5E9?style=flat-square&labelColor=0F172A)](./LICENSE)
[![Trigger: Manual Only](https://img.shields.io/badge/唤醒口令-%2Fphysgate%20%7C%20%24physgate-F59E0B?style=flat-square&labelColor=0F172A)](./skills/physgate/SKILL.md)

[English](./README.md) · **简体中文**

</div>

---

## 12 秒概念动画短片

看 **Claude**、**Gemini** 与 **Codex** 三小只如何把“不问前提、脑补凑代码”的普通 AI 变成受物理定律严格约束的科研搭档：

<div align="center">
  <img src="./assets/physgate_story_cn.gif" width="100%" alt="PhysGate 概念动画短片" />
</div>

---

## 四幕像素动态流程图

<p align="center">
  <img src="./assets/mascot_workflow_cn.svg" width="100%" alt="PhysGate 四幕像素动态工作流" />
</p>

<details>
<summary><b>展开查看图中核心文件与缩写全称说明（<code>QA_RAW.md</code> / <code>SPEC.md</code> / <code>PC-01…</code> / <code>REVIEW_BOARD.md</code>）</b></summary>

<br/>

| 文件 / 缩写 | 完整全称与作用说明 |
| :--- | :--- |
| **`QA_RAW.md`** | **Raw Verbatim Question & Answer Log（原始问答逐字记录）** — 将主 AI 抛出的每一道 `Q1, Q2, Q3…`（均含**专业版 + 浅显版**两段、零诱导选项）与你的回答一字不改原样落盘。 |
| **`SPEC.md`** | **Final Task Specification Contract（最终任务契约）** — 正式写代码前，将你拍板确认的双版研究思路、被排除的备选路线与物理红线原原本本固化。 |
| **`PC-01, PC-02, …`** | **Physics Constraints（物理约束判据 #01, #02…）** — 用于检验结果是否可行的底层物理判据（如质量/能量守恒、非负与饱和上限、渐近极限），必须转化为可自动运行的测试脚本而非纸面空谈。 |
| **`TICKETS.md`** | **Vertical Worktree Slices（2～4 个垂直任务切片）** — 由主 AI（**Claude**）统筹拆解，并派出 **Claude 子 Agent** 在各自独立的 `git worktree` 中并发开发，防止多智能体互改覆盖同一文件。 |
| **`REVIEW_BOARD.md`** | **Independent Cross-Family Review Board（独立跨家族盲审看板）** — 盲审结束后，由主 AI（**Claude**）派出的不参审**书记员子 Agent（Clerk Sub-Agent）**将各异构审稿人的批评与分歧**原话照录**汇总，严禁删减或替主 AI 辩护。 |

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

## 三家族跨模型盲审团

$$\text{Family}(\text{Main AI}) \neq \text{Family}(\text{Auditor A}) \neq \text{Family}(\text{Auditor B})$$

| 席位与官方标识 | 是否参审 | 显式只读通道 | 对应前沿模型示例 | 基座家族 |
| :--- | :---: | :--- | :--- | :--- |
| <img src="./assets/icons/claude.png" width="18" align="absmiddle" /> **Claude · 主执行 AI** | ❌ 严禁自审 | `Claude Code` | **Claude Opus 5.5** | `anthropic` |
| <img src="./assets/icons/gemini.png" width="18" align="absmiddle" /> **Gemini · 盲审员 A** | ✅ 独立盲审 | `Gemini CLI`（只读模式） | **Gemini 4 Carbon** | `google` |
| <img src="./assets/icons/codex_badge.png" width="18" align="absmiddle" /> **Codex · 盲审员 B** | ✅ 独立盲审 | `Codex CLI` (`-s read-only`) | **GPT-6 / Codex** | `openai` |

> **提示**：**盲审员 A** 与 **盲审员 B** 并不局限于 Gemini 和 Codex——你同样可以选用 **MiniMax**（如 **MiniMax M3**）、**DeepSeek** 或通过 **OpenCode**（`opencode --agent plan`）接入的其他异构大模型，只需确保主 AI、盲审员 A、盲审员 B 来自三个不同底层模型家族即可（若未连接或同家族则立即报错中断，严禁主 AI 模拟扮演）。

---

## 实战算例：三维 AI 大气河与高空急流预报场的物理门控审计

未经物理约束的 AI 气象大模型后处理脚本极易出现 **负水汽频谱振铃（$q < 0$）**、**漏算地球曲率 $\cos\phi$ 经线收敛项导致虚假水汽源汇** 以及 **忽略海岸山脉地形气压 $p_s$ 把地下气压层一并积分** 等隐蔽错误。下图展示了 PhysGate 对北太平洋至北美西海岸三维大气河（Atmospheric River）及 300-hPa 急流场的完整物理门控审计结果（源码见 [`examples/ar_ai_physics_audit/`](./examples/ar_ai_physics_audit/)）：

<p align="center">
  <img src="./assets/ar_physics_showcase_cn.png" width="100%" alt="PhysGate 实战算例：三维 AI 大气河与高空急流物理门控审计大图" />
</p>

```bash
# 一键运行全套物理约束自动测试并复现上方高清大图：
python -m pip install -e . && python -m pytest -v
python examples/ar_ai_physics_audit/generate_ar_showcase.py
```

---

**设计灵感致谢**：*AlphaCodium*（流工程与测试锚点）· [`mattpocock/skills`](https://github.com/mattpocock/skills)（渐进式披露、结构化提问与 Worktree 垂直切片）· [`ARIS`](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)（跨模型家族独立盲审协议）。基于 [MIT License](./LICENSE) 开源。
