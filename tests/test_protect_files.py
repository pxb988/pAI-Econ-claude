"""拦住对原始想法和证据的误改，不挡正常追加（规格判断标准表里与这两类文件有关的行）。

全部通过装好的 skill、按 Claude Code 的方式触发 hook。每个用例都有自己的研究工作区，路径含空格。
"""

import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

import installed_skill
import skill_entry

IDEA = "initial_context/hypothesis.md"
DERIVATION = "verification/derivations/P_C5.md"
EVIDENCE = (DERIVATION, "verification/counterexamples/P_C5.py", "verification/numerical/V1_optimality.md")
RECORDED = "# 推导\n\n第一步：令 x > 0。\n\n第二步：结论成立。\n"


class HookCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="my paper ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.workspace = self.root / "Exploration/Project_001_Test"
        self.workspace.mkdir(parents=True)
        self.env = installed_skill.shared().env
        self.skill = installed_skill.get()

    def put(self, name: str, text: str = RECORDED) -> Path:
        path = self.workspace / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_tool(self, tool: str, cwd=None, **tool_input):
        return skill_entry.run_hooks(self.skill, self.env, tool, tool_input, cwd or self.workspace)

    def assert_allowed(self, tool: str, cwd=None, **tool_input):
        results = self.run_tool(tool, cwd, **tool_input)
        self.assertTrue(results)
        for result in results:
            self.assertEqual(result.exit_code, 0, f"{tool_input}\n{result.stderr}")

    def assert_blocked(self, tool: str, cwd=None, **tool_input) -> str:
        """拦截只能来自 protect-files.sh；返回给 Claude 的提示。"""
        for result in self.run_tool(tool, cwd, **tool_input):
            if "protect-files.sh" in result.command:
                self.assertEqual(result.exit_code, 2, f"应当拦下：{tool_input}\n{result.stderr}")
                return result.stderr
        self.fail("protect-files.sh 没有运行")


class EditTools(HookCase):
    def test_new_files_are_allowed(self):
        for name in (IDEA, *EVIDENCE):
            with self.subTest(name):
                self.assert_allowed("Write", file_path=str(self.workspace / name), content="新内容\n")

    def test_existing_idea_cannot_be_changed(self):
        path = str(self.put(IDEA, "原始想法\n"))
        self.assert_blocked("Write", file_path=path, content="另一个想法\n")
        self.assert_blocked("Write", file_path=path, content="原始想法\n补充\n")
        self.assert_blocked("Edit", file_path=path, old_string="原始想法", new_string="原始想法\n补充")

    def test_adding_to_evidence_is_allowed(self):
        for name in EVIDENCE:
            path = str(self.put(name))
            with self.subTest(name):
                self.assert_allowed("Edit", file_path=path, old_string="第二步：结论成立。\n",
                                    new_string="第二步：结论成立。\n\n## 闸门 4\n\n核对一致。\n")
                self.assert_allowed("Edit", file_path=path, old_string="第二步：结论成立。",
                                    new_string="补一步。\n\n第二步：结论成立。")
                self.assert_allowed("Write", file_path=path, content=RECORDED + "\n## 闸门 4\n")

    def test_rewriting_evidence_is_blocked(self):
        for name in EVIDENCE:
            path = str(self.put(name))
            with self.subTest(name):
                self.assert_blocked("Edit", file_path=path, old_string="结论成立", new_string="结论不成立")
                self.assert_blocked("Edit", file_path=path, old_string="第一步：令 x > 0。\n", new_string="")
                self.assert_blocked("Write", file_path=path, content="# 新的推导\n")

    def test_words_slipped_into_a_recorded_line_are_a_rewrite(self):
        path = str(self.put(DERIVATION))
        self.assert_blocked("Edit", file_path=path, old_string="结论成立", new_string="结论成立，仅当 x > 1")
        self.assert_blocked("Write", file_path=path, content="其实不对：" + RECORDED)
        path = str(self.put(DERIVATION, "结论成立"))  # 末尾没有换行
        self.assert_blocked("Edit", file_path=path, old_string="结论成立", new_string="结论成立，仅当 x > 1")
        self.assert_allowed("Edit", file_path=path, old_string="结论成立", new_string="结论成立\n\n## 闸门 4\n")

    def test_an_empty_evidence_file_can_be_filled(self):
        self.assert_allowed("Write", file_path=str(self.put(DERIVATION, "")), content="推导\n")

    def test_replace_all_that_only_adds_lines_is_allowed(self):
        path = str(self.put(DERIVATION, "同一行\n\n同一行\n"))
        self.assert_allowed("Edit", file_path=path, old_string="同一行", new_string="同一行\n注", replace_all=True)
        self.assert_blocked("Edit", file_path=path, old_string="同一行", new_string="改掉", replace_all=True)

    def test_other_workspace_files_are_not_protected(self):
        path = str(self.put("outputs/candidate_propositions.md"))
        self.assert_allowed("Write", file_path=path, content="重写\n")
        self.assert_allowed("Edit", file_path=path, old_string="结论成立", new_string="结论不成立")


