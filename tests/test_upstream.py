"""与原作者仓库的对应关系：他的每个文件都有去处，README 只多了顶部一段。

合并他的新版本后，这里会指出留在旧位置的文件，以及还没有人工移植的改动。
"""

import re
import subprocess
import unittest

import content_baseline
import installed_skill

REPO = installed_skill.REPO
COMMIT = content_baseline.BASELINE["commit"]
MOVES = content_baseline.BASELINE["moves"]
SPLIT = content_baseline.BASELINE["split"]
HAND_PORTED = content_baseline.BASELINE["hand_ported"]

READMES = {"README.md", "README_EN.md"}
# 搬走之后，原位置仍要有的文件：许可证留一份，CLAUDE.md 改成只引用 AGENTS.md。
STAY = {"LICENSE", "CLAUDE.md"}
# 留在原位置、不进 skill 的原作者文件和目录。他新增了别的，先判断运行时用不用得上，再决定归到哪里。
AUTHORS_OWN = READMES | {"Exploration", "examples", "legacy", "figures", "docs", "CHANGELOG.md",
                         "THEORETICAL_ECON_MIGRATION_PLAN.md", ".gitattributes", ".gitignore"}
# 留在原位置，但本 fork 有改动：README 加了顶部，.gitignore 去掉了已搬走的 Lean 设置。
EDITED = READMES | {"CLAUDE.md", ".gitignore"}


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, check=True).stdout


def names(*args: str) -> set:
    return set(filter(None, git(*args).decode("utf-8").split("\0")))


def has_new_place(path: str) -> bool:
    """这个原作者文件按对照表不该留在原位置。"""
    places = [*MOVES, *SPLIT, *(key + "/" for key in HAND_PORTED), *HAND_PORTED]
    return any(path == place or (place.endswith("/") and path.startswith(place)) for place in places)


class EveryOriginalFileHasAPlace(unittest.TestCase):
    def test_nothing_is_left_at_or_missing_from_its_old_place(self):
        original = names("ls-tree", "-r", "-z", "--name-only", COMMIT)
        here = {path for path in original if (REPO / path).exists()}
        should_stay = {path for path in original if not has_new_place(path)} | STAY
        self.assertEqual(sorted(here - should_stay), [], "应该搬走或删除，却还在原位置")
        self.assertEqual(sorted(should_stay - here), [], "原作者的文件不见了，对照表里也没有去处")

    def test_every_other_top_level_file_or_folder_has_been_sorted(self):
        others = {path for path in names("ls-tree", "-r", "-z", "--name-only", COMMIT) if not has_new_place(path)}
        self.assertEqual(sorted({path.split("/")[0] for path in others} - AUTHORS_OWN), [],
                         "原作者新增的文件或目录还没有归类：流程要用的搬进 skill，其余加进 AUTHORS_OWN")

    def test_the_authors_own_documents_are_unchanged(self):
        changed = names("diff", "-z", "--no-renames", "--name-only", "--diff-filter=M", COMMIT)
        self.assertEqual(sorted(changed - EDITED), [])

    def test_changes_to_hand_ported_files_have_been_reviewed(self):
        for path, reviewed in HAND_PORTED.items():
            with self.subTest(path):
                self.assertEqual(git("rev-parse", f"{COMMIT}:{path}").decode().strip(), reviewed,
                                 f"原作者改了 {path}。人工移植完，再更新 baseline.toml 的 [hand_ported]")

    def test_the_table_in_agents_md_covers_every_moved_or_deleted_file(self):
        rules = (REPO / "AGENTS.md").read_text(encoding="utf-8")
        table = re.search(r"^\| 原位置 \|.*\n(?:\|.*\n)+", rules, re.M)[0]
        listed = " ".join(row.split("|")[1] for row in table.splitlines()[2:])
        by_hand = names("ls-tree", "-r", "-z", "--name-only", COMMIT, *HAND_PORTED)
        self.assertEqual(sorted(p for p in {*MOVES, *SPLIT, *by_hand} - {"LICENSE"} if f"`{p}`" not in listed), [])


class ReadmeOnlyGainsATop(unittest.TestCase):
    def top(self, name: str) -> str:
        """本 fork 加在最上方的那段。先确认其余部分与原作者的原文逐字节相同。"""
        ours, original = (REPO / name).read_bytes(), git("show", f"{COMMIT}:{name}")
        self.assertTrue(ours.endswith(original), f"{name} 顶部以外的文字与原作者的不同")
        return ours[:len(ours) - len(original)].decode("utf-8")

    def test_the_rest_is_the_authors_text(self):
        for name in READMES:
            with self.subTest(name):
                self.assertTrue(self.top(name).strip(), "顶部没有本 fork 的说明")

    def test_the_top_gives_every_command(self):
        top = self.top("README.md")
        for command in ("npx skills add pxb988/pAI-Econ-claude --project --agent claude-code --gitignore",
                        "npx skills update econ-theory --project",
                        '/econ-theory "', '/econ-theory empirical-companion "', "/econ-theory --resume ",
                        "/theoretical-economics-claude-skill", "/mode"):
            self.assertIn(command, top)

    def test_the_top_reveals_nothing_personal(self):
        for name in READMES:
            self.assertNotRegex(self.top(name), r"/Users/|/home/|[\w.]+@[\w-]+\.\w+")


if __name__ == "__main__":
    unittest.main()
