"""隔天续做：从真正停下的那一步继续，对不上先问，不重跑、不覆盖。

说明文字怎样被执行，要靠真实会话验证；这里防止真实会话里证明有用的规则被删掉或改变意思。
任务 04、05 已经查过的规则（对不上先问、失败未决定、保留版本信息等）在 test_entry.py 和 test_start_state.py。
"""

import json
import re
import unittest

from test_entry import front, read, section

COMMAND = "`/econ-theory --resume <workspace>`"


def steps(text: str) -> list:
    """编号列表的每一项，含缩进的子项。"""
    return re.findall(r"^\d\. .*(?:\n +.*)*", text, re.M)


class Entry(unittest.TestCase):
    """这些规则要在对话压缩后还留着的前段里。"""

    def setUp(self):
        self.where = section(front(), "## Where to Continue")
        self.protocol = section(front(), "## Resume Protocol")

    def test_resuming_starts_with_the_resume_protocol(self):
        # 原来只写了“先读 state.json”，会话常常跳过续做协议里的位置检查。
        first_line = self.where.strip().splitlines()[0]
        self.assertRegex(first_line, r"`--resume`: `## Resume Protocol` first")

    def test_the_researcher_is_told_where_the_run_stands_before_any_stop(self):
        # 协议第 3 步起就可能停下来等人，所以要在那之前说。
        check = steps(self.protocol)[1]
        for part in ("Tell the researcher", "workspace", "mode", "last recorded step", "next step"):
            self.assertIn(part, check)

    def test_redoing_a_stage_also_redoes_its_gates_and_checkpoints(self):
        self.assertRegex(self.where, r"voids older records and files from that stage on, [^.]*gates and checkpoints")

    def test_lean_runs_once_after_it_is_chosen(self):
        # 入口写明哪两个回答表示选做；怎样算已经结束，写在状态字段里，否则环境不可用时会一再回到 Lean。
        self.assertIn("After MAIN or SELECT, 7a runs before HiL-N1 unless it already ended", self.where)
        line = re.search(r"^- `lean_verification` .*", read("references/state-fields.md"), re.M)[0]
        for ending in ("ENVIRONMENT_UNAVAILABLE", "`outputs/lean_verification_report.md`", "`SKIP LEAN VERIFICATION`"):
            self.assertIn(ending, line.split("Stage 7a has ended")[1])

    def test_steps_an_older_workspace_went_past_are_not_asked_again(self):
        self.assertRegex(self.where, r"(?i)older workspace[^.]*went past[^.]*`references/state-fields\.md → Older Workspaces`")

    def test_every_stop_says_what_to_type_after_reopening(self):
        # 模型看不出对话是重新打开的，所以每次停下来都要写明；只听到“继续”时先提醒，再列出选项。
        # 不能只提醒：对话其实没关过时，研究者会被反复要求输入命令。
        rule = next(p for p in self.where.split("\n\n") if COMMAND in p)
        for part in ("Once a workspace is open", "end every message that waits for the researcher", "protection is off",
                     "“继续”", '"continue"', "reply with that line first, then the open options"):
            self.assertIn(part, rule)

    def test_checkpoints_and_gate_failures_say_it_too(self):
        intro = section(read("references/checkpoints.md"), "## Human Checkpoint (HiL) Protocol").split("###")[0]
        self.assertIn("`SKILL.md → Where to Continue`", intro)
        self.assertRegex(intro, r"“继续”[^.]*\. It is never a decision: reply with that line first, then list the options again")
        failure = section(read("references/gate-rules.md"), "## Quality Gate Logic").split("###")[0]
        self.assertRegex(failure, r"reopening the conversation[^.]*`references/checkpoints\.md`")


class OlderWorkspaces(unittest.TestCase):
    def setUp(self):
        self.text = section(read("references/state-fields.md"), "### Older Workspaces")
        self.rules = steps(self.text)

    def test_three_cases_in_order(self):
        self.assertEqual(len(self.rules), 3)
        recorded, went_past, owed = self.rules
        self.assertRegex(recorded, r"(?i)recorded elsewhere.*do not ask again")
        self.assertRegex(went_past, r"(?i)later step.*HiL-N1 is later than HiL-7a.*do not go back")
        self.assertRegex(went_past, r"(?i)do not fill in a decision")
        self.assertRegex(owed, r"(?i)next step")

    def test_every_place_a_lean_or_simulation_decision_may_be_recorded(self):
        state = json.loads(read("assets/templates/state.json"))
        for place in ("lean_verification.decision", "numerical_simulation.decision"):
            block, key = place.split(".")
            self.assertIn(key, state[block])
            self.assertIn(f"`{place}`", self.rules[0])
        for place in ("logs/stage-log.md", "outputs/formalization_audit.md", "outputs/numerical_simulation_decision.md"):
            self.assertIn(f"`{place}`", self.rules[0])

    def test_an_empty_value_is_not_a_missing_key(self):
        # 示例项目 003：键都在、全是 null，论文却写完了。这是冲突，要问。
        self.assertRegex(self.text, r"`null`[^.]*conflict")

    def test_an_old_finished_flag_does_not_prove_there_is_a_pdf(self):
        rule = next(p for p in self.text.split("\n\n") if "`pdf_generation`" in p)
        self.assertIn("before compiling", rule)
        self.assertIn("`outputs/manuscript.pdf`", rule)
        self.assertIn("`references/completion.md`", rule)


class StoppedBeforeThePdf(unittest.TestCase):
    def setUp(self):
        text = read("references/completion.md")
        self.rule = text[text.index("**Resuming here.**"):text.index("When Stage 10 completes:")]

    def test_it_comes_before_the_steps_and_names_what_each_leaves_behind(self):
        for record in ("`outputs/references_verified.md`", "`outputs/manuscript.tex`", "`gate_results.gate_6`", "`pdf_generation`"):
            self.assertIn(record, self.rule)

    def test_it_goes_to_the_compile_step(self):
        self.assertRegex(self.rule, r'`pdf_generation` is `null`, `"failed"` or missing, go to step 3d; if it is `"success"`, go to step 4')

    def test_the_hard_stop_still_applies_but_decisions_are_not_asked_twice(self):
        self.assertRegex(self.rule, r"Do step 1b first\. It stops here as usual, except for a claim whose decision is already in `logs/stage-log\.md`")

    def test_files_from_before_a_loop_back_are_not_records(self):
        # 闸门 6 退回重做后，旧的 manuscript.tex 还在，不能拿它收尾。
        self.assertRegex(self.rule, r"re-run after a loop-back, records and files from before it do not count")
        self.assertRegex(self.rule, r"start at step 2 and write the manuscript anew")

    def test_the_reviewed_manuscript_is_compiled_as_it_is(self):
        self.assertRegex(self.rule, r"(?i)do not rewrite, reformat or extend")


if __name__ == "__main__":
    unittest.main()
