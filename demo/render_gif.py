"""Render demo/querygate-demo.gif from a real `querygate check` run.

Usage (from the repo root, with querygate-spark installed):

    pip install pillow
    python demo/render_gif.py

The command output in the GIF is captured live from `querygate`, not typed by hand.
The LLM step needs a model and API key (environment variables or the repository's .env,
for example QUERYGATE_MODEL=gemini/gemini-2.5-flash and GEMINI_API_KEY=...) and
`pip install "querygate-spark[llm]"`. The script stops if the LLM is not actually called.
To record with charmbracelet/vhs instead, run `vhs demo/demo.tape`.
"""
from __future__ import annotations

import os
import pathlib
import time
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "querygate-demo.gif"
COLS, ROWS = 96, 16
FONT_SIZE = 16
PAD = 18
BG, FG = (24, 26, 33), (220, 223, 228)
PROMPT, CMD = (97, 175, 239), (229, 229, 229)
COLORS = {"WARNING": (229, 192, 123), "INVALID": (224, 108, 117), "OK": (152, 195, 121)}

COMMANDS = [
    # Scene 1: rules only (offline, about 1 ms per query)
    "cat revenue.sql",
    "querygate check --mode rules revenue.sql churn.sql",
    "echo $?",
    "clear",
    # Scene 2: a fan-out bug the rules cannot see; the LLM reviewer catches it
    "cat fanout.sql",
    "querygate check --mode rules fanout.sql",
    "querygate check --mode llm --suggest fanout.sql",
]
# The LLM step reads the model and key from the repository's .env (or the environment), like the CLI does.
ROOT_ENV = HERE.parent / ".env"


def find_font() -> ImageFont.FreeTypeFont:
    for name in ("DejaVuSansMono.ttf", "Menlo.ttc", "Consolas.ttf", "consola.ttf", "LiberationMono-Regular.ttf"):
        try:
            return ImageFont.truetype(name, FONT_SIZE)
        except OSError:
            continue
    for p in pathlib.Path("/usr/share/fonts").rglob("*Mono*.ttf"):
        return ImageFont.truetype(str(p), FONT_SIZE)
    sys.exit("no monospace TrueType font found")


def run(cmd: str, last_code: int) -> tuple[list[str], int]:
    if cmd == "echo $?":
        return [str(last_code)], last_code
    if cmd.startswith("cat "):
        return (HERE / cmd.split()[1]).read_text(encoding="utf-8").rstrip("\n").splitlines(), 0
    argv = [sys.executable, "-m", "querygate_spark.cli", *cmd.split()[1:]]
    env = dict(os.environ)
    if ROOT_ENV.exists():
        env.setdefault("QUERYGATE_ENV_FILE", str(ROOT_ENV))
    p = subprocess.run(argv, cwd=HERE, capture_output=True, text=True, env=env)
    if "--mode llm" in cmd and (p.returncode == 3 or "model:" not in p.stdout):
        sys.exit(f"LLM step did not run, refusing to render a fake demo:\n{p.stdout}{p.stderr}")
    return p.stdout.rstrip("\n").splitlines(), p.returncode


def wrap(line: str) -> list[str]:
    return [line] if len(line) <= COLS else textwrap.wrap(line, COLS, subsequent_indent="    ")


def main() -> None:
    font = find_font()
    cw = font.getbbox("M")[2]
    lh = int(FONT_SIZE * 1.45)
    size = (PAD * 2 + cw * COLS, PAD * 2 + lh * ROWS)
    screen: list[list[tuple[str, tuple]]] = []
    frames: list[Image.Image] = []
    durations: list[int] = []

    def snap(ms: int, cursor: bool = False) -> None:
        img = Image.new("RGB", size, BG)
        d = ImageDraw.Draw(img)
        for r, segs in enumerate(screen[-ROWS:]):
            x = PAD
            for text, color in segs:
                d.text((x, PAD + r * lh), text, font=font, fill=color)
                x += cw * len(text)
            if cursor and r == len(screen[-ROWS:]) - 1:
                d.rectangle([x, PAD + r * lh + 2, x + cw - 2, PAD + r * lh + lh - 4], fill=FG)
        frames.append(img)
        durations.append(ms)

    def colored(line: str) -> list[tuple[str, tuple]]:
        for word, color in COLORS.items():
            tag = f": {word}"
            if tag in line:
                i = line.index(tag) + 2
                return [(line[:i], FG), (word, color), (line[i + len(word):], FG)]
        return [(line, FG)]

    code = 0
    screen.append([("$ ", PROMPT)])
    snap(700, cursor=True)
    for cmd in COMMANDS:
        for i in range(0, len(cmd), 3):
            screen[-1] = [("$ ", PROMPT), (cmd[: i + 3], CMD)]
            snap(45, cursor=True)
        snap(350, cursor=True)
        if cmd == "clear":
            screen.clear()
            screen.append([("$ ", PROMPT)])
            snap(300, cursor=True)
            continue
        t0 = time.perf_counter()
        out, code = run(cmd, code)
        waited = int((time.perf_counter() - t0) * 1000)
        if "--mode llm" in cmd:  # show the real LLM wait, capped so the GIF stays short
            snap(min(waited, 4000))
        for line in out:
            for piece in wrap(line):
                screen.append(colored(piece))
        screen.append([("$ ", PROMPT)])
        snap(2600 if cmd.startswith("querygate") else 1500, cursor=True)
    snap(3500, cursor=True)
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    print(f"wrote {OUT} ({len(frames)} frames, {sum(durations) / 1000:.1f} s)")


if __name__ == "__main__":
    main()
