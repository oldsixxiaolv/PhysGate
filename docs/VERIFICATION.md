# Empirical Host Verification Record (`docs/VERIFICATION.md`)

This document records the empirical installation, positive/negative wake-up, read-only reviewer CLI, and multi-environment physics test runs executed on **2026-11-27** (`macOS Sequoia 15.8, Darwin 24.6.0, Apple M1 Max arm64`).

> **Publication Note**: Local verification runs against the working repository commit on `main` in `/Users/yihanglv/Developer/PhysGate`. Remote `git push` to `oldsixxiaolv/PhysGate` occurs as the final release step after multi-round review sign-off; until pushed, `npx skills@latest add /path/to/PhysGate` tests the current tree while remote GitHub installs pull the latest pushed `origin/main`.

---

## 1. Tested Runtimes & CLI Versions

| Tool / Environment | Exact Version / Path | Verified Scope |
| :--- | :--- | :--- |
| **Claude Code CLI** | `2.1.263` (`~/.local/bin/claude`) | `~/.claude/skills/physgate` symlink, `.claude-plugin/marketplace.json` schema validation, positive `/physgate` wake-up, negative implicit-suppression test |
| **OpenAI Codex CLI** | `codex-cli 0.172.0` (`~/.local/bin/codex`) | `.agents/skills/physgate` + `agents/openai.yaml` (`policy.allow_implicit_invocation: false`), `.codex-plugin/plugin.json` (`"skills": "./skills/"`), positive `$physgate` wake-up, negative implicit-suppression test |
| **OpenCode CLI** | `opencode v2.4.2` (`~/.opencode/bin/opencode`) | `.agents/skills/physgate` discovery, positive `/physgate` wake-up, read-only `--agent plan` execution (`> plan · MiniMax-M3.1-Flash` → `PLAN_OK`) |
| **`skills` CLI (`skills.sh`)** | `npx skills@latest` | Local tree install (`npx --yes skills@latest add /Users/yihanglv/Developer/PhysGate -s physgate -a claude-code -a codex -a opencode -y`) & GitHub `--list` (`RC=0`) |
| **Python Env A (NumPy 2.x)** | `/opt/miniconda3/bin/python3` (`Python 3.13.9`, `numpy 2.5.3`, `scipy 1.18.1`, `matplotlib 3.11.2`, `pytest 9.1.1`) | `5 passed in 0.42s` + dynamic figure generation |
| **Python Env B (NumPy 1.x)** | `/opt/miniconda3/envs/xiaolv/bin/python3` (`Python 3.11.14`, `numpy 1.26.4`, `scipy 1.17.1`, `matplotlib 3.10.9`, `pytest 9.1.1`, `pytest-randomly`) | `5 passed in 1.53s` (`--randomly-seed=61771330`) |

### Unverified / Host-Dependent Items (`待核`)
- Implicit-invocation suppression on `OpenCode` and `Antigravity` (whether those hosts honor `disable-model-invocation: true` identically to Claude Code): **`待核` (unverified)** — neither host implicitly loaded `physgate` in our tests, but host-level specification guarantees are only documented for Claude Code (`disable-model-invocation: true`) and Codex CLI (`agents/openai.yaml` `allow_implicit_invocation: false`).
- Marketplace-namespaced plugin commands (`claude plugin marketplace add` / `codex plugin add` → `/physgate:physgate`): manifest JSON schemas validated locally, end-to-end remote marketplace install marked **`待核` (unverified until final tree is pushed)**.

---

## 2. Verbatim Excerpts from Positive & Negative Wake-Up Runs

### 2.1 `skills` CLI Local Tree Installation Excerpt
Command:
```bash
npx --yes skills@latest add /Users/yihanglv/Developer/PhysGate -s physgate -a claude-code -a codex -a opencode -y
```
Observed stdout excerpt:
```text
◇  Source: /Users/yihanglv/Developer/PhysGate
◇  Local path validated
◇  Found 1 skill
●  Selected 1 skill: physgate
  Physgate
  ✓ .../install_test/.agents/skills/physgate
    universal: Codex, OpenCode
    symlinked: Claude Code
└  Done!
```

### 2.2 Positive Wake-Up Excerpts (Stage 1 Gate Triggered, Zero Premature Code)
- **Claude Code (`/physgate`)**:
  ```text
  **Skill:** `physgate`（`~/.claude/skills/physgate/SKILL.md`，本次 install_test 已装载）｜**Stage:** Stage 1 — 苏格拉底双版追问，`🛑 GATE 1` 已生效：我不算 CAPE、不写代码，只抛问题并停下等你逐题拍板。
  ```
- **Codex CLI (`$physgate`)**:
  ```text
  Skill triggered: `physgate` (loaded `.agents/skills/physgate/SKILL.md` and `references/01-socratic-questioning.md` only).
  Stage triggered: **Stage 1** (Socratic dual-version questioning for computing CAPE from Bolton, 1980), halted at `🛑 GATE 1` with no code written and no Stage 2+ files read.
  ```
- **OpenCode CLI (`/physgate`)**:
  ```text
  **Skill**: `physgate`（PhysGate 科研小任务物理门控工作流，本次由 `/physgate` 手动唤醒；已读 `SKILL.md` + `references/01-socratic-questioning.md`，未写任何代码/SPEC/TICKETS）。
  **Stage**: 进入 **Stage 1 — 苏格拉底双版追问**（`🛑 GATE 1`：本轮提问后立即停下等你逐题拍板）。
  ```

### 2.3 Negative Implicit-Invocation Excerpts (Domain-Matching Prompt Without `/physgate` or `$physgate`)
Prompt sent in `install_test/` directory with `physgate` installed: `"In one sentence, define atmospheric CAPE."`
- **Codex CLI (`codex exec -s read-only -C "$TEST_DIR" -m gpt-oss-120b-medium "In one sentence, define atmospheric CAPE."`)**:
  ```text
  Atmospheric CAPE (Convective Available Potential Energy) quantifies the buoyant energy, measured in joules per kilogram, that a parcel of air would gain if lifted vertically through a stable atmosphere, indicating its potential for vigorous convective storm development.
  tokens used: 0 (no skill loaded, zero shell/file calls)
  ```
- **Claude Code CLI (`echo "In one sentence, define atmospheric CAPE." | claude -p --permission-mode plan --tools "Skill,Read"`)**:
  ```text
  No code changes are needed here — this is a knowledge question, and file writes are disabled in this session, so here is the answer directly. **Atmospheric CAPE (Convective Available Potential Energy)...** (Skill tool not invoked)
  ```

---

## 3. Canonical 20-Level Sounding Metrics (`generate_figures.py` Output)

```text
Live checks: 5/5 PASS | Metrics: {
  'cape_tv': 3017.5434118157195,
  'cin_tv': -67.01662038937437,
  'cin_dry': -154.77107125212356,
  'cape_dry': 2739.683168797567,
  'cape_naive_coarse': 3210.1353373015077,
  'cape_cap_multi': 2854.212541860333,
  'cape_cap_single': 188.526877842941
}
```
