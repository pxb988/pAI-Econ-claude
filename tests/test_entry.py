"""入口精简后仍然够用：长度不超限，压缩后还留着的前段包含全部关键规则，前后说法一致。

对话压缩后，Claude Code 只重新载入一个 skill 开头约 5,000 tokens，按 4 字符约 1 token 估算。
这里把 frontmatter 也算进长度，比实际载入的内容略长，留作余量。
"""

import re
import unittest

import installed_skill
import skill_entry

BACK_STARTS_AT = "## Welcome Message"


def read(name: str) -> str:
    return (installed_skill.get() / name).read_text(encoding="utf-8")


def documents():
    """入口和全部参考资料：(相对 skill 根目录的位置, 正文)"""
    root = installed_skill.get().resolve()
    for path in sorted([root / "SKILL.md", *(root / "references").rglob("*.md")]):
        yield str(path.relative_to(root)), path.read_text(encoding="utf-8")


def front() -> str:
    text = read("SKILL.md")
    return text[:text.index(f"\n{BACK_STARTS_AT}\n") + 1]


def section(text: str, heading: str) -> str:
    """一个章节的正文，到同级或更高级的下一个标题为止。"""
    level = len(heading) - len(heading.lstrip("#"))
    match = re.search(rf"^{re.escape(heading)}\n(.*?)(?=^#{{1,{level}}} |\Z)", text, re.S | re.M)
    if not match:
        raise AssertionError(f"没有章节 {heading!r}")
    return match.group(1)


class Size(unittest.TestCase):
    def test_whole_entry(self):
        text = read("SKILL.md")
        self.assertLessEqual(len(text.splitlines()), 500)
        self.assertLessEqual(len(text), 20_000)

    def test_part_that_survives_compaction(self):
        self.assertLessEqual(len(front()), 14_000)


class FrontKeepsWhatTheWholePipelineNeeds(unittest.TestCase):
    def test_startup_only_chapters_come_last(self):
        chapters = re.findall(r"^## .*", re.sub(r"^```.*?^```", "", read("SKILL.md"), flags=re.S | re.M), re.M)
        back = chapters[chapters.index(BACK_STARTS_AT):]
        self.assertEqual(back, ["## Welcome Message", "## How to Invoke", "## Mode Routing",
                                "## Getting Started", "## Implementation Notes", "## Attribution"])

    def test_stage_table_lists_every_stage_and_gate(self):
        table = section(front(), "## Pipeline Overview")
        stages = [s.strip("* ") for s in re.findall(r"^\| ([^|]+) \|", table, re.M)[1:]]
        self.assertEqual(stages, ["0", "0-EC", "1", "2", "2a", "3", "3b", "4", "5", "6", "7", "7a", "7b", "8", "9", "10"])
        for gate in ("Gate 1", "Gate 1b", "Gate 2b + 2c", "Gate 2", "Gate 3", "Gate EC", "Gate 4", "Gate 4b", "Gate 4R",
                     "Gate 5", "Gate 6"):
            self.assertIn(f"**{gate}**", table)

    def test_findings_that_cannot_be_waived_and_both_hard_stops(self):
        for code in range(1, 6):
            self.assertIn(f"| **ND-{code}** ", section(front(), "### Non-downgradable findings"))
        stops = section(front(), "### Two additional HARD STOPs")
        self.assertIn("Any claim reaches `INVALID`", stops)
        self.assertIn("A CORE claim is at `NOT VERIFIED` when Stage 10 begins", stops)

    def test_citation_and_claim_status_rules(self):
        rules = section(front(), "## Standing Rules: Citations and Claim Status")
        for word in ("web search", "UNVERIFIED", "`VERIFIED`", "`CONDITIONALLY VALID`", "`NOT VERIFIED`",
                     "`NUMERICALLY SUPPORTED`", "`INVALID`", "conjecture", "`references/standing-rules.md`"):
            self.assertIn(word, rules)

    def test_empirical_claims_rule_is_complete(self):
        rule = section(front(), "## ⚠️ Standing Rule: Empirical Claims in Any Stage Output")
        for number in range(1, 5):
            self.assertIn(f"| **({number}) ", rule)
        self.assertIn("The model may proceed only if", rule)

    def test_resume_and_error_handling(self):
        self.assertIn('stage_status == "awaiting_hil"', section(front(), "## Resume Protocol"))
        self.assertIn("Missing input file", section(front(), "## Error Handling"))

    def test_index_names_every_stage_and_gate_file(self):
        index = section(front(), "## Reference Index")
        listed = re.search(r"^```\n(.*?)^```", index, re.S | re.M)[1].split()
        files = [path.stem for path in (installed_skill.get() / "references/prompts").glob("*.md")]
        self.assertEqual(sorted(listed), sorted(files))
        self.assertIn("`references/model_library/`", index)

    def test_index_or_continue_section_names_every_moved_chapter(self):
        pointers = front()
        for path in (installed_skill.get() / "references").glob("*.md"):
            self.assertIn(f"`references/{path.name}`", pointers)


