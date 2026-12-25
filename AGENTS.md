# 维护规则：`econ-theory` skill

本仓库是 [maxwell2732/pAI-Econ-claude](https://github.com/maxwell2732/pAI-Econ-claude) 的长期自用 fork，把原作者的流程整理成一个用 `npx skills` 装进单个论文文件夹的 Agent Skill。叫法以 `GLOSSARY.md` 为准，为什么这样发布见 `docs/adr/0001-npx-skill-with-claude-code-fields.md`。

## 目录约定

| 位置 | 放什么 | 会被安装 |
|---|---|---|
| `skills/econ-theory/` | Skill 本体，下面四行是它的内部结构 | 是 |
| `skills/econ-theory/SKILL.md`、`LICENSE` | 入口；许可证副本，与根目录的保持一致 | 是 |
| `skills/econ-theory/references/` | 运行时要读的说明：`prompts/`（阶段与闸门）、`model_library/`（模型库），以及从原入口和 `CLAUDE.md` 拆出来的七份说明 | 是 |
| `skills/econ-theory/assets/` | 要复制到研究工作区的模板：`templates/`；版本信息：`version.json` | 是 |
| `skills/econ-theory/scripts/` | 要执行的程序：`hooks/`、`lean_verification/` | 是 |
| `tools/` | 维护仓库用的脚本 | 否 |
| `tests/` | 自动检查；`tests/changes/` 是有意改动清单 | 否 |
| `AGENTS.md`、`docs/adr/`、`GLOSSARY.md` | 本 fork 的规则、决策和术语 | 否 |
| `CLAUDE.md` | 只有一行，引用本文件；原作者写在这里的规则已搬进 Skill 本体 | 否 |
| `Exploration/`、`examples/`、`legacy/`、`figures/`、`README*.md`、`CHANGELOG.md`、`THEORETICAL_ECON_MIGRATION_PLAN.md`、`docs/` 下的其余文件 | 原作者的示例和文档，保持原文 | 否 |

- `SKILL.md` 只能出现在 `skills/econ-theory/`。根目录一旦有 `SKILL.md`，npx 会把整个仓库装进去。
- 更新会清空并替换 Skill 本体，所以研究工作区、Lean 设置和缓存都要放在它之外。Lean 设置和缓存在 `~/.config/econ-theory/`；设了 `XDG_CONFIG_HOME` 时以它代替 `~/.config`。
- 原作者文档里的旧命令（`/mode`、`/theoretical-economics-claude-skill`）、旧路径和对根目录 `settings.json` 的说明，在本 fork 里都已失效，以 `skills/econ-theory/SKILL.md` 为准。

原位置与新位置：

| 原位置 | 新位置（在 `skills/econ-theory/` 下） |
|---|---|
| `SKILL.md` 的每一章 | 拆到 `SKILL.md` 和 `references/*.md`，逐段去向见 `tests/baseline.toml` 的 `[split."SKILL.md"]`；例外是建工作区的四个小步骤，移到 `references/workspace-layout.md`，登记在 `tests/changes/05-start.toml` |
| `CLAUDE.md` 的每一章 | `references/standing-rules.md`，见 `tests/baseline.toml` 的 `[split."CLAUDE.md"]` |
| `prompts/`、`model_library/` | `references/` 下的同名目录 |
| `templates/` | `assets/templates/` |
| `lean_verification/` | `scripts/lean_verification/` |
| `.claude/hooks/` | `scripts/hooks/` |
| `settings.json`、`.claude/commands/mode.md`、`.claude/commands/theoretical-economics-claude-skill.md` | 已删除，git 历史可找回 |

## 只搬不改写

原作者的文字逐字保留，这样合并他的新版本时大部分改动能自动归位。允许的改动只有三种：

1. 路径和命令名，由 `tools/rewrite_paths.py` 统一替换。
2. 入口的章节顺序。
3. 维护者确认过的修正和新增文字。首轮整理的依据是维护者本地的规格 `.scratch/econ-theory-skill/spec.md`（不提交）。

第 2 种记在 `tests/baseline.toml` 的 `[split]` 对照表里：原文切成段，每段写明搬去哪个文件，段内顺序不变，段与段之间的分隔线 `---` 不搬。第 3 种逐处登记到有意改动清单。想润色原文，或发现范围之外的错误时，先告诉维护者，由维护者决定改不改。

## 入口的长度

对话压缩后，Claude Code 只重新载入一个 skill 开头约 5,000 tokens，所以 `SKILL.md` 分两段，以 `## Welcome Message` 为界：前段放整个流程都要用的规则，后段放只在启动时用的内容。

- 上限：全文 500 行、20,000 字符，前段 14,000 字符，都含 frontmatter。放不下时，把细节放进 `references/`，入口留一句指路。
- “不可降级的结论”和“两个硬性停止”只写在入口前段；凡是写“失败两次可带说明继续”的地方，都要同时写它的例外。
- 引用别的章节，写成 `` `references/gate-rules.md → 章节标题` ``，自动检查会确认章节存在。

## 路径写法

`python3 tools/rewrite_paths.py` 把新合并进来的旧路径改成下面的写法，可以重复运行；加 `--check` 只检查不改。

| 类别 | 原文 | 写法 |
|---|---|---|
| Skill 自带的文件，在文字里提到 | `prompts/00-intake.md` | 相对 skill 根目录：`references/prompts/00-intake.md` |
| Skill 自带的文件，在 Markdown 的 shell 代码块里，或紧跟在 `python`、`bash` 后面 | `python lean_verification/runner/lean_verify.py` | `python "<SKILL_ROOT>/scripts/lean_verification/runner/lean_verify.py"` |
| Skill 自带的文件，在 `scripts/hooks/` 的程序里实际读取或执行 | `$CLAUDE_PROJECT_DIR/lean_verification/lean_env.json` | 按脚本自己的位置推算：`$SKILL_ROOT/scripts/…`，变量在脚本开头定义；同目录的文件可以直接用 `$(dirname "$0")/…` |
| 研究工作区里的文件 | `Exploration/…`、`outputs/…`、`verification/…` | 不变 |
| 只在仓库里的文件 | `README`、`CLAUDE.md` | 不变 |

- 入口 frontmatter 的 hook 命令从 `$CLAUDE_PROJECT_DIR` 逐级向上找 `.claude/skills/econ-theory`，这样从论文的子文件夹启动也有效。
- 启动 Claude Code 的文件夹在 `SKILL.md` 里写 `${CLAUDE_PROJECT_DIR}`，参考资料的命令里写占位符 `<START_FOLDER>`，路径用单引号。
- `<SKILL_ROOT>` 是占位符，实际位置由 `SKILL.md` 给出。Claude Code 只在 `SKILL.md` 里替换 `${CLAUDE_SKILL_DIR}`，参考资料里写它不会生效。
- `theoretical-economics-claude-skill` 前面带 `/` 时是命令，换成 `/econ-theory`；不带时是流程名和论文署名，保留。

## 有意改动清单

放在 `tests/changes/`，每个任务一个文件，命名 `NN-<主题>.toml`，检查时按文件名顺序合并读取。路径和命令名的替换不用登记，其余与原文的差异都要登记，否则检查失败。

```toml
[[change]]                 # 改一处原文；before 在文件里必须恰好出现一次
file = "references/prompts/07-proof-sketch.md"   # 相对 skill 根目录
reason = "为什么改"
before = '''原文'''
after = '''新文'''          # 删除时写空字符串；新增时 before 写相邻的原文，after 写原文加新文

[[new_file]]               # 原仓库没有的文件
file = "scripts/hooks/example.py"
reason = "为什么加"

[[rewritten]]              # 整份重写，不再与原文逐行比较；只能用于 .sh 和 .py，且不能同时登记 change
file = "scripts/hooks/protect-files.sh"
reason = "为什么重写，靠什么测试保证行为"
```

比对的基线是 `tests/baseline.toml` 里记录的原作者提交。

## 版本信息

`skills/econ-theory/assets/version.json` 是唯一一份版本信息，新建研究工作区时会抄进状态文件。

- `skill_version`：本 fork 的版本号。Skill 本体有改动时，推送前加一。
- `skill_commit`：所依据的原作者提交。合并他的新版本时，与 `tests/baseline.toml` 的 `commit` 一起改；两处不一致，自动检查会失败。

## 自动检查

```bash
python3 -m unittest discover -s tests
```

- 只跑一个主题时加 `-p 'test_<主题>*.py'`。需要 Python 3.11 以上、Node 和 npm，首次运行要联网下载 `skills` 工具；不用安装其他依赖。
- 检查对象是装好的 skill：先把工作目录里未被 git 忽略的文件（含未提交的改动，不含 `.scratch/`）复制成一份干净来源，再用真实的 `npx skills add --project` 装进临时用户目录下的一个论文文件夹。
- 新主题新建 `tests/test_<主题>.py`，用 `installed_skill.get()` 取装好的目录，用 `skill_entry.run_hooks()` 按 Claude Code 的方式触发 hook。
- 安装前会确认所有安装目标都在临时目录内，安装后会确认真实用户目录里的 skill 和锁文件没有变化。
- 自动检查只核对续做说明的文字，不核对 Claude 实际怎么做。改了续做说明后，用维护者本地的测试台 `.scratch/econ-theory-skill/resume-live/`（不提交）在各停点复测：`python3 -B live.py <结果目录> <模型> <情况,…> [次数]`，情况的名字见 `workspaces.py`。它会启动真实的 Claude 会话，产生费用。

## 合并原作者的更新

步骤待补。