class Terminal(HookCase):
    """终端写法。命令都在工作区目录里运行，用相对路径。"""

    def allow(self, command: str, cwd=None):
        with self.subTest(command):
            self.assert_allowed("Bash", cwd, command=command)

    def block(self, command: str, cwd=None) -> str:
        with self.subTest(command):
            return self.assert_blocked("Bash", cwd, command=command)

    def test_new_files_are_allowed(self):
        for name in (IDEA, *EVIDENCE):
            self.allow(f"mkdir -p {Path(name).parent} && cat > {name} <<'EOF'\n新内容\nEOF")
            self.allow(f"printf 'x' | tee {name}")
            self.allow(f"cp /etc/hosts {name}")

    def test_existing_idea_cannot_be_changed(self):
        self.put(IDEA)
        self.put("draft.md")
        for command in (f"echo x > {IDEA}", f"echo x >> {IDEA}", f"echo x >| {IDEA}", f"echo x &> {IDEA}", f"> {IDEA}",
                        f"echo x | tee {IDEA}", f"echo x | tee -a {IDEA}", f"rm {IDEA}", f"rm -f -- {IDEA}",
                        f"mv {IDEA} old.md", f"mv draft.md {IDEA}", f"mv draft.md {Path(IDEA).parent}/hypothesis.md",
                        f"cp draft.md {IDEA}", f"sed -i '' 's/x/y/' {IDEA}", f"sed -i 's/x/y/' {IDEA}",
                        f"sed -i.bak -e 's/x/y/' {IDEA}", f"sed -E -i '' 's/x/y/' {IDEA}"):
            self.block(command)

    def test_adding_to_evidence_is_allowed(self):
        for name in EVIDENCE:
            self.put(name)
            self.allow(f"echo '## 闸门 4' >> {name}")
            self.allow(f"echo '## 闸门 4' | tee -a {name}")
            self.allow(f"echo '## 闸门 4' | tee --append {name} > /dev/null")
            self.allow(f"cat >> {name} <<'EOF'\n\n## 闸门 4\n\n若 x > 0，则 rm {name} 只是文字；it's fine `\nEOF")

    def test_rewriting_evidence_is_blocked(self):
        for name in EVIDENCE:
            self.put(name)
            for command in (f"echo x > {name}", f"echo x | tee {name}", f"rm {name}", f"mv {name} old.md",
                            f"cp /etc/hosts {name}", f"mv /etc/hosts {name}", f"sed -i '' 's/x/y/' {name}"):
                self.block(command)

    def test_an_empty_evidence_file_has_nothing_to_lose(self):
        self.put(DERIVATION, "")
        self.allow(f"cat > {DERIVATION} <<'EOF'\n推导\nEOF")

    def test_copying_from_a_protected_file_is_allowed(self):
        self.put(IDEA)
        self.put(DERIVATION)
        self.allow(f"cp {IDEA} {DERIVATION} /tmp/")
        self.allow(f"cat {DERIVATION} > /tmp/copy.md")
        self.allow(f"sed 's/x/y/' {DERIVATION} > verification/derivations/P_C5_v2.md")

    def test_reading_or_mentioning_is_allowed(self):
        self.put(IDEA)
        self.put(DERIVATION)
        for command in (f"cat {IDEA}", f"grep -n x {DERIVATION} 2>/dev/null", f"wc -l < {DERIVATION}",
                        f"echo 'rm {IDEA}'", f'echo "x > {IDEA}"', f"ls # rm {IDEA}", f"diff <(cat {IDEA}) {DERIVATION}",
                        f"git commit -m \"$(cat <<'EOF'\n说明：不要 rm {IDEA}，也不要 > {IDEA}\nEOF\n)\"",
                        f"python3 -c 'print(1 > 0)' {DERIVATION} 2>&1", f"sed -n '1,5p' {DERIVATION}", f"touch {DERIVATION}"):
            self.allow(command)

    def test_one_bad_part_blocks_the_whole_command(self):
        self.put(IDEA)
        for command in (f"ls && rm {IDEA}", f"ls; rm {IDEA}", f"ls\nrm {IDEA}", f"ls | tee {IDEA}", f"ls & rm {IDEA}",
                        f"false || rm {IDEA}", f"(ls; rm {IDEA})", f"{{ ls; rm {IDEA}; }}", f'echo "$(rm {IDEA})"',
                        f"echo `rm {IDEA}`", f"if true; then rm {IDEA}; fi", f"{{ ls; pwd; }} > {IDEA}",
                        f"cat > notes.md <<'EOF'\n正文\nEOF\nrm {IDEA}", f"x=$((1 << 2)); rm {IDEA}",
                        f"while read -r f; do ls; done < <(ls); rm {IDEA}", f"cat < <(rm {IDEA})",
                        f"files=(a b); files+=(c); rm {IDEA}", f"case $x in a) ls;; b) rm {IDEA};; esac",
                        f"(for x in 1 2; do case $x in 1) ls;; esac; done; cd /tmp; ls); rm {IDEA}"):
            self.block(command)

    def test_the_program_is_found_behind_a_prefix(self):
        self.put(IDEA)
        for command in (f"/bin/rm {IDEA}", f"LANG=C rm {IDEA}", f"env LANG=C rm {IDEA}", f"sudo -u me rm {IDEA}",
                        f"command rm {IDEA}", f"timeout 5 rm {IDEA}", f"nohup rm {IDEA}", f"\\rm {IDEA}",
                        f"bash -c 'rm {IDEA}'", f"zsh -lc 'ls && rm {IDEA}'", f"eval 'rm {IDEA}'"):
            self.block(command)

    def test_a_folder_that_holds_protected_files(self):
        self.put(IDEA)
        self.put(DERIVATION)
        (self.workspace / "verification/numerical").mkdir()
        (self.workspace / "outputs").mkdir()
        self.put("verification/counterexamples/__pycache__/search.pyc")
        for command in ("rm -rf initial_context", "rm -rf verification/derivations/", "rm -rf verification",
                        "mv verification old", f"rm -rf '{self.workspace}'", "rm verification/derivations/*.md"):
            self.block(command)
        self.block("rm -rf Exploration", self.root)
        self.allow("rm -rf verification/numerical outputs")
        self.allow("rm -rf verification/counterexamples/__pycache__")
        self.allow("rm outputs/*.md")

    def test_moving_or_copying_into_a_folder(self):
        self.put(DERIVATION)
        self.put("P_C5.md")
        self.put("P_C6.md")
        for command in ("cp P_C5.md verification/derivations", "mv P_C6.md P_C5.md verification/derivations/"):
            self.block(command)
        self.allow("mv P_C6.md verification/derivations/")

    def test_copying_a_whole_folder_over_evidence(self):
        self.put(DERIVATION)
        self.put("draft/derivations/P_C5.md", "另一份\n")
        self.put("other/derivations/P_C9.md")
        for command in ("cp -R draft/derivations verification/", "cp -R draft/derivations/ verification/derivations/",
                        "cp -r draft/derivations/. verification/derivations"):
            self.block(command)
        self.allow("cp -R other/derivations verification/")
        self.allow("cp -R verification/derivations draft/")

    def test_several_files_named_at_once(self):
        self.put(DERIVATION)
        self.put("outputs/a.md")
        for command in ("rm verification/derivations/{P_C4,P_C5}.md", "rm {outputs/a,verification/derivations/{P_C4,P_C5}}.md",
                        "for f in verification/derivations/*.md; do sed -i '' 's/x/y/' \"$f\"; done",
                        "for name in P_C4 P_C5\ndo\n  rm verification/derivations/$name.md\ndone",
                        "for d in outputs verification; do for f in a P_C5; do ls; rm $d/derivations/$f.md; done; done",
                        f"if true; then for f in x; do ls; done; rm {DERIVATION}; fi"):
            self.block(command)
        for command in ("rm outputs/{a,b}.md", "for f in outputs/*.md; do rm \"$f\"; done; echo $f",
                        "for f in verification/derivations/*.md; do echo note >> \"$f\"; cat $f; done",
                        "for f in $(ls); do rm \"$f\"; done"):
            self.allow(command)


