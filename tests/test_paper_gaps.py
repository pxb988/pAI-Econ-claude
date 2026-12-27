"""试跑一篇论文后补的三处规则：正文总结有没有说过头、命题没写明的前提、论文写完后的改动从哪一步重来。

三处都在试跑里出过错：命题 3、7、9 漏列假设，扩展命题没写明候选人不限，几处总结比命题宽，小改没有写明重做范围。
"""

import re
import unittest

from test_entry import front, read, section

GATE_6 = "references/prompts/gate-06-math-review.md"
GATE_4 = "references/prompts/gate-04-proof-integrity.md"
GATE_4R = "references/prompts/gate-04r-revision-regate.md"
STAGE_8 = "references/prompts/08-counterexample-finder.md"
COMPLETION = "references/completion.md"
M7 = "### Check M7 — Prose Summaries against the Claims"
UNSTATED = "### Settings the claim leaves unstated"
CHANGES = "## Changes after the Paper Is Finished"


class Rules(unittest.TestCase):
    def contains(self, text: str, cases: dict) -> None:
        for case, words in cases.items():
            with self.subTest(case):
                self.assertIn(words, text)


class ProseSummaries(Rules):
    def test_the_gate_runs_it_as_its_seventh_check(self):
        text = read(GATE_6)
        self.assertIn("Run the seven checks below", text)
        self.assertLess(text.index("### Check M6"), text.index(M7))
        self.assertLess(text.index(M7), text.index("## Correction Protocol"))

    def test_it_reads_every_place_that_sums_up_a_result_and_compares_three_things(self):
        self.contains(section(read(GATE_6), M7), {
            "摘要": "abstract", "引言": "introduction", "结论": "conclusion", "预测": "predictions", "政策": "policy",
            "条件": "**Conditions.**", "适用范围": "**Range.**", "比较对象": "**Comparison.**",
        })

    def test_an_overstatement_is_narrowed_and_listed_without_a_pause(self):
        low = re.search(r"^2\. \*\*LOW\*\*.*", section(read(GATE_6), "## Correction Protocol (differs from other gates)"), re.M)[0]
        self.assertIn("M7", low)
        self.assertRegex(section(read(GATE_6), M7), r"DISCREPANCY \(LOW\):\*\*[^\n]*[Nn]arrow")
        self.assertRegex(read(COMPLETION).split("GATE 6 — MATHEMATICAL REVIEW GATE")[1].split("d. **Compile**")[0],
                         r"(?s)Prose summaries.*before and after.*without pausing")

    def test_the_claim_itself_stays_and_what_narrowing_cannot_fix_goes_to_the_researcher(self):
        limits = section(read(GATE_6), "### Limits on the self-correction authority")
        self.assertRegex(limits, r"M7[^\n]*theorem-like environment")
        self.assertRegex(section(read(GATE_6), M7), r"DISCREPANCY \(SUBSTANTIVE\):\*\*[^\n]*contribution")
        substantive = re.search(r"^3\. \*\*SUBSTANTIVE\*\*.*", read(GATE_6), re.M)[0]
        self.assertIn("M7", substantive)

    def test_a_sentence_nothing_supports_can_be_cut_without_a_loopback(self):
        self.assertRegex(section(read(GATE_6), M7), r"DISCREPANCY \(SUBSTANTIVE\):\*\*[^\n]*offer to cut the sentence[^\n]*no loopback")

    def test_the_gate_file_has_a_table_for_it(self):
        self.assertIn("**Prose summaries (M7):**", read(GATE_6).split("## Output Format")[1])

    def test_the_gate_rules_say_the_same(self):
        rules = read("references/gate-rules.md")
        self.assertRegex(rules, r"\*\*Gate 6 correction exception:\*\*[^\n]*M7")
        self.assertRegex(rules, r"The self-correction authority covers[^\n]*M7")


