"""拦住绕过次数限制的 Lean 调用，以及对 Mathlib 的改动（规格判断标准表里的对应行）。

命题锁和 Lean 记录在 test_guard_records.py，共用这里的 HookCase。

全部通过装好的 skill、按 Claude Code 的方式触发两个 hook。电脑是替身：临时用户目录、替身的 lean 和
Mathlib 项目，不会碰到真实的 `~/mathlib_project`。命令只交给 hook 判断，不执行。
"""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import installed_skill
import skill_entry
from test_lean_tool import Machine

GUARD, PROTECT = "guard-lean.sh", "protect-files.sh"
RUNNER = "scripts/lean_verification/runner/lean_verify.py"


class HookCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="econ theory guard ")
        self.addCleanup(temp.cleanup)
        self.machine = Machine(Path(temp.name).resolve(), skill=installed_skill.get())
        self.workspace = self.machine.folder / "Exploration/Project_001_Test"
        self.workspace.mkdir(parents=True)

    def put(self, name: str, text: str = "原文\n") -> Path:
        path = self.workspace / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_tool(self, tool: str, tool_input: dict, cwd=None) -> dict:
        """{脚本名: 结果}"""
        ran = skill_entry.run_hooks(self.machine.skill, self.machine.env, tool, tool_input, cwd or self.workspace)
        results = {name: result for result in ran for name in (GUARD, PROTECT) if name in result.command}
        self.assertEqual(set(results), {GUARD, PROTECT})
        return results

    def allow(self, command: str, cwd=None):
        self.allow_tool("Bash", cwd, command=command)

    def block(self, by: str, command: str, cwd=None) -> str:
        return self.block_tool(by, "Bash", cwd, command=command)

    def allow_tool(self, tool: str, cwd=None, **tool_input):
        with self.subTest(tool_input):
            for name, result in self.run_tool(tool, tool_input, cwd).items():
                self.assertEqual(result.exit_code, 0, f"{name} 不该拦：{tool_input}\n{result.stderr}")

    def block_tool(self, by: str, tool: str, cwd=None, **tool_input) -> str:
        """只有 `by` 拦下，另一个放行；返回给 Claude 的提示。"""
        with self.subTest(tool_input):
            results = self.run_tool(tool, tool_input, cwd)
            self.assertEqual({name: r.exit_code for name, r in results.items()},
                             {GUARD: 0, PROTECT: 0, by: 2}, f"{tool_input}\n{results[by].stderr}")
            return results[by].stderr
        return ""


