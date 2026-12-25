#!/usr/bin/env python3
"""把原作者仓库里的路径和命令名，改成 skill 里的写法。可以重复运行。

    python3 tools/rewrite_paths.py            # 改写 skills/econ-theory/
    python3 tools/rewrite_paths.py --check    # 只列出需要改写的文件，有则退出码为 1

只改 skill 自带的文件。研究工作区里的文件（Exploration/、outputs/ 等）、只在仓库里的
文件（README、CLAUDE.md 等）和论文署名都不动。三类路径的说明见 AGENTS.md。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "econ-theory"

MOVED = {
    "prompts": "references/prompts",
    "model_library": "references/model_library",
    "templates": "assets/templates",
    "lean_verification": "scripts/lean_verification",
    ".claude/hooks": "scripts/hooks",
}

# 参考资料里的占位符，实际位置由 SKILL.md 给出。
SKILL_ROOT = "<SKILL_ROOT>"
# hook 脚本不经过 Claude 阅读，只能写死全局安装位置（见 docs/adr/0001）。
INSTALLED_ROOT = "$HOME/.claude/skills/econ-theory"

_OLD = "|".join(re.escape(name) for name in MOVED)
# 前面还有路径（如 <workspace>/templates/）说明属于别处；“── ” 是目录树条目，相对它的上级。
_STANDALONE = r"(?<![\w./\\>-])(?<!── )"
_REPO_ROOTED = re.compile(rf"(?:\$CLAUDE_PROJECT_DIR|<repo>)/({_OLD})/")
# 命令在研究者的文件夹里执行，必须写出根目录：Markdown 的 shell 代码块里全部算命令，
# 其他地方只认紧跟在解释器后面的路径。
_SHELL_BLOCK = re.compile(r"^```(?:bash|sh|shell|zsh)\n.*?^```", re.S | re.M)
_IN_BLOCK = re.compile(rf"([\"']?){_STANDALONE}({_OLD})/([^\s\"'`;,|&()]*)\1")
_EXECUTED = re.compile(rf"(?:(?<=python )|(?<=python3 )|(?<=bash ))({_OLD})/([\w./-]*\w)")
_MENTIONED = re.compile(rf"{_STANDALONE}({_OLD})/")
_COMMAND = re.compile(r"(?<![\w./\\>-])/(?:theoretical-economics-claude-skill|mode)(?![\w/-])")


def rewrite(text: str, path: Path) -> str:
    root = INSTALLED_ROOT if path.parent.name == "hooks" else SKILL_ROOT
    # 只在 Markdown 的命令里加引号；程序里的命令写在字符串中，加引号会截断字符串。
    quote = '"' if path.suffix == ".md" else ""
    text = _REPO_ROOTED.sub(lambda m: f"{root}/{MOVED[m[1]]}/", text)
    if path.suffix == ".md":
        text = _SHELL_BLOCK.sub(
            lambda block: _IN_BLOCK.sub(lambda m: f'"{root}/{MOVED[m[2]]}/{m[3]}"', block[0]), text)
    text = _EXECUTED.sub(lambda m: f"{quote}{root}/{MOVED[m[1]]}/{m[2]}{quote}", text)
    text = _MENTIONED.sub(lambda m: f"{MOVED[m[1]]}/", text)
    return _COMMAND.sub("/econ-theory", text)


def main() -> int:
    parser = argparse.ArgumentParser(description="把原仓库的路径和命令名改成 skill 里的写法。")
    parser.add_argument("folder", nargs="?", type=Path, default=SKILL, help="默认是 skills/econ-theory")
    parser.add_argument("--check", action="store_true", help="只检查，不改写")
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error(f"目录不存在：{args.folder}")

    changed = []
    for path in sorted(p for p in args.folder.rglob("*") if p.is_file()):
        try:
            before = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            continue
        after = rewrite(before, path)
        if after != before:
            changed.append(path.relative_to(args.folder))
            if not args.check:
                path.write_bytes(after.encode("utf-8"))
    for name in changed:
        print(name)
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
