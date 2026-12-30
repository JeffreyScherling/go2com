import argparse
import sys
from pathlib import Path

from lark.exceptions import UnexpectedInput

from .interpreter import run
from .robot import DryRunRobot, Go2Robot, RobotError


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--interface", help="z. B. enp3s0; ohne Angabe nur Trockenlauf")
    args = ap.parse_args()

    try:
        source = Path(args.script).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"Skript nicht lesbar: {e}", file=sys.stderr)
        return 1

    try:
        robot = Go2Robot(args.interface) if args.interface else DryRunRobot()
        run(source, robot)
    except UnexpectedInput as e:
        print(f"Syntaxfehler in Zeile {e.line}, Spalte {e.column}:", file=sys.stderr)
        print(e.get_context(source), file=sys.stderr)
        return 1
    except RobotError as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Abgebrochen.", file=sys.stderr)
        return 130
    return 0
