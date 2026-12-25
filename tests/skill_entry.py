"""读取装好的 SKILL.md 的 frontmatter，并按 Claude Code 的方式运行其中登记的 hook。

只用标准库，所以只认本仓库实际使用的 YAML 写法；读不懂就报错，不猜。
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, NamedTuple, Tuple


class HookResult(NamedTuple):
    command: str
    exit_code: int
    stderr: str

    @property
    def blocked(self) -> bool:
        return self.exit_code == 2


def split(skill: Path) -> Tuple[str, str]:
    """返回 (frontmatter 原文, 正文)。"""
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise ValueError("SKILL.md 开头没有 frontmatter")
    return match.group(1), text[match.end():]


def fields(skill: Path) -> Dict[str, str]:
    """frontmatter 的顶层字段。嵌套内容原样保留为文本。"""
    result: Dict[str, str] = {}
    current = None
    for line in split(skill)[0].splitlines():
        top = re.match(r"([A-Za-z][\w-]*):\s*(.*)$", line)
        if top:
            current = top.group(1)
            if current in result:
                raise ValueError(f"字段重复：{current}")
            result[current] = top.group(2).strip().strip('"')
        elif current and (line.startswith(" ") or not line.strip()):
            result[current] += "\n" + line
        else:
            raise ValueError(f"读不懂的 frontmatter 行：{line!r}")
    return result


def hook_commands(skill: Path) -> Dict[str, List[str]]:
    """PreToolUse 的 {匹配规则: [命令, ...]}。"""
    lines = fields(skill)["hooks"].strip("\n").splitlines()
    if lines[0].strip() != "PreToolUse:":
        raise ValueError(f"只认 PreToolUse，实际是 {lines[0].strip()!r}")
    commands: Dict[str, List[str]] = {}
    matcher = None
    for line in lines[1:]:
        text = line.strip()
        if found := re.fullmatch(r'- matcher: "([^"]+)"', text):
            matcher = found.group(1)
            if matcher in commands:
                raise ValueError(f"匹配规则重复：{matcher}")
            commands[matcher] = []
        elif found := re.fullmatch(r"command: '([^']+)'", text):
            commands[matcher].append(found.group(1))
        elif not re.fullmatch(r"hooks:|- type: command|timeout: \d+", text):
            raise ValueError(f"读不懂的 hook 行：{text!r}")
    return commands


def commands_for(skill: Path, tool: str) -> List[str]:
    """一次工具调用会触发的全部 hook 命令。"""
    return [c for matcher, commands in hook_commands(skill).items() if re.fullmatch(matcher, tool) for c in commands]


def run_hooks(skill: Path, env: Dict[str, str], tool: str, tool_input: dict, cwd: Path,
              started_in: Path | None = None) -> List[HookResult]:
    """像 Claude Code 那样，把一次工具调用交给所有匹配的 hook。

    `started_in` 是启动 Claude Code 的文件夹，默认是装了这个 skill 的论文文件夹。
    """
    project = started_in or skill.parents[2]
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input, "cwd": str(cwd)}
    results = []
    for command in commands_for(skill, tool):
        done = subprocess.run(
            ["/bin/sh", "-c", command], input=json.dumps(payload), cwd=cwd,
            env={**env, "CLAUDE_PROJECT_DIR": str(project)}, capture_output=True, text=True, timeout=30,
        )
        results.append(HookResult(command, done.returncode, done.stderr))
    return results
