"""结构合规：名称、字段、hook 接线，以及自带文件的路径都能找到。"""

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import installed_skill
import skill_entry

STANDARD_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
CLAUDE_CODE_FIELDS = {"disable-model-invocation", "hooks"}
HOOK_SCRIPTS = ("protect-files.sh", "guard-lean.sh")


class Frontmatter(unittest.TestCase):
    def setUp(self):
        self.skill = installed_skill.get()
        self.fields = skill_entry.fields(self.skill)

    def test_name_matches_folder(self):
        self.assertEqual(self.fields["name"], "econ-theory")
        self.assertEqual(self.skill.name, "econ-theory")

    def test_description_is_within_the_standard_limit(self):
        self.assertTrue(0 < len(self.fields["description"]) <= 1024)

    def test_only_the_two_agreed_nonstandard_fields(self):
        self.assertEqual(set(self.fields) - STANDARD_FIELDS, CLAUDE_CODE_FIELDS)

    def test_only_a_typed_command_can_start_it(self):
        self.assertEqual(self.fields["disable-model-invocation"], "true")

    def test_entry_tells_where_the_skill_root_is(self):
        self.assertTrue("${CLAUDE_SKILL_DIR}" in skill_entry.split(self.skill)[1], "正文没有给出 skill 根目录")


