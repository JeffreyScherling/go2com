# Status

As of: 2026-12-30, version 0.1.0

Go2Com works completely in the dry run, all 244 tests pass.
**The code has not been tested on the real robot yet.**

## Done

- All commands from `Commands.md`: posture, `move`, `turn`, speed, distance, angle,
  pauses, `repeat`
- Posture check before the start: `balance stand` is needed once after `stand up`,
  otherwise the script aborts before anything moves
- Stopping on errors, Ctrl+C, `kill` and a closed terminal (not on `kill -9`)
- Warnings when a speed, pause or movement is limited
- Dry run without waiting times using `--no-wait`
- Description and license (`AGPL-3.0-or-later`) in `pyproject.toml`
- Claude Code: `CLAUDE.md` (loads this file at the start), test rules in
  `.claude/rules/tests.md`, permission for pytest in `.claude/settings.json`

## Decisions

- `balance stand` is only checked, never sent automatically.
- No new `balance stand` is needed after `rise sit` (still to be verified on the robot).
- Speed limits default to 0.1 and 0.4 m/s. A script can change them with
  `set min_speed 0.05` and `set max_speed 0.8`, there is no fixed upper bound.
- Speed levels are `min`, `slow`, `normal`, `fast` and `max`, with `_speed` for `move`
  and `_turn` for `turn`. With a number, `set slow_speed 0.15` changes the stored
  value, not the current speed (which is only adjusted to stay within the limits).
- `normal_turn` is 18 deg/s, so 90 degrees take 5 s. The other turning levels have the
  same ratios as the walking levels: 6, 12 and 24 deg/s; the maximum is 36 deg/s. The
  limits are changeable like the speed limits.
- A single `move` covers at most 1 m and a single `turn` at most 90 degrees. A script
  changes this with `set range_move` and `set range_turn`. There is no time limit for
  movements, only for pauses (10 s).
- Settings are only changed with `set` in front (`set slow_speed`, not `slow_speed`).
- License "version 3 or later" instead of version 3 only.
- `.md` files are in English; program output, code comments and commit messages in German.

## Open

1. **First test on the real robot** (see below)
2. Interactive mode. `run()` creates a new interpreter on every call; speed,
   distance, angle, pause and posture would have to persist between inputs.

## Known Limitations

- If the robot rejects `Move`, the program does not notice, because the SDK does not
  wait for a reply.
- Distances and angles are only approximate (speed times time, without feedback).
- The actual posture of the robot is not read, only the script is checked.

## Robot Test

To find out: does the Go2 walk after `rise sit` without another `balance stand`?
Leave enough free space and check the script with `--no-wait` first.

```
set delay 1 s
stand up
balance stand
sit down
rise sit
move forward 0.3 m
lay down
```

If it does not move on `move forward`, `ScriptCheck` must require `balance stand`
again after `rise sit`.
