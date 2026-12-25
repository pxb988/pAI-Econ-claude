"""结构合规：名称、字段、hook 接线，以及自带文件的路径都能找到。"""

import re
import tempfile
import unittest
from pathlib import Path

import installed_skill
import skill_entry

STANDARD_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
CLAUDE_CODE_FIELDS = {"disable-model-invocation", "hooks"}
HOOK_DIR = '"$HOME/.claude/skills/econ-theory/scripts/hooks/'
HOOK_SCRIPTS = {f'bash {HOOK_DIR}protect-files.sh"', f'bash {HOOK_DIR}guard-lean.sh"'}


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

    def test_both_matchers_call_both_scripts(self):
        commands = skill_entry.hook_commands(self.skill)
        self.assertEqual(set(commands), {"Edit|Write", "Bash"})
        for matcher, found in commands.items():
            self.assertEqual(set(found), HOOK_SCRIPTS, matcher)
            self.assertEqual(len(found), 2, matcher)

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
        with tempfile.TemporaryDirectory() as empty_home:
            env = {**self.env, "HOME": empty_home}
            results = skill_entry.run_hooks(self.skill, env, "Bash", {"command": "ls"}, Path(empty_home))
            self.assertEqual(len(results), 2)
            self.assertFalse([r for r in results if r.blocked or r.exit_code == 0])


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
        roots = ('"<SKILL_ROOT>/', "<SKILL_ROOT>/", '"$HOME/.claude/skills/econ-theory/', "$HOME/.claude/skills/econ-theory/")
        for name, text in self.texts():
            for prefix in pattern.findall(text):
                self.assertTrue(prefix.endswith(roots), f"{name}: {prefix}")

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
                root = "$HOME/.claude/skills/econ-theory/"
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
