import contextlib
import io
import os
import tempfile
import unittest

from pokerodds.cli import main


def run(*argv, lang="ru"):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = main(["--lang", lang, *argv])
    return code, buf.getvalue()


class CliTest(unittest.TestCase):
    def test_flop_report(self):
        code, out = run("AsKd", "-b", "Qh 7d 2c", "-o", "2", "-n", "3000", "--seed", "1", "-w", "1",
                        "--pot", "100", "--call", "20")
        self.assertEqual(code, 0)
        for text in ("Шанс победы", "По стадиям", "Ауты", "Шансы банка", "Флоп"):
            self.assertIn(text, out)
        self.assertRegex(out, r"погрешность около ±\d+,\d п\.п\.")
        self.assertRegex(out, r"результат [+−]\d+,\d\d\. Скрытые")

    def test_english_report(self):
        code, out = run("AsKd", "-b", "Qh 7d 2c", "-o", "2", "-n", "3000", "--seed", "1", "-w", "1",
                        "--pot", "100", "--call", "20", lang="en")
        self.assertEqual(code, 0)
        for text in ("Your cards", "Win probability", "By stage", "Outs:", "Pot odds", "Flop"):
            self.assertIn(text, out)
        self.assertRegex(out, r"margin of error about ±\d+\.\d pp")
        self.assertRegex(out, r"expected value [+−]\d+\.\d\d\. Implied")
        self.assertNotRegex(out, "[А-Яа-я]")

    def test_english_chart_and_errors(self):
        _, out = run("AhKh", "-b", "2h7hQc", "-n", "1000", "--chart", "--chart-iterations", "300",
                     "--seed", "1", "-w", "1", lang="en")
        self.assertIn("Win probability by next card (turn)", out)
        self.assertIn("Flush", out)
        buf = io.StringIO()
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(buf):
            run("AsAs", lang="en")
        self.assertIn("The same card appears more than once", buf.getvalue())

    def test_unknown_language_rejected(self):
        with self.assertRaises(SystemExit) as ctx, contextlib.redirect_stderr(io.StringIO()):
            run("AsKd", lang="de")
        self.assertEqual(ctx.exception.code, 2)

    def test_preflop_and_river_have_no_outs(self):
        for board in ("", "Qh 7d 2c 9s Jd"):
            _, out = run("AsKd", "-b", board, "-n", "2000", "--seed", "1", "-w", "1")
            self.assertNotIn("Ауты", out)

    def test_chart(self):
        _, out = run("AhKh", "-b", "2h7hQc", "-n", "2000", "--chart", "--chart-iterations", "500", "--seed", "1", "-w", "1")
        self.assertIn("★", out)
        self.assertGreaterEqual(out.count("%"), 47)

    def test_plot_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "chart.png")
            code, _ = run("AhKh", "-b", "2h7hQc", "-n", "1000", "--plot", path, "--chart-iterations", "300", "-w", "1")
            if code == 0:
                self.assertTrue(os.path.getsize(path) > 1000)

    def test_bad_input_exits(self):
        for argv in (["AsAs"], ["AsKd", "-b", "Qh7d"], ["AsKd", "-o", "0"], ["AsKd", "--pot", "10"], ["AsKd", "-r", "0"]):
            with self.assertRaises(SystemExit) as ctx, contextlib.redirect_stderr(io.StringIO()):
                run(*argv)
            self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
