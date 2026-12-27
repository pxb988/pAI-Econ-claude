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
| `Exploration/`、`examples/`、`legacy/`、`figures/`、`README*.md`、`CHANGELOG.md`、`THEORETICAL_ECON_MIGRATION_PLAN.md`、`docs/` 下的其余文件 | 原作者的示例和文档，保持原文，两份 README 只在最上方多一段本 fork 的说明 | 否 |

- `SKILL.md` 只能出现在 `skills/econ-theory/`。根目录一旦有 `SKILL.md`，npx 会把整个仓库装进去。
- 更新会清空并替换 Skill 本体，所以研究工作区、Lean 设置和缓存都要放在它之外。Lean 设置和缓存在 `~/.config/econ-theory/`；设了 `XDG_CONFIG_HOME` 时以它代替 `~/.config`。
- 原作者文档里的旧命令（`/mode`、`/theoretical-economics-claude-skill`）、旧路径和对根目录 `settings.json` 的说明，在本 fork 里都已失效，以 `skills/econ-theory/SKILL.md` 为准。

原位置与新位置：

| 原位置 | 新位置（在 `skills/econ-theory/` 下） |
|---|---|
| `SKILL.md` 的每一章 | 拆到 `SKILL.md` 和 `references/*.md`，逐段去向见 `tests/baseline.toml` 的 `[split."SKILL.md"]`；例外是建工作区的四个小步骤，移到 `references/workspace-layout.md`，登记在 `tests/changes/05-start.toml` |
| `CLAUDE.md` 的每一章 | `references/standing-rules.md`，见 `tests/baseline.toml` 的 `[split."CLAUDE.md"]`；要点另写在 `SKILL.md → Standing Rules: Citations and Claim Status`，自动检查不会拿它和原文比 |
| `prompts/`、`model_library/` | `references/` 下的同名目录 |
| `templates/` | `assets/templates/` |
| `lean_verification/` | `scripts/lean_verification/` |
| `.claude/hooks/` | `scripts/hooks/`，下面两个脚本是整份重写 |
| `.claude/hooks/guard-lean.sh` | 判断和提示在 `scripts/hooks/guard_lean.py`，同名 `.sh` 只负责调用它 |
| `.claude/hooks/protect-files.sh` | 判断和提示在 `scripts/hooks/protect_files.py`，同名 `.sh` 只负责调用它 |
| `settings.json` | 已删除。hook 的登记移到 `SKILL.md` 的 frontmatter；代理和自动放行的权限是作者本机的设置，不搬 |
| `.claude/commands/mode.md` | 已删除。模式的判断在 `SKILL.md → Mode Routing`，写法在 `SKILL.md → How to Invoke` |
| `.claude/commands/theoretical-economics-claude-skill.md` | 已删除。由 `/econ-theory` 代替 |

已删除的文件都能从 git 历史找回。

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
- 除 `test_upstream.py` 查仓库本身外，检查对象是装好的 skill：先把工作目录里未被 git 忽略的文件（含未提交的改动，不含 `.scratch/`）复制成一份干净来源，再用真实的 `npx skills add --project` 装进临时用户目录下的一个论文文件夹。
- 新主题新建 `tests/test_<主题>.py`，用 `installed_skill.get()` 取装好的目录，用 `skill_entry.run_hooks()` 按 Claude Code 的方式触发 hook。
- 安装前会确认所有安装目标都在临时目录内，安装后会确认真实用户目录里的 skill 和锁文件没有变化。
- 自动检查只核对续做说明的文字，不核对 Claude 实际怎么做。改了续做说明后，用维护者本地的测试台 `.scratch/econ-theory-skill/resume-live/`（不提交）在各停点复测：`python3 -B live.py <结果目录> <模型> <情况,…> [次数]`，情况的名字见 `workspaces.py` 和 `gaps.py`。它会启动真实的 Claude 会话，产生费用。

## 合并原作者的更新

远程名：`origin` 是本 fork（`pxb988/pAI-Econ-claude`），`upstream` 是原作者（`maxwell2732/pAI-Econ-claude`）。维护者说“合并原作者的更新”时，从第 1 步做到第 6 步。

合并前、提交前、推送前各停一次，等维护者同意；每次同意只管那一步。

### 1. 看他改了什么

先确认：当前在 `main`，除 `.scratch/` 外没有未提交的改动，`git remote -v` 与上面的远程名一致，自动检查全部通过。然后：

```bash
git fetch upstream
OLD=$(git merge-base HEAD upstream/main)
grep -q "^commit = \"$OLD\"" tests/baseline.toml && echo "可以合并"
git log --oneline "$OLD..upstream/main"
git diff --name-status "$OLD" upstream/main
```

- 没有新提交：告诉维护者，到此为止。
- 没有出现“可以合并”：基线和 git 历史对不上，可能是原作者改写过历史。停下来告诉维护者。

逐个读完改动，按上面的目录约定和对照表给每个文件归类，再用日常说法告诉维护者：

- 研究流程有什么变化：阶段、闸门标准、模型库、论文格式；
- 哪些和本 fork 的有意改动（`tests/changes/`）冲突，建议怎么取舍；
- 有没有新的程序、hook 或权限，它们会做什么；
- 处理完要从旧位置删掉哪些文件；
- 建议合并还是暂缓。

每个改动的文件都归了类，才算做完这一步。**问维护者是否合并。**

### 2. 合并，停在提交之前

```bash
git -c merge.directoryRenames=true merge --no-commit --no-ff upstream/main
git status --short
git ls-files SKILL.md settings.json .claude prompts model_library templates lean_verification
```

