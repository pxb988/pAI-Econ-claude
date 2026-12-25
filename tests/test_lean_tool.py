"""Lean 工具：设置和缓存的位置、环境检查、次数、命题锁和状态。

不依赖真实 Lean。每个测试都有自己的临时用户目录，里面是替身的 `lake`、`lean` 和 Mathlib
项目，然后像流程那样运行装好的 `lean_verify.py`，只看输出、退出码和它留下的文件。
替身的输出格式抄自真实的 Lean 4.37.0-rc2；测试里的 Lean 文件本身也是合法的 Lean。
"""

import atexit
import functools
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import NamedTuple

import installed_skill

TOOLCHAIN = "leanprover/lean4:v4.37.0-rc2"
MATHLIB_REV = "0c200c9b54fe785fbaeea52be8f47c60245788bc"

# 真实的 `lake env printenv LEAN_PATH` 会列出项目里每个依赖的编译目录。
LAKE = """
import pathlib, sys
if sys.argv[1:] != ["env", "printenv", "LEAN_PATH"]:
    sys.exit("替身 lake 只认 env printenv LEAN_PATH，收到：" + " ".join(sys.argv[1:]))
here = pathlib.Path.cwd()
packages = sorted((here / ".lake/packages").iterdir())
print(":".join(str(p / ".lake/build/lib/lean") for p in [*packages, here]))
"""

# 识别三种写法：`fail "…"` 报错，`#print axioms X` 列公理，其余视为通过并写出 olean。
LEAN = """
import json, pathlib, re, sys
args = sys.argv[1:]
if args == ["--version"]:
    print("Lean (version VERSION, arm64-apple-darwin24.6.0, commit 97c12b4b3a30da846df0acb6ea9bedffa21428ea, Release)")
    sys.exit()
def say(severity, kind, data):
    print(json.dumps({"caption": "", "data": data, "fileName": args[-1], "kind": kind,
                      "pos": {"column": 0, "line": 1}, "severity": severity}, ensure_ascii=False))
code = re.sub(r"/-.*?-/", "", pathlib.Path(args[-1]).read_text(encoding="utf-8"), flags=re.S)
failed = re.search(r'fail "([^"]*)"', code)
if failed:
    say("error", "[anonymous]", failed.group(1))
    sys.exit(1)
for name in re.findall(r"^#print axioms (\\w+)", code, re.M):
    say("information", "[anonymous]", f"'EconLean.{name}' depends on axioms: [propext, Classical.choice, Quot.sound]")
if "-o" in args:
    pathlib.Path(args[args.index("-o") + 1]).write_bytes(b"olean")
"""


@functools.lru_cache(maxsize=None)
def program(source: str) -> Path:
    """写出一个替身程序。整个进程共用一份：macOS 对每个新的可执行文件都要先检查一遍，很慢。"""
    folder = Path(tempfile.mkdtemp(prefix="econ-theory-programs-"))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    (folder / "main.py").write_text(source, encoding="utf-8")
    run = folder / "run"
    run.write_text(
        f'#!/bin/sh\nexec {shlex.quote(sys.executable)} -I {shlex.quote(str(folder / "main.py"))} "$@"\n', encoding="utf-8")
    run.chmod(0o755)
    return run


class Ran(NamedTuple):
    exit_code: int
    output: dict


