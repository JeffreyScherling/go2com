import math
import sys
import time
from copy import deepcopy
from pathlib import Path

from lark import Lark
from lark.visitors import Interpreter

parser = Lark(
    Path(__file__).with_name("grammar.lark").read_text(encoding="utf-8"),
    parser="lalr",
    propagate_positions=True,
)

# Startwerte, alle im Skript änderbar; min und max sind zugleich die Grenzen
SPEED_LEVELS = {"min": 0.1, "slow": 0.2, "normal": 0.3, "fast": 0.4, "max": 0.4}  # m/s
TURN_LEVELS = {"min": 6, "slow": 12, "normal": 18, "fast": 24, "max": 36}  # Grad/s
STEP = 0.1  # m/s
# Gelten für `move` und `turn` ohne Zahl und zugleich als Höchstwert pro Befehl
DEFAULT_DISTANCE = 1.0  # m
DEFAULT_ANGLE = 90.0  # Grad
LONGEST_WAIT = 1e9  # s, etwa 31 Jahre; viel mehr kann time.sleep() nicht

POSTURE_COMMANDS = {"stand_up", "lay_down", "sit_down", "rise_sit", "balance_stand"}


class ScriptError(Exception):
    """Das Skript ist syntaktisch richtig, aber so nicht ausführbar."""


def _round(value):
    """Tempo, Strecke und Winkel haben höchstens zwei Nachkommastellen."""
    return round(float(value), 2)


class Pace:
    """Tempo einer Bewegungsart (`move` oder `turn`) mit Stufen und Grenzen."""

    def __init__(self, name, unit, levels):
        self.name, self.unit = name, unit
        self.levels = dict(levels)
        self.value = levels["normal"]

    def __str__(self):
        return (f"{self.name}: {self.value:g} {self.unit} "
                f"(min. {self.levels['min']:g}, max. {self.levels['max']:g})")

    def set(self, tree, value):
        """Einzige Stelle, die das Tempo setzt: immer zwischen min und max."""
        self.value = self._limit(tree, value)

    def set_level(self, tree):
        """Mit Zahl den Wert der Stufe ändern, ohne Zahl mit diesem Tempo fahren."""
        level, value = tree.data.split("_")[0], tree.children[0]
        if value is None:
            self.set(tree, self.levels[level])
        elif level in ("min", "max"):
            self.levels[level] = _round(value)
            self.set(tree, self.value)  # an die neue Grenze anpassen
        else:
            self.levels[level] = self._limit(tree, value)

    def check_limit(self, tree):
        """Für die Vorabprüfung: Grenze übernehmen, unmögliche Werte ablehnen."""
        if tree.children[0] is None:
            return
        self.levels[tree.data.split("_")[0]] = _round(tree.children[0])
        low, high = self.levels["min"], self.levels["max"]
        if not 0 < low <= high:
            raise ScriptError(f"Zeile {tree.meta.line}: {self.name}grenzen min. {low:g} "
                              f"und max. {high:g} {self.unit} passen nicht "
                              "(0 < min <= max).")

    def _limit(self, tree, value):
        low, high = self.levels["min"], self.levels["max"]
        value = _round(value)
        limited = max(low, min(value, high))
        if limited != value:
            print(f"Warnung: Zeile {tree.meta.line} falsch konfiguriert: {self.name} "
                  f"{value:g} {self.unit} liegt nicht zwischen min. {low:g} und "
                  f"max. {high:g} {self.unit}. Es gilt {limited:g} {self.unit}.")
        return limited


def walking_pace():
    return Pace("Tempo", "m/s", SPEED_LEVELS)


def turning_pace():
    return Pace("Drehtempo", "Grad/s", TURN_LEVELS)


