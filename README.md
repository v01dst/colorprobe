# colorprobe

Detect terminal color support the way CLI tools actually decide it —
`NO_COLOR`, `FORCE_COLOR`, `CLICOLOR`, `TERM=dumb`, tty checks, `COLORTERM`
and 256-color terms — plus ANSI strip/wrap helpers. Pure Python stdlib.

```python
from colorprobe import detect, strip_ansi, style

detect()                                   # "none" | "ansi16" | "ansi256" | "truecolor"
detect(env={"TERM": "xterm-256color"}, stream=tty)  # "ansi256"
strip_ansi(text)                           # remove CSI/OSC escapes
style("ok", "bold", level="ansi16")        # "\x1b[1mok\x1b[0m" (plain when level="none")
```

Precedence: `NO_COLOR` (any value, even empty) wins over everything;
`FORCE_COLOR` maps `0/false`→none, `2`→ansi256, `3/truecolor`→truecolor,
anything else→ansi16, and overrides the tty check; then `CLICOLOR=0`,
`TERM=dumb`, non-tty → none; finally `COLORTERM` and `TERM` patterns.

```bash
colorprobe              # print level for this terminal
colorprobe --json
cat colored.log | colorprobe --strip
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see `LICENSE`.
