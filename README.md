# Go2Com

A small command language (DSL) for controlling the Unitree Go2,
written in Python with Lark, managed with uv.

## Getting Started

    uv run go2com 5_demo                            # dry run
    uv run go2com 5_demo --no-wait                  # dry run without waiting times
    uv run go2com 5_demo --interface enp3s0         # real robot

Without a script, Go2Com starts in interactive mode, see below.

The easiest way is `start.bash`, it works on the PC and on the robot, see "Starting with
start.bash". All ways to start are listed in [COMMANDS.md](COMMANDS.md#starting).

Scripts are in the folder `scripts/` and must end in `.go2`. On the command line, both the
folder and the extension can be left out. A script elsewhere is started with its path.

uv installs the SDK (`unitree_sdk2_python`) automatically, which requires `git`.
Replace `enp3s0` with the network interface the Go2 is connected to (list them
with `ip addr`). If no robot can be reached, the program aborts with code 3102
after about 20 s.

## Starting with start.bash

    ./start.bash                 # with the settings in the file
    ./start.bash 5_demo robot      # script and mode only for this call

`start.bash` never installs anything, it only uses what is already there. On the PC, run
`uv sync` once before, on the robot `./install.bash`.

The settings are at the top of `start.bash`:

| Setting | Preset | Meaning |
|---|---|---|
| `SCRIPT` | `5_demo` | script from `scripts/` or with its path, `-i` for the interactive mode |
| `MODE` | `fast` | `fast`: dry run without waiting times, `dry`: dry run in real time, `robot`: **moves the real robot** |
| `INTERFACE` | `auto` | network interface to the robot, `auto` looks for an address `192.168.123.x` |
| `CONFIRM` | `yes` | ask before the mode `robot` whether there is enough space and the emergency stop is ready |
| `PYTHON` | `auto` | Python to use, `auto` finds the right one on the PC and on the robot |

Speed, distance, angle and pauses are set in the script.

## Interactive Mode

    uv run go2com                 # dry run
    ./start.bash -i robot         # real robot, asks first

```
go2> stand up
go2> wait 2 balance stand
go2> move forward 0.3
go2> repeat 2 {
...> turn left 45
...> }
go2> exit
```

Every line is checked and executed immediately. It can contain several commands. Speed,
distance, angle and posture are kept until the end of the session. A rejected line sends
nothing and changes nothing, after that you can continue.

Ctrl+C stops the robot, also while it is standing still, and the session continues. If this
interrupts a posture command or a `repeat` that contains one, `stand up` and `balance stand` are
required again before the next movement. `exit`, `quit` or Ctrl+D end the session, the robot
stays in its posture.

## Tests

    uv run pytest

The tests use a simulated clock and a fake SDK, they never move a real robot.

## Example

`scripts/5_demo.go2`:

```
set distance 1
set angle 90
stand up
wait 2
balance stand         # required before walking, unlocks the motors
wait 1
move forward
move backward
turn left
turn right
stop
sit down
wait 2
rise sit
wait 2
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
warning is shown whenever a speed or a movement is limited.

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

No command waits until the robot has finished its motion, pauses are only made with
`wait`. Without a pause, the next command is sent immediately, even while the robot is
still standing up. Therefore add a `wait` after every posture command and after `hello`,
except at the end of the script. Starting values, not yet tested on the real robot:

| Command | Pause afterwards |
|---|---|
| `stand up`, `lay down`, `sit down`, `rise sit` | `wait 2` |
| `balance stand` | `wait 1` |
| `hello` | `wait 3` |

`move` and `turn` run until their time is up. Add `wait 1` between two movements if the
robot should pause there.

## Running on the Robot via SSH

Go2Com can run directly on the computer inside the Go2 (Ubuntu 20.04, Python 3.8). Everything
is placed in `~/go2`, ROS 2 is not changed. These steps have been tried on a PC with Python
3.8, not yet on the robot.

**1. Copy**, on the PC in the project folder (replace `<IP>` with the address of the robot):

    git archive --prefix=go2com/ HEAD | ssh unitree@<IP> 'mkdir -p go2 && tar -x -C go2'

**2. Set up**, once on the robot after `ssh unitree@<IP>` (needs internet access):

    cd ~/go2/go2com
    ./install.bash

`install.bash` shows every step before it is executed and only continues after you confirm it
with `j`. Anything else ends the setup, a new call continues at that point. It sends nothing to
the robot and changes neither the system nor ROS 2. If the Unitree SDK is already installed for
`python3`, only `lark` is added. Otherwise it builds `cyclonedds` 0.10.2, creates a Python
environment and installs the SDK there.

**3. Start**, on the robot:

    cd ~/go2/go2com
    ./start.bash 5_demo fast              # dry run
    ./start.bash 1_connection robot     # connection test, only sends StopMove

`start.bash` finds the interface with an address `192.168.123.x` by itself and keeps the
`cyclonedds` of ROS 2 out. If the connection test reports no error, the connection works. Only
then let the robot stand up.

**4. First test**, only after the connection test, with at least 2 m of free space around the
robot and the remote control in your hand (emergency stop: hold L2 + B, according to MYBOTSHOP).
Start the next script only if the one before worked:

| Start | What it tests |
|---|---|
| `./start.bash 1_connection robot` | connection, only sends `StopMove` |
| `./start.bash 2_posture robot` | stand up and lie down |
| `./start.bash 3_move robot` | first movement, 0.3 m forward |
| `./start.bash 4_rise_sit robot` | whether the Go2 walks after `rise sit` without another `balance stand` |
| `./start.bash 5_demo robot` | everything together, 1 m forward and back, 90 degrees left and right |

With `fast` instead of `robot`, each script can be checked in a dry run first. Single commands
can be tried with `./start.bash -i robot`. Ctrl+C stops the robot. If the robot stands but does
not walk, the program does not notice it.

After changes to Go2Com, commit them, then repeat step 1. This overwrites `start.bash` and the
scripts of the same name on the robot. The folders `dds`, `venv` and `app` in `~/go2` are
needed at every start.

While the robot moves:

- Keep the remote control ready for the emergency stop (hold L2 + B, according to MYBOTSHOP).
- Do not control the robot with the tablet or a ROS program at the same time.
- Start Go2Com in an `ssh` session you have logged in to, not with `nohup`, `tmux` or `screen`.
  Otherwise it does not stop when the connection ends. If the Wi-Fi drops, the script
  continues until the robot notices it.

## Structure

    go2com/
    ├── pyproject.toml
    ├── README.md
    ├── COMMANDS.md
    ├── STATUS.md
    ├── CLAUDE.md
    ├── start.bash
    ├── install.bash
    ├── scripts/
    │   ├── 1_connection.go2
    │   ├── 2_posture.go2
    │   ├── 3_move.go2
    │   ├── 4_rise_sit.go2
    │   └── 5_demo.go2
    ├── src/
    │   └── go2com/
    │       ├── __init__.py
    │       ├── interpreter.py
    │       ├── robot.py
    │       └── grammar.lark
    └── tests/
        ├── conftest.py
        ├── test_cli.py
        ├── test_install_bash.py
        ├── test_interactive.py
        ├── test_interpreter.py
        └── test_start_bash.py

## Xclip only for copy Readme.md

    xclip -selection clipboard README.md

## License

GNU Affero General Public License, version 3 or any later version
(`AGPL-3.0-or-later`), see `LICENSE`.
