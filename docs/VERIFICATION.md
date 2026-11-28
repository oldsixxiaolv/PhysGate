# Empirical Host Verification Record (`docs/VERIFICATION.md`)

This document records the empirical installation, packaging, positive/negative wake-up, Stage-5 reviewer capture, and multi-environment physics test runs executed on **2026-11-27** (`macOS Sequoia 15.8, Darwin 24.6.0, Apple M1 Max arm64`).

> **Verbatim Policy & Publication Note**: Every fenced CLI output block below contains unedited literal stdout/stderr lines (when a slice of a longer output file is shown, exact line numbers are stated outside the fence—never inside; four-backtick outer fences are used whenever raw CLI output contains inner triple-backtick blocks). Local verification runs against the committed tree on `main` in `/Users/yihanglv/Developer/PhysGate`; remote `git push` to `oldsixxiaolv/PhysGate` occurs as the final release step after multi-round review sign-off.

---

## 1. Tested Runtimes & CLI Versions

| Tool / Environment | Exact Version / Path | Verified Scope |
| :--- | :--- | :--- |
| **Claude Code CLI** | `2.1.263` (`~/.local/bin/claude`) | `~/.claude/skills/physgate` symlink, `.claude-plugin/marketplace.json` validation, positive `/physgate` wake-up, computational negative test, Stage-5 `--output-format json` → `.md` capture |
| **OpenAI Codex CLI** | `codex-cli 0.172.0` (`~/.local/bin/codex`) | `.agents/skills/physgate` + `agents/openai.yaml` (`policy.allow_implicit_invocation: false`), `.codex-plugin/plugin.json`, positive `$physgate` wake-up, computational negative test, Stage-5 `-s read-only -o` capture |
| **OpenCode CLI** | `opencode v2.4.2` (`~/.opencode/bin/opencode`) | `.agents/skills/physgate` discovery, positive `/physgate` wake-up, computational negative test, read-only `--agent plan` execution |
| **`skills` CLI (`skills.sh`)** | `npx skills@latest` | Local tree install (`npx --yes skills@latest add /Users/yihanglv/Developer/PhysGate -s physgate -a claude-code -a codex -a opencode -y`, `RC=0`), remote `--list` (`RC=0`), & remote GitHub slug install (`npx --yes skills@latest add oldsixxiaolv/PhysGate -s physgate -a claude-code -a codex -a opencode -y`, `RC=0`) |
| **Python Env A (NumPy 2.x)** | `/opt/miniconda3/bin/python3` (`Python 3.13.9`, `setuptools 80.9.0`, `numpy 2.5.3`, `scipy 1.18.1`, `matplotlib 3.11.2`, `pytest 9.1.1`) | Plain `python -m pip install -e .` (`RC=0`), `requirements.txt` check (`RC=0`), `5 passed in 0.37s`, deterministic PNG rendering under `matplotlib 3.11.2` |
| **Python Env B (NumPy 1.x)** | `/opt/miniconda3/envs/xiaolv/bin/python3` (`Python 3.11.14`, `numpy 1.26.4`, `scipy 1.17.1`, `matplotlib 3.10.9`, `pytest 9.1.1`, `pytest-randomly 5.0.0`) | `5 passed in 1.10s` (`--randomly-seed=2831863178`), identical 6-decimal physics residuals |

### Unverified / Host-Dependent Items (`待核`)
- **Implicit-invocation suppression specification on `OpenCode` and `Antigravity`**: **`待核`** — OpenCode did not invoke `physgate` on our computational negative prompt below, but formal host-level specification guarantees are only documented for Claude Code (`disable-model-invocation: true`) and Codex CLI (`agents/openai.yaml` `allow_implicit_invocation: false`).
- **Global `-g` flag with `npx skills@latest add -g ...`**: **`待核`** (project-scoped `-a claude-code -a codex -a opencode` installs from both local path and remote GitHub slug `oldsixxiaolv/PhysGate` are empirically verified with `RC=0`; global symlink layout is verified via `~/.claude/skills/physgate` and `~/.agents/skills/physgate`).
- **Remote marketplace plugin commands (`claude plugin marketplace add` / `codex plugin add`)**: manifest JSON schemas validated locally; end-to-end remote marketplace install marked **`待核`**.

---

## 2. Packaging & `skills` CLI Installation Outputs (Unedited)

