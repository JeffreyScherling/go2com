# Go2Com

A small command language (DSL) for controlling the Unitree Go2,
written in Python with Lark, managed with uv.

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
set distance 1
set angle 90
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
[COMMANDS.md](COMMANDS.md).

### Details

`move` and `turn` send `Move(vx, vy, vyaw)`, with positive values for forward, left
and turning left. `Move` is resent every 0.1 s until the time is up, followed by
`StopMove()`. For `move` the time is the distance divided by the speed, for `turn` the
angle divided by the turning speed. Distances and angles are therefore approximate.

`set distance` and `set angle` apply to every `move` and `turn` without a value. They are
also the maximum: `move forward 2` needs `set distance 2` or more beforehand. A
warning is shown whenever a speed, a pause or a movement is limited.

Walking and turning speed always stay between their min and max. If a command asks for
anything else, the nearest limit applies and a warning names the misconfigured line and
both limits.

`balance stand` is required for every `move` and `turn`, even at the start of a
script. After `stand up` it is needed only once and applies to all following
movements, even after `sit down` and `rise sit`. It is needed again only after
`lay down` or another `stand up`. The whole script is checked before it starts; if
something is missing, the program aborts before anything moves.

Ctrl+C, `kill` and closing the terminal stop the robot (`kill -9` does not).

## Notes

On the real robot, a fixed waiting time is active after these commands, so that the
robot can finish the motion before the next command starts:

| Command | Waiting time |
|---|---|
| `stand up`, `lay down`, `sit down`, `rise sit` | 2 s |
| `balance stand` | 1 s |
| `hello` | 3 s |

There is no waiting time after `move`, `turn` and `stop`. Add `wait 1` between two
movements if the robot should pause there. The dry run does not include the fixed
waiting times.

## Structure

    go2com/
    ├── pyproject.toml
    ├── README.md
    ├── COMMANDS.md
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
