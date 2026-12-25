"""建研究工作区：建在启动文件夹、位置不落进 skill 目录、默认不进论文仓库的提交。

这些步骤写在参考资料的命令块里。测试从装好的 skill 里取出命令，像 Claude 那样填好占位符，
分别用 bash 和 zsh 真正运行。
"""

import functools
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import installed_skill
from test_entry import read, section

LAYOUT = "references/workspace-layout.md"
SHELLS = [shell for shell in ("/bin/bash", "/bin/zsh") if os.path.exists(shell)]


def command(name: str, heading: str) -> str:
    """某个章节里唯一的 bash 命令块；允许整块随列表缩进。"""
    blocks = re.findall(r"^( *)```bash\n(.*?)^ *```", section(read(name), heading), re.S | re.M)
    if len(blocks) != 1:
        raise AssertionError(f"{name} 的 {heading!r} 应恰好有一个命令块，实际 {len(blocks)} 个")
    return blocks[0][1]


def run(script: str, shell: str, cwd: Path, home: Path, **values) -> str:
    """填好 <占位符> 后运行，返回标准输出。"""
    for key, value in values.items():
        script = script.replace(f"<{key}>", str(value).replace("'", "'\\''"))  # 按说明转义单引号
    left = re.findall(r"<[A-Za-z_]+>", script)
    if left:
        raise AssertionError(f"还有没填的占位符：{left}")
    env = {**installed_skill.shared().env, "HOME": str(home)}
    return subprocess.run([shell, "-c", script], cwd=cwd, env=env, capture_output=True, text=True, timeout=20).stdout


def each_shell(test):
    """把测试在每种 shell 里各跑一遍，每遍都用新的论文文件夹。"""
    @functools.wraps(test)
    def run_all(self):
        for shell in SHELLS:
            with self.subTest(shell):
                self.new_paper()
                test(self, shell)
    return run_all