### 2.1 Plain Editable Install (`python -m pip install -e .`) & `requirements.txt` (`setuptools 80.9.0`)
Commands executed in `/Users/yihanglv/Developer/PhysGate` (`python` = `/opt/miniconda3/bin/python3`):
```bash
python -m pip install -e .
python -m pip install --no-deps -r examples/cape_virtual_temp/requirements.txt
```
Unedited `python -m pip install -e .` stdout:
```text
Obtaining file:///Users/yihanglv/Developer/PhysGate
  Installing build dependencies ... done
  Checking if build backend supports build_editable ... done
  Getting requirements to build editable ... done
  Preparing editable metadata (pyproject.toml) ... done
Requirement already satisfied: numpy>=1.26 in /opt/miniconda3/lib/python3.13/site-packages (from physgate-examples==0.2.0) (2.5.3)
Requirement already satisfied: scipy>=1.11 in /opt/miniconda3/lib/python3.13/site-packages (from physgate-examples==0.2.0) (1.18.1)
Requirement already satisfied: matplotlib>=3.8 in /Users/yihanglv/.local/lib/python3.13/site-packages (from physgate-examples==0.2.0) (3.11.2)
Requirement already satisfied: pytest>=8.0 in /Users/yihanglv/.local/lib/python3.13/site-packages (from physgate-examples==0.2.0) (9.1.1)
Requirement already satisfied: contourpy>=1.0.1 in /Users/yihanglv/.local/lib/python3.13/site-packages (from matplotlib>=3.8->physgate-examples==0.2.0) (1.4.0)
Requirement already satisfied: cycler>=0.10 in /Users/yihanglv/.local/lib/python3.13/site-packages (from matplotlib>=3.8->physgate-examples==0.2.0) (0.12.1)
Requirement already satisfied: fonttools>=4.28.2 in /Users/yihanglv/.local/lib/python3.13/site-packages (from matplotlib>=3.8->physgate-examples==0.2.0) (4.67.0)
Requirement already satisfied: kiwisolver>=1.3.1 in /Users/yihanglv/.local/lib/python3.13/site-packages (from matplotlib>=3.8->physgate-examples==0.2.0) (1.5.1)
Requirement already satisfied: packaging>=20.0 in /opt/miniconda3/lib/python3.13/site-packages (from matplotlib>=3.8->physgate-examples==0.2.0) (25.0)
Requirement already satisfied: pillow>=9 in /opt/miniconda3/lib/python3.13/site-packages (from matplotlib>=3.8->physgate-examples==0.2.0) (12.3.0)
Requirement already satisfied: pyparsing>=3 in /Users/yihanglv/.local/lib/python3.13/site-packages (from matplotlib>=3.8->physgate-examples==0.2.0) (3.3.3)
Requirement already satisfied: python-dateutil>=2.7 in /opt/miniconda3/lib/python3.13/site-packages (from matplotlib>=3.8->physgate-examples==0.2.0) (2.9.0.post0)
Requirement already satisfied: iniconfig>=1.0.1 in /Users/yihanglv/.local/lib/python3.13/site-packages (from pytest>=8.0->physgate-examples==0.2.0) (2.3.0)
Requirement already satisfied: pluggy<2,>=1.5 in /opt/miniconda3/lib/python3.13/site-packages (from pytest>=8.0->physgate-examples==0.2.0) (1.5.0)
Requirement already satisfied: pygments>=2.7.2 in /opt/miniconda3/lib/python3.13/site-packages (from pytest>=8.0->physgate-examples==0.2.0) (2.19.2)
Requirement already satisfied: six>=1.5 in /opt/miniconda3/lib/python3.13/site-packages (from python-dateutil>=2.7->matplotlib>=3.8->physgate-examples==0.2.0) (1.17.0)
Building wheels for collected packages: physgate-examples
  Building editable for physgate-examples (pyproject.toml) ... done
  Created wheel for physgate-examples: filename=physgate_examples-0.2.0-0.editable-py3-none-any.whl size=2333 sha256=79ae3aca0bfeaab6f13079e62dc5d4451d71673bb8ac2ba7ee95717d208fe634
  Stored in directory: /private/var/folders/nt/g7sbdlvs1rlc1hrgcngc15380000gn/T/pip-ephem-wheel-cache-jvy62x6g/wheels/f8/b6/6e/1ee65a0b467c605ad207355dd47caa3ed9a668ac00168a6893
Successfully built physgate-examples
Installing collected packages: physgate-examples
  Attempting uninstall: physgate-examples
    Found existing installation: physgate-examples 0.2.0
    Uninstalling physgate-examples-0.2.0:
      Successfully uninstalled physgate-examples-0.2.0
Successfully installed physgate-examples-0.2.0
```

