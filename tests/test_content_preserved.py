"""内容没丢、顺序没变：与原作者基线的差异，只能是路径替换或已登记的有意改动。"""

import shutil
import tempfile
import unittest
from pathlib import Path

import content_baseline
import installed_skill


class NothingLost(unittest.TestCase):
    def test_installed_skill_matches_the_baseline(self):
        found = content_baseline.problems(installed_skill.get())
        self.assertFalse(found, "\n" + "\n".join(found))


class DamageIsCaught(unittest.TestCase):
    """故意弄坏一份副本，确认上面的比对真的会失败。"""

    VICTIM = "references/prompts/00-intake.md"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.copy = Path(temp.name) / "copy"
        shutil.copytree(installed_skill.get(), self.copy)
        self.victim = self.copy / self.VICTIM
        self.lines = self.victim.read_text(encoding="utf-8").splitlines(keepends=True)

    def assert_caught(self, name: str):
        new = [p for p in content_baseline.problems(self.copy) if p.startswith(name + "：")]
        self.assertEqual(len(new), 1, f"没有发现 {name} 的问题")

    def two_adjacent_lines(self) -> int:
        return next(i for i in range(len(self.lines) - 1)
                    if self.lines[i].strip() and self.lines[i + 1].strip() and self.lines[i] != self.lines[i + 1])

    def test_a_deleted_line(self):
        del self.lines[self.two_adjacent_lines()]
        self.victim.write_text("".join(self.lines), encoding="utf-8")
        self.assert_caught(self.VICTIM)

    def test_two_swapped_lines(self):
        i = self.two_adjacent_lines()
        self.lines[i], self.lines[i + 1] = self.lines[i + 1], self.lines[i]
        self.victim.write_text("".join(self.lines), encoding="utf-8")
        self.assert_caught(self.VICTIM)

    def test_an_example_file_mixed_in(self):
        shutil.copy(installed_skill.REPO / "examples/quickstart-task.txt", self.copy / "references/quickstart-task.txt")
        self.assert_caught("references/quickstart-task.txt")

    def test_changed_line_endings(self):
        self.victim.write_bytes("".join(self.lines).replace("\n", "\r\n").encode("utf-8"))
        self.assert_caught(self.VICTIM)

    def test_a_missing_file(self):
        self.victim.unlink()
        self.assert_caught(self.VICTIM)


class ChangeList(unittest.TestCase):
    """清单本身写错时要报错，不能悄悄放行。"""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.copy = self.folder / "copy"
        shutil.copytree(installed_skill.get(), self.copy)

    def load(self, text: str):
        (self.folder / "99-test.toml").write_text(text, encoding="utf-8")
        return content_baseline.load_changes(self.folder)

    def test_unknown_kind_or_missing_reason_is_rejected(self):
        for text in ('[[typo]]\nfile = "a"\nreason = "b"\n',
                     '[[new_file]]\nfile = "a"\n',
                     '[[new_file]]\nfile = "a"\nreason = " "\n'):
            with self.subTest(text), self.assertRaises(content_baseline.BadChangeList):
                self.load(text)

    def problems_with(self, kind: str, file: str, **fields):
        changes = content_baseline.load_changes()
        changes[kind].append({"file": file, "reason": "x", "source": "99", **fields})
        return [p for p in content_baseline.problems(self.copy, changes) if p.startswith(file + "：")]

    def test_a_registered_new_file_is_accepted(self):
        (self.copy / "scripts/hooks/extra.py").write_text("x = 1\n", encoding="utf-8")
        self.assertFalse(self.problems_with("new_file", "scripts/hooks/extra.py"))
        self.assertTrue(self.problems_with("new_file", "scripts/hooks/never_written.py"))

    def test_only_programs_can_be_registered_as_rewritten(self):
        for file, allowed in (("scripts/hooks/protect-files.sh", True), ("references/prompts/00-intake.md", False)):
            (self.copy / file).write_text("全新内容\n", encoding="utf-8")
            with self.subTest(file):
                self.assertEqual(not self.problems_with("rewritten", file), allowed)

    def test_a_file_cannot_be_both_changed_and_rewritten(self):
        file = "scripts/hooks/protect-files.sh"
        changes = content_baseline.load_changes()
        changes["rewritten"].append({"file": file, "reason": "x", "source": "99"})
        changes["change"].append({"file": file, "reason": "x", "before": "没有这句话", "after": "", "source": "99"})
        self.assertTrue([p for p in content_baseline.problems(self.copy, changes) if p.startswith(file + "：")])

    def test_a_change_whose_original_text_is_gone_is_reported(self):
        found = self.problems_with("change", "LICENSE", before="没有这句话", after="")
        self.assertTrue([p for p in found if "出现 0 次" in p])


if __name__ == "__main__":
    unittest.main()
