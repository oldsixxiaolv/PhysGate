# 03 — 异构多智能体无污染盲审、独立书记员汇总与双闭环整改（Stage 5 – Stage 7）

本文档借鉴并强化 [ARIS (Auto-claude-code-research-in-sleep)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep) 的跨模型独立审查协议，定义 `PhysGate` 在 **Stage 5（异构多智能体盲审与汇总）**、**Stage 6（首轮 AI 整改与人类审阅）** 及 **Stage 7（人类补充物理条件终轮整改交付）** 的严格执行准则。

---

## 1. 审查席位铁律：主 AI 回避 + 三方两两异构 + 断连即报错

### 1.1 主 AI 完全回避审查
- **审查环节绝对不包含主 AI 自身**。主 AI 仅是被审查的执行方（Executor）与纯原始文件路径的机械投递员，无权担任审稿人、无权对自身代码打分、无权在盲审看板中插嘴辩解。

### 1.2 模型家族两两异构核验（含微调、蒸馏与代理别名溯源）
联合审查必须调用 **至少 2 个外部审查智能体**（若用户在项目配置中指定了 $K \ge 2$ 个审查席位，则**全部 $K$ 个席位均为必选席位**），且必须按**实际运行的底层基座模型家族（Foundation Model Family）**满足两两异构：

- **标准模型家族划分（9 大常见家族示例，具体模型 ID 须以宿主实测 `models` 清单为准）**：
  - `anthropic`（如 Claude Opus 5.5 / Claude Sonnet 5 系列）
  - `google`（如 Gemini 4 Carbon 系列）
  - `minimax`（如 MiniMax M3 系列）
  - `openai`（如 GPT-6 Astra / GPT-OSS 系列）
  - `deepseek`（如 DeepSeek V4.1 系列）
  - `xai`（如 Grok 系列）
  - `qwen`（通义千问系列）、`moonshot`（Kimi 系列）、`zhipu`（GLM 系列）等。
- **硬性不等式（必须同时成立）**：
  1. $\text{Family}(\text{Reviewer}_i) \neq \text{Family}(\text{Main AI})\ \ (\forall i)$（任何审查模型均不得与主 AI 同属一家族）；
  2. $\text{Family}(\text{Reviewer}_i) \neq \text{Family}(\text{Reviewer}_j)\ \ (\forall i \neq j)$（各审查模型彼此之间也不得同属一家族）。
- **微调、蒸馏与网关别名溯源规则（防伪装异构）**：
  1. **调用外壳 ≠ 模型家族**：`OpenCode`、`Codex`、`Claude Code` 或第三方 API 路由仅是调用传输外壳（Transport），严禁凭工具名称推断家族！例如 `Claude Code` 若通过环境变量路由至 `MiniMax M3`，其真实家族为 `minimax` 而非 `anthropic`；`Codex` 若通过网关路由至 `Gemini 4 Carbon`，其真实家族为 `google` 而非 `openai`。
  2. **微调与蒸馏模型按基座血统归类**：基于某一开源基座（如 Qwen、Llama、DeepSeek）微调或蒸馏的衍生模型，一律归入其**原始基座模型家族**；若基座血统不明（`unknown`），视为无法证实异构性，不得放行。