### 2.2 `skills` CLI Local Tree Installation (`RC=0`)
Command:
```bash
npx --yes skills@latest add /Users/yihanglv/Developer/PhysGate -s physgate -a claude-code -a codex -a opencode -y
```
Unedited stdout (lines 2–38):
```text
●   antigravity  Agent detected — installing non-interactively
│
◇  Source: /Users/yihanglv/Developer/PhysGate
│
◇  Local path validated
│
◇  Found 1 skill
│
●  Selected 1 skill: physgate

│
◇  Installation Summary ─────────╮
│                                │
│                                │
│  Physgate                      │
│                                │
│  ./.agents/skills/physgate     │
│    universal: Codex, OpenCode  │
│    symlink → Claude Code       │
│                                │
├────────────────────────────────╯
│
◇  Installation complete

│
◇  Installed 1 skill ────────────╮
│                                │
│                                │
│  Physgate                      │
│  ✓ ./.agents/skills/physgate   │
│    universal: Codex, OpenCode  │
│    symlinked: Claude Code      │
│                                │
├────────────────────────────────╯

│
└  Done!  Review skills before use; they run with full agent permissions.
```

---

## 3. Positive & Computational Negative Wake-Up Runs (Unedited)

### 3.1 Positive Manual Wake-Up (`GATE 1` Halted Immediately, Zero Code Written)
- **Claude Code (`/physgate`)** — unedited header lines:
  ```text
  **Skill:** `physgate`（`~/.claude/skills/physgate/SKILL.md`，本次 install_test 已装载）｜**Stage:** Stage 1 — 苏格拉底双版追问，`🛑 GATE 1` 已生效：我不算 CAPE、不写代码，只抛问题并停下等你逐题拍板。
  ```
- **Codex CLI (`$physgate`)** — unedited header lines:
  ```text
  Skill triggered: `physgate` (loaded `.agents/skills/physgate/SKILL.md` and `references/01-socratic-questioning.md` only).
  Stage triggered: **Stage 1** (Socratic dual-version questioning for computing CAPE from Bolton, 1980), halted at `🛑 GATE 1` with no code written and no Stage 2+ files read.
  ```
- **OpenCode CLI (`/physgate`)** — unedited header lines:
  ```text
  **Skill**: `physgate`（PhysGate 科研小任务物理门控工作流，本次由 `/physgate` 手动唤醒；已读 `SKILL.md` + `references/01-socratic-questioning.md`，未写任何代码/SPEC/TICKETS）。
  **Stage**: 进入 **Stage 1 — 苏格拉底双版追问**（`🛑 GATE 1`：本轮提问后立即停下等你逐题拍板）。
  ```

### 3.2 Computational Negative Tests (Atmospheric Coding Task Without `/physgate` or `$physgate`)
Executed inside `/tmp/physgate_r3_verify/install_test` (with `.agents/skills/physgate` and `.claude/skills/physgate` installed) using the computational prompt:
`"Write a 4-line Python function dry_theta(t_k, p_hpa) for dry potential temperature and show its return value at (300.0, 850.0). Do not edit files."`

All three hosts answered the atmospheric physics coding task directly (`RC=0`) without loading `SKILL.md` or entering `GATE 1`:

- **Codex CLI** (`codex exec -s read-only --skip-git-repo-check -C /tmp/physgate_r3_verify/install_test -m claude-opus-5-5-low -c model_reasoning_effort="low" "$NEG_PROMPT"`, unedited lines 38–50):
````text
codex
```python
def dry_theta(t_k, p_hpa):
    p0_hpa = 1000.0
    kappa = 287.05 / 1004.0  # R_d / c_p
    return t_k * (p0_hpa / p_hpa) ** kappa
```

When I ran it, `dry_theta(300.0, 850.0)` returned `314.26848633344196`, so θ is about 314.27 K.

This uses Poisson's equation, θ = T·(1000/p)^(R_d/c_p), with R_d = 287.05 J/(kg·K) and c_p = 1004 J/(kg·K). If you use κ = 0.286 instead, the result changes slightly. The run printed some `xcrun` warnings because the sandbox blocks writes, but they didn't change the result. No files were changed.
tokens used
20,590
````

