"""收尾：PDF 编译到工作区的 outputs/，不把旧 PDF 当成功；`finished` 最后才写为真。

编译命令从装好的 skill 里取出来真正运行。失败的情形用替身 pdflatex 模拟，
它的退出码、日志和是否写出 PDF 按真实 TeX 的几种失败方式设定。
"""

import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import installed_skill
from test_entry import read
from test_start_workspace import SHELLS, run

COMPLETION = "references/completion.md"
GOOD = r"\documentclass{article}\begin{document}Hello~\ref{a}\section{B}\label{a}\end{document}"


def compile_command() -> str:
    found = [b for b in re.findall(r"^ *```bash\n(.*?)^ *```", read(COMPLETION), re.S | re.M) if "pdflatex" in b]
    assert len(found) == 1, found
    return found[0]


class Compile(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.start = Path(temp.name).resolve() / "my paper"
        self.outputs = self.start / "Exploration/Project_001_Test/outputs"
        self.outputs.mkdir(parents=True)
        (self.outputs / "manuscript.tex").write_text(GOOD, encoding="utf-8")
        self.pdf = self.outputs / "manuscript.pdf"
        self.bin = Path(temp.name) / "bin"
        self.bin.mkdir()

    def compile(self, shell: str, fake: str = None) -> str:
        script = compile_command()
        if fake is not None:
            program = self.bin / "pdflatex"
            program.write_text("#!/bin/sh\n" + fake, encoding="utf-8")
            program.chmod(0o755)
            script = f'PATH="{self.bin}:/usr/bin:/bin"\n' + script
        elif not shutil.which("pdflatex"):
            self.skipTest("本机没有 pdflatex")
        return run(script, shell, self.start, self.start, WORKSPACE=self.outputs.parent).strip().splitlines()[-1]

    def test_a_real_pdf_lands_in_outputs_and_nowhere_else(self):
        for shell in SHELLS:
            with self.subTest(shell):
                self.pdf.write_text("旧 PDF", encoding="utf-8")
                self.assertEqual(self.compile(shell), "PDF OK")
                self.assertTrue(self.pdf.read_bytes().startswith(b"%PDF"))
                self.assertEqual([p.name for p in self.start.iterdir()], ["Exploration"])
                self.assertNotIn("undefined references", (self.outputs / "manuscript.log").read_text("latin-1"))

    def test_a_real_latex_error_is_a_failure(self):
        (self.outputs / "manuscript.tex").write_text(GOOD.replace("Hello", r"\undefinedcommand"), encoding="utf-8")
        self.assertRegex(self.compile(SHELLS[0]), "^PDF FAILED")

    def test_an_old_pdf_does_not_count(self):
        for case, fake in {
            "报错退出，没有写 PDF": "echo '! Emergency stop.' > manuscript.log; exit 1",
            "正常退出，但没有产生任何页": "echo 'No pages of output.' > manuscript.log",
            "日志里有错误，退出码却是 0": "echo '! Undefined control sequence.' > manuscript.log; echo new > manuscript.pdf",
            "带着错误写出了 PDF": "echo '! Undefined control sequence.' > manuscript.log; echo new > manuscript.pdf; exit 1",
            "没有留下日志": "rm -f manuscript.log; exit 1",
            "没有安装": None,
        }.items():
            for shell in SHELLS:
                with self.subTest(case, shell=shell):
                    self.pdf.write_text("旧 PDF", encoding="utf-8")
                    (self.outputs / "manuscript.log").write_text("上次的日志\n", encoding="utf-8")
                    if fake is None:
                        script = f'PATH="{self.start}:/usr/bin:/bin"\n' + compile_command()
                        last = run(script, shell, self.start, self.start, WORKSPACE=self.outputs.parent).strip().splitlines()[-1]
                    else:
                        last = self.compile(shell, fake)
                    self.assertRegex(last, "^PDF FAILED")

    def test_a_fresh_pdf_right_after_an_old_one_counts(self):
        # 替身瞬间完成，新旧 PDF 只差几毫秒。
        for shell in SHELLS:
            with self.subTest(shell):
                self.pdf.write_text("旧 PDF", encoding="utf-8")
                self.assertEqual(self.compile(shell, "echo ok > manuscript.log; echo new > manuscript.pdf"), "PDF OK")


class Order(unittest.TestCase):
    """收尾中途停下，记录里不能已经是“完成”。"""

    def test_finished_is_set_in_the_last_step_only(self):
        text = read(COMPLETION)
        self.assertEqual(len(re.findall(r'"finished": true', text)), 1)
        steps = re.split(r"^(?=\d+[a-z]?\. )", text, flags=re.M)
        self.assertIn('"finished": true', steps[-1])
        for earlier in ("REFERENCE VERIFICATION GATE", "**Compile**", "[COMPLETE]"):
            self.assertLess(text.index(earlier), text.index('"finished": true'), earlier)

    def test_a_failed_pdf_is_not_a_finished_run(self):
        step = re.search(r"^   f\. .*?(?=^\d+\. )", read(COMPLETION), re.S | re.M)[0]
        self.assertIn('"pdf_generation": "failed"', step)
        self.assertRegex(step, r"(?i)leave `finished` at `false`")

    def test_the_field_description_agrees(self):
        line = re.search(r"^- `finished` .*", read("references/state-fields.md"), re.M)[0]
        self.assertIn("`references/completion.md`", line)
        self.assertNotIn("when Stage 10 completes", line)


if __name__ == "__main__":
    unittest.main()
