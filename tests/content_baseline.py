"""把装好的 skill 与原作者的基线逐个文件比对。

先从基线原文出发：整体搬迁的文件原样取用，拆开的文件按 baseline.toml 的对照表切段、
重新拼好；再依次套用 tests/changes/*.toml 里登记的改动，要求结果与装好的文件完全一致。

路径和命令名的写法在比较前统一，不需要登记；这里的统一规则与 tools/rewrite_paths.py
各写各的，避免脚本的错误被同一套规则掩盖。
"""

from __future__ import annotations

import difflib
import io
import re
import subprocess
import tarfile
import tomllib
from pathlib import Path
from typing import Dict, List

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parent
BASELINE = tomllib.loads((TESTS / "baseline.toml").read_text(encoding="utf-8"))

# 只有程序可以登记为整份重写，它们的行为由测试保证；说明文字必须逐处登记。
_REWRITABLE = {".sh", ".py"}
_KEYS = {
    "change": {"file", "reason", "before", "after"},
    "new_file": {"file", "reason"},
    "rewritten": {"file", "reason"},
}


class BadChangeList(ValueError):
    """有意改动清单或对照表写错了，或登记的原文已经对不上。"""


def load_changes(folder: Path = TESTS / "changes") -> Dict[str, List[dict]]:
    merged: Dict[str, List[dict]] = {kind: [] for kind in _KEYS}
    for path in sorted(folder.glob("*.toml")):
        for kind, entries in tomllib.loads(path.read_text(encoding="utf-8")).items():
            if kind not in _KEYS:
                raise BadChangeList(f"{path.name}：不认识的类别 [[{kind}]]")
            for entry in entries:
                if set(entry) != _KEYS[kind] or not entry["reason"].strip():
                    raise BadChangeList(f"{path.name}：[[{kind}]] 需要且只能有 {sorted(_KEYS[kind])}，reason 不能为空")
                merged[kind].append({**entry, "source": path.name})
    return merged


def cut(text: str, starts: List[str]) -> Dict[str, str]:
    """按登记的开头把原文切成 {开头: 整段}；段尾的空行和分隔线 `---` 不算内容。"""
    at = {}
    for start in starts:
        found = [m.start() for m in re.finditer("^" + re.escape(start), text, re.M)]
        if len(found) != 1:
            raise BadChangeList(f"对照表里的开头在原文出现 {len(found)} 次，应恰好 1 次：{start[:60]!r}")
        at[start] = found[0]
    order = sorted(at, key=at.get)
    if not order or at[order[0]] != 0 or len(set(at.values())) != len(starts):
        raise BadChangeList("对照表没有从原文第一行开始，或同一段登记了两次")
    ends = [at[start] for start in order[1:]] + [len(text)]
    return {start: re.sub(r"(?:\n+---)?\s*\Z", "", text[at[start]:end]) for start, end in zip(order, ends)}


def _baseline_files() -> Dict[str, str]:
    """{相对 skill 根目录的新位置: 基线原文}"""
    moves, split = BASELINE["moves"], BASELINE["split"]
    archive = subprocess.run(
        ["git", "archive", "--format=tar", BASELINE["commit"], "--", *moves, *split],
        cwd=REPO, capture_output=True, check=True,
    ).stdout
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            if member.name in split:
                targets = split[member.name]
                pieces = cut(tar.extractfile(member).read().decode("utf-8"), [s for t in targets.values() for s in t])
                for new, starts in targets.items():
                    files[new] = "\n\n".join(pieces[start] for start in starts) + "\n"
            elif member.isfile():
                old = next(m for m in moves if member.name == m or (m.endswith("/") and member.name.startswith(m)))
                new = moves[old] + member.name[len(old):] if old.endswith("/") else moves[old]
                files[new] = tar.extractfile(member).read().decode("utf-8")
    return files


def canonical(text: str) -> str:
    """把新旧两种路径、命令名的写法统一成一种，只用于比较。"""
    text = re.sub(r'"<SKILL_ROOT>/([^"\n]*)"', r"\1", text)
    folders = [(new, old) for old, new in BASELINE["moves"].items() if old.endswith("/")]
    names = "|".join(re.escape(name) for pair in folders for name in pair)
    text = re.sub(
        r"(?:<SKILL_ROOT>|<repo>|\$CLAUDE_PROJECT_DIR|\$HOME/\.claude/skills/econ-theory)/(?=" + names + ")", "", text)
    for new, old in folders:
        text = text.replace(new, old)
    return re.sub(r"(?<![\w./-])/(?:theoretical-economics-claude-skill|mode)(?![\w/-])", "/econ-theory", text)


def problems(skill: Path, changes: Dict[str, List[dict]] | None = None) -> List[str]:
    """返回所有没有登记的差异；空列表表示内容完整。"""
    changes = load_changes() if changes is None else changes
    skill = skill.resolve()
    expected = {name: canonical(text) for name, text in _baseline_files().items()}
    installed = {str(p.relative_to(skill)): p for p in skill.rglob("*") if p.is_file()}
    rewritten = {entry["file"] for entry in changes["rewritten"]}
    added = {entry["file"] for entry in changes["new_file"]}
    found: List[str] = []

    for name in sorted((rewritten - set(expected)) | (added & set(expected))):
        found.append(f"{name}：清单类别不对，整份重写只用于原有文件，新增只用于原来没有的文件")
    for name in sorted(rewritten):
        if Path(name).suffix not in _REWRITABLE:
            found.append(f"{name}：说明文字不能登记为整份重写，请逐处登记")
        if any(entry["file"] == name for entry in changes["change"]):
            found.append(f"{name}：既登记了逐处改动又登记了整份重写，只能留一种")
    for entry in changes["change"]:
        name = entry["file"]
        if name in rewritten:
            continue
        before, after = canonical(entry["before"]), canonical(entry["after"])
        count = expected.get(name, "").count(before) if before else 0
        if count != 1:
            found.append(f"{name}：{entry['source']} 登记的原文出现 {count} 次，应恰好 1 次：{before[:60]!r}")
            continue
        expected[name] = expected[name].replace(before, after)

    for name in sorted(set(expected) | added):
        if name not in installed:
            found.append(f"{name}：缺少文件")
    for name in sorted(set(installed) - set(expected) - added):
        found.append(f"{name}：多出的文件，没有登记")
    for name in sorted((set(expected) & set(installed)) - rewritten):
        # 按字节读取，换行符的变化也算差异。
        actual = canonical(installed[name].read_bytes().decode("utf-8"))
        if actual != expected[name]:
            diff = difflib.unified_diff(
                expected[name].split("\n"), actual.split("\n"), "原文加已登记的改动", "装好的文件", lineterm="", n=0)
            found.append(f"{name}：有未登记的差异\n    " + "\n    ".join(line.replace("\r", "\\r") for line in list(diff)[2:14]))
    return found