class RunningLean(HookCase):
    def test_direct_calls_are_blocked_with_or_without_arguments(self):
        for command in ("lean", "lake", "lean x.lean", "lake build", "lake env lean x.lean", "lake exe cache get",
                        "lake update", "~/.elan/bin/lean x.lean", "'/opt/my tools/lake' build", "lean.exe x.lean",
                        "Lean x.lean", "lean +leanprover/lean4:v4.37.0-rc2 x.lean", "elan run stable lean x.lean",
                        "elan run --install leanprover/lean4:v4.37.0-rc2 lake build", "lean $FILE", "lean < x.lean"):
            self.block(GUARD, command)

    def test_the_call_is_found_wherever_it_hides(self):
        for command in ("LEAN_PATH=/x lean x.lean", "env LEAN_PATH=/x lean x.lean", "timeout 60 lean x.lean",
                        "time lake build", "nohup lake build &", "ls *.lean | xargs lean", "bash -c 'lean x.lean'",
                        'out="$(lean x.lean 2>&1)"', "(cd lean_proofs && lean x.lean)",
                        "for f in *.lean; do lean \"$f\"; done", "if lean x.lean; then echo ok; fi",
                        "ls\nlean x.lean", "/usr/bin/time -o log.txt lake build", "gtimeout 60 lean x.lean",
                        "case $x in\n a|lean) ls;;\n b) lean x.lean;;\nesac", "f() { lean x.lean; }; f",
                        "[[ $x =~ (a|b) ]] && lean x.lean", "ls *.(a|b); lean x.lean"):
            self.block(GUARD, command)

    def test_one_harmless_part_does_not_excuse_the_rest(self):
        runner = f'python3 "{self.machine.skill / RUNNER}" env-check'
        for command in ("lean --version && lean x.lean", "lean --version; lake update", f"{runner} && lake update",
                        f"{runner} || lean x.lean", "echo lean_verify.py; lean x.lean", "lean x.lean --version",
                        "lean x.lean # lean_verify.py", "lake update --help x", "elan show; lake build"):
            self.block(GUARD, command)

    def test_asking_for_the_version_is_allowed(self):
        for command in ("lean --version", "lake --version", "lean --help", "lake -h", "~/.elan/bin/lean --version 2>&1",
                        "which lean && lean --version | head -1", "lean +stable --version", "elan run stable lean --version",
                        "elan show", "elan toolchain list", "command -v lean", "lean --version; lake --version"):
            self.allow(command)

    def test_the_official_script_is_allowed(self):
        script = self.machine.skill / RUNNER
        for command in (f'python3 "{script}" env-check', f'python "{script}" attempt --workspace "{self.workspace}" '
                        "--claim-id P1 --strategy 'lean on lake lemma; then lean harder'",
                        f'cd "{self.workspace}" && python3 "{script}" audit --workspace . | tee outputs/audit.txt'):
            self.allow(command)

    def test_files_and_words_named_lean_are_allowed(self):
        self.put("lean_proofs/EconLean/Proofs.lean")
        for command in ("grep -rn lean docs/", "cat foo.lean", "echo lean proof", "mkdir -p verification/lean",
                        "rg 'lake build' .", "ls lean lake", "echo 'run; lean x.lean'", "cd lean && ls", "ls # lean x.lean",
                        "cat > notes.md <<'EOF'\nlean x.lean\nlake build\nEOF", "git commit -m 'lean: lake update'",
                        "find . -name '*.lean'", "./lean_report.sh", "python3 lean.py", "sed -n 1,5p lean_proofs/EconLean/Proofs.lean",
                        "echo x > lean_proofs/EconLean/Proofs.lean", "case $f in\n lean|lake) echo hi;;\n a|lean) ls;;\nesac",
                        "[[ $x =~ (lean|lake) ]] && echo y", "if [[ $x == (lean|lake) ]]; then ls; fi", "ls lean_proofs/*.(lean|txt)"):
            self.allow(command)


