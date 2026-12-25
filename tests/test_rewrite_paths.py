"""路径替换脚本：只改 skill 自带的文件路径和命令名，可以重复运行。"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import installed_skill

SCRIPT = installed_skill.REPO / "tools" / "rewrite_paths.py"
LEAN = "lean_verification/runner/lean_verify.py"
ROOTED = f'"<SKILL_ROOT>/scripts/{LEAN}"'
GLOBAL = "$HOME/.claude/skills/econ-theory"

# (文件名, 原文, 应得的结果)
CASES = {
    "提到自带文件": ("a.md", "See `prompts/00-intake.md` and `templates/state.json`.",
                "See `references/prompts/00-intake.md` and `assets/templates/state.json`."),
    "模型库内部互相引用": ("references/model_library/a.md",
                  "combine with `model_library/human_capital_and_labor/roy-model.md`, see `screening.md`",
                  "combine with `references/model_library/human_capital_and_labor/roy-model.md`, see `screening.md`"),
    "同一条命令混有两类路径": ("a.md",
                    f"python {LEAN} skip   --workspace Exploration/Project_NNN_<Abbrev>   --declined-by x",
                    f"python {ROOTED} skip   --workspace Exploration/Project_NNN_<Abbrev>   --declined-by x"),
    "命令后换行续写": ("a.md", f"python {LEAN} lock \\\n  --workspace Exploration/P \\\n",
                f"python {ROOTED} lock \\\n  --workspace Exploration/P \\\n"),
    "代码块里用变量保存脚本位置": ("a.md", f"```bash\nR={LEAN}\nW=Exploration/Project_NNN_<Abbrev>\n```\n",
                      f"```bash\nR={ROOTED}\nW=Exploration/Project_NNN_<Abbrev>\n```\n"),
    "代码块里的其他命令": ("a.md", f"```bash\ncp templates/state.json Exploration/P/\npython3 -u '{LEAN}' audit\n```\nsee `prompts/x.md`",
                  f'```bash\ncp "<SKILL_ROOT>/assets/templates/state.json" Exploration/P/\npython3 -u {ROOTED} audit\n```\n'
                  "see `references/prompts/x.md`"),
    "句子里的命令，后面有标点": ("a.md", f"Run python {LEAN}, then wait.", f"Run python {ROOTED}, then wait."),
    "只是提到脚本": ("a.md", f"goes through `{LEAN}`.", f"goes through `scripts/{LEAN}`."),
    "程序里的说明": ("a.py", f'"use lean_verification/lean_env.json." # <repo>/{LEAN}',
               f'"use scripts/lean_verification/lean_env.json." # <SKILL_ROOT>/scripts/{LEAN}'),
    "hook 用固定的全局位置": ("scripts/hooks/a.sh",
                    f'[ -f "$CLAUDE_PROJECT_DIR/lean_verification/lean_env.json" ]\nblock "run\n  python {LEAN} audit"',
                    f'[ -f "{GLOBAL}/scripts/lean_verification/lean_env.json" ]\nblock "run\n  python {GLOBAL}/scripts/{LEAN} audit"'),
    "Python 写的 hook 也一样": ("scripts/hooks/a.py", "# $CLAUDE_PROJECT_DIR/lean_verification/lean_env.json",
                          f"# {GLOBAL}/scripts/lean_verification/lean_env.json"),
    "hook 提到自己": ("a.md", "enforced by `.claude/hooks/protect-files.sh`", "enforced by `scripts/hooks/protect-files.sh`"),
    "命令名": ("a.md", '/theoretical-economics-claude-skill --task x\n/mode empirical-companion "y"\nthe `/mode` command',
            '/econ-theory --task x\n/econ-theory empirical-companion "y"\nthe `/econ-theory` command'),
}

# 必须原样保留的内容。
UNTOUCHED = {
    "论文署名": r"\texttt{pAI-Econ-claude} (\texttt{theoretical-economics-claude-skill})\\[4pt]",
    "流程名": "**theoretical-economics-claude-skill** is developed by:",
    "工作区路径": "`Exploration/Project_001_X/outputs/a.md`, `verification/lean/lean_verification_status.json`, "
             "`outputs/lean_verification_report.md`, `gates/gate-04-proof-integrity.md`",
    "工作区里的同名目录": "Exploration/Project_001_X/templates/a.md and <workspace>/prompts/b.md and $W/lean_verification/c",
    "目录树条目": "├── templates/                    # the four Lean files",
    "状态字段": '"lean_verification": { "status": null }',
    "仓库文件": "documented in `CLAUDE.md`; keep the PNG for README/slides; see `SKILL.md`",
    "相近的词": "/models /mode-switch https://example.com/mode/x docs/mode-empirical-companion.md",
}


def run(folder: Path, *flags: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *flags, str(folder)], capture_output=True, text=True)


class RewriteRules(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def rewrite(self, name: str, text: str) -> str:
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        result = run(self.folder)
        self.assertEqual(result.returncode, 0, result.stderr)
        return path.read_text(encoding="utf-8")

    def test_bundled_paths_and_commands_are_rewritten(self):
        for label, (name, before, after) in CASES.items():
            with self.subTest(label):
                self.assertEqual(self.rewrite(name, before), after)

    def test_everything_else_is_untouched(self):
        for label, text in UNTOUCHED.items():
            with self.subTest(label):
                self.assertEqual(self.rewrite("a.md", text), text)

    def test_second_run_changes_nothing(self):
        for name, before, after in CASES.values():
            self.assertEqual(self.rewrite(name, after), after)

    def test_check_reports_without_writing(self):
        path = self.folder / "a.md"
        path.write_text("`prompts/x.md`", encoding="utf-8")
        result = run(self.folder, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("a.md", result.stdout)
        self.assertEqual(path.read_text(encoding="utf-8"), "`prompts/x.md`")

    def test_missing_folder_is_an_error(self):
        self.assertNotIn(run(self.folder / "nope").returncode, (0, 1))


class InstalledSkill(unittest.TestCase):
    def test_nothing_is_left_to_rewrite(self):
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / "copy"
            shutil.copytree(installed_skill.get(), copy)
            result = run(copy, "--check")
            self.assertEqual((result.returncode, result.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