### 1.3 显式只读调用、预检取证与断连熔断红线（Fail-Closed, Zero Roleplay）
发起正式盲审前，必须对**每一个配置的外部审查席位**执行连通性与真实模型身份预检（单次审查建议超时上限 `300s`～`600s`），且**所有审查命令必须显式启用只读模式/只读工具集**，严禁赋予审查智能体文件写入权限：
- **常见显式只读非交互调用模板**（将 `<model_id>` 与 `<provider>/<model>` 替换为目标宿主实测可用 ID）：
  - **Gemini CLI**（只读规划模式）：`gemini -p "$(cat .physgate_reviews/review_prompt.txt)" -m "<model_id>" > ".physgate_reviews/raw_reviewer_A.md"`
  - **Codex CLI**（显式 `-s read-only` 沙箱）：`codex exec -s read-only -C "<project_root>" -m "<model_id>" -o ".physgate_reviews/raw_reviewer_B.md" - < ".physgate_reviews/review_prompt.txt"`（从会话头日志核实 `model:` 与 `provider:` 回显）
  - **OpenCode CLI**（显式 `--agent plan` 只读规划 Agent，支持接入 MiniMax / DeepSeek 等多家族模型）：先运行 `opencode models` 核实可用列表，再运行 `opencode run --agent plan -m "<provider>/<model>" "$(cat .physgate_reviews/review_prompt.txt)" > ".physgate_reviews/raw_reviewer_B.md"`
  - **Claude Code CLI**（`--permission-mode plan` + 只读工具，同时导出 `.json` 元数据与 `.md` 纯文本供书记员统一核对）：`cat ".physgate_reviews/review_prompt.txt" | claude -p --permission-mode plan --tools "Read,Grep,Glob" --output-format json > ".physgate_reviews/raw_reviewer_C.json"`，并用 `python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); open(sys.argv[2],"w").write(d["result"])' .physgate_reviews/raw_reviewer_C.json .physgate_reviews/raw_reviewer_C.md` 提取正文（确保每个席位均有对应的 `raw_reviewer_<seat>.md`！）
- **预检证据落盘与网关诚实性边界**：必须将各席位实测返回的模型身份回显（如会话头 `model:`/`provider:` 或 `raw_reviewer_*.json` 中的 `modelUsage`）如实填入 `REVIEW_BOARD.md` 第 1 节核验证据列，严禁预填 `PASS`。注意：客户端回显仅代表路由/网关声称的模型标识；若使用不透明第三方中转网关且无法确认其真实底层基座血统，一律视为血统不明（`unknown`）并按第 28 行规则熔断中止！
- **熔断红线**：只要**任一必选外部审查席位**出现未安装、未连接、鉴权失败、超时、空输出、返回错误，或无法凑齐 $\ge 2$ 个与主 AI 及彼此两两不同家族的模型——**必须立即中断流程，向用户如实报告失败命令、退出码与原始报错信息**。
- **绝对禁令**：在任何情况下，**严禁主 AI 自行模拟、分饰多角、代写审稿意见，也严禁派生同家族本地子 Agent 冒充外部异构审查智能体**！

---

## 2. 无过滤原始文件路径投喂协议（Zero-Contamination Protocol）

主 AI 在向外部审查智能体发送材料时，**严禁改写、裁剪、整合或覆盖任何原始文件**。注意：若用户的原始参考文献位于 `<project_root>` 之外的目录，调用外部审查 CLI 时须确认其只读沙箱可读该路径（或将原始文献原封不动软链/原样复制备份到项目 `refs/` 下并在清单中注明原路径），确保审查智能体能直接读取原文件而非盲猜。

### 必传纯原始文件绝对路径清单（四大类缺一不可）
1. **原始参考文献与输入数据路径**：用户提供的全部论文 PDF / Markdown / 说明文档及输入数据文件路径；
2. **原始逐字问答记录路径**：`<project_root>/QA_RAW.md`；
3. **最终任务契约与切片计划路径**：`<project_root>/SPEC.md`、`<project_root>/TICKETS.md`；
4. **实现与测试原始产物路径**：全部实现源代码路径、**自动化物理约束测试脚本路径**、首版结果文件及 Stage 4 物理测试实测日志路径。

### 严禁夹带的污染内容
- ❌ 主 AI 对任务背景、文献公式或代码逻辑的**自行总结或转述**；
- ❌ 主 AI 对实验结果的**解释、定性结论或自夸**；
- ❌ **引导性提问**（如“这个近似是否合理？”）；
- ❌ 其他审查智能体的意见（初审阶段严格盲审隔离）。

### 标准无污染投喂 Prompt 模板（主 AI 机械套用，仅替换路径）

