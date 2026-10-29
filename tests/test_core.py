import io
import os
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout

from latex_submission_cleaner.cli import main
from latex_submission_cleaner.core import clean_tex, remove_commands, strip_comments


class CleanTests(unittest.TestCase):
    def test_strip_comments(self):
        src = "a % comment\n% whole line\n50\\% done\nb\\\\% after linebreak\n"
        self.assertEqual(strip_comments(src), "a %\n50\\% done\nb\\\\%\n")

    def test_verbatim_untouched(self):
        src = "\\begin{verbatim}\n100% kept\n\\end{verbatim}\n"
        self.assertEqual(strip_comments(src), src)

    def test_remove_nested_todo(self):
        self.assertEqual(remove_commands("x \\todo[inline]{fix {this} now} y \\note{n}", ("todo", "note")), "x  y ")

    def test_comment_environment(self):
        self.assertEqual(clean_tex("a\n\\begin{comment}\nsecret\n\\end{comment}\nb"), "a\nb")


class BuildTests(unittest.TestCase):
    def test_build_submission(self):
        with tempfile.TemporaryDirectory() as d:
            def w(name, text="x"):
                p = os.path.join(d, name)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(text)
            w("main.tex", "\\documentclass{article}\\usepackage{mystyle}\n\\begin{document}\n"
                          "\\input{sec/intro}\n\\includegraphics[width=1cm]{figs/plot}\n"
                          "\\bibliography{refs}\n\\end{document}\n")
            w("sec/intro.tex", "Intro text. % private remark\n\\todo{write more}\n")
            w("figs/plot.pdf")
            w("figs/unused.png")
            w("mystyle.sty")
            w("refs.bib", "@misc{a,}")
            w("main.bbl", "\\begin{thebibliography}{1}\\end{thebibliography}")
            w("notes.txt")
            out = os.path.join(d, "submission")
            zp = os.path.join(d, "sub.zip")
            with redirect_stdout(io.StringIO()) as buf:
                main([os.path.join(d, "main.tex"), "-o", out, "--zip", zp])
            with open(os.path.join(out, "main.tex"), encoding="utf-8") as fh:
                tex = fh.read()
            self.assertIn("Intro text.", tex)
            self.assertNotIn("private remark", tex)
            self.assertNotIn("write more", tex)
            self.assertNotIn("\\input", tex)
            with zipfile.ZipFile(zp) as z:
                names = sorted(n.replace("\\", "/") for n in z.namelist())
            self.assertEqual(names, ["figs/plot.pdf", "main.bbl", "main.tex", "mystyle.sty", "refs.bib"])
            self.assertIn("figs", buf.getvalue())
            self.assertIn("unused.png", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