class UnstatedAssumptions(Rules):
    def test_the_proof_check_follows_citations_back(self):
        check = section(read(GATE_4), "### Check 3 — Assumption Usage")
        self.assertRegex(check, r"Follow every citation back")
        self.contains(check, {
            "引用的命题": "every assumption that result uses",
            "引用的定义": "definition",
            "各级角色都查": "CORE, SUPPORTING and EXTENSION",
        })

    def test_the_severity_rules_did_not_move(self):
        self.contains(section(read(GATE_4), "### Check 3 — Assumption Usage"), {
            "核心命题漏列仍是不通过": "- **FAIL:** `undeclared_but_used` is non-empty for a CORE claim (trigger FT-5)",
            "其他命题漏列仍是警告": "- **WARNING:** An undeclared assumption is load-bearing for a SUPPORTING or EXTENSION claim only",
        })

    def test_the_revision_gate_uses_the_same_definition(self):
        check = section(read(GATE_4R), "### Check R3 — Assumption usage on the revised statement (Gate 4 Check 3, on changed text)")
        self.assertRegex(check, r"`used`[^\n]*cit")

    def test_the_search_covers_settings_the_claim_does_not_state(self):
        rule = section(read(STAGE_8), UNSTATED)
        self.assertIn("every claim", rule)
        self.contains(rule, {"人数": "number", "期限": "horizon", "退出": "exit", "平局": "tie"})

    def test_a_break_there_uses_the_existing_stop(self):
        rule = section(read(STAGE_8), UNSTATED)
        self.assertIn("`COUNTEREXAMPLE FOUND`", rule)
        self.assertIn("HiL-6", rule)

    def test_the_researcher_sees_settings_that_did_not_break(self):
        hil = section(read("references/checkpoints.md"), "### HiL-6 — Counterexample Resolution (after Stage 8)")
        self.assertIn("Settings a proof uses and its claim does not state", hil)
        self.assertIn("STATE SETTING [P_n]", hil)

    def test_the_report_and_the_stage_summary_ask_for_it(self):
        self.assertIn("### Attempt 0b: Unstated settings", read(STAGE_8).split("## Output Template")[1])
        self.assertIn("Settings the claim leaves unstated", section(read("references/stage-execution.md"), "### Stage 8 — Counterexample Finder"))


class ChangesAfterThePaper(Rules):
    def rows(self) -> list:
        table = re.findall(r"^\| (.+?) \| (.+?) \|$", section(read(COMPLETION), CHANGES), re.M)
        return [row for row in table if not row[0].startswith(("What changes", "---"))]

    def test_five_kinds_each_with_its_own_steps(self):
        rows = self.rows()
        self.assertEqual(len(rows), 5)
        for (kind, steps), (word, wanted) in zip(rows, (
            ("Wording", ("Gate 6", "compile")),
            ("reference", ("step 2", "Gate 1", "Gate 2c", "Gate 6", "compile")),
            ("claim", ("approve", "Gate 4R", "status pass", "Gate 6", "compile")),
            ("definition or assumption", ("Gate 2", "Gate 3", "row above")),
            ("equilibrium concept", ("Stage 4",)),
        )):
            with self.subTest(word):
                self.assertIn(word, kind)
                for step in wanted:
                    self.assertIn(step, steps)

    def test_ask_first_archive_and_stop_on_failure(self):
        self.contains(section(read(COMPLETION), CHANGES), {
            "先说类别、等同意": "wait for the researcher's yes",
            "旧稿先存档": "`logs/superseded_rev<N>/`",
            "没通过就停": "stop",
            "记进日志": "`[CHANGE AFTER COMPLETION]",
        })

    def test_an_interrupted_change_is_found_on_resume(self):
        resume = read(COMPLETION).split("**Resuming here.**")[1].split("When Stage 10 completes:")[0]
        self.assertIn("[CHANGE AFTER COMPLETION]", resume)
        self.assertIn(CHANGES.removeprefix("## "), resume)

    def test_it_does_not_reopen_the_whole_run(self):
        """入口每一步前都会读到“重跑某阶段会作废其后的记录”，例外要写在同一处。"""
        self.assertRegex(section(read(COMPLETION), CHANGES), r"other records[^\n]*stand")
        self.assertRegex(section(front(), "## Where to Continue"), r"voids older records[^.]*; after the PDF, only what its change line lists\.")

    def test_a_changed_definition_rechecks_claims_whose_words_stay_the_same(self):
        scope = section(read(GATE_4R), "## Scope")
        self.assertRegex(scope, r"(?m)^4\. After a change to a finished paper[^\n]*text is the same[^\n]*`NOT VERIFIED`")
        self.assertIn("goes through Gate 4R all the same", section(read(COMPLETION), CHANGES))
        self.assertIn("item 4 of the gate's scope list", read("references/stage-execution.md"))

    def test_the_old_paper_is_kept_before_the_change_is_logged(self):
        """先记日志再存档，中断后会以为已经存过。"""
        steps = section(read(COMPLETION), CHANGES)
        self.assertLess(steps.index("**Archive.**"), steps.index("**Record.**"))
        self.assertIn("edits to files included", steps)


if __name__ == "__main__":
    unittest.main()
