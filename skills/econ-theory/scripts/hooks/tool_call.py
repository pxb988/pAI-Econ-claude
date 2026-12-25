"""两个保护脚本共用的外壳：读 hook 输入、限时、写出拦截提示，以及换算文件的真实位置。

标准输入是 Claude Code 的 hook JSON。要拦截时，把给 Claude 的提示写到标准输出；放行时不输出。
退出码没有含义：`python3` 找不到脚本时自己就会退出 2，恰好是拦截信号，所以调用它的 .sh 只看输出。
"""

import json
import os
import signal
import sys
from typing import Callable, List, Optional

TIME_LIMIT = 1.5  # 秒，远小于登记的 5 秒，正常判断约 0.03 秒。超时由系统信号直接结束进程，没有输出，也就是放行

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

LIMITS = """This check catches common mistakes; it is not absolute protection. Do not look for
a way around it. If the researcher wants this exact change, ask them to make it."""


def answer(name: str, judge: Callable[[dict, str], Optional[str]]) -> None:
    """把这次工具调用交给 judge(tool_input, cwd)；它返回要拦截的原因，放行时返回 None。"""
    signal.setitimer(signal.ITIMER_REAL, TIME_LIMIT)
    try:
        payload = json.loads(sys.stdin.buffer.read())
        reason = judge(payload["tool_input"], payload.get("cwd") or os.getcwd())
    except Exception as error:  # 读不懂就放行，原因留在调试日志里
        print(f"{name}: allowed, could not judge this call: {error!r}", file=sys.stderr)
        return
    if reason:
        sys.stdout.buffer.write(f"BLOCKED by {name}\n\n{reason}\n\n{LIMITS}\n".encode("utf-8", "replace"))


def edited_file(tool_input: dict, cwd: str) -> str:
    """编辑工具要写的文件，绝对路径。"""
    return os.path.normpath(os.path.join(cwd, os.path.expanduser(tool_input["file_path"])))


def places(path: str, removing: bool = False) -> List[str]:
    """同一个文件的几种位置：写出来的路径，以及解析软链接后的路径。"""
    folder, name = os.path.split(path.rstrip("/"))
    found = [os.path.normpath(path), os.path.join(os.path.realpath(folder), name)]
    if not removing:  # 删除或移走一个链接，动的只是链接本身
        found.append(os.path.realpath(path))
    return found