class ChangingMathlib(HookCase):
    """受保护的是 Lean 工具实际选用的那个 Mathlib，不是写死的位置。"""

    INSIDE = ".lake/packages/mathlib/Mathlib/Order/Basic.lean"

    def setUp(self):
        super().setUp()
        self.mathlib = self.mathlib_at(self.machine.mathlib)

    def mathlib_at(self, folder: Path) -> Path:
        self.machine.build_mathlib(folder)
        path = folder / self.INSIDE
        path.parent.mkdir(parents=True)
        path.write_text("theorem x : True := trivial\n", encoding="utf-8")
        return folder

    def assert_protected(self, folder: Path):
        self.block(GUARD, f"rm -rf '{folder}/.lake'")
        self.block_tool(GUARD, "Write", file_path=str(folder / "lakefile.toml"), content="x")

    def assert_not_protected(self, folder: Path):
        self.allow(f"rm -rf '{folder}/.lake'")
        self.allow_tool("Write", file_path=str(folder / "lakefile.toml"), content="x")

    def test_edit_tools(self):
        path = str(self.mathlib / self.INSIDE)
        self.block_tool(GUARD, "Edit", file_path=path, old_string="True", new_string="False")
        self.block_tool(GUARD, "Write", file_path=path, content="x")
        self.block_tool(GUARD, "Write", file_path=str(self.mathlib / "Scratch.lean"), content="#check x")

    def test_terminal(self):
        self.put("Mine.lean")
        for command in (f"echo x > ~/mathlib_project/{self.INSIDE}", "echo x >> ~/mathlib_project/lakefile.toml",
                        "echo x | tee ~/mathlib_project/Scratch.lean", f"rm ~/mathlib_project/{self.INSIDE}",
                        "rm -rf ~/mathlib_project", f"rm -rf '{self.machine.home}'", "mv ~/mathlib_project ~/old",
                        "cp Mine.lean ~/mathlib_project/", "mv Mine.lean ~/mathlib_project/Mine.lean",
                        "sed -i '' 's/x/y/' ~/mathlib_project/lean-toolchain", "cd ~/mathlib_project && rm -rf .lake",
                        "ls && (cd ~/mathlib_project; echo x > a.lean)", "chmod -R u+w ~/mathlib_project", "chown me ~/mathlib_project/lean-toolchain",
                        "truncate -s 0 ~/mathlib_project/lean-toolchain", "rmdir ~/mathlib_project/MathlibProject"):
            self.block(GUARD, command)

    def test_reading_is_allowed(self):
        self.put("outputs/a.md")
        for command in (f"cat ~/mathlib_project/{self.INSIDE}", "grep -rn pow_le_one ~/mathlib_project/.lake > hits.txt",
                        "cp ~/mathlib_project/lean-toolchain lean_proofs/", "cd ~/mathlib_project && ls 2>/dev/null",
                        "ls ~/mathlib_project | tee outputs/list.txt", "echo 'rm -rf ~/mathlib_project'",
                        "rm outputs/a.md", "rm -rf ~/mathlib_project_old", "echo x > ~/mathlib_project.txt",
                        "cd ~/mathlib_project && mkdir -p /tmp/notes", "touch -r ~/mathlib_project/lean-toolchain stamp",
                        "cd ~/mathlib_project && chmod +x /tmp/a.sh"):
            self.allow(command)

    def test_the_same_place_written_differently(self):
        link = self.machine.root / "borrowed"
        link.symlink_to(self.mathlib)
        paths = [f"{link}/a.lean", f"{self.machine.home}/./x/../mathlib_project/a.lean"]
        if Path(str(self.mathlib).upper()).exists():
            paths.append(f"{self.machine.home}/Mathlib_Project/a.lean")
        for path in paths:
            self.block(GUARD, f"echo x > '{path}'")
            self.block_tool(GUARD, "Write", file_path=path, content="x")
        self.allow(f"rm '{link}'")  # 删掉的只是链接

    def test_it_follows_the_settings_the_lean_tool_uses(self):
        in_file = self.mathlib_at(self.machine.root / "from file")
        in_variable = self.mathlib_at(self.machine.root / "from variable")
        self.assert_protected(self.mathlib)
        self.machine.write_settings(in_file)
        self.assert_protected(in_file)
        self.assert_not_protected(self.mathlib)
        self.machine.env["PAI_ECON_LEAN_PROJECT"] = str(in_variable)
        self.assert_protected(in_variable)
        self.assert_not_protected(in_file)
        self.assertEqual(self.machine.which_mathlib(), (0, f"{in_variable}\n"))

    def test_it_searches_from_the_folder_of_the_tool_call(self):
        shutil.rmtree(self.mathlib)
        nearby = self.mathlib_at(self.machine.folder / "lean_proofs")
        self.block(GUARD, "rm -rf lean_proofs/.lake", self.machine.folder)
        self.block_tool(GUARD, "Write", self.machine.folder, file_path=str(nearby / "a.lean"), content="x")

    def test_without_mathlib_nothing_is_protected_but_lean_calls_are_still_blocked(self):
        shutil.rmtree(self.mathlib)
        self.assert_not_protected(self.mathlib)
        self.block(GUARD, "lake update")


