import math
import sys
import time
from functools import wraps
from pathlib import Path

from lark import Lark
from lark.visitors import Interpreter

parser = Lark(
    Path(__file__).with_name("grammar.lark").read_text(encoding="utf-8"),
    parser="lalr",
    propagate_positions=True,
)

DEFAULT_SPEED = 0.3  # m/s
MIN_SPEED = 0.1      # Startwerte der Grenzen, im Skript änderbar
MAX_SPEED = 0.4
SLOW, FAST, STEP = 0.2, 0.4, 0.1
DEFAULT_DISTANCE = 1.0  # m
TURN_SPEED = 18.0    # Grad/s, also 90 Grad in 5 s
SLOW_TURN, FAST_TURN = 12.0, 24.0
MIN_TURN_SPEED, MAX_TURN_SPEED = 6.0, 36.0  # Startwerte, im Skript änderbar
DEFAULT_ANGLE = 90.0  # Grad
MAX_DURATION = 10.0  # s pro Befehl, bei Bewegungen durch range_* ersetzbar


class ScriptError(Exception):
    """Das Skript ist syntaktisch richtig, aber so nicht ausführbar."""


def _round(value):
    """Tempo und Winkel haben höchstens zwei Nachkommastellen."""
    return round(float(value), 2)


def _clamp(tree, name, unit, value, low, high):
    """Auf low bis high begrenzen und falsche Werte melden."""
    value = _round(value)
    limited = max(low, min(value, high))
    if limited != value:
        print(f"Warnung: Zeile {tree.meta.line} falsch konfiguriert: {name} "
              f"{value:g} {unit} liegt nicht zwischen min. {low:g} und "
              f"max. {high:g} {unit}. Es gilt {limited:g} {unit}.")
    return limited


class SimulatedClock:
    """Ersetzt `time` im Trockenlauf: Pausen vergehen sofort."""

    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def with_delay(method):
    """Nach einem Roboterbefehl die mit `set delay` gewählte Pause einlegen."""
    @wraps(method)
    def wrapper(self, tree):
        method(self, tree)
        self.clock.sleep(self.delay)
    return wrapper


