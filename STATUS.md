# Status
2026_12_30 bd9e87b

As of: 2026-12-30, version 0.1.0

Go2Com works completely in the dry run, all 314 tests pass.
**The code has not been tested on the real robot yet.**

## Done

- All commands from `COMMANDS.md`: posture, `move`, `turn`, speed, distance, angle,
  pauses, `repeat`
- Check of posture and impossible values before the start
- Stopping on errors, Ctrl+C, `kill` and a closed terminal (not on `kill -9`)
- Warnings when a speed or movement is limited
- Dry run without waiting times using `--no-wait`
- Interactive mode (start without a script): speed, distance, angle and posture are kept,
  Ctrl+C stops the robot and the session continues
- `install.bash` sets up Go2Com on the robot, every step only after confirmation
- `start.bash` with all start settings, for the PC and the robot, preset to a dry run
- Description and license (`AGPL-3.0-or-later`) in `pyproject.toml`
- Claude Code: `CLAUDE.md` (loads this file at the start), test rules in
  `.claude/rules/tests.md`, permission for pytest in `.claude/settings.json`

## Decisions

- `balance stand` is only checked, never sent automatically.
- One `balance stand` after `stand up` is enough, even after `rise sit` (still to be
  verified on the robot, see "Robot Test").
- `set distance` and `set angle` are both the default and the maximum per command.
- Speed limits, distance and angle have cautious defaults, but a script can change them without a
  fixed upper bound. There is no time limit for movements and pauses
  (only pauses that Python cannot wait for are rejected).
- `normal_turn` is chosen so that 90 degrees take 5 s. The levels from `min` to `fast`
  have the same ratios for `turn` as for `move`.
- With a number, a speed level only changes its stored value, not the current speed.
- Settings are only changed with `set` in front.
- All values are written without a unit.
- Pauses are only made with `wait`. No command waits on its own, also not on the real
  robot, and missing pauses are not reported.
- For the robot test, Go2Com runs directly on the computer inside the Go2, started via SSH
  (see "Running on the Robot via SSH").
- In interactive mode, `stand up` is required after an aborted posture command, because the
  posture is then unknown.
- License "version 3 or later" instead of version 3 only.

## Open

1. **Set up Go2Com on the robot** (see "Running on the Robot via SSH")
2. **First test on the real robot** (see "Robot Test")

## Known Limitations

- If the robot rejects `Move`, the program does not notice, because the SDK does not
  wait for a reply.
- Distances and angles are only approximate (speed times time, without feedback).
- Without `wait` after a posture command, the next command is sent while the robot is still
  moving. How it reacts and how long the pauses must be has not been tested.
- The actual posture of the robot is not read, only the script is checked.

## Running on the Robot via SSH

The setup and the notes for running are in `README.md`, section "Running on the Robot via SSH".

- The robot has Ubuntu 20.04.6 LTS, Python 3.8.10, `build-essential` 12.8, cmake 3.16.3, git 2.25.1 and
  ROS 2 Foxy with its own `cyclonedds` 0.7.0. That version does not fit the SDK (0.10.2), so Go2Com needs its
  own build and must not load the one from ROS. The robot is reachable by IP over Wi-Fi and is used
  via SSH or a tablet. Go2Com runs on its internal computer, because the SDK looks for the
  robot in the internal network `192.168.123.x`.
- Tried on a PC (Intel) with Python 3.8: `cyclonedds` 0.10.2 can be built (its C library also
  with cmake 3.16.3), Go2Com
  loads the real SDK and reports code 3102 without a robot. The tests pass with
  Python 3.8, 3.10 and 3.12.
- `pyproject.toml` still requires Python 3.12 because of the newer `cyclonedds` for the PC,
  therefore `start.bash` starts it on the robot without installing it.
- `install.bash` was run completely on a PC with Python 3.8, also with an existing SDK and
  without `python3-venv`, which is missing on the robot.
- `unitree_sdk2_python` is already there; whether
  it can be used directly has not been checked.
- Still unknown: whether the setup works on the robot, its processor type and
  the name of the interface.

## Robot Test

To find out: does the Go2 walk after `rise sit` without another `balance stand`?
Leave enough free space and check the script with `--no-wait` first.

```
stand up
wait 2
balance stand
wait 1
sit down
wait 2
rise sit
wait 2
move forward 0.3
lay down
```

If it does not move on `move forward`, `ScriptCheck` must require `balance stand`
again after `rise sit`.
