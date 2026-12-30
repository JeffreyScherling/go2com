# Commands

All commands of Go2Com. Commands are not case-sensitive. Speeds, distances
and angles can have up to two decimal places, written with a point. Distances and angles
must be at least 0.01.

Distances are in meters, angles in degrees, walking speeds in m/s, turning speeds in
deg/s and pauses in seconds. Units are not written.

## Posture and Gestures

| Command | Go2 command | Effect |
|---|---|---|
| `stand up` | `StandUp()` | stand up |
| `balance stand` | `BalanceStand()` | required before `move` and `turn`, once after `stand up` |
| `sit down` | `Sit()` | sit down |
| `rise sit` | `RiseSit()` | get up from sitting |
| `lay down` | `StandDown()` | lie down |
| `hello` | `Hello()` | greet |
| `stop` | `StopMove()` | stop |

## Movement

| Command | Effect | Default |
|---|---|---|
| `move forward 1` | also `backward`, `left`, `right` | distance from `set distance` |
| `turn left 45` | also `right` | angle from `set angle` |

## Settings

| Command | Effect | Default |
|---|---|---|
| `set speed 0.25` | walking speed in m/s | 0.3 m/s |
| `set turn speed 30` | turning speed in deg/s | 18 deg/s |
| `set speed slower` | one step slower | -0.1 m/s |
| `set speed faster` | one step faster | +0.1 m/s |
| `set speed step 0.05` | step of `slower` and `faster` | 0.1 m/s |
| `set distance 1` | distance of `move` without a value, and maximum for every `move` | 1 m |
| `set angle 90` | angle of `turn` without a value, and maximum for every `turn` | 90 degrees |

## Speed Levels

| Level | For `move` | Default | For `turn` | Default |
|---|---|---|---|---|
| lower limit | `set min_speed` | 0.1 m/s | `set min_turn` | 6 deg/s |
| slow | `set slow_speed` | 0.2 m/s | `set slow_turn` | 12 deg/s |
| normal | `set normal_speed` | 0.3 m/s | `set normal_turn` | 18 deg/s |
| fast | `set fast_speed` | 0.4 m/s | `set fast_turn` | 24 deg/s |
| upper limit | `set max_speed` | 0.4 m/s | `set max_turn` | 36 deg/s |

Without a value, the level applies from now on. With a value, only the level itself is
changed, e.g. `set slow_speed 0.15` or `set slow_turn 10`.

## Flow and Display

| Command | Effect |
|---|---|
| `wait 1` | pause in seconds |
| `repeat 3 { ... }` | repeat, can be nested |
| `show speed` | show the walking speed and its limits |
| `show turn speed` | show the turning speed and its limits |
| `# text` | comment |

## Interactive Mode

Only at the prompt, not in scripts:

| Command | Effect |
|---|---|
| `exit`, `quit` or Ctrl+D | end the session, the robot stays in its posture |
| Ctrl+C | stop the robot and continue |

## Starting

| Start | Meaning |
|---|---|
| `uv run go2com 5_demo` | run a script, dry run in real time |
| `uv run go2com 5_demo --no-wait` | run a script, dry run without waiting times |
| `uv run go2com 5_demo --interface enp3s0` | run a script, **moves the real robot** |
| `uv run go2com` | interactive mode, dry run; also with `--no-wait` or `--interface enp3s0` |
| `./start.bash` | use the settings at the top of `start.bash` (preset: `5_demo`, `fast`) |
| `./start.bash 5_demo fast` | run a script, dry run without waiting times |
| `./start.bash 5_demo dry` | run a script, dry run in real time |
| `./start.bash 5_demo robot` | run a script, **moves the real robot**, asks first |
| `./start.bash -i fast` | interactive mode, dry run without waiting times; also with `dry` |
| `./start.bash -i robot` | interactive mode, **moves the real robot**, asks first |

Replace `enp3s0` with the network interface the Go2 is connected to (list them with `ip addr`).
If no robot can be reached, the program aborts with code 3102 after about 20 s.

### Settings of start.bash

`start.bash` works on the PC and on the robot. It never installs anything, it only uses what is
already there.

The settings are at the top of `start.bash`:

| Setting | Preset | Meaning |
|---|---|---|
| `SCRIPT` | `5_demo` | script from `scripts/` or with its path, `-i` for the interactive mode |
| `MODE` | `fast` | `fast`: dry run without waiting times, `dry`: dry run in real time, `robot`: **moves the real robot** |
| `INTERFACE` | `auto` | network interface to the robot, `auto` looks for an address `192.168.123.x` |
| `CONFIRM` | `yes` | ask before the mode `robot` whether there is enough space and the emergency stop is ready |
| `PYTHON` | `auto` | Python to use, `auto` finds the right one on the PC and on the robot |

Speed, distance, angle and pauses are set in the script.

## Setting Up

| Command | Effect |
|---|---|
| `uv sync` | set up Go2Com on the PC |
| `./install.bash` | set up Go2Com on the robot, every step only after confirmation with `j` |

## Testing and Building

| Command | Effect |
|---|---|
| `uv run pytest` | run all tests |
| `uv build` | build the package |