class SameFileWrittenDifferently(HookCase):
    """按文件的真实位置判断，换一种路径写法也是同一个文件。"""

    def assert_recognized(self, idea: str, derivation: str, cwd=None):
        """两类文件、编辑工具和终端各测一遍；追加证据始终放行。"""
        with self.subTest(idea):
            self.assert_blocked("Write", cwd, file_path=idea, content="x\n")
            self.assert_blocked("Bash", cwd, command=f"echo x >> '{idea}'")
            self.assert_blocked("Bash", cwd, command=f"rm '{idea}'")
        with self.subTest(derivation):
            self.assert_blocked("Edit", cwd, file_path=derivation, old_string="结论成立", new_string="x")
            self.assert_blocked("Bash", cwd, command=f"echo x > '{derivation}'")
            self.assert_blocked("Bash", cwd, command=f"mv '{derivation}' /tmp/")
            self.assert_allowed("Edit", cwd, file_path=derivation, old_string="结论成立。\n", new_string="结论成立。\n注\n")
            self.assert_allowed("Bash", cwd, command=f"echo x >> '{derivation}'")

    def setUp(self):
        super().setUp()
        self.put(IDEA)
        self.put(DERIVATION)
        self.put("outputs/notes.md")

    def test_dots_and_doubled_slashes(self):
        for prefix in ("./", "outputs/../", ".//", "../Project_001_Test/"):
            self.assert_recognized(f"{self.workspace}/{prefix}{IDEA}", f"{self.workspace}/{prefix}{DERIVATION}")
            self.assert_recognized(prefix + IDEA, prefix + DERIVATION)

    def test_different_case(self):
        if not (self.workspace / IDEA.upper()).exists():
            self.skipTest("这个磁盘区分文件名大小写")
        self.assert_recognized("Initial_Context/Hypothesis.MD", "VERIFICATION/Derivations/p_c5.md")

    def test_relative_to_another_folder(self):
        self.assert_recognized("hypothesis.md", "../verification/derivations/P_C5.md", self.workspace / "initial_context")

    def test_symlinked_folder(self):
        (self.root / "current").symlink_to(self.workspace)
        (self.root / "context").symlink_to(self.workspace / "initial_context")
        (self.root / "proofs").symlink_to(self.workspace / "verification/derivations")
        self.assert_recognized(f"{self.root}/current/{IDEA}", f"{self.root}/current/{DERIVATION}")
        self.assert_recognized(f"{self.root}/context/hypothesis.md", f"{self.root}/proofs/P_C5.md")

    def test_a_link_to_the_file_itself(self):
        link = self.workspace / "idea.md"
        link.symlink_to(self.workspace / IDEA)
        self.assert_blocked("Write", file_path=str(link), content="x\n")
        self.assert_blocked("Bash", command="echo x > idea.md")
        self.assert_allowed("Bash", command="rm idea.md")  # 删掉的只是链接

    def test_a_protected_file_stored_elsewhere(self):
        real = self.root / "ideas.md"
        real.write_text("原始想法\n", encoding="utf-8")
        idea = self.workspace / IDEA
        idea.unlink()
        idea.symlink_to(real)
        self.assert_blocked("Write", file_path=str(idea), content="x\n")
        self.assert_blocked("Bash", command=f"echo x > {IDEA}")
        self.assert_blocked("Bash", command=f"rm {IDEA}")

    def test_paths_built_inside_the_command(self):
        folder = "Exploration/Project_001_Test"
        for command in (f"cd {folder} && rm {IDEA}", f"cd {folder}/initial_context; echo x > hypothesis.md",
                        f"(cd /tmp) && rm {folder}/{IDEA}", f'W={folder}; rm "$W/{IDEA}"',
                        f'W="$(pwd)/{folder}"\necho x > "${{W}}/{IDEA}"', f"export W={folder} && rm $W/{IDEA}",
                        f'W="$PWD/{folder}" && cd "$W" && rm {IDEA}', f"rm {folder}/initial_context/hypo*",
                        f'rm "{self.workspace}/{IDEA}"', f"rm {str(self.workspace / IDEA).replace(' ', chr(92) + ' ')}"):
            with self.subTest(command):
                self.assert_blocked("Bash", self.root, command=command)

    def test_a_folder_change_does_not_leak_or_get_guessed(self):
        for command in (f"cd /tmp && rm {IDEA}", f'cd "$NOWHERE_SET" && rm {IDEA}', f'rm "$NOWHERE_SET/{IDEA}"',
                        f"W=/tmp; rm $W/{IDEA}"):
            with self.subTest(command):
                self.assert_allowed("Bash", command=command)

    def test_a_new_file_whose_folder_does_not_exist_yet(self):
        new = self.root / "Exploration/Project_002_New"
        self.assert_allowed("Write", file_path=str(new / IDEA), content="想法\n")
        self.assert_allowed("Bash", command=f"mkdir -p '{new}/initial_context' && echo x > '{new / IDEA}'")


