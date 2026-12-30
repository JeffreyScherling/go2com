import argparse
from pathlib import Path

from lark.exceptions import UnexpectedInput

from .interpreter import run
from .robot import DryRunRobot, Go2Robot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--interface", help="z. B. enp3s0; ohne Angabe nur Trockenlauf")
    args = ap.parse_args()

    source = Path(args.script).read_text(encoding="utf-8")
    robot = Go2Robot(args.interface) if args.interface else DryRunRobot()
    try:
        run(source, robot)
    except UnexpectedInput as e:
        print(f"Syntaxfehler in Zeile {e.line}, Spalte {e.column}:")
        print(e.get_context(source))
