# Status
2026_12_30 a6f8dca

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
- License "version 3 or later" instead of version 3 only.

## Open

1. **First test on the real robot** (see below)
2. Interactive mode. `run()` creates a new interpreter on every call; speed,
   distance, angle and posture would have to persist between inputs.

## Known Limitations

- If the robot rejects `Move`, the program does not notice, because the SDK does not
  wait for a reply.
- Distances and angles are only approximate (speed times time, without feedback).
- Without `wait` after a posture command, the next command is sent while the robot is still
  moving. How it reacts and how long the pauses must be has not been tested.
- The actual posture of the robot is not read, only the script is checked.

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
