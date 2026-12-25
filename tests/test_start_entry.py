"""入口里的启动说明：四条模式判断顺序、缺内容先问、启动文件夹和工作区位置。

说明文字怎样被执行，要靠真实会话验证；这里防止规则被删掉、调换顺序或改变意思。
"""

import re
import unittest

from test_entry import documents, front, read, section


class ModeRouting(unittest.TestCase):
    def setUp(self):
        self.text = section(read("SKILL.md"), "## Mode Routing")
        order = self.text[self.text.index("**Resolution order"):self.text.index("**Accepted spellings:**")]
        self.rules = re.findall(r"^\d\. (.*)", order, re.M)

    def test_there_are_four_rules_and_the_first_match_wins(self):
        self.assertEqual(len(self.rules), 4)
        self.assertIn("first match wins", self.text)

    def test_1_resuming_keeps_the_recorded_mode(self):
        self.assertIn("`--resume <workspace>`", self.rules[0])
        self.assertIn("`state.json`", self.rules[0])
        self.assertRegex(self.rules[0], r"(?i)ignore any mode token")
        self.assertIn("no `mode` key is `theory-development`", self.rules[0])

    def test_2_a_known_mode_name_and_the_ordinary_word_full(self):
        rule = self.rules[1]
        self.assertRegex(rule, r"(?i)first word .* known mode name")
        self.assertRegex(rule, r"`full` .*only when .*quoted text, `--task`, or nothing")

    def test_3_a_mistyped_mode_name_is_asked_about(self):
        rule = self.rules[2]
        for condition in ("not a known mode name", "not quoted", "does not start with `--`", "quoted text or `--task`"):
            self.assertIn(condition, rule)
        self.assertIn("**Unrecognized mode value**", rule)

    def test_3_also_covers_a_space_for_the_hyphen_and_an_unquoted_misspelling(self):
        rule = self.rules[2]
        for words in ("resemble `empirical-companion` or `theory-development`", "misspelled",
                      "a space for the hyphen", "with or without quotes"):
            self.assertIn(words, rule)

    def test_4_everything_else_is_the_idea(self):
        rule = self.rules[3]
        self.assertIn("research input", rule)
        self.assertLess(rule.index("`mode:` line"), rule.index("theory-development"))

    def test_every_name_the_rules_rely_on_is_listed(self):
        for name in ("empirical_companion", "theory_development", "full", "full_pipeline", "model_extension",
                     "phenomenon_to_model", "model_critique", "manuscript_skeleton_only"):
            self.assertIn(f"`{name}`", self.text)

    def test_a_mode_without_an_idea_is_asked_about_first(self):
        text = section(read("SKILL.md"), "## How to Invoke")
        self.assertRegex(text, r"(?i)only a mode name.*ask the user for (it|their research idea) before proceeding")


class Location(unittest.TestCase):
    POINTER = "`references/workspace-layout.md → Create or Open a Workspace`"

    def test_the_entry_gives_the_start_folder(self):
        # Claude Code 只在入口里替换这两个变量；启动文件夹与 hook 使用的是同一个值。
        root = section(front(), "## Skill Root")
        self.assertIn("${CLAUDE_SKILL_DIR}", root)
        self.assertRegex(root, r"(?i)start folder[^\n]*`\$\{CLAUDE_PROJECT_DIR\}`")

    def test_new_runs_and_resumes_both_check_the_location(self):
        step = re.search(r"^2\. \*\*Create the workspace\*\*.*", section(read("SKILL.md"), "## Getting Started"), re.M)[0]
        self.assertIn(self.POINTER, step)
        first = re.search(r"^1\. .*", section(front(), "## Resume Protocol"), re.M)[0]
        self.assertIn(self.POINTER, first)
        self.assertLess(first.index(self.POINTER), first.index("`state.json`"))

    def test_nothing_is_placed_in_a_repository_root(self):
        for name, text in documents():
            self.assertNotRegex(text, r"(?i)repo(sitory)? root", name)

    def test_numbering_is_left_to_the_given_command(self):
        text = section(read("references/standing-rules.md"), "## Project Structure")
        self.assertIn("`references/workspace-layout.md → Create it`", text)


if __name__ == "__main__":
    unittest.main()
