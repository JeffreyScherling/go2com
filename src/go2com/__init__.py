import argparse
import signal
import sys
from pathlib import Path

from lark.exceptions import UnexpectedInput

from .interpreter import ScriptError, SimulatedClock, run
from .robot import DryRunRobot, Go2Robot, RobotError


EXTENSION = ".go2"
STOP_SIGNALS = (signal.SIGTERM, signal.SIGHUP)  # kill, Terminal geschlossen


def _terminate(signum, frame):
    for s in STOP_SIGNALS:  # das Anhalten nicht durch weitere Signale stören
        signal.signal(s, signal.SIG_IGN)
    raise SystemExit(128 + signum)  # run() hält den Roboter an


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script", help=f"Skript, die Endung {EXTENSION} kann entfallen")
    ap.add_argument("--interface", help="z. B. enp3s0; ohne Angabe nur Trockenlauf")
    ap.add_argument("--no-wait", action="store_true",
                    help="Trockenlauf ohne Wartezeiten")
    args = ap.parse_args()
    if args.no_wait and args.interface:
        ap.error("--no-wait geht nur im Trockenlauf, also ohne --interface")

    for s in STOP_SIGNALS:
        if signal.getsignal(s) != signal.SIG_IGN:  # nohup respektieren
            signal.signal(s, _terminate)

    try:
        path = args.script  # ohne removesuffix(), das gibt es erst ab Python 3.9
        if not path.endswith(EXTENSION):
            path += EXTENSION
        source = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"Skript nicht lesbar: {e}", file=sys.stderr)
        return 1

    try:
        robot = Go2Robot(args.interface) if args.interface else DryRunRobot()
        run(source, robot, SimulatedClock() if args.no_wait else None)
    except UnexpectedInput as e:
        print(f"Syntaxfehler in Zeile {e.line}, Spalte {e.column}:", file=sys.stderr)
        print(e.get_context(source), file=sys.stderr)
        return 1
    except ScriptError as e:
        print(f"Fehler im Skript: {e}", file=sys.stderr)
        return 1
    except RobotError as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Abgebrochen.", file=sys.stderr)
        return 130
    return 0