已搬走的目录里，原作者的修改和新增多数会自动落到新位置，新建子目录和 `.claude/hooks/` 里的常常不会。最后一条命令列出还留在旧位置的文件：该搬的用 `git mv` 挪过去，第 3 步做完时应当什么都不列。

`git merge --abort` 能退回合并前，但会丢掉合并后做的全部处理，用之前先问维护者。

### 3. 处理冲突和手工移植

原作者单个文件的改动用 `git diff "$OLD" upstream/main -- <原位置>` 看。命令行的变量不会留到下一条命令，每次都要用第 1 步的写法重新设 `OLD`；提交合并之前，它一直指向旧版本。

| 情况 | 怎么处理 |
|---|---|
| 新位置的文件里有冲突标记 | 取原作者的新文字，再把 `tests/changes/` 里登记的改动套上去；路径不用手改，留给第 4 步 |
| `SKILL.md`：每次改动都会冲突，他的新版会留在根目录 | 逐处看他的改动，在 `[split."SKILL.md"]` 里查到所在的那段搬去了哪个文件，改在那里；他新增或改名的章节，同时登记进 `[split]`。全部移完再 `git rm SKILL.md`。入口几乎没有空余字符：新增的细节放进 `references/`；仍放不下，就压缩本 fork 自己加的文字，不动原作者的 |
| `CLAUDE.md` | 保留只有 `@AGENTS.md` 的一行，改动移到 `references/standing-rules.md`；再看入口前段的要点要不要跟着改 |
| README | 保留本 fork 最上方那段，下面全部用他的新文字 |
| `LICENSE` | 根目录的会自动更新，把它复制到 `skills/econ-theory/LICENSE` |
| `.gitignore` | 他新增的行都要留下 |
| 两个保护脚本 | 他的改动移植到 `guard_lean.py` 或 `protect_files.py`，先在 `tests/test_guard_*.py`、`tests/test_protect_files.py` 里补测试，再删掉他的原脚本 |
| `.claude/hooks/` 里多了新脚本 | 移到 `scripts/hooks/`，不用登记到 `tests/changes/`；文件名补进对照表，在入口的 frontmatter 里接上。维护者不想要的，文件照样移过去，但不接上 |
| 已删除的文件又出现，或 `.claude/` 的其他地方多了新文件 | 有用的内容按对照表移过去，登记到 `tests/changes/`，再删掉；多出来的文件名补进对照表，不在 `.claude/` 里的还要登记进 `[hand_ported]`。删除用 `git rm`，逐个写出文件名；他新增的文件要加 `-f`，否则会报错 |
| 他新增了模型、阶段或闸门 | 模型归 `references/model_library/`，不用登记。阶段和闸门归 `references/prompts/`，并写进入口的阶段总表和资料索引、`stage-execution.md` 或 `gate-rules.md`，以及 `tests/test_entry.py` 的阶段名单 |
| 他新增了别的文件或目录 | 运行时要用的，归入 `references/`、`assets/` 或 `scripts/`，登记到 `[moves]`；是目录的话，`tools/rewrite_paths.py` 的 `MOVED` 也要加。其余留在原位置，补进目录约定，并加进 `tests/test_upstream.py` 的 `AUTHORS_OWN` |
| 根目录或别处新增了 `SKILL.md` | 内容按 `SKILL.md` 那一行处理，然后删掉，并像上面已删除的文件那样登记；仓库里只能有一个 |
| 他删除或改名了文件 | 跟着做，再用 `grep` 找出还在引用旧名字的地方 |

`git status` 里没有未解决的冲突，旧位置没有残留，第 1 步列出的每个文件都有了着落，才算做完这一步。

### 4. 更新路径、基线和版本

1. 运行 `python3 tools/rewrite_paths.py`。
2. `tests/baseline.toml`：`commit` 换成 `git rev-parse upstream/main` 的结果。`[hand_ported]` 里有变化的，移植完再换成 `git rev-parse upstream/main:<路径>` 的结果；他已删掉的，去掉那一行。
3. 按“版本信息”一节改 `assets/version.json`。

### 5. 检查

```bash
python3 tools/rewrite_paths.py --check
python3 -m unittest discover -s tests
```

- 提示“登记的原文出现 0 次”：原作者改了那处文字，去看他的新文字。本 fork 的改动仍然需要，就更新 `before` 和 `after`；他已经自己改好，就删掉这条登记，并采用他的写法。同一处可能登记了几次，后一条的 `before` 是前一条改完的样子。
- 提示“有未登记的差异”：先查是不是移植时漏了或改错了；确实要保留的差异，经维护者同意后才登记。
- 检查查不出的，对着第 1 步的清单再人工看一遍：移植后的保护脚本、入口前段的要点、`.gitignore`，以及他新增的章节是否真的会被流程读到。
- 他改了阶段、检查点、收尾或状态字段时，核对本 fork 自己写的续做说明还对不对：`SKILL.md → Where to Continue`、`references/state-fields.md → Older Workspaces`、`references/completion.md` 开头的 “Resuming here” 和末尾的 “Changes after the Paper Is Finished”。这几段一有改动，就告诉维护者需要用真实会话复测，会产生费用。

两条命令都通过，而且是在最后一次改动之后跑的，才算做完这一步。

### 6. 提交和推送

向维护者报告：合进了什么、手工移植了什么、放弃了什么、检查结果、没有验证的部分。

**问维护者是否提交。** 同意后按路径暂存本次涉及的文件，用 `chore(upstream): 合并原作者 <提交号前 7 位> 的更新` 提交，确认 `git log -1 --format=%p` 有两个上级提交。

**问维护者是否推送。** 同意后 `git push origin main`。已经装好的论文不受影响，要到各自的文件夹里运行更新命令才会换成新版本。