class WhenItCannotJudge(HookCase):
    """读不懂、缺东西或自己出错时一律放行，绝不能退出 2。"""

    def setUp(self):
        super().setUp()
        self.idea = str(self.put(IDEA))

    def broken_skill(self) -> Path:
        """另一个论文文件夹，里面装着可以随意弄坏的副本。"""
        self.skill = self.root / "other paper/.claude/skills/econ-theory"
        shutil.copytree(installed_skill.get(), self.skill)
        return self.skill

    def assert_everything_passes(self):
        for tool, tool_input in (("Write", {"file_path": self.idea, "content": "x"}), ("Bash", {"command": f"rm '{self.idea}'"}),
                                 ("Write", {"file_path": str(self.root / "new.md"), "content": "x"})):
            self.assert_allowed(tool, **tool_input)

    def test_input_that_is_not_a_tool_call(self):
        command, = [c for c in skill_entry.commands_for(self.skill, "Bash") if "protect-files.sh" in c]
        env = {**self.env, "CLAUDE_PROJECT_DIR": str(installed_skill.shared().paper)}
        for raw in (b"", b"not json", b"[]", b"null", b'{"tool_input": 3}', b'{"tool_input": {}}', b"\xff\xfe",
                    b'{"tool_input": {"command": null}}', b'{"tool_input": {"file_path": 7}}', b'{"tool_name": "Write"'):
            with self.subTest(raw):
                done = subprocess.run(["/bin/sh", "-c", command], input=raw, env=env, cwd=self.workspace, capture_output=True)
                self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_command_the_shell_could_not_parse_either(self):
        for command in (f"rm {IDEA} 'x", f'rm {IDEA} "x', f"rm {IDEA} $(", f"rm {IDEA} `x", f"rm {IDEA} >", f"((rm {IDEA}", ""):
            with self.subTest(command):
                self.assert_allowed("Bash", command=command)

    def test_an_edit_with_missing_fields_or_an_impossible_path(self):
        self.put(DERIVATION)
        self.assert_allowed("Edit", file_path=str(self.workspace / DERIVATION))
        self.assert_allowed("Write", file_path="bad\0path", content="x")

    def test_no_python(self):
        tools = self.root / "bin"
        tools.mkdir()
        for name in ("bash", "cat", "dirname", "grep", "head", "jq", "sed", "tr"):
            (tools / name).symlink_to(shutil.which(name))
        self.env = {**self.env, "PATH": str(tools)}
        self.assert_everything_passes()

    def test_missing_or_broken_helper_scripts(self):
        hooks = self.broken_skill() / "scripts/hooks"
        self.assert_blocked("Write", file_path=self.idea, content="x")  # 弄坏之前，这份副本是有效的
        for name in ("shell_commands.py", "protect_files.py"):
            for text in ("raise SystemExit(2)\n", "print('x'); raise SystemExit(2)\n", "这不是 Python\n", None):
                original = (hooks / name).read_bytes()
                (hooks / name).unlink() if text is None else (hooks / name).write_text(text, encoding="utf-8")
                with self.subTest(name, text=text):
                    self.assert_everything_passes()
                (hooks / name).write_bytes(original)
        (hooks / "protect-files.sh").unlink()
        for result in self.run_tool("Bash", command=f"rm {IDEA}"):
            self.assertNotEqual(result.exit_code, 2)  # bash 找不到脚本时是 127，Claude Code 照常执行

    def test_it_gives_up_before_claude_code_does(self):
        """登记的超时是 5 秒。用互相指向的链接造一个走不完的文件夹。"""
        maze = self.workspace / "maze"
        maze.mkdir()
        for name in "abc":
            (maze / name).symlink_to(maze)
        start = time.monotonic()
        self.assert_allowed("Bash", command="rm maze/**/nothing.md")
        self.assertLess(time.monotonic() - start, 4)

    def test_long_text_is_not_slow(self):
        self.put(DERIVATION)
        text = "若 `x > 0`，则 $f(x) > 0$；it's \"fine\"。\n" * 10_000
        start = time.monotonic()
        self.assert_allowed("Bash", command=f"cat >> {DERIVATION} <<'EOF'\n{text}EOF")
        self.assertLess(time.monotonic() - start, 2)

    def test_running_it_leaves_nothing_in_the_installed_skill(self):
        self.assert_blocked("Bash", command=f"rm {IDEA}")
        self.assertFalse(list(installed_skill.get().rglob("__pycache__")))


