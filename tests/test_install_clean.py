"""安装干净：只装 skill 本体，不碰真实用户目录，重装不影响外部文件。"""

import unittest
from pathlib import Path

import installed_skill


class InstallIsIsolated(unittest.TestCase):
    def setUp(self):
        self.sandbox = installed_skill.shared()

    def test_refuses_when_claude_config_dir_points_outside(self):
        env = dict(self.sandbox.env, CLAUDE_CONFIG_DIR=str(Path.home() / ".claude"))
        with self.assertRaises(installed_skill.UnsafeTarget):
            installed_skill.assert_targets_inside(env, self.sandbox.root)

    def test_refuses_when_any_location_is_unset_or_leaks(self):
        for change in ({"HOME": str(Path.home())}, {"CODEX_HOME": "/somewhere/else"}):
            with self.subTest(change), self.assertRaises(installed_skill.UnsafeTarget):
                installed_skill.assert_targets_inside({**self.sandbox.env, **change}, self.sandbox.root)
        env = dict(self.sandbox.env)
        del env["XDG_STATE_HOME"]
        with self.assertRaises(installed_skill.UnsafeTarget):
            installed_skill.assert_targets_inside(env, self.sandbox.root)

    def test_refuses_a_symlink_that_escapes(self):
        link = self.sandbox.root / "escape"
        link.symlink_to(Path.home())
        self.addCleanup(link.unlink)
        env = dict(self.sandbox.env, CLAUDE_CONFIG_DIR=str(link / ".claude"))
        with self.assertRaises(installed_skill.UnsafeTarget):
            installed_skill.assert_targets_inside(env, self.sandbox.root)

    def test_telemetry_is_off(self):
        self.assertEqual(self.sandbox.env["DISABLE_TELEMETRY"], "1")
        self.assertEqual(self.sandbox.env["DO_NOT_TRACK"], "1")


class OnlyTheSkillBodyIsInstalled(unittest.TestCase):
    def setUp(self):
        self.skill = installed_skill.get()

    def test_exactly_one_skill_is_installed(self):
        self.assertEqual([p.name for p in self.skill.parent.iterdir()], ["econ-theory"])

    def test_it_lands_in_the_paper_folder_and_nowhere_global(self):
        sandbox = installed_skill.shared()
        self.assertEqual(self.skill.resolve(), (sandbox.paper / ".claude/skills/econ-theory").resolve())
        self.assertEqual({p.name for p in sandbox.paper.iterdir()}, {".claude", ".gitignore", "skills-lock.json"})
        found = [p for p in sandbox.home.rglob("econ-theory") if not p.is_relative_to(sandbox.paper)]
        self.assertEqual(found, [])

    def test_top_level_holds_only_the_standard_folders(self):
        folders = {p.name for p in self.skill.iterdir() if p.is_dir()}
        self.assertEqual(folders, {"references", "assets", "scripts"})

    def test_no_examples_legacy_or_author_settings(self):
        paths = [str(p.relative_to(self.skill)) for p in self.skill.rglob("*")]
        for name in ("Exploration", "examples", "legacy", "figures", "commands", "CHANGELOG.md",
                     "settings.json", ".claude", "tests", "tools"):
            self.assertFalse([p for p in paths if name in Path(p).parts], name)

    def test_author_proxy_is_not_shipped(self):
        for path in self.skill.rglob("*"):
            if path.is_file():
                self.assertNotIn(b"127.0.0.1:7897", path.read_bytes(), path)

    def test_license_keeps_both_copyright_notices(self):
        text = (self.skill / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("Copyright (c) 2026 Chen Zhu, Xiaolu Wang, Weilong Zhang", text)
        self.assertIn("Original work copyright (c) 2026 Pierfrancesco Beneventano", text)
        self.assertEqual(text, (installed_skill.REPO / "LICENSE").read_text(encoding="utf-8"))


class ReinstallLeavesOutsideFilesAlone(unittest.TestCase):
    def test_research_workspace_survives(self):
        sandbox = installed_skill.Sandbox()
        self.addCleanup(sandbox.close)
        sandbox.install()
        draft = sandbox.paper / "Exploration/Project_001_Test/outputs/research_intake.md"
        draft.parent.mkdir(parents=True)
        draft.write_text("研究稿\n", encoding="utf-8")
        sandbox.install()
        self.assertEqual(draft.read_text(encoding="utf-8"), "研究稿\n")


if __name__ == "__main__":
    unittest.main()
