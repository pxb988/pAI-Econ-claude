# 用 npx 安装的 skill，不做 plugin，并保留两个非标准字段

这个 fork 以标准 Agent Skill 的形式发布，用 `npx skills add --project` 装进单个论文文件夹，不打包成 Claude Code plugin，因为维护者平时所有 skill 都用这个工具安装和更新。标准不含“只能手动启动”和“用程序拦截违规操作”，而流程会建文件夹、花大量用量，还要调用有次数限制的 Lean，所以仍在 `SKILL.md` 里使用 `disable-model-invocation` 和 `hooks` 两个 Claude Code 专用字段。

## Considered Options

- **打包成 plugin**：hook 能可靠定位自己的脚本，但安装方式与维护者的习惯不符。
- **全局安装**：装一次处处可用，更新也只要一次。但它会出现在所有无关项目里，更新还会让写到一半的论文中途换规则。首轮按它实现，2026-12-25 维护者改为项目级。
- **严格只用标准字段**：能通过官方参考校验器，但会失去手动启动限制和程序拦截。

## Consequences

- 官方参考校验器会报“多余字段”，这是预期结果；除这两个字段外不应再有其他报错。
- 截至 2026-12-25，Claude Code 文档没有给出在 skill 的 hook 里引用自身目录的写法。hook 命令改为从 `CLAUDE_PROJECT_DIR` 逐级向上找 `.claude/skills/econ-theory`：从论文文件夹或它的子文件夹启动都有效，从论文的上级文件夹启动则无效。
- 只保证项目级安装，每篇论文各装一份、各自更新。Lean 和 Mathlib 仍是全机共用一份。
- 只保证 Claude Code。其他工具能装、能读，但不会执行手动启动限制和 hook。
- 更新会整体替换 skill 目录，因此研究工作区和 Lean 环境设置都必须放在它之外。
- 写在 skill 里的 hook 只在当次对话有效，退出或恢复对话后会被移除，所以隔天续做必须重新输入 `/econ-theory --resume <工作区>`。它的作用是防止常见误操作，不是无法绕过的安全措施。