class SimulatedClock:
    """Ersetzt `time` im Trockenlauf: Pausen vergehen sofort."""

    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Go2Interpreter(Interpreter):
    def __init__(self, robot, clock=None):
        self.robot = robot
        self.clock = clock or time
        self.walking, self.turning = walking_pace(), turning_pace()
        self.step = STEP
        self.distance = DEFAULT_DISTANCE
        self.angle = DEFAULT_ANGLE

    def stand_up(self, tree):
        self.robot.stand_up()

    def lay_down(self, tree):
        self.robot.lay_down()

    def sit_down(self, tree):
        self.robot.sit_down()

    def rise_sit(self, tree):
        self.robot.rise_sit()

    def balance_stand(self, tree):
        self.robot.balance_stand()

    def hello(self, tree):
        self.robot.hello()

    def stop(self, tree):
        self.robot.stop()

    def set_speed(self, tree):
        self.walking.set(tree, tree.children[0])

    def set_turn_speed(self, tree):
        self.turning.set(tree, tree.children[0])

    def slower(self, tree):
        self.walking.set(tree, self.walking.value - self.step)

    def faster(self, tree):
        self.walking.set(tree, self.walking.value + self.step)

    def walking_level(self, tree):
        self.walking.set_level(tree)

    def turning_level(self, tree):
        self.turning.set_level(tree)

    min_speed = slow_speed = normal_speed = fast_speed = max_speed = walking_level
    min_turn = slow_turn = normal_turn = fast_turn = max_turn = turning_level

    def show_speed(self, tree):
        print(self.walking)

    def show_turn_speed(self, tree):
        print(self.turning)

    def set_distance(self, tree):
        self.distance = _round(tree.children[0])

    def set_angle(self, tree):
        self.angle = _round(tree.children[0])

    def speed_step(self, tree):
        self.step = _round(tree.children[0])

    def move(self, tree):
        direction, distance = tree.children
        distance = self.distance if distance is None else _round(distance)
        v = self.walking.value
        vx, vy = {"forward": (v, 0), "backward": (-v, 0),
                  "left": (0, v), "right": (0, -v)}[direction.lower()]
        distance = self._limit_way(tree, distance, self.distance, "m", "distance")
        self._drive(vx, vy, 0, distance / v)  # ohne Rückmeldung nur ungefähr

    def turn(self, tree):
        side, angle = tree.children
        angle = self.angle if angle is None else _round(angle)
        rate = round(math.radians(self.turning.value), 5)  # rad/s
        w = rate if side.lower() == "left" else -rate
        angle = self._limit_way(tree, angle, self.angle, "Grad", "angle")
        self._drive(0, 0, w, math.radians(angle) / rate)  # Winkel nur ungefähr

    def wait(self, tree):
        self.clock.sleep(float(tree.children[0]))

    def repeat(self, tree):
        count, *body = tree.children
        for _ in range(int(count)):
            for statement in body:
                self.visit(statement)

    @staticmethod
    def _limit_way(tree, way, limit, unit, setting):
        """Strecke oder Winkel auf `set distance` bzw. `set angle` begrenzen."""
        if way > limit:
            print(f"Warnung: Zeile {tree.meta.line}: {way:g} {unit} gekürzt auf "
                  f"{limit:g} {unit} (set {setting})")
        return min(way, limit)

    def _drive(self, vx, vy, vyaw, seconds):
        # Move regelmäßig nachsenden, danach stoppen; bei Abbruch stoppt Session
        end = self.clock.monotonic() + seconds
        while (rest := end - self.clock.monotonic()) > 0.001:
            self.robot.move(vx, vy, vyaw)
            self.clock.sleep(min(0.1, rest))  # genau enden, nicht im 0,1-s-Raster
        self.robot.stop()


