import io
import json
import unittest
from contextlib import redirect_stdout

import colorprobe
from colorprobe import detect, has_ansi, strip_ansi, style, wrap


class FakeTTY(io.StringIO):
    def isatty(self):
        return True


class TestDetect(unittest.TestCase):
    def test_no_color_wins(self):
        self.assertEqual(detect(env={"NO_COLOR": ""}, stream=FakeTTY()), "none")
        self.assertEqual(detect(env={"NO_COLOR": "1", "FORCE_COLOR": "3"}, stream=FakeTTY()), "none")

    def test_force_color_levels(self):
        cases = {"0": "none", "false": "none", "1": "ansi16", "": "ansi16",
                 "2": "ansi256", "3": "truecolor", "truecolor": "truecolor"}
        for value, expected in cases.items():
            self.assertEqual(detect(env={"FORCE_COLOR": value}, stream=io.StringIO()),
                               expected, value)

    def test_clicolor_and_dumb(self):
        self.assertEqual(detect(env={"CLICOLOR": "0", "TERM": "xterm-256color"},
                                stream=FakeTTY()), "none")
        self.assertEqual(detect(env={"TERM": "dumb"}, stream=FakeTTY()), "none")

    def test_non_tty_is_none(self):
        self.assertEqual(detect(env={"TERM": "xterm-256color"}, stream=io.StringIO()), "none")

    def test_term_patterns_on_tty(self):
        tty = FakeTTY()
        self.assertEqual(detect(env={"TERM": "xterm-256color"}, stream=tty), "ansi256")
        self.assertEqual(detect(env={"TERM": "xterm", "COLORTERM": "truecolor"}, stream=tty),
                         "truecolor")
        self.assertEqual(detect(env={"TERM": "xterm"}, stream=tty), "ansi16")
        self.assertEqual(detect(env={"TERM": "linux"}, stream=tty), "ansi16")
        self.assertEqual(detect(env={"TERM": "unknown-term"}, stream=tty), "none")
        self.assertEqual(detect(env={}, stream=tty), "none")


class TestAnsiHandling(unittest.TestCase):
    def test_strip_ansi(self):
        text = "\x1b[1m\x1b[31mred\x1b[0m plain \x1b]8;;http://x\x07link\x1b]8;;\x07"
        self.assertEqual(strip_ansi(text), "red plain link")
        self.assertEqual(strip_ansi("clean"), "clean")

    def test_has_ansi(self):
        self.assertTrue(has_ansi("\x1b[32mok\x1b[0m"))
        self.assertFalse(has_ansi("plain [31m text"))

    def test_wrap_and_style(self):
        self.assertEqual(wrap("hi", "31", level="ansi16"), "\x1b[31mhi\x1b[0m")
        self.assertEqual(wrap("hi", "1", "31", level="truecolor"), "\x1b[1;31mhi\x1b[0m")
        self.assertEqual(wrap("hi", "31", level="none"), "hi")
        self.assertEqual(style("hi", "bold", level="ansi256"), "\x1b[1mhi\x1b[0m")
        with self.assertRaises(ValueError):
            style("hi", "sparkles", level="ansi16")

    def test_rgb_styles(self):
        from colorprobe import bg_rgb, fg_rgb, style_rgb
        self.assertEqual(fg_rgb(255, 0, 128), "38;2;255;0;128")
        self.assertEqual(fg_rgb((1, 2, 3)), "38;2;1;2;3")
        self.assertEqual(bg_rgb(0, 0, 0), "48;2;0;0;0")
        self.assertEqual(style_rgb("hi", fg=(255, 0, 0), level="truecolor"),
                         "\x1b[38;2;255;0;0mhi\x1b[0m")
        self.assertEqual(style_rgb("hi", fg=(255, 0, 0), level="none"), "hi")
        with self.assertRaises(ValueError):
            fg_rgb(256, 0, 0)
        with self.assertRaises(ValueError):
            fg_rgb((1, 2))

    def test_cli(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(colorprobe.main(["--json"]), 0)
        payload = json.loads(out.getvalue())
        self.assertIn(payload["level"], colorprobe.LEVELS)

    def test_cli_strip(self):
        import sys
        old_stdin = sys.stdin
        try:
            sys.stdin = io.StringIO("\x1b[32mgreen\x1b[0m text")
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(colorprobe.main(["--strip"]), 0)
            self.assertEqual(out.getvalue(), "green text")
        finally:
            sys.stdin = old_stdin


if __name__ == "__main__":
    unittest.main()
