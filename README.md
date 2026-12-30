# Go2Com

A small command language (DSL) for controlling the Unitree Go2,
written in Python with Lark, managed with uv.

## Getting Started

    uv run go2com demo                            # dry run
    uv run go2com demo --no-wait                  # dry run without waiting times
    uv run go2com demo --interface enp3s0         # real robot

Script files must end in `.go2`, on the command line the extension can be left out.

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

Go2Com can run directly on the computer inside the Go2 (Ubuntu 20.04, Python 3.8). There it
uses `cyclonedds` 0.10.2, which is built from source because there is no ready-made package
for ARM. Everything is placed in `~/go2`, ROS 2 is not changed. The robot needs internet
access for the setup. These steps have been tried on a PC with Python 3.8, not yet on the
robot.

**1. Copy Go2Com**, on the PC in the project folder (replace `<IP>` with the address of the robot):

    ssh unitree@<IP> mkdir -p go2
    git archive --prefix=go2com/ HEAD | ssh unitree@<IP> tar -x -C go2

**2. Set up**, on the robot after `ssh unitree@<IP>`:

    python3 --version                # should show 3.8
    sudo apt update
    apt install -s git cmake build-essential python3-venv    # trial run, changes nothing
    sudo apt install git cmake build-essential python3-venv
    unset CMAKE_PREFIX_PATH LD_LIBRARY_PATH PYTHONPATH CYCLONEDDS_URI   # keep ROS 2 out of the build
    cd ~/go2
    git clone -b releases/0.10.x https://github.com/eclipse-cyclonedds/cyclonedds
    cmake -S cyclonedds -B build -DCMAKE_INSTALL_PREFIX=$HOME/go2/dds -DCMAKE_BUILD_TYPE=Release
    cmake --build build --target install -j2
    git clone https://github.com/unitreerobotics/unitree_sdk2_python sdk
    git -C sdk checkout 814556d15970dd2ecf1c9984e845ca02ab07e206

    python3 -m venv venv
    venv/bin/pip install -U pip
    CYCLONEDDS_HOME=$HOME/go2/dds venv/bin/pip install --no-binary cyclonedds cyclonedds==0.10.2 lark
    venv/bin/pip install --no-deps ./sdk
    venv/bin/pip install --no-deps --ignore-requires-python ./go2com

If the trial run would remove packages or upgrade many ROS packages, stop there. Do not run
`apt upgrade`, it could change the software of the robot.

`python3-venv` is needed because Ubuntu ships Python without the part that sets up `pip` in a
new environment (error message "ensurepip is not available"). If it cannot be installed,
replace the lines `python3 -m venv venv` and `venv/bin/pip install -U pip` with:

    python3 -m venv --without-pip venv
    curl -fLO https://bootstrap.pypa.io/pip/3.8/get-pip.py
    venv/bin/python get-pip.py

Keep `~/go2/dds`, it is needed at every start. After changes to Go2Com, repeat step 1 and the
last command with `--force-reinstall`.

**3. Test the connection**, on the robot:

    cd ~/go2
    unset LD_LIBRARY_PATH PYTHONPATH CYCLONEDDS_URI   # ROS 2 has its own cyclonedds
    ip -br addr                                       # find the interface with 192.168.123.18
    venv/bin/go2com go2com/demo --no-wait
    echo stop > test.go2
    venv/bin/go2com test --interface eth0             # only sends StopMove

If the last command prints nothing, the connection works. Only then let the robot stand up.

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
