# 用 npx 安装的 skill，不做 plugin，并保留两个非标准字段

这个 fork 以标准 Agent Skill 的形式发布，用 `npx skills add` 全局安装，不打包成 Claude Code plugin，因为维护者平时所有 skill 都用这个工具安装和更新。标准不含“只能手动启动”和“用程序拦截违规操作”，而流程会建文件夹、花大量用量，还要调用有次数限制的 Lean，所以仍在 `SKILL.md` 里使用 `disable-model-invocation` 和 `hooks` 两个 Claude Code 专用字段。

## Considered Options

- **打包成 plugin**：hook 能可靠定位自己的脚本，但安装方式与维护者的习惯不符。
- **严格只用标准字段**：能通过官方参考校验器，但会失去手动启动限制和程序拦截。

## Consequences

- 官方参考校验器会报“多余字段”，这是预期结果；除这两个字段外不应再有其他报错。
- 截至 2026-12-25，Claude Code 文档没有给出在 skill 的 hook 里引用自身目录的写法，脚本路径只能写成全局安装的固定位置，因此只支持全局安装。
- 只保证 Claude Code。其他工具能装、能读，但不会执行手动启动限制和 hook。
- 更新会整体替换 skill 目录，因此研究工作区和 Lean 环境设置都必须放在它之外。
- 写在 skill 里的 hook 只在当次对话有效，退出或恢复对话后会被移除，所以隔天续做必须重新输入 `/econ-theory --resume <工作区>`。它的作用是防止常见误操作，不是无法绕过的安全措施。
