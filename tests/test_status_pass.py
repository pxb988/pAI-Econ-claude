"""闸门 4 的补判：反例搜索做完后，没有改写过的命题也要重新判定状态，再进阶段 9。

“已证明”要求有反例搜索的结果，而搜索在闸门 4 之后。少了这一步，没改写的命题永远停在 NOT VERIFIED，写论文前必被拦下。
"""

import re
import unittest

from test_entry import front, read, section

NAME = "Gate 4 status pass"
LOG = "[GATE 4 — Status Pass]"


class StatusPass(unittest.TestCase):
    def test_the_stage_table_puts_it_after_gate_4r_and_before_stage_9(self):
        table = section(front(), "## Pipeline Overview")
        row = re.search(r"^\| 8 \|.*", table, re.M)[0]
        self.assertRegex(row, rf"Gate 4R\*\* \(after HiL-6[^)]*\), then \*\*{NAME}\*\*")

    def test_a_resumed_run_finds_out_from_the_log_whether_it_was_done(self):
        rules = section(front(), "## Where to Continue")
        self.assertRegex(rules, rf"Claims revised at HiL-6 go to Gate 4R\. Then the {NAME} covers the rest \([^)]*\blog\b")

    def test_the_step_sits_between_gate_4r_and_stage_9(self):
        text = read("references/stage-execution.md")
        places = [text.index(h) for h in ("### Gate 4R — ", "### Gate 4 Status Pass", "### Stage 9 — ")]
        self.assertEqual(places, sorted(places))
        step = section(text, "### Gate 4 Status Pass (after HiL-6 and Gate 4R, before Stage 9)")
        self.assertIn("`references/prompts/gate-04-proof-integrity.md → After Stage 8: Status Pass`", step)
        self.assertIn(LOG, step)
        entry = re.search(r"^- Entry condition: .*", section(text, "### Stage 9 — Economic Interpretation"), re.M)[0]
        self.assertIn(LOG, entry)

    def test_it_covers_exactly_the_claims_gate_4r_does_not(self):
        self.assertIn("every claim still in use that Gate 4R's scope list leaves out", self.rules())
        self.assertIn("superseded or discarded", self.rules())

    def test_it_applies_the_existing_ceilings_instead_of_its_own(self):
        for case, words in {
            "状态的定义和上限以验证记录的说明为准": "`references/prompts/verification-record.md → Claim status vocabulary`",
            "没跑数值模拟时，独立性等级也有人填": "`references/prompts/proof-code-independence.md`",
            "依赖的命题没证成，自己也不能算证成": "`depends_on`",
        }.items():
            with self.subTest(case):
                self.assertIn(words, self.rules())

    def test_a_status_still_needs_every_item_of_evidence(self):
        for case, words in {
            "没找到反例只补上缺的那一项": "`NO COUNTEREXAMPLE FOUND` supplies that one item",
            "不为了放行而提高": "Do not raise a claim because the manuscript is blocked",
            "没做搜索的核心命题到不了“已证明”": "`SEARCH NOT PERFORMED`",
            "已判错的不碰": "`INVALID`",
            "证据不全就留在原处": "stays `NOT VERIFIED`",
        }.items():
            with self.subTest(case):
                self.assertIn(words, self.rules())

    def test_gate_4r_hands_over_to_it_instead_of_stage_9(self):
        text = read("references/prompts/gate-04r-revision-regate.md")
        for start in (r"\*\*If the scope list is empty\*\*", r"\[If PASS: ", r"\[If NOT RUN: "):
            line = re.search(rf"^{start}.*", text, re.M)[0]
            with self.subTest(line[:40]):
                self.assertRegex(line, rf"{NAME}.*Stage 9")

    def test_the_manuscript_stop_first_makes_up_a_missed_pass(self):
        step = read("references/completion.md").split("1b. ")[1].split("compute three counts")[0]
        self.assertIn(LOG, step)
        self.assertRegex(step, r"no `outputs/manuscript.tex` that still counts")

    def test_an_older_workspace_is_not_sent_back_for_it(self):
        self.assertRegex(section(read("references/state-fields.md"), "### Older Workspaces"),
                         rf"{NAME} has no key[^\n]*`references/completion.md` step 1b")

    def test_the_state_field_notes_are_still_pointed_to(self):
        steps = read("references/stage-execution.md").split("**What the mode controls.**")[0]
        self.assertRegex(steps, r"(?m)^7\. Update `state.json`.*`references/state-fields.md`")

    def test_every_other_place_that_lists_who_sets_a_status(self):
        self.assertIn(NAME, section(read("references/prompts/verification-record.md"), "## Location and ownership"))
        self.assertRegex(read("references/gate-rules.md"), rf"\*\*{NAME}:\*\*")
        self.assertRegex(read("references/checkpoints.md"), rf"Gate 4R runs immediately after this checkpoint.*{NAME}")

    @staticmethod
    def rules() -> str:
        return section(read("references/prompts/gate-04-proof-integrity.md"), "## After Stage 8: Status Pass")


if __name__ == "__main__":
    unittest.main()
