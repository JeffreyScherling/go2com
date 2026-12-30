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
MIN_SPEED = 0.1
MAX_SPEED = 0.5      # m/s, bewusst konservativ
SLOW, FAST, STEP = 0.3, 0.4, 0.1
DEFAULT_DISTANCE = 1.0  # m
YAW_SPEED = 0.5      # rad/s
DEFAULT_ANGLE = 90.0  # Grad
MAX_DURATION = 10.0  # s pro Befehl


def with_delay(method):
    """Nach einem Roboterbefehl die mit `set delay` gewählte Pause einlegen."""
    @wraps(method)
    def wrapper(self, tree):
        method(self, tree)
        time.sleep(self.delay)
    return wrapper


class Go2Interpreter(Interpreter):
    def __init__(self, robot):
        self.robot = robot
        self.speed = DEFAULT_SPEED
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
        self._set_speed(float(tree.children[0]))

    def set_distance(self, tree):
        self.distance = float(tree.children[0])

    def set_delay(self, tree):
        self.delay = min(float(tree.children[0]), MAX_DURATION)

    def set_angle(self, tree):
        self.angle = float(tree.children[0])

    def slow(self, tree):
        self._set_speed(SLOW)

    def fast(self, tree):
        self._set_speed(FAST)

    def slower(self, tree):
        self._set_speed(self.speed - STEP)

    def faster(self, tree):
        self._set_speed(self.speed + STEP)

    @with_delay
    def move(self, tree):
        direction, distance = tree.children
        distance = self.distance if distance is None else float(distance)
        v = self.speed
        vx, vy = {"forward": (v, 0), "backward": (-v, 0),
                  "left": (0, v), "right": (0, -v)}[direction.lower()]
        seconds = distance / v  # ohne Rückmeldung, Strecke nur ungefähr
        if seconds > MAX_DURATION:
            print(f"Warnung: {distance} m gekürzt auf {v * MAX_DURATION:.1f} m")
        self._drive(vx, vy, 0, min(seconds, MAX_DURATION))

    @with_delay
    def turn(self, tree):
        side, angle = tree.children
        angle = self.angle if angle is None else float(angle)
        w = YAW_SPEED if side.lower() == "left" else -YAW_SPEED
        seconds = math.radians(angle) / YAW_SPEED  # Winkel nur ungefähr
        if seconds > MAX_DURATION:
            limit = math.degrees(YAW_SPEED * MAX_DURATION)
            print(f"Warnung: {angle:g} Grad gekürzt auf {limit:.0f} Grad")
        self._drive(0, 0, w, min(seconds, MAX_DURATION))

    def wait(self, tree):
        time.sleep(min(float(tree.children[0]), MAX_DURATION))

    def repeat(self, tree):
        count, *body = tree.children
        for _ in range(int(count)):
            for statement in body:
                self.visit(statement)

    def _set_speed(self, value):
        self.speed = round(max(MIN_SPEED, min(value, MAX_SPEED)), 2)

    def _drive(self, vx, vy, vyaw, seconds):
        # Move regelmäßig nachsenden und am Ende immer stoppen
        end = time.monotonic() + seconds
        try:
            while time.monotonic() < end:
                self.robot.move(vx, vy, vyaw)
                time.sleep(0.1)
        finally:
            self.robot.stop()


def run(source, robot):
    tree = parser.parse(source)  # erst alles prüfen, dann bewegen
    try:
        Go2Interpreter(robot).visit(tree)
    except BaseException:  # auch Strg+C: Roboter vor dem Abbruch anhalten
        try:
            robot.stop()
        except Exception as e:
            print(f"Warnung: Anhalten fehlgeschlagen: {e}", file=sys.stderr)
        raise
