"""拦住对已锁定的 Lean 命题和 Lean 工具记录的手工改动（规格判断标准表里的对应行）。

测法与 test_guard_lean.py 相同：装好的 skill、替身电脑，命令只交给 hook 判断，不执行。
"""

import unittest

import test_guard_lean
from test_guard_lean import PROTECT


class LockedStatements(test_guard_lean.HookCase):
    """锁定后不能改命题文件，解除锁定后可以。锁由真正的 Lean 工具加上和解除。"""

    LEAN = "lean_proofs/EconLean"
    FILES = ("ModelDefinitions.lean", "ApprovedStatements.lean")

    def lean_tool(self, command: str, *args: str):
        ran = self.machine.run(command, "--workspace", str(self.workspace), *args)
        self.assertEqual(ran.exit_code, 0, ran.output)

    def setUp(self):
        super().setUp()
        self.machine.install_lean()
        self.lean_tool("init")
        for name in self.FILES:
            self.assertTrue((self.workspace / self.LEAN / name).is_file())
        self.put("draft/ApprovedStatements.lean", "def P0_stmt : Prop := True\n")

    def lock(self):
        self.lean_tool("lock", "--approved-by", "human:tester", "--response", "APPROVE")

    def each_way_to_change(self):
        for name in self.FILES:
            path = f"{self.LEAN}/{name}"
            yield "Edit", {"file_path": str(self.workspace / path), "old_string": "namespace", "new_string": "x"}
            yield "Write", {"file_path": str(self.workspace / path), "content": "x"}
            for command in (f"echo x > {path}", f"echo x >> {path}", f"echo x | tee -a {path}", f"rm {path}",
                            f"mv {path} old.lean", f"cp draft/ApprovedStatements.lean {path}",
                            f"mv draft/ApprovedStatements.lean {path}", f"sed -i '' 's/x/y/' {path}"):
                yield "Bash", {"command": command}
        for command in ("rm -rf lean_proofs", "mv lean_proofs/EconLean old", f"cp draft/*.lean {self.LEAN}/",
                        f"cd {self.LEAN} && echo x > ApprovedStatements.lean", f"echo x > ./{self.LEAN}/../EconLean/ModelDefinitions.lean"):
            yield "Bash", {"command": command}

    def test_locked_then_unlocked(self):
        for tool, tool_input in self.each_way_to_change():
            self.allow_tool(tool, **tool_input)
        self.lock()
        for tool, tool_input in self.each_way_to_change():
            message = self.block_tool(PROTECT, tool, **tool_input)
            self.assertIn("locked by a Stage 7a formalization approval", message)
        self.lean_tool("unlock", "--approved-by", "human:tester", "--response", "可以修订命题")
        for tool, tool_input in self.each_way_to_change():
            self.allow_tool(tool, **tool_input)

    def test_the_proof_stays_editable_while_locked(self):
        self.lock()
        proof = f"{self.LEAN}/Proofs.lean"
        self.allow_tool("Edit", file_path=str(self.workspace / proof), old_string="namespace", new_string="x")
        for command in (f"echo x >> {proof}", f"cat {self.LEAN}/ApprovedStatements.lean", f"cp {self.LEAN}/*.lean draft/",
                        f"sed -i '' 's/x/y/' {proof}", "rm -rf lean_proofs/build", f"echo x >> {self.LEAN}/VerificationAudit.lean"):
            self.allow(command)

    def test_another_workspace_is_not_locked(self):
        self.lock()
        other = self.machine.folder / "Exploration/Project_002_Other" / self.LEAN / self.FILES[0]
        self.allow_tool("Write", file_path=str(other), content="x")
        self.allow(f"echo x > '{other}'")


