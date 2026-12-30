import argparse
import re
import signal
import sys
from pathlib import Path

from lark.exceptions import UnexpectedInput

from .interpreter import ScriptError, Session, SimulatedClock
from .robot import DryRunRobot, Go2Robot, RobotError


EXTENSION = ".go2"
SCRIPTS = Path("scripts")  # hier wird gesucht, wenn es das Skript sonst nicht gibt
ERRORS = (UnexpectedInput, ScriptError, RobotError)
STOP_SIGNALS = (signal.SIGTERM, signal.SIGHUP)  # kill, Terminal geschlossen


def _terminate(signum, frame):
    for s in STOP_SIGNALS:  # das Anhalten nicht durch weitere Signale stören
        signal.signal(s, signal.SIG_IGN)
    raise SystemExit(128 + signum)  # Session bzw. interactive() hält den Roboter an


def _report(error, source):
    if isinstance(error, UnexpectedInput):
        print(f"Syntaxfehler in Zeile {error.line}, Spalte {error.column}:", file=sys.stderr)
        print(error.get_context(source), file=sys.stderr)
    elif isinstance(error, ScriptError):
        print(f"Fehler im Skript: {error}", file=sys.stderr)
    else:
        print(f"Abbruch: {error}", file=sys.stderr)


def _is_open(source):
    """Fehlt noch eine schließende Klammer von `repeat`?"""
    code = re.sub(r"#[^\n]*", "", source)
    return code.count("{") > code.count("}")


def interactive(session):
    """Befehle einzeln eingeben; nach Fehlern und Strg+C geht es weiter."""
    try:
        import readline  # noqa: F401  Pfeiltasten und Verlauf für input()
    except ImportError:
        pass
    print("Interaktiver Modus: Strg+C hält an, exit oder Strg+D beendet.")
    source = ""
    while True:
        waiting = True  # auf eine Eingabe; sonst hält execute() selbst an
        try:
            source += input("...> " if source else "go2> ") + "\n"
            waiting = False
            if source.strip().lower() in ("exit", "quit"):
                return 0
            if _is_open(source):
                continue
            session.execute(source)
        except EOFError:
            print()
            return 0
        except ERRORS as e:
            _report(e, source)
            if not sys.stdin.isatty():  # umgeleitete Eingabe: nicht weitermachen
                return 1
        except KeyboardInterrupt:
            if waiting:
                session.stop()
            print("\nAngehalten.", file=sys.stderr)
        except BaseException:  # kill, Terminal geschlossen
            if waiting:
                session.stop()
            raise
        source = ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script", nargs="?",
                    help=f"Skript, die Endung {EXTENSION} und der Ordner "
                         f"{SCRIPTS}/ können entfallen; "
                         "ohne Skript startet der interaktive Modus")
    ap.add_argument("--interface", help="z. B. enp3s0; ohne Angabe nur Trockenlauf")
    ap.add_argument("--no-wait", action="store_true",
                    help="Trockenlauf ohne Wartezeiten")
    args = ap.parse_args()
    if args.no_wait and args.interface:
        ap.error("--no-wait geht nur im Trockenlauf, also ohne --interface")

    for s in STOP_SIGNALS:
        if signal.getsignal(s) != signal.SIG_IGN:  # nohup respektieren
            signal.signal(s, _terminate)

    source = ""
    if args.script is not None:
        path = args.script  # ohne removesuffix(), das gibt es erst ab Python 3.9
        if not path.endswith(EXTENSION):
            path += EXTENSION
        if not Path(path).exists() and (SCRIPTS / path).exists():
            path = SCRIPTS / path
        try:
            source = Path(path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            print(f"Skript nicht lesbar: {e}", file=sys.stderr)
            return 1

    try:
        robot = Go2Robot(args.interface) if args.interface else DryRunRobot()
        session = Session(robot, SimulatedClock() if args.no_wait else None)
        if args.script is None:
            return interactive(session)
        session.execute(source)
    except ERRORS as e:
        _report(e, source)
        return 1
    except KeyboardInterrupt:
        print("Abgebrochen.", file=sys.stderr)
        return 130
    return 0
