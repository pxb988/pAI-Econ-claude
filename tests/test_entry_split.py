"""拆开的入口和 CLAUDE.md：每一段都能按对照表找到新位置，丢失、调换、放错文件都会被发现。

逐段比较由 content_baseline.problems() 完成；这里确认对照表没有漏段，并故意弄坏副本来验证。
"""

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import content_baseline
import installed_skill

SPLIT = content_baseline.BASELINE["split"]


def original(name: str) -> str:
    """原作者基线里的整个文件，直接从 git 读，不经过被测代码。"""
    return subprocess.run(["git", "show", f"{content_baseline.BASELINE['commit']}:{name}"],
                          cwd=installed_skill.REPO, capture_output=True, text=True, check=True).stdout


def chapters(text: str):
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            yield line


class MapIsComplete(unittest.TestCase):
    def test_every_original_chapter_has_a_new_place(self):
        self.assertEqual(set(SPLIT), {"SKILL.md", "CLAUDE.md"})
        for name, targets in SPLIT.items():
            registered = [start for starts in targets.values() for start in starts]
            for chapter in chapters(original(name)):
                self.assertEqual(registered.count(chapter), 1, f"{name} 的 {chapter!r} 应在对照表里恰好出现一次")

    def test_a_wrong_starting_line_is_rejected(self):
        text = "# 甲\n正文\n\n## 乙\n正文\n\n## 乙\n正文\n"
        for starts in (["# 甲", "## 丙"], ["# 甲", "## 乙"], ["正文"]):
            with self.subTest(starts), self.assertRaises(content_baseline.BadChangeList):
                content_baseline.cut(text, starts)


class DamageIsCaught(unittest.TestCase):
    ENTRY = "SKILL.md"
    MOVED = "references/gate-rules.md"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.copy = Path(temp.name) / "copy"
        shutil.copytree(installed_skill.get(), self.copy)

    def damaged(self):
        """有问题的文件，只看拆分出来的这些；别的主题可能正改到一半。"""
        ours = {new for targets in SPLIT.values() for new in targets}
        return {p.split("：")[0] for p in content_baseline.problems(self.copy)} & ours

    def edit(self, name: str, change):
        path = self.copy / name
        before = path.read_text(encoding="utf-8")
        after = change(before)
        self.assertNotEqual(before, after, "没有弄坏任何东西，测试本身有问题")
        path.write_text(after, encoding="utf-8")

    def test_an_untouched_copy_is_clean(self):
        self.assertEqual(self.damaged(), set())

    def test_deleting_the_exception_to_the_second_failure_rule(self):
        self.edit(self.ENTRY, lambda t: re.sub(r" This does not apply to a non-downgradable finding;[^\n]*", "", t))
        self.assertEqual(self.damaged(), {self.ENTRY})

    def test_swapping_two_lines_inside_a_piece(self):
        def swap(text):
            a, b = (re.search(rf"^\| FT-{n} \|.*\n", text, re.M)[0] for n in (3, 4))
            return text.replace(a + b, b + a)
        self.edit(self.MOVED, swap)
        self.assertEqual(self.damaged(), {self.MOVED})

    def test_moving_a_piece_to_the_wrong_file(self):
        piece = re.search(r"### Recording a downgrade\n.*?(?=\n### )", (self.copy / self.MOVED).read_text(encoding="utf-8"), re.S)[0]
        self.edit(self.MOVED, lambda t: t.replace(piece, ""))
        self.edit(self.ENTRY, lambda t: t + "\n" + piece)
        self.assertEqual(self.damaged(), {self.ENTRY, self.MOVED})


if __name__ == "__main__":
    unittest.main()