```text
请你作为一名严谨、挑剔的独立科学计算与物理审稿人，对以下科研小任务进行独立盲审。
请直接读取下方列出的全部原始文件，不要依赖任何二手转述，自行从源头交叉核验。

【原始文件绝对路径清单】
1. 原始参考文献与输入数据：
   - <路径列表>
2. 人类与执行方全部原始逐字问答记录：
   - <project_root>/QA_RAW.md
3. 最终任务契约与切片文件：
   - <project_root>/SPEC.md
   - <project_root>/TICKETS.md
4. 实现代码、物理约束测试脚本与运行产物：
   - 实现代码：<代码文件路径列表>
   - 物理约束测试脚本：<测试脚本路径列表>
   - 第一版结果与测试日志：<结果与日志路径列表>

【强制核查维度】
1. 意图与文献保真度：对比原始文献、`QA_RAW.md` 与 `SPEC.md`，检查实现代码是否忠实落实了人类拍板的全部假设、公式、单位转换、坐标约定与边界处理，有无曲解或遗漏。
2. 科学计算与数值正确性：逐行核查物理公式离散、积分/微分格式、插值逻辑、数组索引、常数取值及极端/缺测边界工况是否存在科学或程序缺陷。
3. 物理约束测试脚本专项审计（防“放水测试”核查）：重点审查测试脚本本身是否忠实且完备地检验了 `SPEC.md` 中的每一条 `PC-XX` 物理约束——严查是否存在过宽容差阈值、恒真断言、空洞通过、用被测代码自身输出当真值（自证循环）、图表硬编码“PASS”字面量、跳过关键边界工况或漏测某条物理判据等“放水测试”行为。

请输出你的完整独立初审报告，明确列出：
- 核查发现的具体缺陷（按 `[致命 Fatal / 严重 Major / 轻微 Minor]` 分级，必须指明具体文件、行号与物理/数学依据）；
- 针对物理约束测试脚本是否存在“放水”或漏检的明确审计结论；
- 具体可验证的整改要求。
注意：本次审查为只读审计，请勿修改任何项目文件。
```

---

## 3. 原始返回强制归档与 `REVIEW_BOARD.md` 并行盲审协议

1. **初始化审查看板**：读取 [`../templates/REVIEW_BOARD.template.md`](../templates/REVIEW_BOARD.template.md)，在项目根目录创建 `REVIEW_BOARD.md`，填入主 AI 与各外部审查方的通道、真实底层模型家族及**预检实测回显证据**。
2. **并行独立初审与强制原始文件归档**：并行启动各外部审查智能体，**必须将每位审查方的原始未加工输出先落盘保存至 `.physgate_reviews/raw_reviewer_<seat>.md`**，随后将其完整全文**一字不差地原样写入 `REVIEW_BOARD.md` 第 3 节对应席位区块**（若配置了第 3、第 4 个审查席位，按相同结构依次扩展 `3.3`、`3.4` 节）。
3. **零干预禁令**：严禁主 AI 在 `REVIEW_BOARD.md` 中插嘴回复、反驳、添加批注、删节批评或润色措辞。

---

## 4. 独立“书记员（Clerk）”子 Agent 逐条原话汇总协议

当全部外部审查方的初审报告落盘后，主 AI **不得自行总结审稿意见**，必须派发一个拥有**全新独立上下文窗口的“书记员（Clerk）”子 Agent**（若当前宿主环境不支持派生独立子 Agent，必须触发熔断或通过独立非交互只读 CLI 进程执行该纯归类任务，严禁由持有主执行上下文的主 AI 自审自编）：