class HookWiring(unittest.TestCase):
    def setUp(self):
        self.skill = installed_skill.get()
        self.env = installed_skill.shared().env
        self.paper = installed_skill.shared().paper

    def test_every_guarded_tool_runs_both_scripts_once(self):
        for tool in ("Edit", "Write", "Bash"):
            found = skill_entry.commands_for(self.skill, tool)
            self.assertEqual(len(found), 2, tool)
            for script in HOOK_SCRIPTS:
                self.assertEqual(len([c for c in found if f"/{script}" in c]), 1, (tool, script))
        self.assertEqual(skill_entry.commands_for(self.skill, "Read"), [])

    def test_they_work_from_the_paper_folder_and_any_folder_below_it(self):
        idea = self.paper / "Exploration/Project_001_Test/initial_context/hypothesis.md"
        idea.parent.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.paper / "Exploration")
        idea.write_text("想法\n", encoding="utf-8")
        for folder in (self.paper, self.paper / "Exploration", idea.parent):
            with self.subTest(folder):
                results = skill_entry.run_hooks(
                    self.skill, self.env, "Write", {"file_path": str(idea), "content": "x"}, folder, started_in=folder)
                self.assertEqual([r.exit_code for r in results], [2, 0], results)

    def test_the_suggested_lean_command_runs_as_written(self):
        # 测试用的论文文件夹路径含空格。
        blocked = skill_entry.run_hooks(self.skill, self.env, "Bash", {"command": "lean x.lean"}, self.paper)[1]
        self.assertEqual(blocked.exit_code, 2)
        command = next(l.strip() for l in blocked.stderr.splitlines() if l.strip().startswith("python ")).split(" env-check")[0]
        done = subprocess.run(["/bin/sh", "-c", command.replace("python", "python3 -B", 1) + " --help"],
                              cwd=self.paper, env=self.env, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_folder_that_only_shares_the_beginning_of_the_name_is_not_used(self):
        other = self.paper.with_name(self.paper.name + " 2")
        other.mkdir()
        self.addCleanup(other.rmdir)
        results = skill_entry.run_hooks(self.skill, self.env, "Bash", {"command": "ls"}, other, started_in=other)
        self.assertEqual([r.exit_code for r in results], [127, 127], results)

    def test_scripts_are_found_and_allow_ordinary_work(self):
        with tempfile.TemporaryDirectory(prefix="my paper ") as cwd:
            for tool, tool_input in (
                ("Write", {"file_path": f"{cwd}/notes.md", "content": "x"}),
                ("Edit", {"file_path": f"{cwd}/notes.md", "old_string": "x", "new_string": "y"}),
                ("Bash", {"command": "ls"}),
            ):
                results = skill_entry.run_hooks(self.skill, self.env, tool, tool_input, Path(cwd))
                self.assertEqual([r.exit_code for r in results], [0, 0], (tool, results))

    def test_a_missing_script_does_not_block(self):
        with tempfile.TemporaryDirectory() as elsewhere:
            for folder in (Path(elsewhere), Path("/")):
                results = skill_entry.run_hooks(
                    self.skill, self.env, "Bash", {"command": "ls"}, Path(elsewhere), started_in=folder)
                self.assertEqual([r.exit_code for r in results], [127, 127], results)


class BundledPaths(unittest.TestCase):
    """文中提到的自带文件都存在，且没有遗留原仓库的旧路径。"""

    # 由使用者或程序生成、不随 skill 分发的文件。
    NOT_SHIPPED = {
        "scripts/lean_verification/lean_env.json",
        "scripts/lean_verification/provider/",
    }

    def setUp(self):
        self.skill = installed_skill.get()

    def texts(self):
        for path in sorted(self.skill.resolve().rglob("*")):
            if path.is_file():
                yield path.relative_to(self.skill.resolve()), path.read_text(encoding="utf-8")

    def test_mentioned_files_exist(self):
        pattern = re.compile(r"(?:references|assets|scripts)/[\w./-]*[\w/]")
        seen = 0
        for name, text in self.texts():
            for mention in pattern.findall(text):
                seen += 1
                if mention not in self.NOT_SHIPPED:
                    self.assertTrue((self.skill / mention).exists(), f"{name} 提到的 {mention} 不存在")
        self.assertGreater(seen, 100)

    def test_no_old_repository_paths_are_left(self):
        # 目录树里的条目（前面是 “── ”）相对它自己的上级，不是仓库路径。
        pattern = re.compile(
            r"(?<!── )(?<![\w./-])(?:(?:\$CLAUDE_PROJECT_DIR|<repo>)/)?"
            r"(?:prompts|model_library|templates|lean_verification|\.claude/(?:hooks|commands))/"
        )
        for name, text in self.texts():
            for number, line in enumerate(text.splitlines(), 1):
                self.assertIsNone(pattern.search(line), f"{name}:{number}: {line.strip()}")

    def test_bundled_paths_hang_only_off_the_skill_root(self):
        # 研究工作区里若有同名目录，不能被误改成 skill 的路径。
        pattern = re.compile(
            r"(\S*/)(?:references/(?:prompts|model_library)|assets/templates|scripts/(?:hooks|lean_verification))/")
        # 最后一种是入口的 hook 命令：从启动文件夹逐级向上找这个相对路径。
        roots = ("<SKILL_ROOT>/", "$SKILL_ROOT/", "f=.claude/skills/econ-theory/")
        for name, text in self.texts():
            for prefix in pattern.findall(text):
                self.assertTrue(prefix.endswith(roots), f"{name}: {prefix}")

    def test_nothing_points_at_a_global_install(self):
        for name, text in self.texts():
            self.assertNotRegex(text, r"(?:~|\$HOME|\$\{HOME\})/\.(?:claude|agents)/skills", name)

    def test_commands_carry_the_skill_root(self):
        # 命令在研究者的文件夹里执行，只写相对路径会找不到文件。
        own = r"(?:references|assets|scripts)/(?:prompts|model_library|templates|hooks|lean_verification)/"
        block = re.compile(r"^```(?:bash|sh|shell|zsh)\n(.*?)^```", re.S | re.M)
        seen = 0
        for name, text in self.texts():
            if name.suffix == ".md":
                commands = "\n".join(block.findall(text)) + "\n" + "\n".join(re.findall(r"python3? .*", text))
                root = '"<SKILL_ROOT>/'
            elif name.parts[:2] == ("scripts", "hooks"):
                commands = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(("#", "printf")))
                root = "$SKILL_ROOT/"
            else:
                continue
            for found in re.finditer(own, commands):
                seen += 1
                before = commands[:found.start()]
                self.assertTrue(before.endswith(root), f"{name}：{commands[max(0, found.start() - 40):found.end()]!r}")
        self.assertGreater(seen, 10)

    def test_no_old_command_names_are_left(self):
        pattern = re.compile(r"(?<![\w./-])/(?:mode|theoretical-economics-claude-skill)(?![\w/-])")
        for name, text in self.texts():
            for number, line in enumerate(text.splitlines(), 1):
                self.assertIsNone(pattern.search(line), f"{name}:{number}: {line.strip()}")


if __name__ == "__main__":
    unittest.main()
