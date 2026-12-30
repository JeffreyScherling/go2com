# Status
2026_12_30 de61c4c

As of: 2026-12-30, version 0.1.0

Go2Com works completely in the dry run, all 264 tests pass.
**The code has not been tested on the real robot yet.**

## Done

- All commands from `COMMANDS.md`: posture, `move`, `turn`, speed, distance, angle,
  pauses, `repeat`
- Check of posture and impossible values before the start
- Stopping on errors, Ctrl+C, `kill` and a closed terminal (not on `kill -9`)
- Warnings when a speed or movement is limited
- Dry run without waiting times using `--no-wait`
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
- License "version 3 or later" instead of version 3 only.

## Open

1. **Set up Go2Com on the robot** (see "Running on the Robot via SSH")
2. **First test on the real robot** (see "Robot Test")
3. Interactive mode. `run()` creates a new interpreter on every call; speed,
   distance, angle and posture would have to persist between inputs.

## Known Limitations

- If the robot rejects `Move`, the program does not notice, because the SDK does not
  wait for a reply.
- Distances and angles are only approximate (speed times time, without feedback).
- Without `wait` after a posture command, the next command is sent while the robot is still
  moving. How it reacts and how long the pauses must be has not been tested.
- The actual posture of the robot is not read, only the script is checked.

## Running on the Robot via SSH

The robot is reachable by IP over Wi-Fi and is used via SSH or a tablet. Go2Com is to run on
its internal computer, because the SDK looks for the robot in the internal network
`192.168.123.x`.

Known:

- The tests pass with Python 3.8, 3.10 and 3.12 (with the fake SDK).
- `pyproject.toml` requires Python 3.12, so `uv` and `pip` refuse older versions.
- `cyclonedds` has no ready-made Linux package for ARM. If the robot has an ARM computer, an
  installation that is already there must be used, or it must be built from source.

Still to be found out on the robot (read-only, moves nothing):

```
ssh unitree@<IP> 'uname -m; grep PRETTY /etc/os-release; python3 --version; ip -br addr; python3 -c "import cyclonedds, unitree_sdk2py; print(unitree_sdk2py.__file__)"; python3 -c "import lark; print(lark.__version__)"; pip3 list 2>/dev/null | grep -iE "cyclone|unitree|lark"; ls -d ~/*cyclone* ~/*unitree* 2>/dev/null; ps aux | grep -i ros | grep -v grep | head -5'
```

When running it:

- Log in with `ssh` first and start Go2Com in that session, so that it gets the signal to stop
  when the connection ends.
- `--interface` needs the interface with the address `192.168.123.18` (according to MYBOTSHOP).
- Do not start Go2Com with `nohup`, `tmux` or `screen`, otherwise it does not stop when the
  connection ends. If the Wi-Fi drops, the script continues until the robot notices it.
- Do not control the robot with the tablet at the same time. Keep the remote control ready for
  the emergency stop (hold L2 + B, according to MYBOTSHOP).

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
