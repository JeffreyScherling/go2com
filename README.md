# Go2Com

A small command language (DSL) for controlling the Unitree Go2,
written in Python with Lark, managed with uv.

## Todo
- interactive mode

## Getting Started

    uv run go2com demo.go2                        # dry run
    uv run go2com demo.go2 --no-wait              # dry run without waiting times
    uv run go2com demo.go2 --interface enp3s0     # real robot

uv installs the SDK (`unitree_sdk2_python`) automatically, which requires `git`.
Replace `enp3s0` with the network interface the Go2 is connected to (list them
with `ip addr`). If no robot can be reached, the program aborts with code 3102
after about 20 s.

## Tests

    uv run pytest

The tests use a simulated clock and a fake SDK, they never move a real robot.

## Example

`demo.go2`:

```
set distance 1 m
set delay 1 s
set angle 90 deg
stand up
balance stand         # required before walking, unlocks the motors
move forward
move backward
turn left
turn right
stop
sit down
rise sit
lay down
```

## Commands

### Posture and Gestures

| Command | Go2 command | Effect |
|---|---|---|
| `stand up` | `StandUp()` | stand up |
| `balance stand` | `BalanceStand()` | required before `move` and `turn`, once after `stand up` |
| `sit down` | `Sit()` | sit down |
| `rise sit` | `RiseSit()` | get up from sitting |
| `lay down` | `StandDown()` | lie down |
| `hello` | `Hello()` | greet |
| `stop` | `StopMove()` | stop |

### Movement

| Command | Effect |
|---|---|
| `move forward 1 m` | also `backward`, `left`, `right`; without a value, `set distance` applies |
| `turn left 45 deg` | also `right` and `45°`; without a value, `set angle` applies |

### Settings

These do not move the robot and always start with `set`.

| Command | Effect | Default |
|---|---|---|
| `set speed 0.3` | walking speed within its limits | 0.3 m/s |
| `set turn speed 30 deg/s` | turning speed within its limits | 18 deg/s (90 degrees in 5 s) |
| `set speed slower` | -0.1 m/s (one step) | |
| `set speed faster` | +0.1 m/s (one step) | |
| `set speed step 0.05` | change the step of `slower` and `faster` | 0.1 m/s |
| `set distance 1 m` | default distance | 1 m |
| `set angle 90 deg` | default turning angle | 90 degrees |
| `set range_speed 5 m` | maximum distance of a single `move` | what fits into 10 s |
| `set range_turn 360 deg` | maximum angle of a single `turn` | what fits into 10 s |
| `set delay 1 s` | pause after every robot command, at most 10 s | none |

### Speed Levels

| Level | For `move` | Default | For `turn` | Default |
|---|---|---|---|---|
| lower limit | `set min_speed` | 0.1 m/s | `set min_turn` | 6 deg/s |
| slow | `set slow_speed` | 0.2 m/s | `set slow_turn` | 12 deg/s |
| normal | `set normal_speed` | 0.3 m/s | `set normal_turn` | 18 deg/s |
| fast | `set fast_speed` | 0.4 m/s | `set fast_turn` | 24 deg/s |
| upper limit | `set max_speed` | 0.4 m/s | `set max_turn` | 36 deg/s |

Without a value, the robot uses this level from now on. With a value, only the level
itself is changed: `set slow_speed 0.15`, `set slow_turn 10 deg/s`.

### Flow

| Command | Effect |
|---|---|
| `wait 1 s`, `delay 1 s` | single pause, at most 10 s |
| `repeat 3 { ... }` | repeat, can be nested |
| `show speed` | print the current, minimum and maximum walking speed |
| `show turn speed` | print the current, minimum and maximum turning speed |
| `# text` | comment |

Commands are not case-sensitive. Speeds and angles can have up to two decimal places
(`set speed 0.25`, `turn left 45.25 deg`), further digits are rounded.

### Details

`move` and `turn` send `Move(vx, vy, vyaw)`, with positive values for forward, left
and turning left. `Move` is resent every 0.1 s until the time is up, followed by `StopMove()`. For
`move` the time is the distance divided by the speed, for `turn` it follows from the
angle and the turning speed. Distances and angles are therefore approximate. Each movement
takes at most 10 s, so a turn is limited to 180 degrees at the default turning speed.
`set range_speed` and `set range_turn` replace this limit by a maximum distance or angle
per command; the movement may then take longer than 10 s. A warning is shown
whenever a speed, a pause or a movement is limited.

Walking and turning speed always stay between their min and max. If a command asks for anything else, the
nearest limit applies and a warning names the misconfigured line and both limits.

`balance stand` is required for every `move` and `turn`, even at the start of a
script. After `stand up` it is needed only once and applies to all following
movements, even after `sit down` and `rise sit`. It is needed again only after
`lay down` or another `stand up`. The whole script is checked before it starts; if
something is missing, the program aborts before anything moves.

Ctrl+C, `kill` and closing the terminal stop the robot (`kill -9` does not).

## Context for AI Assistants

Layout (in `src/go2com/`):
- `grammar.lark`: grammar (LALR parser)
- `interpreter.py`: Lark `Interpreter`, limits speed and duration;
  `ScriptCheck` checks posture and speed limits in advance
- `robot.py`: `DryRunRobot` (output only) and `Go2Robot`
  (`SportClient` from `unitree_sdk2_python`)
- `__init__.py`: command line (`main`), dry run only without `--interface`

`demo.go2` in the project folder is the example script.

Rules:
- Commands are in English, scripts end in `.go2`.
- No command combinations for now: one Go2Com command triggers at most one Go2
  command. Exception: `move` and `turn` end with `StopMove`.
- Safety first: keep the duration limit (only replaced by
  `set range_speed`/`range_turn`) and the default speed limits (only a
  script changes them, with `set min_speed`/`max_speed` and
  `set min_turn`/`max_turn`), `StopMove` after every
  movement, no jumps or flips without asking first.
- Add new commands to the grammar, the interpreter and, if needed, both robot
  classes, and test them in a dry run.
- The code has not been tested on the real robot yet.
- In scripts, set the pause once at the beginning with `set delay 1 s`.

## Structure

    go2com/
    ├── pyproject.toml
    ├── README.md
    ├── STATUS.md
    ├── CLAUDE.md
    ├── demo.go2
    ├── src/
    │   └── go2com/
    │       ├── __init__.py
    │       ├── interpreter.py
    │       ├── robot.py
    │       └── grammar.lark
    └── tests/
        ├── conftest.py
        ├── test_cli.py
        └── test_interpreter.py

## Xclip only for copy Readme.md

    xclip -selection clipboard README.md

## License

GNU Affero General Public License, version 3 or any later version
(`AGPL-3.0-or-later`), see `LICENSE`.