- **不参与审查**：书记员不新增个人技术评审意见，不做价值评判。
- **双重源文件交叉校验（防篡改漏项）**：书记员必须**同时读取 `.physgate_reviews/raw_reviewer_*.md`（及同目录 `.json` 元数据，如有）、`REVIEW_BOARD.md` 与 `SPEC.md`**，逐席位核对行数与字节数，确认 `REVIEW_BOARD.md` 第 3 节与各 `raw_reviewer_<seat>.md` 内容完全一致、无任何条目被主 AI 截断遗漏，并在 `REVIEW_BOARD.md` 第 4 节核验回执槽位如实填入各席位行数/字节核对结果。
- **原话摘录式客观归类（严禁概括稀释）**：将所有审查意见归类写入 `REVIEW_BOARD.md` 第 4 节《联合整改意见》（或独立 `JOINT_ACTION_ITEMS.md`），每一条缺陷必须**保留原审稿人的定级、精确 `文件:行号` 与完整批评原话直接引用**：
  1. **物理约束测试脚本审计必改项**（逐条原话引用各审稿人指出的放水/空洞断言/容差/漏检问题）；
  2. **科研实现代码与物理逻辑必改项**（按 `Fatal / Major / Minor` 归类，即使仅单一审稿人提出的意见也必须 100% 完整保留，严禁丢弃少数派意见）；
  3. **审查方分歧意见原话并列区（Verbatim Side-by-Side）**：不同审稿人判断不一致或建议互斥处，必须将各方原话完整并列呈现，严禁书记员自行折中抹平！

---

## 5. Stage 6：首轮整改、无例外增量盲审复核、实测重跑与人类审阅（`🛑 GATE 4`）

1. **先修测试，再修实现，严禁放宽容差**：
   - 若《联合整改意见》指出物理约束测试存在放水或漏检，**先收紧/补强测试脚本**（确认能捕获缺陷），再修复实现代码；
   - **反放水铁律**：未经人类明确批准，主 AI **严禁在 Stage 6 私自调大 `SPEC.md` 容差阈值、删减测试断言或注释失败用例**！
2. **变更强制增量盲审复核（Mandatory Delta Blind Check）**：
   - 只要 Stage 6 对**任何业务求解代码、`PC-XX` 测试脚本或 `SPEC.md` 条目**作出了修改，主 AI **必须**将修改后的原始文件路径清单（及 `git diff` 范围，严禁附带主 AI 自夸说明）再次发送给原外部异构审查席位做只读增量复核，并将返回原文追加至 `REVIEW_BOARD.md` 第 5 节（严禁由主 AI 自行判定“改动很小无需复核”！）。
3. **强制重跑全部物理约束测试并贴出实测输出**：重新生成结果与图表，**完整运行全套自动化物理约束测试脚本**（保存日志 `results/physics_test_stage6.log`），在向用户汇报时**直接贴出测试命令、各项 `PC-XX` 实测数值与完整通过日志**。
4. **呈交人类综合审阅（`🛑 GATE 4`）**：展示逐项修复对照、增量盲审回执、审查分歧原话（如有）、实测测试日志及最新研究结果，请用户审阅并**补充此前未讲清或漏掉的物理条件**，**立即停下等待用户回复**。

---

## 6. Stage 7：人类补充物理条件后的终轮整改、增量复核与实测闭环交付

1. **实时逐字追加 `QA_RAW.md` + 同步更新 `SPEC.md` 与测试套件**：
   - 将用户在 Stage 6/7 提出的所有补充意见及澄清问答**当回合实时逐字原样追加至 `QA_RAW.md` 末尾（`## Stage 6–7 Verbatim Amendments`）**；
   - 在 `SPEC.md` 第 6 节登记新增/修订的物理约束（如 `PC-NEW-01`），并将其编写为新的非自证自动化测试函数（严禁放宽原有 `PC-XX` 阈值）。
2. **终轮代码整改与强制增量盲审复核**：完成代码与结果更新后，凡涉及任何代码、`PC-XX` / `PC-NEW-XX` 测试脚本或 `SPEC.md` 变更，**必须再次调用原外部异构审查席位做只读增量复核**（追加至 `REVIEW_BOARD.md` 第 5 节），确保人类新补充的测试与代码同样经过异构防放水审计。
3. **终轮强制实测闭环（严禁口头交差）**：**无论改动多微小，整改后必须再次实际运行全套物理约束自动化测试脚本**（含原有全部 `PC-XX` + 新增 `PC-NEW-XX`），保存终验日志（`results/physics_test_final.log`），并在最终回复中**完整贴出实测通过输出与数据**，直至用户明确满意收官。
