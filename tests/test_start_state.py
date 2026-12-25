"""状态文件和版本信息：skill 只自带一份版本，写进工作区的是它，不是论文仓库的提交号。"""

import json
import re
import subprocess
import unittest

import content_baseline
import installed_skill
from test_entry import documents, read, section

VERSION_FILE = "assets/version.json"
STATE = "assets/templates/state.json"
RECORD = "assets/templates/verification_record.json"


def original(name: str) -> dict:
    """原作者基线里的模板。"""
    return json.loads(subprocess.run(["git", "show", f"{content_baseline.BASELINE['commit']}:{name}"],
                                     cwd=installed_skill.REPO, capture_output=True, text=True, check=True).stdout)


class Version(unittest.TestCase):
    def test_the_installed_skill_names_its_own_version_and_upstream_commit(self):
        version = json.loads(read(VERSION_FILE))
        # 键名与状态文件、验证记录里的字段相同，可以原样抄过去。
        self.assertEqual(set(version), {"skill_version", "skill_commit"})
        # 带名称，免得和原作者的 v1.x 混淆。
        self.assertRegex(version["skill_version"], r"^econ-theory \d+\.\d+\.\d+$")
        self.assertEqual(version["skill_commit"], content_baseline.BASELINE["commit"])

    def test_no_other_version_is_written_anywhere(self):
        root = installed_skill.get().resolve()
        number = json.loads(read(VERSION_FILE))["skill_version"].split()[-1]
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            name, text = str(path.relative_to(root)), path.read_text(encoding="utf-8")
            self.assertNotIn("1.5.0", text, name)
            if name != VERSION_FILE:
                self.assertNotIn(f"econ-theory {number}", text, name)

    def test_the_version_never_comes_from_the_current_repository(self):
        for name, text in documents():
            self.assertNotRegex(text, r"git rev-parse|git short hash", name)

    def test_each_place_that_creates_a_record_points_to_the_version_file(self):
        for name, heading in (("SKILL.md", "## Getting Started"),
                              ("references/state-fields.md", "## State Management"),
                              ("references/prompts/verification-record.md", "## Schema")):
            self.assertIn(f"`{VERSION_FILE}`", section(read(name), heading), name)
        step = re.search(r"\*\*Step 1c .*?(?=\n\*\*Step |\n## )", read("references/prompts/06-proposition-generator.md"), re.S)[0]
        self.assertIn(f"`{VERSION_FILE}`", step)

    def test_resuming_keeps_the_recorded_version(self):
        line = re.search(r"^- `skill_version`.*", read("references/state-fields.md"), re.M)[0]
        self.assertRegex(line, r"(?i)resuming, keep")


class Templates(unittest.TestCase):
    def test_the_state_template_gains_exactly_two_fields(self):
        expected = original("templates/state.json")
        expected["skill_version"] = ""  # 启动时从版本文件写入
        expected["human_decisions"]["hil_7a"] = None
        expected["pdf_generation"] = None
        self.assertEqual(json.loads(read(STATE)), expected)

    def test_the_verification_record_template_is_unchanged(self):
        self.assertEqual(json.loads(read(RECORD)), original("templates/verification_record.json"))

    def test_both_new_fields_are_described(self):
        text = read("references/state-fields.md")
        self.assertIn("`hil_7a`", re.search(r"^- `human_decisions`.*", text, re.M)[0])
        self.assertRegex(text, r'(?m)^- `pdf_generation` .*"success".*"failed".*null')

    def test_gate_results_are_not_limited_to_pass_and_fail(self):
        line = re.search(r"^- `gate_results` .*", read("references/state-fields.md"), re.M)[0]
        self.assertNotIn('"PASS"|"FAIL"', line)
        self.assertIn("CONDITIONAL PASS", line)


if __name__ == "__main__":
    unittest.main()