class Machine:
    """一台只有替身 Lean 的电脑。所有路径都带空格。"""

    def __init__(self, root: Path, home: Path | None = None, skill: Path | None = None) -> None:
        self.root = root
        self.home = home or root / "some one"
        self.folder = root / "my paper"
        self.skill = skill or self.folder / ".claude/skills/econ-theory"
        if skill is None:
            shutil.copytree(installed_skill.get(), self.skill)
        self.settings = self.home / ".config/econ-theory/lean_env.json"
        self.cache = self.settings.with_name("lean_env_cache.json")
        self.mathlib = self.home / "mathlib_project"
        self.folder.mkdir(exist_ok=True)
        # 从零搭环境变量，不继承真实的 ELAN_HOME、PAI_ECON_LEAN_PROJECT；PATH 里没有 lake。
        self.env = {"HOME": str(self.home), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8",
                    "PYTHONDONTWRITEBYTECODE": "1"}

    def install_program(self, path: Path, source: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(program(source))

    def install_toolchain(self, toolchain: str = TOOLCHAIN, elan_home: Path | None = None) -> None:
        folder = toolchain.replace("/", "--").replace(":", "---")
        source = LEAN.replace("VERSION", toolchain.split(":v")[1])
        self.install_program((elan_home or self.home / ".elan") / "toolchains" / folder / "bin/lean", source)

    def install_lake(self, folder: Path | None = None) -> None:
        self.install_program((folder or self.home / ".elan/bin") / "lake", LAKE)

    def build_mathlib(self, project: Path, toolchain: str = TOOLCHAIN, rev: str = MATHLIB_REV) -> Path:
        olean = project / ".lake/packages/mathlib/.lake/build/lib/lean/Mathlib/Tactic/Linarith.olean"
        olean.parent.mkdir(parents=True, exist_ok=True)
        olean.touch()
        (project / "lean-toolchain").write_text(toolchain + "\n", encoding="utf-8")
        (project / "lake-manifest.json").write_text(
            json.dumps({"packages": [{"name": "mathlib", "rev": rev}]}), encoding="utf-8")
        return project

    def write_settings(self, project: Path) -> None:
        self.settings.parent.mkdir(parents=True, exist_ok=True)
        self.settings.write_text(json.dumps({"provider_project": str(project)}), encoding="utf-8")

    def install_lean(self) -> "Machine":
        self.install_toolchain()
        self.install_lake()
        self.build_mathlib(self.mathlib)
        return self

    def run(self, command: str, *args: str, **env: str) -> Ran:
        """在与仓库无关的研究文件夹里运行 `lean_verify.py`。"""
        done = subprocess.run(
            [sys.executable, str(self.skill / "scripts/lean_verification/runner/lean_verify.py"), command, *args],
            cwd=self.folder, env={**self.env, **env}, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, encoding="utf-8", timeout=60)
        if not done.stdout.startswith("{"):
            return Ran(done.returncode, {"stderr": done.stderr})
        return Ran(done.returncode, json.loads(done.stdout))

    def which_mathlib(self, **env: str) -> tuple:
        """留给 hook 的接口：(退出码, 输出)。"""
        done = subprocess.run(
            [sys.executable, str(self.skill / "scripts/lean_verification/runner/econlean_env.py"), "--provider"],
            cwd=self.folder, env={**self.env, **env}, capture_output=True, text=True, encoding="utf-8", timeout=60)
        return done.returncode, done.stdout


class LeanCase(unittest.TestCase):
    def setUp(self):
        self.machine = self.new_machine()

    def new_machine(self) -> Machine:
        temp = tempfile.TemporaryDirectory(prefix="econ-theory-lean-")
        self.addCleanup(temp.cleanup)
        return Machine(Path(temp.name).resolve())


class FindingLean(LeanCase):
    def assert_available(self, ran: Ran):
        self.assertEqual((ran.exit_code, ran.output.get("status")), (0, "AVAILABLE"), ran.output)

    def test_lake_outside_path_is_found_in_the_elan_folder(self):
        self.machine.install_lean()
        self.assert_available(self.machine.run("env-check"))

    def test_lake_and_toolchain_in_a_custom_elan_home(self):
        elan = self.machine.root / "custom elan"
        self.machine.install_toolchain(elan_home=elan)
        self.machine.install_lake(elan / "bin")
        self.machine.build_mathlib(self.machine.mathlib)
        self.assertEqual(self.machine.run("env-check").exit_code, 3)
        self.assert_available(self.machine.run("env-check", ELAN_HOME=str(elan)))

    def test_settings_come_from_the_variable_then_the_file_then_a_search(self):
        m = self.machine.install_lean()
        in_file = m.build_mathlib(m.root / "from file")
        in_variable = m.build_mathlib(m.root / "from variable")
        self.assertEqual(m.run("env-check").output["provider_project"], str(m.mathlib))
        m.write_settings(in_file)
        self.assertEqual(m.run("env-check").output["provider_project"], str(in_file))
        ran = m.run("env-check", PAI_ECON_LEAN_PROJECT=str(in_variable))
        self.assertEqual(ran.output["provider_project"], str(in_variable))
        # 变量取消后回到设置文件，不能沿用变量留下的缓存。
        self.assertEqual(m.run("env-check").output["provider_project"], str(in_file))

    def test_a_changed_toolchain_or_mathlib_version_is_noticed(self):
        m = self.machine.install_lean()
        self.assertEqual(m.run("env-check").output["toolchain"], TOOLCHAIN)
        newer = "leanprover/lean4:v4.38.0"
        m.install_toolchain(newer)
        m.build_mathlib(m.mathlib, newer, rev="f" * 40)
        ran = m.run("env-check").output
        self.assertEqual((ran["toolchain"], ran["mathlib_rev"]), (newer, "f" * 40))
        self.assertIn("4.38.0", ran["lean_version"])

    def test_the_settings_folder_follows_xdg_config_home(self):
        m = self.machine.install_lean()
        elsewhere = m.root / "my settings"
        self.assert_available(m.run("env-check", XDG_CONFIG_HOME=str(elsewhere)))
        self.assertTrue((elsewhere / "econ-theory" / m.cache.name).is_file())
        self.assertFalse(m.cache.exists())

    def test_hooks_can_ask_which_mathlib_is_in_use_without_starting_lean(self):
        m = self.machine.install_lean()
        chosen = m.build_mathlib(m.root / "chosen mathlib")
        m.write_settings(chosen)
        (m.home / ".elan/bin/lake").unlink()
        shutil.rmtree(m.home / ".elan/toolchains")
        self.assertEqual(m.which_mathlib(), (0, str(chosen) + "\n"))
        self.assertEqual(m.which_mathlib(PAI_ECON_LEAN_PROJECT=str(m.mathlib)), (0, str(m.mathlib) + "\n"))
        self.assertEqual(m.which_mathlib(PAI_ECON_LEAN_PROJECT="/nowhere"), (3, ""))

    def test_force_asks_lake_again(self):
        m = self.machine.install_lean()
        before = m.run("env-check").output["lean_path"]
        (m.mathlib / ".lake/packages/extra").mkdir()
        self.assertEqual(m.run("env-check").output["lean_path"], before)
        self.assertIn("packages/extra", m.run("env-check", "--force").output["lean_path"])
        self.assertIn("packages/extra", m.run("env-check").output["lean_path"], "强制重查的结果应写回缓存")

    def test_a_failed_forced_check_does_not_leave_the_old_result_behind(self):
        m = self.machine.install_lean()
        self.assert_available(m.run("env-check"))
        lake = m.home / ".elan/bin/lake"
        lake.unlink()
        lake.symlink_to(program("import sys; sys.exit('broken manifest')"))
        self.assert_unavailable(m.run("env-check", "--force"))
        self.assert_unavailable(m.run("env-check"))

    def test_another_lean_release_does_not_stand_in_for_the_pinned_one(self):
        m = self.machine.install_lean()
        self.assert_available(m.run("env-check"))
        m.build_mathlib(m.mathlib, "leanprover/lean4:v4.99.0")
        ran = m.run("env-check")
        self.assert_unavailable(ran)
        self.assertIn("elan toolchain install leanprover/lean4:v4.99.0", ran.output["remedy"])

    def test_a_cached_result_never_hides_a_broken_setup(self):
        for name, break_it in {
            "lake 没了": lambda m: (m.home / ".elan/bin/lake").unlink(),
            "工具链没了": lambda m: shutil.rmtree(m.home / ".elan/toolchains"),
            "Mathlib 没了": lambda m: shutil.rmtree(m.mathlib / ".lake"),
            "设置指向别处": lambda m: m.write_settings(m.root / "nowhere"),
            "设置写坏了": lambda m: (m.write_settings(m.mathlib), m.settings.write_text("[]", encoding="utf-8")),
        }.items():
            with self.subTest(name):
                m = self.new_machine().install_lean()
                self.assert_available(m.run("env-check"))
                break_it(m)
                self.assert_unavailable(m.run("env-check"))
                m.cache.unlink()
                self.assert_unavailable(m.run("env-check"))

    def test_without_lean_every_command_says_so_and_costs_nothing(self):
        m = self.machine
        self.assert_unavailable(m.run("env-check"))
        m.run("init", "--workspace", "Exploration/Project 001")
        for command in ("lock", "attempt", "audit"):
            args = {"lock": ["--approved-by", "human:tester", "--response", "APPROVE"], "attempt": ["--claim-id", "P0"]}
            self.assert_unavailable(m.run(command, "--workspace", "Exploration/Project 001", *args.get(command, [])))
        status = m.run("status", "--workspace", "Exploration/Project 001").output["status"]
        self.assertEqual(status, "ENVIRONMENT_UNAVAILABLE")
        self.assertEqual(m.run("budget", "--workspace", "Exploration/Project 001").output["budget"]["claims"], {})

    def assert_unavailable(self, ran: Ran):
        self.assertEqual((ran.exit_code, ran.output.get("status")), (3, "ENVIRONMENT_UNAVAILABLE"), ran.output)
        self.assertTrue(ran.output["reason"] and ran.output["remedy"])


class Project(LeanCase):
    """一个已经 `init` 并锁定占位命题 P0 的研究工作区。"""

    WORKSPACE = "Exploration/Project 001"
    GOOD = "theorem P0 : P0_stmt := by\n  intro a _ha\n  unfold placeholderObjective\n  ring\n"

    def setUp(self):
        super().setUp()
        self.machine.install_lean()
        self.folder = self.machine.folder / self.WORKSPACE
        self.assertEqual(self.run_tool("init").exit_code, 0)
        self.assertEqual(self.lock().output["status"], "LOCKED")

    def write_lean(self, name: str, imports: str, body: str) -> None:
        (self.folder / f"lean_proofs/EconLean/{name}.lean").write_text(
            f"import EconLean.{imports}\n\nnamespace EconLean\n\n{body}\n\nend EconLean\n", encoding="utf-8")

    def run_tool(self, command: str, *args: str) -> Ran:
        return self.machine.run(command, "--workspace", self.WORKSPACE, *args)

    def lock(self, *args: str) -> Ran:
        return self.run_tool("lock", "--approved-by", "human:tester", "--response", "APPROVE", "--claim-id", "P0", *args)

    def attempt(self, error: str | None = None, claim: str = "P0") -> Ran:
        """提交一次证明；给了 error 就是以这句报错失败的证明。"""
        self.write_lean("Proofs", "ApprovedStatements", self.GOOD if error is None else f'theorem P0 : P0_stmt := by\n  fail "{error}"\n')
        return self.run_tool("attempt", "--claim-id", claim)

    def refused(self, ran: Ran) -> str:
        """确认这次尝试被次数限制拒绝，返回原因。"""
        self.assertEqual((ran.exit_code, ran.output["status"]), (6, "BUDGET_EXHAUSTED"), ran.output)
        return ran.output["reason"]


class Budget(Project):
    def use_up_attempts(self):
        for error in ("alpha", "beta", "gamma", "delta", "epsilon"):
            self.assertEqual(self.attempt(error).exit_code, 1)
        self.assertEqual(self.refused(self.attempt()), "ATTEMPTS_EXHAUSTED")

    def extend(self, *args: str, by: str = "human:tester") -> Ran:
        return self.run_tool("budget", "--extend", "--authorized-by", by, "--reason", "near a proof", *args)

    def test_an_approved_extension_lets_the_search_continue(self):
        self.use_up_attempts()
        self.assertEqual(self.extend("--max-attempts-per-claim", "6").exit_code, 0)
        ran = self.attempt()
        self.assertEqual((ran.exit_code, ran.output["status"]), (0, "PROOF_COMPILES"), ran.output)
        self.assertEqual(ran.output["attempt"]["attempt_number"], 6, "历史次数要保留")
        self.assertEqual(self.refused(self.attempt()), "ATTEMPTS_EXHAUSTED")

    def test_an_extension_without_an_approver_is_refused(self):
        self.use_up_attempts()
        for args in ((), ("--authorized-by", ""), ("--authorized-by", "  ")):
            with self.subTest(args):
                ran = self.run_tool("budget", "--extend", "--max-attempts-per-claim", "9", *args)
                self.assertEqual((ran.exit_code, ran.output["status"]), (2, "ERROR"))
        self.assertEqual(self.run_tool("budget").output["budget"]["limits"]["max_attempts_per_claim"], 5)
        self.assertEqual(self.refused(self.attempt()), "ATTEMPTS_EXHAUSTED")

    def test_only_the_limit_that_ran_out_reopens_the_search(self):
        self.attempt("same")
        self.assertEqual(self.attempt("same").output["reason"], "NO_PROGRESS")
        ran = self.extend("--max-attempts-per-claim", "9")
        self.assertIn("--max-identical-errors", ran.output["still_exhausted"]["P0"])
        self.assertEqual(self.refused(self.attempt()), "NO_PROGRESS")
        self.assertEqual(self.extend("--max-identical-errors", "3").output["still_exhausted"], {})
        self.assertEqual(self.attempt().output["attempt"]["attempt_number"], 3)

    def test_an_extension_reports_every_limit_that_still_blocks(self):
        for error in ("alpha", "beta", "gamma", "same", "same"):
            ran = self.attempt(error)
        self.assertEqual(ran.output["reason"], "NO_PROGRESS")
        still = self.extend("--max-identical-errors", "3").output["still_exhausted"]
        self.assertIn("--max-attempts-per-claim", still["P0"])
        self.assertEqual(self.extend("--max-attempts-per-claim", "6").output["still_exhausted"], {})
        self.assertEqual(self.attempt().exit_code, 0)

    def test_running_out_of_stage_time_can_be_extended_too(self):
        self.extend("--step-budget", "0")
        self.assertEqual(self.refused(self.attempt()), "STEP_TIME_EXHAUSTED")
        self.assertIn("--step-budget",
                      self.extend("--max-attempts-per-claim", "9").output["still_exhausted"]["(step)"])
        self.extend("--step-budget", "600")
        self.assertEqual(self.attempt().exit_code, 0)

    def test_the_ledger_keeps_who_extended_and_why_it_had_stopped(self):
        self.use_up_attempts()
        self.extend("--max-attempts-per-claim", "6", by="human:tester")
        ledger = json.loads((self.folder / "verification/lean/lean_budget.json").read_text(encoding="utf-8"))
        change = ledger["limit_changes"][-1]
        self.assertEqual((change["authorized_by"], change["reopened"]), ("human:tester", {"P0": "ATTEMPTS_EXHAUSTED"}))
        self.assertEqual(ledger["claims"]["P0"]["attempts"], 5)


    def test_limits_given_too_late_are_refused_instead_of_ignored(self):
        lock_file = self.folder / "verification/lean/statement_lock.json"
        before = lock_file.read_bytes()
        for ran in (self.lock("--lean-timeout", "25"), self.run_tool("init", "--max-attempts-per-claim", "50")):
            self.assertEqual((ran.exit_code, ran.output["status"]), (2, "ERROR"), ran.output)
            self.assertIn("budget --extend", ran.output["detail"])
        self.assertEqual(lock_file.read_bytes(), before, "被拒绝的锁定不能留下痕迹")

    def test_limits_given_at_init_take_effect(self):
        other = ("--workspace", "Exploration/Project 002")
        self.machine.run("init", *other, "--lean-timeout", "25")
        ran = self.machine.run("lock", *other, "--approved-by", "human:tester", "--response", "APPROVE",
                               "--lean-timeout", "25")
        self.assertEqual(ran.output["budget"]["limits"]["lean_wall_clock_timeout_seconds"], 25)


class VerifiedStatus(Project):
    """旧的“已验证”何时作废，只有什么能恢复。"""

    REVISED = "def P0_stmt : Prop := ∀ a : ℝ, 0 ≤ a → placeholderObjective a 0 = 0"

    def setUp(self):
        super().setUp()
        self.lock_file = self.folder / "verification/lean/statement_lock.json"
        self.assertEqual(self.attempt().exit_code, 0)
        self.audit("VERIFIED")

    def audit(self, expected: str):
        self.assertEqual(self.run_tool("audit").output["status"], expected)
        self.assertEqual(self.status(), expected)

    def status(self) -> str:
        """闸门读的就是这个文件，不是命令的输出。"""
        path = self.folder / "verification/lean/lean_verification_status.json"
        return json.loads(path.read_text(encoding="utf-8"))["status"]

    def unlock(self, by: str = "human:tester", response: str = "同意，把严格不等号改弱") -> Ran:
        return self.run_tool("unlock", "--approved-by", by, "--response", response)

    def revise_statement(self):
        self.write_lean("ApprovedStatements", "ModelDefinitions", self.REVISED)

    def test_statements_inside_comments_are_not_targets(self):
        """模板开头的注释里就有示例 `def P1_stmt`；被注释掉的旧命题也不算。"""
        self.assertEqual(self.lock().output["approved_statements"], ["P0_stmt"])
        real = "def P0_stmt : Prop := ∀ a : ℝ, 0 < a → placeholderObjective a 0 = 0"
        self.write_lean("ApprovedStatements", "ModelDefinitions",
                        f"/- 旧版 /- 嵌套 -/\ndef P2_stmt : Prop := True\n-/\n-- def P3_stmt : Prop := True\n{real}\n\n"
                        "/-- 说明 -/\ndef P4_stmt : Prop := True")
        self.assertEqual(self.lock().output["approved_statements"], ["P0_stmt", "P4_stmt"])
        lock = json.loads(self.lock_file.read_text(encoding="utf-8"))
        self.assertEqual(lock["approved_statements"]["P0_stmt"]["statement_normalized"], real.split(":= ")[1])

    def test_a_new_attempt_withdraws_it_until_the_next_audit(self):
        self.attempt("missing lemma")
        self.assertEqual(self.status(), "INCOMPLETE")
        self.attempt()
        self.assertEqual(self.status(), "INCOMPLETE", "编译通过不等于已验证")
        self.audit("VERIFIED")

    def test_locking_again_withdraws_it(self):
        self.assertEqual(self.lock().exit_code, 0)
        self.assertEqual(self.status(), "INCOMPLETE")
        self.audit("VERIFIED")

    def test_a_result_awaiting_human_approval_is_withdrawn_as_well(self):
        self.run_tool("lock", "--approved-by", "test:probe", "--response", "APPROVE")
        self.audit("FORMALIZATION_REVIEW_REQUIRED")
        self.attempt("missing lemma")
        self.assertEqual(self.status(), "INCOMPLETE")

    def test_a_statement_edited_under_the_lock_withdraws_it(self):
        self.revise_statement()
        self.assertEqual(self.attempt().exit_code, 5)
        self.assertEqual(self.status(), "INCOMPLETE")

    def test_a_lock_removed_by_hand_withdraws_it(self):
        self.lock_file.unlink()
        self.assertEqual(self.attempt().exit_code, 4)
        self.assertEqual(self.status(), "INCOMPLETE")

    def test_a_refused_attempt_or_lock_leaves_it_alone(self):
        self.assertEqual(self.refused(self.attempt(claim="P9")), "CLAIM_LIMIT_REACHED")
        self.assertEqual(self.lock("--lean-timeout", "25").exit_code, 2)
        self.assertEqual(self.run_tool("lock", "--approved-by", "human:tester", "--response", " ").exit_code, 2)
        self.assertEqual(self.status(), "VERIFIED")

    def test_revising_a_statement_needs_a_fresh_approval(self):
        self.assertEqual(self.unlock().output["status"], "UNLOCKED")
        self.assertEqual(self.status(), "INCOMPLETE")
        self.assertFalse(self.lock_file.exists(), "hook 靠这个文件是否存在判断有没有锁定")
        self.revise_statement()
        ran = self.attempt()
        self.assertEqual((ran.exit_code, ran.output["status"]), (4, "FORMALIZATION_REVIEW_REQUIRED"))
        self.audit("FORMALIZATION_REVIEW_REQUIRED")
        self.assertEqual(self.lock().exit_code, 0)
        self.assertEqual(self.attempt().output["attempt"]["attempt_number"], 2, "历史次数要保留")
        self.audit("VERIFIED")

    def test_released_locks_are_kept_as_history(self):
        first = json.loads(self.lock_file.read_text(encoding="utf-8"))
        self.unlock(by="human:tester", response="同意，先放开")
        self.revise_statement()
        self.lock()
        self.unlock(response="再改一次")
        self.lock()
        history = json.loads(self.lock_file.read_text(encoding="utf-8"))["history"]
        self.assertEqual([h["released"]["response"] for h in history], ["同意，先放开", "再改一次"])
        self.assertEqual(history[0]["released"]["approved_by"], "human:tester")
        self.assertEqual(history[0]["lock"]["approved_statements"], first["approved_statements"])
        self.assertIn("0 ≤ a", history[1]["lock"]["approved_statements"]["P0_stmt"]["statement_normalized"])

    def test_unlocking_needs_an_approver_and_their_words(self):
        for args in ((), ("--approved-by", "human:tester"), ("--response", "同意"),
                     ("--approved-by", " ", "--response", "同意"), ("--approved-by", "human:tester", "--response", "")):
            with self.subTest(args):
                self.assertEqual(self.run_tool("unlock", *args).exit_code, 2)
        self.assertTrue(self.lock_file.is_file())
        self.assertEqual(self.status(), "VERIFIED")

    def test_unlocking_twice_says_there_is_no_lock(self):
        self.unlock()
        self.assertEqual(self.unlock().exit_code, 4)

    def test_editor_files_never_decide_the_verdict(self):
        self.audit("VERIFIED")   # 上一次审计已经生成编辑器配置
        (self.folder / "lean_proofs/.gitignore").write_bytes(b"\xff\xfe build/")
        ran = self.run_tool("audit")
        self.assertEqual((ran.exit_code, ran.output.get("status")), (0, "VERIFIED"), ran.output)
        self.assertEqual(ran.output["vscode"]["status"], "SKIPPED")


class SettingsSurviveAnUpdate(unittest.TestCase):
    def test_reinstalling_keeps_settings_and_cache(self):
        sandbox = installed_skill.Sandbox()
        self.addCleanup(sandbox.close)
        sandbox.install()
        m = Machine(sandbox.root, home=sandbox.home, skill=sandbox.skill_dir)
        m.install_lean()
        m.write_settings(m.build_mathlib(m.root / "chosen mathlib"))
        before = m.run("env-check")
        self.assertEqual(before.output["provider_project"], str((m.root / "chosen mathlib").resolve()))
        kept = {path: path.read_bytes() for path in (m.settings, m.cache)}
        for path in kept:
            self.assertFalse(path.resolve().is_relative_to(m.skill.resolve()), path)
        sandbox.install()
        self.assertEqual({path: path.read_bytes() for path in kept}, kept)
        self.assertEqual(m.run("env-check"), before)


if __name__ == "__main__":
    unittest.main()
