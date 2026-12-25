"""闸门通过后建议的下一步，与入口的阶段总表一致，不跳过中间的闸门和人工检查点。"""

import re
import unittest

from test_entry import front, read, section

PROMPTS = "references/prompts/"


def advice(name: str, verdict: str) -> str:
    """输出模板里某个结论对应的那一行建议。"""
    lines = re.findall(rf"^\[If {verdict}: .*", read(PROMPTS + name), re.M)
    assert len(lines) == 1, (name, verdict, lines)
    return lines[0]


class NextStepAfterAGate(unittest.TestCase):
    def assert_in_order(self, text: str, *steps: str):
        found = [text.find(step) for step in steps]
        self.assertNotIn(-1, found, text)
        self.assertEqual(found, sorted(found), text)

    def test_the_stage_table_is_what_these_checks_assume(self):
        table = section(front(), "## Pipeline Overview")
        for row, steps in (("3b", ["Gate 2b + 2c"]), ("6", ["Gate 3", "Gate EC", "HiL-5"]), ("7", ["Gate 4", "HiL-7a", "HiL-N1"])):
            self.assert_in_order(re.search(rf"^\| \**{row}\** \|.*", table, re.M)[0], *steps)

    def test_gate_2b_leads_to_gate_2c_before_stage_4(self):
        text = read(PROMPTS + "gate-02b-canonical-fit.md")
        for start in (r"\*\*CONDITIONAL PASS \(proceed with caveat\):\*\*", r"- If PASS:"):
            self.assert_in_order(re.search(rf"^{start}.*", text, re.M)[0], "Gate 2c", "Stage 4")

    def test_gate_3_leads_to_gate_ec_first_in_companion_mode_only(self):
        name = "gate-03-non-triviality.md"
        for verdict in ("PASS", "CONDITIONAL PASS"):
            self.assertRegex(advice(name, verdict), r'"Proceed to HiL-5[.;]')
            self.assertNotIn("Gate EC", advice(name, verdict))
        addendum = section(read(PROMPTS + name), "## Empirical-Companion Mode Addendum")
        step = re.search(r"^\*\*Next step\.\*\*.*?(?=\n\n|\Z)", addendum, re.S | re.M)
        self.assertTrue(step, "补充说明里没有写下一步")
        self.assert_in_order(step[0], "PASS or CONDITIONAL PASS", "Gate EC", "`references/prompts/gate-ec-empirical-alignment.md`", "HiL-5", "replaces")

    def test_gate_4_leads_to_both_optional_module_questions_before_stage_8(self):
        for verdict in ("PASS", "CONDITIONAL PASS"):
            self.assert_in_order(advice("gate-04-proof-integrity.md", verdict), "HiL-7a", "HiL-N1", "Stage 8")
        self.assertIn("the following proof steps require attention before formalization: [list]",
                      advice("gate-04-proof-integrity.md", "CONDITIONAL PASS"))


if __name__ == "__main__":
    unittest.main()