class LeanRecords(test_guard_lean.HookCase):
    """次数、命题锁和状态只由 Lean 工具写，手工改或凭空造一份都不行；搜索日志可以追加。"""

    FOLDER = "verification/lean"
    NAMES = ("lean_budget.json", "statement_lock.json", "statement_lock_released.json",
             "lean_verification_status.json")

    def test_changing_a_record_is_blocked(self):
        self.put("draft.json", "{}")
        for name in self.NAMES:
            path = str(self.put(f"{self.FOLDER}/{name}", "{}\n").relative_to(self.workspace))
            self.block_tool(PROTECT, "Edit", file_path=str(self.workspace / path), old_string="{}", new_string="{ }")
            self.block_tool(PROTECT, "Write", file_path=str(self.workspace / path), content="{}")
            for command in (f"echo x > {path}", f"echo x >> {path}", f"echo x | tee {path}", f"rm -f {path}",
                            f"mv {path} old.json", f"cp draft.json {path}", f"mv draft.json {path}",
                            f"sed -i '' 's/5/9/' {path}", f"ls && echo x > ./{path}", f"cd verification; echo x > lean/{name}"):
                self.block(PROTECT, command)
        for command in ("rm -rf verification/lean", "mv verification/lean /tmp/", f"rm {self.FOLDER}/*.json"):
            self.block(PROTECT, command)

    def test_making_one_up_is_blocked(self):
        for name in self.NAMES:
            path = f"{self.FOLDER}/{name}"
            self.block_tool(PROTECT, "Write", file_path=str(self.workspace / path), content='{"status": "VERIFIED"}')
            self.block(PROTECT, f"mkdir -p {self.FOLDER} && echo x > {path}")

    def test_the_search_log_can_be_added_to_but_not_rewritten(self):
        """07a 要求 Claude 把目标和候选引理记进日志；工具只往里写，不拿它判断状态。"""
        path = f"{self.FOLDER}/lean_proof_search_log.jsonl"
        file = str(self.put(path, '{"event": "attempt"}\n'))
        self.allow(f"echo '{{\"goal\": \"x\"}}' >> {path}")
        self.allow_tool("Edit", file_path=file, old_string='{"event": "attempt"}\n', new_string='{"event": "attempt"}\n{"goal": "x"}\n')
        self.block_tool(PROTECT, "Edit", file_path=file, old_string="attempt", new_string="audit")
        self.block_tool(PROTECT, "Write", file_path=file, content="{}\n")
        for command in (f"echo x > {path}", f"echo x | tee {path}", f"rm {path}", f"mv {path} old", f"cp /etc/hosts {path}",
                        f"mv /etc/hosts {path}", f"sed -i '' 's/x/y/' {path}"):
            self.block(PROTECT, command)

    def test_the_same_record_written_differently(self):
        self.put(f"{self.FOLDER}/lean_budget.json")
        (self.workspace / "records").symlink_to(self.workspace / self.FOLDER)
        paths = ["records/lean_budget.json"]
        if (self.workspace / "VERIFICATION").exists():
            paths.append("Verification/Lean/LEAN_BUDGET.json")
        for path in paths:
            self.block(PROTECT, f"echo x > {path}")
            self.block_tool(PROTECT, "Write", file_path=str(self.workspace / path), content="x")

    def test_reading_and_neighbours_are_allowed(self):
        for name in self.NAMES:
            self.put(f"{self.FOLDER}/{name}", "{}\n")
        for command in (f"cat {self.FOLDER}/*.json", f"jq .claims {self.FOLDER}/lean_budget.json > /tmp/claims.json",
                        f"cp {self.FOLDER}/lean_budget.json /tmp/", f"mkdir -p {self.FOLDER}", f"echo x > {self.FOLDER}/notes.md",
                        "echo x > outputs_lean_budget.json", f"echo '{self.FOLDER}/lean_budget.json > x'"):
            self.allow(command)
        self.allow_tool("Write", file_path=str(self.workspace / "outputs/lean_verification_report.md"), content="x")

    def test_copying_a_whole_workspace_is_allowed(self):
        self.put(f"{self.FOLDER}/lean_budget.json")
        (self.machine.folder / "backup").mkdir()
        for target in ("backup/", "Exploration/Project_001_Copy"):
            self.allow(f"cp -R Exploration/Project_001_Test {target}", self.machine.folder)


if __name__ == "__main__":
    unittest.main()
