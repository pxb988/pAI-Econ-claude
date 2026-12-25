"""判断一次工具调用会不会误改受保护的研究文件。由 protect-files.sh 调用。

判断规则：
- 原始想法 `initial_context/hypothesis.md`：可以新建；已有的不能改、覆盖、删除或移走。
- 证据 `verification/{derivations,counterexamples,numerical}/`：可以新建和追加；原有的每一行都要留着。
- 已锁定的 Lean 命题文件：锁还在时不能改；没锁或解除锁定后可以。
- Lean 工具的记录（次数、命题锁、状态）：只由 Lean 工具写，也不能手工新建。
- Lean 搜索日志：与证据相同，可以追加。流程要求 Claude 往里记，工具也不拿它判断状态。
"""

import os

import shell_commands
import tool_call

IDEA, EVIDENCE, STATEMENT, RECORD = "idea", "evidence", "statement", "record"
EVIDENCE_FOLDERS = {"derivations", "counterexamples", "numerical"}
STATEMENT_FILES = {"modeldefinitions.lean", "approvedstatements.lean"}
RECORD_FILES = {"lean_budget.json", "statement_lock.json", "statement_lock_released.json",
                "lean_verification_status.json"}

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

STATEMENT_ADVICE = f"""This file is locked by a Stage 7a formalization approval.

Only Proofs.lean may change during proof search. Editing the model definitions or the approved statements replaces the proposition the researcher reviewed, and the integrity audit reports STATEMENT LOCK VIOLATION.

If the proposition needs a different assumption, return to Stage 5 (Assumption Audit) and Stage 6 (Proposition Generation), revise it there, re-run the formalization audit, and take a fresh approval. The revised claim is a new claim at NOT VERIFIED.

The file can be edited again after `lean_verify.py unlock`, which records the
researcher's own agreement to revise the proposition. When that is appropriate:
{os.path.join(tool_call.SKILL_ROOT, "references", "prompts", "07a-formal-verification.md")}, section 6."""

RECORD_ADVICE = """Only the Lean tool writes this record: the attempt counter, the statement lock
and the verification status. A hand-made entry would let an unproved claim pass
as verified.

Use `lean_verify.py` instead: `status` and `budget` show it; `attempt`, `audit`,
`lock`, `unlock` and `skip` update it. Only the researcher extends a budget, with
`budget --extend`. Notes on a proof search can be appended to
verification/lean/lean_proof_search_log.jsonl."""

ADVICE = {IDEA: IDEA_ADVICE, EVIDENCE: EVIDENCE_ADVICE, STATEMENT: STATEMENT_ADVICE, RECORD: RECORD_ADVICE}


def kind(path):
    """路径属于哪一类受保护的文件；都不是就返回 None。比较时不分大小写，与 macOS 的文件系统一致。"""
    parts = path.casefold().split("/")
    if parts[-2:] == ["initial_context", "hypothesis.md"]:
        return IDEA
    for folder, inside in zip(parts, parts[1:-1]):
        if folder == "verification" and inside in EVIDENCE_FOLDERS and "__pycache__" not in parts:
            return EVIDENCE
    folder, name, workspace = parts[-3:-1], parts[-1], "/".join(path.split("/")[:-3])
    if folder == ["lean_proofs", "econlean"] and name in STATEMENT_FILES:
        return STATEMENT if os.path.isfile(f"{workspace}/verification/lean/statement_lock.json") else None
    if folder == ["verification", "lean"] and name == "lean_proof_search_log.jsonl":
        return EVIDENCE
    if folder == ["verification", "lean"] and name in RECORD_FILES:
        return RECORD if os.path.isdir(workspace) else None  # 整个工作区复制到新位置时，目标还不存在
    return None


def protection(path, removing=False):
    """同 kind，但按文件的真实位置判断：写出来的路径、解析软链接后的路径，任何一个符合就算。"""
    return next(filter(None, map(kind, tool_call.places(path, removing))), None)


def keeps_every_line(old, new):
    """原有的每一行是否都原样、按原来的顺序留着；只允许在行与行之间插入新行。"""
    recorded = old.replace("\r\n", "\n").rstrip("\n")
    remaining = iter(new.replace("\r\n", "\n").split("\n"))
    return not recorded or all(line in remaining for line in recorded.split("\n"))


def edit_breaks(tool_input, cwd):
    """编辑工具：返回会被破坏的 (类别, 路径)，没有就返回 None。"""
    path = tool_call.edited_file(tool_input, cwd)
    found = protection(path)
    if found in (STATEMENT, RECORD):
        return found, path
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
                continue
            found = protection(path, removing)
            if found in (STATEMENT, RECORD) and not (removing and not os.path.lexists(path)):
                return found, path
            if os.path.isfile(path):
                keeps = how == shell_commands.ADD or (not removing and os.path.getsize(path) == 0)
                if found == IDEA or (found == EVIDENCE and not keeps):
                    return found, path
    return None


def judge(tool_input, cwd):
    breaks = command_breaks(tool_input["command"], cwd) if "command" in tool_input else edit_breaks(tool_input, cwd)
    if not breaks:
        return None
    found, path = breaks
    return f"This would change a protected file: {path}\n\n{ADVICE[found]}"


if __name__ == "__main__":
    tool_call.answer("protect-files.sh", judge)