class Go2Interpreter(Interpreter):
    def __init__(self, robot, clock=None):
        self.robot = robot
        self.clock = clock or time
        self.speed = DEFAULT_SPEED
        self.slowest, self.fastest = MIN_SPEED, MAX_SPEED
        self.step = STEP
        self.max_distance = None  # m, ohne `set range_speed` gilt MAX_DURATION
        self.max_angle = None  # Grad, ohne `set range_turn` gilt MAX_DURATION
        self.turn_rate = TURN_SPEED
        self.turn_slowest, self.turn_fastest = MIN_TURN_SPEED, MAX_TURN_SPEED
        self.levels = {
            "slow_speed": SLOW, "normal_speed": DEFAULT_SPEED, "fast_speed": FAST,
            "slow_turn": SLOW_TURN, "normal_turn": TURN_SPEED, "fast_turn": FAST_TURN,
        }
        self.distance = DEFAULT_DISTANCE
        self.angle = DEFAULT_ANGLE
        self.delay = 0.0  # s, ohne `set delay` keine Pause

    @with_delay
    def stand_up(self, tree):
        self.robot.stand_up()

    @with_delay
    def lay_down(self, tree):
        self.robot.lay_down()

    @with_delay
    def sit_down(self, tree):
        self.robot.sit_down()

    @with_delay
    def rise_sit(self, tree):
        self.robot.rise_sit()

    @with_delay
    def balance_stand(self, tree):
        self.robot.balance_stand()

    @with_delay
    def hello(self, tree):
        self.robot.hello()

    @with_delay
    def stop(self, tree):
        self.robot.stop()

    def set_speed(self, tree):
        self._set_speed(tree, float(tree.children[0]))

    def show_speed(self, tree):
        print(f"Tempo: {self.speed:g} m/s (min. {self.slowest:g}, max. {self.fastest:g})")

    def show_turn_speed(self, tree):
        print(f"Drehtempo: {self.turn_rate:g} Grad/s "
              f"(min. {self.turn_slowest:g}, max. {self.turn_fastest:g})")

    def set_distance(self, tree):
        self.distance = float(tree.children[0])

    def set_delay(self, tree):
        self.delay = self._limit_pause(tree.children[0])

    def set_angle(self, tree):
        self.angle = _round(tree.children[0])

    # Mit Zahl den Wert der Stufe ändern, ohne Zahl mit diesem Tempo fahren
    def speed_level(self, tree):
        value, = tree.children
        if value is None:
            self._set_speed(tree, self.levels[tree.data])
        else:
            self.levels[tree.data] = self._limit_speed(tree, value)

    def turn_level(self, tree):
        value, = tree.children
        if value is None:
            self._set_turn_speed(tree, self.levels[tree.data])
        else:
            self.levels[tree.data] = self._limit_turn_speed(tree, value)

    slow_speed = normal_speed = fast_speed = speed_level
    slow_turn = normal_turn = fast_turn = turn_level

    # Mit Zahl die Grenze ändern, ohne Zahl mit diesem Tempo fahren
    def min_speed(self, tree):
        value, = tree.children
        if value is None:
            self._set_speed(tree, self.slowest)
        else:
            self.slowest = _round(value)
            self._set_speed(tree, self.speed)

    def max_speed(self, tree):
        value, = tree.children
        if value is None:
            self._set_speed(tree, self.fastest)
        else:
            self.fastest = _round(value)
            self._set_speed(tree, self.speed)

    def speed_step(self, tree):
        self.step = _round(tree.children[0])

    def range_speed(self, tree):
        self.max_distance = _round(tree.children[0])

    def range_turn(self, tree):
        self.max_angle = _round(tree.children[0])

    def set_turn_speed(self, tree):
        self._set_turn_speed(tree, tree.children[0])

    def min_turn(self, tree):
        value, = tree.children
        if value is None:
            self._set_turn_speed(tree, self.turn_slowest)
        else:
            self.turn_slowest = _round(value)
            self._set_turn_speed(tree, self.turn_rate)

    def max_turn(self, tree):
        value, = tree.children
        if value is None:
            self._set_turn_speed(tree, self.turn_fastest)
        else:
            self.turn_fastest = _round(value)
            self._set_turn_speed(tree, self.turn_rate)

    def slower(self, tree):
        self._set_speed(tree, self.speed - self.step)

    def faster(self, tree):
        self._set_speed(tree, self.speed + self.step)

    @with_delay
    def move(self, tree):
        direction, distance = tree.children
        distance = self.distance if distance is None else float(distance)
        v = self.speed
        vx, vy = {"forward": (v, 0), "backward": (-v, 0),
                  "left": (0, v), "right": (0, -v)}[direction.lower()]
        distance = self._limit_way(tree, distance, v, self.max_distance, "m")
        self._drive(vx, vy, 0, distance / v)  # ohne Rückmeldung nur ungefähr

    @with_delay
    def turn(self, tree):
        side, angle = tree.children
        angle = self.angle if angle is None else _round(angle)
        rate = round(math.radians(self.turn_rate), 5)  # rad/s
        w = rate if side.lower() == "left" else -rate
        angle = self._limit_way(tree, angle, self.turn_rate, self.max_angle, "Grad")
        self._drive(0, 0, w, math.radians(angle) / rate)  # Winkel nur ungefähr

    def wait(self, tree):
        self.clock.sleep(self._limit_pause(tree.children[0]))

    def repeat(self, tree):
        count, *body = tree.children
        for _ in range(int(count)):
            for statement in body:
                self.visit(statement)

    def _set_speed(self, tree, value):
        """Einzige Stelle, die das Tempo setzt: immer zwischen min und max."""
        self.speed = self._limit_speed(tree, value)

    def _limit_speed(self, tree, value):
        return _clamp(tree, "Tempo", "m/s", value, self.slowest, self.fastest)

    def _set_turn_speed(self, tree, value):
        self.turn_rate = self._limit_turn_speed(tree, value)

    def _limit_turn_speed(self, tree, value):
        return _clamp(tree, "Drehtempo", "Grad/s", value,
                      self.turn_slowest, self.turn_fastest)

    def _limit_way(self, tree, way, speed, limit, unit):
        """Strecke oder Winkel auf range_* begrenzen, ohne range_* auf 10 s."""
        reason = "range_speed" if unit == "m" else "range_turn"
        if limit is None:
            limit = round(speed * MAX_DURATION, 2)
            reason = f"höchstens {MAX_DURATION:g} s"
        if way > limit:
            print(f"Warnung: Zeile {tree.meta.line}: {way:g} {unit} gekürzt auf "
                  f"{limit:g} {unit} ({reason})")
        return min(way, limit)

    def _limit_pause(self, value):
        seconds = float(value)
        if seconds > MAX_DURATION:
            print(f"Warnung: Pause {seconds:g} s gekürzt auf {MAX_DURATION:g} s")
        return min(seconds, MAX_DURATION)

    def _drive(self, vx, vy, vyaw, seconds):
        # Move regelmäßig nachsenden, danach stoppen; bei Abbruch stoppt run()
        end = self.clock.monotonic() + seconds
        while (rest := end - self.clock.monotonic()) > 0.001:
            self.robot.move(vx, vy, vyaw)
            self.clock.sleep(min(0.1, rest))  # genau enden, nicht im 0,1-s-Raster
        self.robot.stop()