class Messages(HookCase):
    """提示要说清楚拦了什么、该怎么做，并写明不是绝对保护。"""

    def test_idea(self):
        path = self.put(IDEA)
        for text in (self.assert_blocked("Write", file_path=str(path), content="x"), self.assert_blocked("Bash", command=f"rm {IDEA}")):
            self.assertIn(str(path), text)
            self.assertIn("logs/stage-log.md", text)
            self.assertIn("not absolute protection", text)

    def test_evidence(self):
        path = self.put(DERIVATION)
        for text in (self.assert_blocked("Write", file_path=str(path), content="x"), self.assert_blocked("Bash", command=f"rm {DERIVATION}")):
            self.assertIn(str(path), text)
            for advice in ("Edit", "`>>`", "`tee -a`", "new file", "verification_record.json", "not absolute protection"):
                self.assertIn(advice, text)


class LockedLeanStatements(HookCase):
    """原有的第三条规则（锁定后的 Lean 命题文件）保持不变。"""

    def test_only_locked_statement_files_are_blocked(self):
        for name in ("ModelDefinitions.lean", "ApprovedStatements.lean"):
            path = str(self.put(f"lean_proofs/EconLean/{name}"))
            self.assert_allowed("Edit", file_path=path, old_string="x", new_string="y")
        self.put("verification/lean/statement_lock.json", "{}")
        for name in ("ModelDefinitions.lean", "ApprovedStatements.lean"):
            path = str(self.workspace / f"lean_proofs/EconLean/{name}")
            self.assertIn("locked by a Stage 7a", self.assert_blocked("Edit", file_path=path, old_string="x", new_string="y"))
        self.assert_allowed("Write", file_path=str(self.workspace / "lean_proofs/EconLean/Proofs.lean"), content="x")