class WhenItCannotJudge(HookCase):
    """读不懂、缺东西或自己出错时一律放行，绝不能退出 2。"""

    CALLS = (("Bash", {"command": "lean x.lean"}), ("Bash", {"command": "rm -rf ~/mathlib_project"}),
             ("Bash", {"command": "ls"}), ("Write", {"file_path": "new.md", "content": "x"}))

    def setUp(self):
        super().setUp()
        self.machine.build_mathlib(self.machine.mathlib)

    def assert_everything_passes(self):
        for tool, tool_input in self.CALLS:
            self.allow_tool(tool, **tool_input)

    def breakable_skill(self) -> Path:
        """另一个论文文件夹，里面装着可以随意弄坏的副本。"""
        self.machine.skill = self.machine.root / "other paper/.claude/skills/econ-theory"
        shutil.copytree(installed_skill.get(), self.machine.skill)
        self.block(GUARD, "lean x.lean")  # 弄坏之前，这份副本是有效的
        self.block(GUARD, "rm -rf ~/mathlib_project")
        return self.machine.skill

    def test_input_that_is_not_a_tool_call(self):
        command, = [c for c in skill_entry.commands_for(self.machine.skill, "Bash") if GUARD in c]
        env = {**self.machine.env, "CLAUDE_PROJECT_DIR": str(self.machine.skill.parents[2])}
        for raw in (b"", b"lean x.lean", b"[]", b'{"tool_input": 3}', b'{"tool_input": {}}', b"\xff\xfe",
                    b'{"tool_input": {"command": null}}', b'{"tool_input": {"file_path": 7}}', b'{"command": "lean x.lean"'):
            with self.subTest(raw):
                done = subprocess.run(["/bin/sh", "-c", command], input=raw, env=env, cwd=self.workspace, capture_output=True)
                self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_command_the_shell_could_not_parse_either(self):
        for command in ("lean 'x", 'lean "x', "lean $(", "lean `x", "lean >", ""):
            self.allow(command)

    def test_no_python(self):
        tools = self.machine.root / "bin"
        tools.mkdir()
        for name in ("bash", "dirname"):
            (tools / name).symlink_to(shutil.which(name))
        self.machine.env["PATH"] = str(tools)
        self.assert_everything_passes()

    def test_missing_or_broken_scripts(self):
        hooks = self.breakable_skill() / "scripts/hooks"
        for name in ("guard_lean.py", "shell_commands.py", "tool_call.py"):
            for text in ("raise SystemExit(2)\n", "print('x'); raise SystemExit(2)\n", "这不是 Python\n", None):
                original = (hooks / name).read_bytes()
                (hooks / name).unlink() if text is None else (hooks / name).write_text(text, encoding="utf-8")
                self.assert_everything_passes()
                (hooks / name).write_bytes(original)
        (hooks / GUARD).unlink()
        self.assertNotEqual(self.run_tool("Bash", {"command": "lean x.lean"})[GUARD].exit_code, 2)

    def test_a_broken_lean_tool_does_not_stop_the_other_half(self):
        tool = self.breakable_skill() / "scripts/lean_verification/runner/econlean_env.py"
        for text in ("raise SystemExit(2)\n", "这不是 Python\n", None):
            tool.unlink() if text is None else tool.write_text(text, encoding="utf-8")
            self.block(GUARD, "lean x.lean")
            self.allow("rm -rf ~/mathlib_project")

    def test_it_leaves_nothing_behind(self):
        self.block(GUARD, "lean x.lean")
        self.block(GUARD, "rm -rf ~/mathlib_project")
        self.assertFalse(list(installed_skill.get().rglob("__pycache__")))
        self.assertFalse(self.machine.cache.exists())


class Messages(HookCase):
    def test_the_suggested_command_really_runs(self):
        self.machine.install_lean()
        text = self.block(GUARD, "lean x.lean")
        self.assertIn("not absolute protection", text)
        suggested, = [line.strip() for line in text.splitlines() if line.endswith("env-check")]
        done = subprocess.run(["/bin/sh", "-c", suggested], env=self.machine.env, cwd=self.workspace, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('"AVAILABLE"', done.stdout)

    def test_mathlib(self):
        self.machine.build_mathlib(self.machine.mathlib)
        text = self.block(GUARD, "echo x > ~/mathlib_project/a.lean")
        self.assertIn(str(self.machine.mathlib / "a.lean"), text)
        self.assertIn("read-only", text)


if __name__ == "__main__":
    unittest.main()