class ScriptCheck(Interpreter):
    """Prüft vorab Tempogrenzen und ob vor `move`/`turn` ein `balance stand` gilt.

    Der Go2 meldet abgelehnte Move-Befehle nicht zurück. `balance stand` ist
    nach `stand up` nur einmal nötig und gilt auch nach `sit down`/`rise sit`.
    """

    def __init__(self):
        self.slowest, self.fastest = MIN_SPEED, MAX_SPEED
        self.turn_slowest, self.turn_fastest = MIN_TURN_SPEED, MAX_TURN_SPEED
        self.balanced = False
        self.needed = None  # Befehl, um aus dem Sitzen oder Liegen aufzustehen

    def stand_up(self, tree):
        self.balanced, self.needed = False, None

    def sit_down(self, tree):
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

    turn = move

    def min_speed(self, tree):
        if tree.children[0] is not None:
            self.slowest = _round(tree.children[0])
            self._check_limits(tree, "Tempogrenzen", "m/s", self.slowest, self.fastest)

    def max_speed(self, tree):
        if tree.children[0] is not None:
            self.fastest = _round(tree.children[0])
            self._check_limits(tree, "Tempogrenzen", "m/s", self.slowest, self.fastest)

    def min_turn(self, tree):
        if tree.children[0] is not None:
            self.turn_slowest = _round(tree.children[0])
            self._check_turn_limits(tree)

    def max_turn(self, tree):
        if tree.children[0] is not None:
            self.turn_fastest = _round(tree.children[0])
            self._check_turn_limits(tree)

    def speed_step(self, tree):
        if _round(tree.children[0]) == 0:
            raise ScriptError(f"Zeile {tree.meta.line}: Die Schrittweite muss "
                              "mindestens 0.01 m/s sein.")

    def range_speed(self, tree):
        if _round(tree.children[0]) == 0:
            raise ScriptError(f"Zeile {tree.meta.line}: `{tree.data}` muss "
                              "mindestens 0.01 sein.")

    range_turn = range_speed

    def _check_turn_limits(self, tree):
        self._check_limits(tree, "Drehtempogrenzen", "Grad/s",
                           self.turn_slowest, self.turn_fastest)

    @staticmethod
    def _check_limits(tree, name, unit, low, high):
        if not 0 < low <= high:
            raise ScriptError(f"Zeile {tree.meta.line}: {name} min. {low:g} und "
                              f"max. {high:g} {unit} passen nicht (0 < min <= max).")

    def repeat(self, tree):
        count, *body = tree.children
        # Der zweite Durchlauf beginnt evtl. in anderer Haltung, danach ändert
        # sich nichts mehr
        for _ in range(min(int(count), 2)):
            for statement in body:
                self.visit(statement)


def run(source, robot, clock=None):
    tree = parser.parse(source)  # erst alles prüfen, dann bewegen
    ScriptCheck().visit(tree)
    try:
        Go2Interpreter(robot, clock).visit(tree)
    except BaseException:  # auch Strg+C: Roboter vor dem Abbruch anhalten
        try:
            robot.stop()
        except Exception as e:
            print(f"Warnung: Anhalten fehlgeschlagen: {e}", file=sys.stderr)
        raise
