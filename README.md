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

## Commands

| Command | Effect |
|---|---|
| `stand up`, `sit down`, `lay down` | posture |
| `balance stand` | required for `move` and `turn`, once after `stand up` |
| `rise sit` | get up from sitting |
| `move forward` | also `backward`, `left`, `right`; without a value, `set distance` applies |
| `turn left` | also `right`; without a value, `set angle` applies, otherwise e.g. `turn left 45 deg` |
| `set speed 0.3` | speed in m/s (0.1 to 0.5) |
| `set distance 1 m` | set the default distance (does not start moving) |
| `set angle 90 deg` | set the default turning angle (does not turn) |
| `set delay 1 s` | automatic pause after every robot command |
| `slow`, `fast` | speed 0.3 or 0.4 m/s |
| `slower`, `faster` | change the speed by 0.1 m/s |
| `stop`, `hello` | stop, greet |
| `delay 1s` | single additional pause (`wait 1s` does the same) |
| `repeat 3 { ... }` | repeat |

Defaults: speed 0.3 m/s, distance 1 m, angle 90 degrees, no pause. Distances are
approximate (speed times time), with at most 10 s per movement. Turning angles are
approximate as well, at most about 286 degrees per command. A warning is shown
whenever a speed, a pause or a movement is limited.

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
  `PostureCheck` checks the posture in advance
- `robot.py`: `DryRunRobot` (output only) and `Go2Robot`
  (`SportClient` from `unitree_sdk2_python`)
- `__init__.py`: command line (`main`), dry run only without `--interface`

`demo.go2` in the project folder is the example script.

Rules:
- Commands are in English, scripts end in `.go2`.
- No command combinations for now: one Go2Com command triggers at most one Go2
  command. Exception: `move` and `turn` end with `StopMove`.
- Safety first: keep the speed and duration limits, `StopMove` after every
  movement, no jumps or flips without asking first.
- Add new commands to the grammar, the interpreter and, if needed, both robot
  classes, and test them in a dry run.
- The code has not been tested on the real robot yet.
- In scripts, set the pause once at the beginning with `set delay 1 s`.

## Project Name: Go2Com
A lark language project, to define a command language for the Go2 python-bridge commands interface.

## Base Commands Description
Lay Down -> StandDown
Stand Up -> StandUp
Balance Stand -> BalanceStand
Sit Down -> Sit
Rise Sit -> RiseSit
Set Speed 0.3 -> no Go2 command (sets speed in m/s)
Set Distance 1 m -> no Go2 command (sets default distance)
Set Angle 90 deg -> no Go2 command (sets default angle)
Set Delay 1 s -> no Go2 command (sets pause after each robot command)
Move Forward -> Move
Turn Left -> Move
Slow -> no Go2 command (0.3 m/s)
Fast -> no Go2 command (0.4 m/s)
Slower -> no Go2 command (decrease by 0.1 m/s)
Faster -> no Go2 command (increase by 0.1 m/s)
Stop -> StopMove
Delay 1s -> no Go2 command (pause)

## Structure

    go2com/
    ├── pyproject.toml
    ├── README.md
    ├── demo.go2
    └── src/
        └── go2com/
            ├── __init__.py
            ├── interpreter.py
            ├── robot.py
            └── grammar.lark

## Command Table

| Go2Com command | Go2 EDU command (`SportClient`) |
|---|---|
| `stand up` | `StandUp()` |
| `balance stand` | `BalanceStand()` |
| `sit down` | `Sit()` |
| `rise sit` | `RiseSit()` |
| `lay down` | `StandDown()` |
| `hello` | `Hello()` |
| `stop` | `StopMove()` |
| `move forward 1 m` | `Move(v, 0, 0)` |
| `move backward` | `Move(-v, 0, 0)` |
| `move left` | `Move(0, v, 0)` |
| `move right` | `Move(0, -v, 0)` |
| `turn left` | `Move(0, 0, 0.5)` |
| `turn right` | `Move(0, 0, -0.5)` |
| `set speed 0.3` | no robot command, sets `v = 0.3` |
| `slow` / `fast` | no robot command, `v = 0.3` / `v = 0.4` |
| `slower` / `faster` | no robot command, `v - 0.1` / `v + 0.1` |
| `set distance 1 m` | no robot command, sets the default distance |
| `set angle 90 deg` | no robot command, sets the default angle |
| `set delay 1 s` | no robot command, sets the pause |
| `delay 1s` / `wait 1s` | no robot command, pause |
| `repeat 3 { ... }` | no robot command, loop |

`v` is the current speed in m/s (default 0.3). `Move` is resent every 0.1 s until
the time is up, followed by `StopMove()`. For `move` the time is the distance
divided by the speed, for `turn` it follows from the angle at 0.5 rad/s, at most
10 s in each case.

## Demo
- balance stand is necessary, to unlock the motors!
```
set distance 1 m
set delay 1 s
set angle 90 deg
stand up
balance stand         # required before walking
move forward
move backward
turn left
turn right
stop
sit down
rise sit
lay down
```

## Usage

    uv run go2com demo.go2

## Xclip only for copy Readme.md

    xclip -selection clipboard README.md

## License

GNU Affero General Public License, version 3 or any later version
(`AGPL-3.0-or-later`), see `LICENSE`.
