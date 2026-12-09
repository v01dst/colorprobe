"""colorprobe — detect terminal color support and handle ANSI escapes."""

import argparse
import json
import os
import re
import sys

__version__ = "0.2.0"
__all__ = [
    "detect", "supports_color", "strip_ansi", "has_ansi", "style", "wrap",
    "fg_rgb", "bg_rgb", "style_rgb",
    "LEVELS", "main", "__version__",
]

LEVELS = ("none", "ansi16", "ansi256", "truecolor")

_ANSI_RE = re.compile(
    r"\x1b\[[0-9;?]*[ -/]*[@-~]"          # CSI sequences
    r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"  # OSC sequences
    r"|\x1b[@-Z\\-_]"                      # single-char escapes
)

STYLES = {
    "bold": "1", "dim": "2", "italic": "3", "underline": "4",
    "red": "31", "green": "32", "yellow": "33", "blue": "34",
    "magenta": "35", "cyan": "36", "white": "37", "gray": "90",
    "bright_red": "91", "bright_green": "92", "bright_yellow": "93",
    "bright_blue": "94", "bright_magenta": "95", "bright_cyan": "96",
}


def _stream_is_tty(stream):
    getter = getattr(stream, "isatty", None)
    if not callable(getter):
        return False
    try:
        return bool(getter())
    except Exception:
        return False


def detect(env=None, stream=None):
    """Return the color level: none | ansi16 | ansi256 | truecolor.

    Precedence: NO_COLOR < FORCE_COLOR < CLICOLOR=0 < TERM=dumb < not-a-tty
    < COLORTERM < TERM patterns. `env` defaults to os.environ and `stream`
    to sys.stdout.
    """
    env = os.environ if env is None else env
    stream = sys.stdout if stream is None else stream
    if "NO_COLOR" in env:
        return "none"
    force = env.get("FORCE_COLOR")
    if force is not None:
        value = str(force).strip().lower()
        if value in ("0", "false"):
            return "none"
        if value in ("2", "256"):
            return "ansi256"
        if value in ("3", "truecolor", "true"):
            return "truecolor"
        return "ansi16"
    if env.get("CLICOLOR") == "0":
        return "none"
    term = str(env.get("TERM", "")).lower()
    if term == "dumb":
        return "none"
    if not _stream_is_tty(stream):
        return "none"
    colorterm = str(env.get("COLORTERM", "")).lower()
    if colorterm in ("truecolor", "24bit"):
        return "truecolor"
    if "256color" in term or "256" in term:
        return "ansi256"
    if any(token in term for token in ("color", "xterm", "screen", "tmux", "rxvt", "linux", "ansi", "vt100")):
        return "ansi16"
    return "none"


def supports_color(env=None, stream=None):
    return detect(env=env, stream=stream) != "none"


def strip_ansi(text):
    return _ANSI_RE.sub("", text)


def has_ansi(text):
    return _ANSI_RE.search(text) is not None


def wrap(text, *codes, level=None, env=None, stream=None):
    """Wrap text in ANSI codes unless the detected level is none."""
    if level is None:
        level = detect(env=env, stream=stream)
    if level == "none" or not codes:
        return text
    joined = ";".join(str(c) for c in codes)
    return f"\x1b[{joined}m{text}\x1b[0m"


def style(text, name, level=None, env=None, stream=None):
    """Wrap text in a named style (see STYLES); unknown names raise ValueError."""
    try:
        code = STYLES[name]
    except KeyError:
        raise ValueError(f"unknown style {name!r} (expected one of {sorted(STYLES)})") from None
    return wrap(text, code, level=level, env=env, stream=stream)


def _check_rgb(rgb):
    try:
        r, g, b = rgb
    except (TypeError, ValueError):
        raise ValueError(f"expected an (r, g, b) triple, got {rgb!r}") from None
    for channel in (r, g, b):
        if not isinstance(channel, int) or isinstance(channel, bool) or not 0 <= channel <= 255:
            raise ValueError(f"RGB channel out of range 0-255: {channel!r}")
    return r, g, b


def fg_rgb(r, g=None, b=None):
    """ANSI 24-bit foreground code for an (r, g, b) triple or 3 ints."""
    if g is None and b is None:
        r, g, b = _check_rgb(r)
    else:
        r, g, b = _check_rgb((r, g, b))
    return f"38;2;{r};{g};{b}"


def bg_rgb(r, g=None, b=None):
    """ANSI 24-bit background code for an (r, g, b) triple or 3 ints."""
    if g is None and b is None:
        r, g, b = _check_rgb(r)
    else:
        r, g, b = _check_rgb((r, g, b))
    return f"48;2;{r};{g};{b}"


def style_rgb(text, fg=None, bg=None, level=None, env=None, stream=None):
    """Wrap text in 24-bit RGB color codes (plain text when level is none)."""
    codes = []
    if fg is not None:
        codes.append(fg_rgb(fg))
    if bg is not None:
        codes.append(bg_rgb(bg))
    return wrap(text, *codes, level=level, env=env, stream=stream)


def main(argv=None):
    p = argparse.ArgumentParser(prog="colorprobe", description=__doc__)
    p.add_argument("--json", action="store_true", help="print the detection result as JSON")
    p.add_argument("--strip", action="store_true", help="strip ANSI escapes from stdin to stdout")
    args = p.parse_args(argv)
    if args.strip:
        data = sys.stdin.read()
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
        sys.stdout.write(strip_ansi(data))
        return 0
    level = detect()
    if args.json:
        print(json.dumps({"level": level, "supports_color": level != "none",
                          "is_tty": _stream_is_tty(sys.stdout)}, indent=2))
    else:
        print(level)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