class ScriptCheck(Interpreter):
    """Prüft vorab die Haltung vor `move`/`turn` und alle unmöglichen Werte.

    Der Go2 meldet abgelehnte Move-Befehle nicht zurück. `balance stand` ist
    nach `stand up` nur einmal nötig und gilt auch nach `sit down`/`rise sit`.
    """

    def __init__(self):
        self.walking, self.turning = walking_pace(), turning_pace()
        self.balanced = False
        self.needed = None  # Befehl, um aus dem Sitzen oder Liegen aufzustehen

    def copy(self):
        new = ScriptCheck()  # deepcopy() scheitert an __getattr__ von Lark
        new.walking, new.turning = deepcopy(self.walking), deepcopy(self.turning)
        new.balanced, new.needed = self.balanced, self.needed
        return new

    def stand_up(self, tree):
        self.balanced, self.needed = False, None

    def sit_down(self, tree):
        if self.needed is None:  # nach `lay down` bleibt `stand up` nötig
            self.needed = "rise sit"

    def lay_down(self, tree):
        self.balanced, self.needed = False, "stand up"

    def balance_stand(self, tree):
        if self.needed is None:
            self.balanced = True

    def rise_sit(self, tree):
        if self.needed == "rise sit":
            self.needed = None

    def move(self, tree):
        missing = self.needed or (None if self.balanced else "balance stand")
        if missing:
            raise ScriptError(f"Zeile {tree.meta.line}: Vor `{tree.data}` "
                              f"fehlt `{missing}`.")
        if tree.children[1] is not None:
            self._check_way(tree, tree.children[1])

    turn = move

    def walking_limit(self, tree):
        self.walking.check_limit(tree)

    def turning_limit(self, tree):
        self.turning.check_limit(tree)

    min_speed = max_speed = walking_limit
    min_turn = max_turn = turning_limit

    def speed_step(self, tree):
        if _round(tree.children[0]) == 0:
            raise ScriptError(f"Zeile {tree.meta.line}: Die Schrittweite muss "
                              "mindestens 0.01 m/s sein.")

    def set_distance(self, tree):
        self._check_way(tree, tree.children[0])

    set_angle = set_distance

    @staticmethod
    def _check_way(tree, way):
        if _round(way) == 0:
            raise ScriptError(f"Zeile {tree.meta.line}: Strecke und Winkel "
                              "müssen mindestens 0.01 sein.")

    def wait(self, tree):
        if float(tree.children[0]) > LONGEST_WAIT:
            raise ScriptError(f"Zeile {tree.meta.line}: Die Pause ist zu lang, "
                              f"möglich sind höchstens {LONGEST_WAIT:.0f} s.")

    def repeat(self, tree):
        count, *body = tree.children
        # Der zweite Durchlauf beginnt evtl. in anderer Haltung, danach ändert
        # sich nichts mehr
        for _ in range(min(int(count), 2)):
            for statement in body:
                self.visit(statement)


class Session:
    """Führt Eingaben nacheinander aus; Haltung und Einstellungen bleiben erhalten."""

    def __init__(self, robot, clock=None):
        self.robot = robot
        self.interpreter = Go2Interpreter(robot, clock)
        self.check = ScriptCheck()

    def execute(self, source):
        tree = parser.parse(source)  # erst alles prüfen, dann bewegen
        self.check.copy().visit(tree)  # Kopie: Abgelehntes ändert nichts
        statement = None
        try:
            for statement in tree.children:
                self.interpreter.visit(statement)
                self.check.visit(statement)
        except BaseException:  # auch Strg+C: Roboter vor dem Abbruch anhalten
            self.stop()
            self._after_abort(statement)
            raise

    def stop(self):
        try:
            self.robot.stop()
        except Exception as e:
            print(f"Warnung: Anhalten fehlgeschlagen: {e}", file=sys.stderr)

    def _after_abort(self, statement):
        """Die Prüfung an das anpassen, was wirklich ausgeführt wurde."""
        self.check.walking = deepcopy(self.interpreter.walking)
        self.check.turning = deepcopy(self.interpreter.turning)
        if statement and any(t.data in POSTURE_COMMANDS for t in statement.iter_subtrees()):
            self.check.lay_down(statement)  # Haltung unbekannt: `stand up` verlangen


def run(source, robot, clock=None):
    """Ein ganzes Skript mit eigenen Startwerten ausführen."""
    Session(robot, clock).execute(source)
