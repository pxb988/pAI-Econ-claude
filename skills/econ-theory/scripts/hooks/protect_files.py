"""判断一次工具调用会不会误改原始想法或已记录的证据。由 protect-files.sh 调用。

标准输入是 Claude Code 的 hook JSON。要拦截时，把给 Claude 的提示写到标准输出；放行时不输出。
退出码没有含义：`python3` 找不到脚本时自己就会退出 2，恰好是拦截信号，所以 protect-files.sh 只看输出。

判断规则：
- 原始想法 `initial_context/hypothesis.md`：可以新建；已有的不能改、覆盖、删除或移走。
- 证据 `verification/{derivations,counterexamples,numerical}/`：可以新建和追加；原有的每一行都要留着。
"""

import json
import os
import signal
import sys

import shell_commands

TIME_LIMIT = 2  # 秒。超时由系统信号直接结束进程，没有输出，也就是放行
IDEA, EVIDENCE = "idea", "evidence"
EVIDENCE_FOLDERS = {"derivations", "counterexamples", "numerical"}

IDEA_ADVICE = """This is the researcher's original idea. It is written once and then left alone:
no edits, additions, overwrites, deletions or moves.

If the research input needs to change, record the change in logs/stage-log.md and
in the relevant stage output. The verbatim user input stays as it is."""

EVIDENCE_ADVICE = """Verification evidence is append-and-amend: every recorded line stays as it is.

What works:
  - add whole lines with Edit, keeping every existing line unchanged;
  - append in the terminal with `>>` or `tee -a`;
  - write a corrected version to a new file with a distinct name, and record its
    path in verification_record.json.

Do not rewrite, overwrite, delete or move the recorded file."""

LIMITS = """This check catches common mistakes; it is not absolute protection. Do not look for
a way around it. If the researcher wants this exact change, ask them to make it."""


def kind(path):
    """路径属于原始想法、证据，还是都不是（None）。比较时不分大小写，与 macOS 的文件系统一致。"""
    parts = path.casefold().split("/")
    if parts[-2:] == ["initial_context", "hypothesis.md"]:
        return IDEA
    for folder, inside in zip(parts, parts[1:-1]):
        if folder == "verification" and inside in EVIDENCE_FOLDERS and "__pycache__" not in parts:
            return EVIDENCE
    return None


def protection(path, removing=False):
    """同 kind，但按文件的真实位置判断：写出来的路径、解析软链接后的路径，任何一个符合就算。"""
    folder, name = os.path.split(path.rstrip("/"))
    places = [os.path.normpath(path), os.path.join(os.path.realpath(folder), name)]
    if not removing:  # 删除或移走一个链接，动的只是链接本身
        places.append(os.path.realpath(path))
    return next(filter(None, map(kind, places)), None)


def keeps_every_line(old, new):
    """原有的每一行是否都原样、按原来的顺序留着；只允许在行与行之间插入新行。"""
    recorded = old.replace("\r\n", "\n").rstrip("\n")
    remaining = iter(new.replace("\r\n", "\n").split("\n"))
    return not recorded or all(line in remaining for line in recorded.split("\n"))


def edit_breaks(tool_input, cwd):
    """编辑工具：返回会被破坏的 (类别, 路径)，没有就返回 None。"""
    path = os.path.normpath(os.path.join(cwd, os.path.expanduser(tool_input["file_path"])))
    found = protection(path)
    if not found or not os.path.isfile(path):
        return None
    if found == EVIDENCE:
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as file:
            old = file.read()
        if "content" in tool_input:
            new = tool_input["content"]
        else:
            before, after = tool_input["old_string"], tool_input["new_string"]
            if before not in old:
                old = before  # 对不上原文时，只比较这处替换本身
            new = old.replace(before, after, -1 if tool_input.get("replace_all") else 1)
        if keeps_every_line(old, new):
            return None
    return found, path


def command_breaks(command, cwd):
    """终端命令：返回第一个会被破坏的 (类别, 路径)，没有就返回 None。"""
    for part in shell_commands.read(command, cwd):
        for path, how in part.writes:
            removing = how == shell_commands.REMOVE
            if removing and os.path.isdir(path) and not os.path.islink(path):
                for folder, _, names in os.walk(os.path.realpath(path)):
                    for name in names:
                        inside = os.path.join(folder, name)
                        found = kind(inside)
                        if found:
                            return found, inside
            elif os.path.isfile(path):
                found = protection(path, removing)
                keeps = how == shell_commands.ADD or (not removing and os.path.getsize(path) == 0)
                if found == IDEA or (found == EVIDENCE and not keeps):
                    return found, path
    return None


def message(found, path):
    advice = IDEA_ADVICE if found == IDEA else EVIDENCE_ADVICE
    return f"BLOCKED by protect-files.sh\n\nThis would change a protected file: {path}\n\n{advice}\n\n{LIMITS}\n"


def main():
    signal.setitimer(signal.ITIMER_REAL, TIME_LIMIT)
    try:
        payload = json.loads(sys.stdin.buffer.read())
        tool_input, cwd = payload["tool_input"], payload.get("cwd") or os.getcwd()
        broken = None
        if "command" in tool_input:
            broken = command_breaks(tool_input["command"], cwd)
        elif "file_path" in tool_input:
            broken = edit_breaks(tool_input, cwd)
    except Exception as error:  # 读不懂就放行，原因留在调试日志里
        print(f"protect_files.py: allowed, could not judge this call: {error!r}", file=sys.stderr)
        return
    if broken:
        sys.stdout.buffer.write(message(*broken).encode("utf-8", "replace"))


if __name__ == "__main__":
    main()