class AcrossTheRealStages(HookCase):
    """阶段 7 写推导，闸门 4 在同一个文件里补一节，之后谁也改不掉第一节。"""

    STAGE_7 = "# P_C5 推导\n\n一阶条件给出 $x^* = a/2$。\n"

    def write(self, path: Path, content: str):
        self.assert_allowed("Write", file_path=str(path), content=content)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def edit(self, path: Path, old: str, new: str):
        self.assert_allowed("Edit", file_path=str(path), old_string=old, new_string=new)
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def terminal(self, command: str):
        self.assert_allowed("Bash", command=command)
        subprocess.run(["bash", "-c", command], cwd=self.workspace, check=True)

    def test_stage_7_then_gate_4_then_a_rewrite(self):
        path = self.workspace / DERIVATION
        self.write(path, self.STAGE_7)
        last = "一阶条件给出 $x^* = a/2$。"
        self.edit(path, last, last + "\n\n## Gate 4\n\n独立重算，结果一致。")
        self.terminal(f"cat >> {DERIVATION} <<'EOF'\n\n## Gate 4R\n\n修订后复核，若 a > 0 仍成立。\nEOF")
        recorded = path.read_text(encoding="utf-8")
        self.assertTrue(recorded.startswith(self.STAGE_7))
        self.assertIn("## Gate 4R", recorded)

        self.assert_blocked("Edit", file_path=str(path), old_string="a/2", new_string="a/3")
        self.assert_blocked("Bash", command=f"sed -i '' 's#a/2#a/3#' {DERIVATION}")
        self.write(path.with_name("P_C5_v2.md"), recorded.replace("a/2", "a/3"))


if __name__ == "__main__":
    unittest.main()
