"""判断一次工具调用是不是在绕过次数限制直接运行 Lean，或者会改动借用的 Mathlib。由 guard-lean.sh 调用。

- 运行 Lean：只看真正被执行的程序，不看参数、路径和引号里出现的 “lean”；复合命令逐段判断。
- Mathlib：由 Lean 工具自己的查找函数给出它实际选用的项目，里面的内容只能读。
"""

import os
import shutil
import sys
from typing import List, Optional

import shell_commands
import tool_call

RUNNER = os.path.join(tool_call.SKILL_ROOT, "scripts", "lean_verification", "runner")
PYTHON = "python" if shutil.which("python") else "python3"  # 与说明文档一致；没有 python 时也能照着运行
ONLY_ASKS = {"--version", "-v", "--help", "-h"}
CHANGES_ITS_ARGUMENTS = {"chmod", "chown", "rmdir", "truncate"}

DIRECT_CALL = f"""Direct `lean` / `lake` invocation is not permitted here.

Stage 7a reaches Lean only through the budgeted runner, which persists the
attempt counter to verification/lean/lean_budget.json before starting the
compiler. A direct call bypasses the budget, the wall-clock timeout, the
process-tree kill, the forced `autoImplicit false`, and the proof search log.

Use instead:
  {PYTHON} "{RUNNER}/lean_verify.py" env-check
  {PYTHON} "{RUNNER}/lean_verify.py" attempt --workspace <W> --claim-id <ID>
  {PYTHON} "{RUNNER}/lean_verify.py" audit   --workspace <W>

If the budget is exhausted, that is the answer: write VERIFICATION INCOMPLETE
and continue to Stage 7b / Stage 8. Only the researcher extends a budget, with
`lean_verify.py budget --extend --authorized-by "human:<name>"`.

To probe Mathlib for a lemma name, put `#check @name` in a scratch Lean file
and run it through the runner."""


def mathlib_advice(path: str) -> str:
    return f"""This would write to the provider Mathlib project: {path}

That project is borrowed read-only. Its prebuilt Mathlib is what makes Stage 7a
usable without a multi-hour compile, and this repository does not own it.

All generated proofs, logs and artifacts belong inside the research workspace:
<workspace>/lean_proofs/ and <workspace>/verification/lean/.

If the provider genuinely needs to change, ask the researcher first."""


def runs_lean(program: Optional[str], args: List[Optional[str]]) -> bool:
    if program == "elan" and args[:1] == ["run"]:  # elan run [--install] <版本> <程序> …
        rest = [arg for arg in args[1:] if arg != "--install"]
        return len(rest) > 1 and runs_lean(os.path.basename(rest[1] or ""), rest[2:])
    if (program or "").casefold() not in ("lean", "lake", "lean.exe", "lake.exe"):
        return False
    if args and (args[0] or "").startswith("+"):  # lean +<版本> …
        args = args[1:]
    return not args or not ONLY_ASKS.issuperset(args)


def written_paths(command: shell_commands.Command) -> List[tuple]:
    """这一段会改动的 (路径, 是不是删除或移走)。"""
    paths = [(path, how == shell_commands.REMOVE) for path, how in command.writes]
    if command.program in CHANGES_ITS_ARGUMENTS and command.cwd:
        names = [arg for arg in command.args if arg and not arg.startswith("-")]
        if command.program in ("chmod", "chown"):
            names = names[1:]  # 第一个是权限或所有者
        paths += [(os.path.join(command.cwd, name), False) for name in names]
    return paths


def mathlib_in_use(cwd: str) -> str:
    """Lean 工具从 cwd 运行时会选用的 Mathlib 项目；没有就抛异常，也就是放行。"""
    sys.path.insert(0, RUNNER)
    import econlean_env
    os.chdir(cwd)  # 自动查找包含当前文件夹
    return str(econlean_env.discover_provider_project())


def touches(path: str, removing: bool, project: str) -> bool:
    """path 在 project 里面；删除或移走时，path 也可能是装着 project 的上层文件夹。"""
    project = project.casefold() + "/"
    for place in tool_call.places(path, removing):
        place = place.casefold().rstrip("/") + "/"
        if place.startswith(project) or (removing and project.startswith(place)):
            return True
    return False


def judge(tool_input: dict, cwd: str) -> Optional[str]:
    if "command" in tool_input:
        commands = shell_commands.read(tool_input["command"], cwd)
        if any(runs_lean(command.program, command.args) for command in commands):
            return DIRECT_CALL
        paths = [found for command in commands for found in written_paths(command)]
    else:
        paths = [(tool_call.edited_file(tool_input, cwd), False)]
    if paths:
        project = mathlib_in_use(cwd)
        for path, removing in paths:
            if touches(path, removing, project):
                return mathlib_advice(path)
    return None


if __name__ == "__main__":
    tool_call.answer("guard-lean.sh", judge)
