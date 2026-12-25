"""文字里“见某文件的某章节”都能找到：文件存在，章节、编号和步骤也存在。

认这几种写法：`文件.md → 章节`、`文件.md -> 章节`、`文件.md` §编号、`文件.md` step 编号、
`## 章节`（同一文件，或同一行里点名的文件），以及人工检查点“defined in `文件.md`”。
"""

import re
import unittest

import installed_skill
from test_entry import documents

ROOT = installed_skill.get().resolve()


def headings(name: str, text: str = None):
    """文件里所有标题的文字，包括代码块里输出模板的标题。"""
    text = (ROOT / name).read_text(encoding="utf-8") if text is None else text
    return [h.strip() for h in re.findall(r"^\s*#{1,6} (.+)$", text, re.M)]


def has_heading(name: str, wanted: str) -> bool:
    # 可以只写编号，省略破折号后面的名称，例如 Stage 10 或 HiL-N3；其余要写全。
    return any(h == wanted or h.startswith(f"{wanted} — ") for h in headings(name))


def has_step(name: str, step: str) -> bool:
    number, letter = re.fullmatch(r"(\d+)([a-z]?)", step).groups()
    text = (ROOT / name).read_text(encoding="utf-8")
    if re.search(rf"^{step}\. ", text, re.M):
        return True
    block = re.search(rf"^{number}\. .*?(?=^\d+[a-z]?\. |\Z)", text, re.S | re.M)
    return bool(letter and block and re.search(rf"^\s+{letter}\. ", block[0], re.M))


def broken(name: str, text: str):
    """返回这份文件里所有落空的引用。"""
    found = []
    for file, wanted in re.findall(r"`([\w./-]+\.md) ?(?:→|->) ?([^`]+)`", text):
        if not (ROOT / file).is_file() or not has_heading(file, wanted):
            found.append(f"{file} → {wanted}")
    for file, number in re.findall(r"`(references/[\w./-]+\.md)` §(\d+)", text):
        if not (ROOT / file).is_file() or not any(re.match(rf"§?{number}\b", h) for h in headings(file)):
            found.append(f"{file} §{number}")
    for file, step in re.findall(r"`(references/[\w./-]+\.md)` step (\d+[a-z]?)", text):
        if not (ROOT / file).is_file() or not has_step(file, step):
            found.append(f"{file} step {step}")
    for line in text.splitlines():
        for wanted in re.findall(r"`#{2,4} ([^`]+)`", line):
            mentioned = re.findall(r"`([\w./-]+\.md)`", line)
            named = [f for f in mentioned if (ROOT / f).is_file()]
            if mentioned and not named:
                continue  # 说的是研究工作区里某个产物的章节，不随 skill 分发
            if wanted not in headings(name, text) and not any(has_heading(f, wanted) for f in named):
                found.append(f"## {wanted}")
        for checkpoint, file in re.findall(r"(HiL-\w+) \(defined in `([^`]+)`\)", line):
            if not (ROOT / file).is_file() or not has_heading(file, checkpoint):
                found.append(f"{checkpoint} in {file}")
        for step, wanted in re.findall(r"step (\d+[a-z]?) of `#{2,4} ([^`]+)`", line):
            body = re.search(rf"^#+ {re.escape(wanted)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
            if not body or not re.search(rf"^{step}\. ", body[1], re.M):
                found.append(f"step {step} of {wanted}")
    return found


class References(unittest.TestCase):
    def test_every_section_mentioned_exists(self):
        for name, text in documents():
            self.assertEqual(broken(name, text), [], name)

    def test_section_references_are_actually_seen(self):
        # 防止写法变了以后，上面的检查什么都没认出来却照样通过。
        text = "\n".join(t for _, t in documents())
        self.assertGreater(len(re.findall(r"\.md ?(?:→|->) ?", text)), 15)
        self.assertGreater(len(re.findall(r"\.md` §\d", text)), 5)
        self.assertGreater(len(re.findall(r"\.md` step \d", text)), 2)

    def test_mentions_of_the_entry_name_a_chapter(self):
        # 章节大多已移走，只写“见 SKILL.md”会让人去错地方。
        for name, text in documents():
            for line in text.splitlines():
                if name == "SKILL.md" or line.endswith("`theoretical-economics-claude-skill` — see `SKILL.md`"):
                    continue
                for mention in re.finditer(r"SKILL\.md", line):
                    around = line[max(0, mention.start() - 60):mention.end() + 40]
                    self.assertRegex(around, r"`SKILL\.md (?:→|->) |`## [^`]+`[^`]*`SKILL\.md`|`SKILL\.md`, in the files under",
                                     f"{name}: {around}")

    def test_no_mention_of_the_old_completion_chapter_without_its_file(self):
        for name, text in documents():
            self.assertNotRegex(text, r"Completion step|see the Workspace Layout", name)


class WrongReferencesAreCaught(unittest.TestCase):
    def test_each_way_of_writing(self):
        good = ("`SKILL.md → Gate Limits`", "`references/gate-rules.md -> Objective FAIL triggers`",
                "`references/prompts/proof-code-independence.md` §8", "`references/completion.md` step 3c",
                "`references/completion.md` step 1b", "`## Mode Routing` in `SKILL.md`",
                "HiL-N3 (defined in `references/checkpoints.md`)", "`references/stage-execution.md → Stage 10`")
        bad = ("`SKILL.md → Objective FAIL triggers`", "`SKILL.md → Gate`", "`references/stage-execution.md → Stage 11`", "`references/gate-rules.md -> Objective FAIL trigger`",
               "`references/no-such-file.md → Gate list`", "`references/prompts/proof-code-independence.md` §9",
               "`references/completion.md` step 2f", "`## Mode Routes` in `SKILL.md`", "`## Mode Routing`",
               "HiL-N9 (defined in `references/checkpoints.md`)", "HiL-N3 (defined in `SKILL.md`)")
        for text in good:
            with self.subTest(text):
                self.assertEqual(broken("references/x.md", text), [])
        for text in bad:
            with self.subTest(text):
                self.assertEqual(len(broken("references/x.md", text)), 1)


if __name__ == "__main__":
    unittest.main()