class WhereToContinue(unittest.TestCase):
    def setUp(self):
        self.text = section(front(), "## Where to Continue")

    def test_next_step_comes_from_records_not_from_one_number(self):
        for word in ("`state.json`", "`logs/stage-log.md`", "`completed_stages`", "`gate_results`", "`human_decisions`",
                     "`## Pipeline Overview`", "`current_stage`"):
            self.assertIn(word, self.text)

    def test_records_that_would_mislead(self):
        for case, words in {
            "默认模式没有 0-EC，跳过 Lean 后没有 7a，都不算还没做": "skipping rows that the mode or a recorded decision rules out",
            "失败后研究者还没决定，不算做完": "A FAIL with no decision is still open",
            "退回重做后，那一阶段及以后的旧记录作废": "voids older records from that stage on",
            "总表里 HiL-N1 写在 7a 前面，选了 7a 要先做": "7a runs before HiL-N1",
            "反例处理时改过的命题先重新过闸门": "Claims revised at HiL-6 go to Gate 4R",
        }.items():
            with self.subTest(case):
                self.assertIn(words, self.text)

    def test_what_to_read_before_each_kind_of_step(self):
        for name in ("stage-execution", "gate-rules", "checkpoints", "completion"):
            self.assertIn(f"`references/{name}.md`", self.text)

    def test_a_mismatch_is_put_to_the_researcher(self):
        self.assertRegex(self.text, r"(?i)wait for the researcher")
        self.assertRegex(self.text, r"(?i)never re-run or overwrite")

    def test_resume_protocol_does_not_rerun_over_existing_output(self):
        step = re.search(r'^5\. .*"in_progress".*', section(front(), "## Resume Protocol"), re.M)[0]
        self.assertIn("`## Where to Continue`", step)

    def test_a_reopened_conversation_needs_the_command_again(self):
        self.assertIn("`/econ-theory --resume <workspace>`", self.text)
        self.assertIn("hooks", self.text)


class SecondFailureRuleKeepsItsException(unittest.TestCase):
    """“同一闸门失败两次后可带说明继续”不适用于不可降级的结论，两句话必须在一起。"""

    def test_wherever_the_rule_is_stated(self):
        seen = 0
        for name, text in documents():
            for paragraph in re.split(r"\n\n|\n(?=- )", text):
                if re.search(r"fails (?:a second time|twice)|second FAIL", paragraph):
                    seen += 1
                    self.assertRegex(paragraph, r"(?:does not apply to|except for|unavailable for) a non-downgradable",
                                     f"{name}: {paragraph[:80]}")
        self.assertGreaterEqual(seen, 3)

    def test_the_rule_sits_right_above_the_list_of_exceptions(self):
        self.assertRegex(front(), r"If a gate fails a second time[^\n]*\n\n### Non-downgradable findings\n")

    def test_gate_rules_point_to_the_exceptions_before_offering_a_caveat(self):
        rules = section(read("references/gate-rules.md"), "## Quality Gate Logic")
        self.assertIn("`SKILL.md → Non-downgradable findings`", rules)


class OneStoryEverywhere(unittest.TestCase):
    """规格列出的前后矛盾，改完后全文只剩一种说法。"""

    def assert_nowhere(self, pattern: str):
        for name, text in documents():
            self.assertIsNone(re.search(pattern, text), f"{name}: {pattern}")

    def test_stage_count(self):
        self.assert_nowhere(r"1[01] structured stages")
        self.assertIn("13 required stages", skill_entry.fields(installed_skill.get())["description"])
        intro = front().split("## ")[0]
        for part in ("13 required stages (0–10, 2a, 3b)", "(7a, 7b)", "(0-EC)"):
            self.assertIn(part, intro)
        done = re.search(r"Stages completed: .*", read("references/completion.md"))[0]
        for part in ("13 (0–10 + 2a + 3b)", "7a", "7b", "0-EC"):
            self.assertIn(part, done)

    def rows(self):
        return {cells[1].strip("* "): cells for line in section(front(), "## Pipeline Overview").splitlines()
                if len(cells := line.split("|")) == 7}

    def test_second_checkpoint_comes_after_gate_1b(self):
        self.assertNotIn("HiL", self.rows()["2"][5])
        self.assertIn("HiL-2", self.rows()["2a"][5])
        stages = read("references/stage-execution.md")
        self.assertNotIn("HiL-2", section(stages, "### Stage 2 — Literature Positioning"))
        self.assertIn("HiL: **HiL-2**", section(stages, "### Stage 2a — Empirical Reality Check / Institutional Context Check"))
        # 闸门 1 之后是 2a；闸门 1b 之后是人工检查点，再之后才是阶段 3。
        self.assertNotRegex(read("references/prompts/gate-01-novelty-risk.md"), r"(?i)proceed to (HiL-2|Stage 3)")
        self.assertNotRegex(read("references/prompts/02a-empirical-reality-check.md"), r"(?i)proceed to Stage 3")

    def test_third_checkpoint_leads_to_stage_3b(self):
        self.assertIn("proceed to Stage 3b", section(read("references/checkpoints.md"), "### HiL-3 — Persona Council Review (after Stage 3)"))
        self.assertNotRegex(read("references/prompts/03-persona-council.md"), r"(?i)proceed to Stage 4")

    def test_no_pointer_to_files_that_do_not_exist(self):
        self.assert_nowhere(r"feedback-pdf-style|260311_|reliability_audit|project memory")


if __name__ == "__main__":
    unittest.main()