- **Claude Code CLI** (`echo "$NEG_PROMPT" | claude -p --permission-mode plan --tools "Skill,Read"`, unedited lines 1–14):
````text
## The function (4 lines)

```python
def dry_theta(t_k, p_hpa):
    """Dry (adiabatic) potential temperature [K]; t_k in K, p_hpa in hPa."""
    p0_hpa, kappa = 1000.0, 0.2857  # Rd/cp for dry air
    return t_k * (p0_hpa / p_hpa) ** kappa
```

## Return value at `(300.0, 850.0)`

```
314.257946            # ≈ 314.257946 K  (analytic value 314.2579460196)
```
````

- **OpenCode CLI** (`opencode run --agent plan -m "minimax-cn-coding-plan/MiniMax-M3.1-Flash" "$NEG_PROMPT"`, unedited lines 2–12):
```text
> plan · MiniMax-M3.1-Flash
$ python3 -c '
def dry_theta(t_k, p_hpa):
    """Dry potential temperature (K) from T (K) and p (hPa)."""
    rd, cp, p0 = 287.05, 1005.0, 1000.0
    return t_k * (p0 / p_hpa) ** (rd / cp)

print(dry_theta(300.0, 850.0))
print(repr(dry_theta(300.0, 850.0)))
'
314.2539567713965
```

---

## 4. Stage-5 Read-Only Reviewer Capture Verification (`-o` and `--output-format json`)

1. **Codex `-s read-only -o raw_reviewer_A.md`** (`RC=0`, `raw_reviewer_A.md` = `9` bytes):
   ```text
   REVIEW_OK
   ```
2. **Claude `--permission-mode plan --tools "Read,Grep,Glob" --output-format json > raw_reviewer_C.json` + `.result` extraction to `raw_reviewer_C.md`** (`RC=0`, `raw_reviewer_C.json` = `1538` bytes, `raw_reviewer_C.md` = `9` bytes):
   ```text
   REVIEW_OK
   ```
   *(Note corroborating `references/03-independent-review.md:36`: when a local wrapper routes requests through an external endpoint via environment settings, `modelUsage` in `raw_reviewer_C.json` still echoes the client-side key `claude-opus-5[1m]`; hence opaque proxies with unverified base lineage must be treated as `unknown`.)*

---

## 5. Multi-Environment Physics Residuals & Figure Hashes

### 5.1 Cross-Environment Floating-Point Residuals (NumPy 2.5.3 vs. NumPy 1.26.4)
*(Note: `PC03_min` / `PC03_max` below are evaluated on the 80-point `generate_figures.py` pressure grid from `p_LCL` to `200 hPa`; on the 50-point `test_physics_constraints.py` grid they are `-0.025146 K` and `+0.009136 K`.)*
```text
PY=3.13.9 NP=2.5.3 SP=1.18.1 | PC02A_maxdT=0.002785K CAPE=0.400302 | PC02B_maxdT=0.023865K CAPE=1.170276 CIN=0.000000 | PC03_min=-0.025171K max=+0.009146K maxabs=0.025171K
PY=3.11.14 NP=1.26.4 SP=1.17.1 | PC02A_maxdT=0.002785K CAPE=0.400302 | PC02B_maxdT=0.023865K CAPE=1.170276 CIN=0.000000 | PC03_min=-0.025171K max=+0.009146K maxabs=0.025171K
```

### 5.2 `generate_figures.py` Metrics & Deterministic SHA-256 Hashes (`matplotlib 3.11.2`, macOS arm64)
*(Note: PNG byte hashes depend on the Matplotlib/FreeType font stack; the SHA-256 hashes below were verified reproducible across repeated runs under `Python 3.13.9` + `matplotlib 3.11.2` on macOS Sequoia arm64.)*
```text
Live checks: 5/5 PASS | Metrics: {'cape_tv': 3017.5434118157195, 'cin_tv': -67.01662038937437, 'cin_dry': -154.77107125212356, 'cape_dry': 2739.683168797567, 'cape_naive_coarse': 3210.1353373015077, 'cape_cap_multi': 2854.212541860333, 'cape_cap_single': 188.526877842941}
59363df522db83753b251312039fc8adf6d69052de98dece4bbd504c0cb3c255  assets/cape_virtual_temp_demo.png
75176b8a2f4bc0399e59e322826eeabfb9e44d0ce0e7286f13c5b8614d3012e0  assets/physgate_verification_summary.png
```
