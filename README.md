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

All commands with their effects and default values are listed in
[Commands.md](Commands.md).

### Details

`move` and `turn` send `Move(vx, vy, vyaw)`, with positive values for forward, left
and turning left. `Move` is resent every 0.1 s until the time is up, followed by `StopMove()`. For
`move` the time is the distance divided by the speed, for `turn` it follows from the
angle and the turning speed. Distances and angles are therefore approximate. A single
`move` covers at most 1 m and a single `turn` at most 90 degrees, unless the script
changes this with `set range_move` and `set range_turn`. A warning is shown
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
- Safety first: keep the default ranges (only a script changes them, with
  `set range_move`/`range_turn`) and the default speed limits (only a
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
    ├── Commands.md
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