class Workspace(unittest.TestCase):
    """论文文件夹里有一份 skill 的副本，可以随便改动。"""

    def new_paper(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve() / "home"
        self.paper = self.home / "my paper"
        self.skill = self.paper / ".claude/skills/econ-theory"
        shutil.copytree(installed_skill.get(), self.skill)
        (self.home / "Desktop").mkdir()

    def create(self, shell: str, start: Path, name: str = "SignalGame", skill: Path = None) -> str:
        # 从别的文件夹运行：对话中途 cd 过，也要建在启动文件夹里。
        return run(command(LAYOUT, "### Create it"), shell, self.home, self.home,
                   START_FOLDER=start, SKILL_ROOT=skill or self.skill, ModelAbbrev=name)

    def created(self, output: str) -> Path:
        match = re.search(r"^WORKSPACE: (.+)$", output, re.M)
        self.assertTrue(match, f"没有建出工作区：{output!r}")
        return Path(match[1])

    def outside_skill(self):
        """skill 本体之外的全部文件夹和文件。"""
        return {p for p in self.home.rglob("*") if not p.is_relative_to(self.skill)}


class Create(Workspace):
    @each_shell
    def test_it_goes_under_the_start_folder(self, shell):
        chapter = self.paper / "chapter 2"
        chapter.mkdir()
        for start in (self.paper, chapter):
            made = self.created(self.create(shell, start))
            self.assertEqual(made.parent, start / "Exploration")
            self.assertTrue(made.is_dir())
            self.assertEqual({p.name for p in made.iterdir()}, {"initial_context", "outputs", "gates", "logs"})

    @each_shell
    def test_numbering_continues_from_the_highest_in_that_folder(self, shell):
        self.assertEqual(self.created(self.create(shell, self.paper)).name, "Project_001_SignalGame")
        # 008、009 不能被当成八进制；其他名字不参与编号。
        for name in ("Project_008_A", "Project_002_B", "Project_X", "notes"):
            (self.paper / "Exploration" / name).mkdir()
        self.assertEqual(self.created(self.create(shell, self.paper)).name, "Project_009_SignalGame")
        self.assertEqual(self.created(self.create(shell, self.paper)).name, "Project_010_SignalGame")

    @each_shell
    def test_an_unwritable_start_folder_falls_back_to_the_desktop_and_renumbers(self, shell):
        locked = self.home / "locked"
        locked.mkdir()
        locked.chmod(0o555)
        self.addCleanup(locked.chmod, 0o755)
        (self.home / "Desktop/Exploration/Project_004_Old").mkdir(parents=True)
        made = self.created(self.create(shell, locked))
        self.assertEqual(made, self.home / "Desktop/Exploration/Project_005_SignalGame")
        self.assertEqual(list(locked.iterdir()), [])

    @each_shell
    def test_an_exploration_folder_that_cannot_be_entered_also_falls_back(self, shell):
        closed = self.paper / "Exploration"
        closed.mkdir()
        self.addCleanup(closed.chmod, 0o755)
        for mode in (0o000, 0o600):
            closed.chmod(mode)
            made = self.created(self.create(shell, self.paper))
            self.assertEqual(made.parent, self.home / "Desktop/Exploration")

    @each_shell
    def test_special_characters_in_the_path_are_taken_literally(self, shell):
        start = self.home / 'cost $5 `touch oops` "draft" it\'s 论文'
        start.mkdir()
        made = self.created(self.create(shell, start))
        self.assertEqual(made, start / "Exploration/Project_001_SignalGame")
        self.assertEqual({p.name for p in self.home.iterdir()}, {"my paper", "Desktop", start.name})

    @each_shell
    def test_a_wrong_path_is_an_error_not_a_new_folder(self, shell):
        before = self.outside_skill()
        for start, skill in ((self.home / "typo", self.skill), (self.paper, self.home / "typo")):
            self.assertRegex(self.create(shell, start, skill=skill), r"^FAILED")
        self.assertEqual(self.outside_skill(), before)


class NeverInsideTheSkill(Workspace):
    def assert_refused(self, output: str, before):
        self.assertIn("REFUSED", output)
        self.assertNotIn("WORKSPACE:", output)
        self.assertEqual(self.outside_skill(), before)
        self.assertFalse((self.skill / "Exploration").exists())

    @each_shell
    def test_creating(self, shell):
        by_link = self.home / "shortcut"
        by_link.symlink_to(self.skill / "references")
        elsewhere = self.home / "other"
        elsewhere.mkdir()
        (elsewhere / "Exploration").symlink_to(self.skill / "assets")
        before = self.outside_skill()
        for start in (self.skill, self.skill / "references", by_link, elsewhere):
            self.assert_refused(self.create(shell, start), before)

    @each_shell
    def test_falling_back_to_the_desktop(self, shell):
        locked = self.home / "locked"
        locked.mkdir()
        locked.chmod(0o555)
        self.addCleanup(locked.chmod, 0o755)
        (self.home / "Desktop").rmdir()
        (self.home / "Desktop").symlink_to(self.skill)
        before = self.outside_skill()
        self.assert_refused(self.create(shell, locked), before)

    @each_shell
    def test_resuming(self, shell):
        inside = self.skill / "Exploration/Project_001_Old"
        inside.mkdir(parents=True)
        outside = self.paper / "Exploration/Project_001_Good"
        outside.mkdir(parents=True)
        (outside / "state.json").write_text("{}", encoding="utf-8")
        link = self.paper / "Exploration/Project_002_Link"
        link.symlink_to(inside)
        script = command(LAYOUT, "### Resume one")

        def check(shell, workspace):
            return run(script, shell, self.home, self.home,
                       START_FOLDER=self.paper, SKILL_ROOT=self.skill, WORKSPACE=workspace).strip()

        self.assertIn("REFUSED", check(shell, inside))
        self.assertIn("REFUSED", check(shell, link))
        self.assertIn("NOT FOUND", check(shell, self.paper / "Exploration/Project_404_None"))
        # 相对路径从启动文件夹算起，不看当前所在的文件夹。
        for written in (outside, "Exploration/Project_001_Good"):
            self.assertEqual(check(shell, written), f"WORKSPACE: {outside}")
        for not_one in ("", "Exploration"):
            self.assertRegex(check(shell, not_one), "^NOT A WORKSPACE")

    @each_shell
    def test_the_skill_folder_itself_may_be_a_link(self, shell):
        link = self.home / "linked-skill"
        link.symlink_to(self.skill)
        before = self.outside_skill()
        self.assert_refused(self.create(shell, self.skill, skill=link), before)


class StartFolder(Workspace):
    """从论文的上级文件夹启动时，两个保护 hook 向上找不到脚本，要先提醒研究者。"""

    def check(self, shell: str, start: Path) -> str:
        return run(command(LAYOUT, "### Check the start folder"), shell, self.home, self.home, START_FOLDER=start).strip()

    @each_shell
    def test_the_paper_folder_and_folders_below_it_are_fine(self, shell):
        below = self.paper / "chapter 2/drafts"
        below.mkdir(parents=True)
        for start in (self.paper, below):
            self.assertEqual(self.check(shell, start), f"PROTECTED BY: {self.paper}")

    @each_shell
    def test_a_folder_above_the_paper_is_not(self, shell):
        for start in (self.home, Path("/")):
            self.assertEqual(self.check(shell, start), "NOT PROTECTED")

    @each_shell
    def test_it_looks_for_the_script_itself_like_the_hook_does(self, shell):
        (self.skill / "scripts/hooks/protect-files.sh").unlink()
        self.assertEqual(self.check(shell, self.paper), "NOT PROTECTED")

    def test_what_the_researcher_is_told(self):
        text = section(read(LAYOUT), "### Check the start folder")
        self.assertRegex(text, r"`NOT PROTECTED`")
        self.assertRegex(text, r"(?i)create nothing")
        self.assertRegex(text, r"(?i)wait for")
        self.assertIn("`/econ-theory`", text)


class StaysOutOfThePaperRepository(Workspace):
    def git(self, *args: str) -> str:
        env = {**installed_skill.shared().env, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
        return subprocess.run(["git", *args], cwd=self.paper, env=env, capture_output=True, text=True, check=True).stdout

    @each_shell
    def test_git_status_does_not_show_the_research(self, shell):
        self.git("init", "-q")
        (self.paper / ".gitignore").write_text(".claude/\n", encoding="utf-8")
        made = self.created(self.create(shell, self.paper))
        (made / "outputs/research_intake.md").write_text("未公开的想法\n", encoding="utf-8")
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), "?? .gitignore\n")
        self.assertEqual((self.paper / ".gitignore").read_text(encoding="utf-8"), ".claude/\n")

    @each_shell
    def test_a_warning_when_the_existing_ignore_file_lets_the_research_through(self, shell):
        self.git("init", "-q")
        self.assertNotIn("NOT IGNORED BY GIT", self.create(shell, self.paper))
        (self.paper / "Exploration/.gitignore").write_text("outputs/*.pdf\n", encoding="utf-8")
        output = self.create(shell, self.paper)
        self.created(output)
        self.assertIn("NOT IGNORED BY GIT", output)

    @each_shell
    def test_an_existing_ignore_file_is_left_alone(self, shell):
        own = self.paper / "Exploration/.gitignore"
        own.parent.mkdir()
        for content in ("", "outputs/*.pdf\n"):
            own.write_text(content, encoding="utf-8")
            self.created(self.create(shell, self.paper))
            self.assertEqual(own.read_text(encoding="utf-8"), content)


if __name__ == "__main__":
    unittest.main()
