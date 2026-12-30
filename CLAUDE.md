# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Go2Com is a small command language (DSL) for the Unitree Go2 robot, written with Lark, managed with uv.
Program output, code comments and commit messages are in German, the commands of the language and `.md` files in English.

## Current Status

@STATUS.md

`STATUS.md` is loaded here at every start. After changes that affect what is done, open, decided or a known limitation, update `STATUS.md` in the same commit: keep it short, remove finished items from "Open", update the date. `git log` shows the history.

## Commands

```bash
uv run go2com demo.go2 --no-wait            # dry run, finishes immediately
uv run go2com demo.go2                      # dry run in real time (about 23 s)
uv run pytest                               # all tests
uv run pytest tests/test_interpreter.py::test_nested_repeat   # single test
uv run pytest -k posture                    # tests by name
uv build                                    # build the package
```

`--interface <network interface>` moves the real robot: run it only when explicitly asked to.
No linter is set up.

## How a Script Runs

`main()` (`__init__.py`) → `run()` (`interpreter.py`) → robot class (`robot.py`)

1. `run()` parses the whole script (`grammar.lark`, LALR). The grammar aliases (`-> stand_up`) are the method names in the Lark `Interpreter` classes.
2. `ScriptCheck` walks the tree before anything moves and raises `ScriptError` if a posture command is missing before `move`/`turn` or the speed limits are impossible.
3. `Go2Interpreter` executes, limits speed and duration (constants at the top of the file) and calls `DryRunRobot` or `Go2Robot`. Both have the same methods.

Easy to miss:

- **Stopping:** `_drive()` only stops after a completed movement. On any abort, `run()` stops the robot via `except BaseException`. Ctrl+C (`KeyboardInterrupt`) as well as SIGTERM and SIGHUP (`SystemExit` from `_terminate`) rely on this.
- **`Move` is an SDK call without a reply:** if the robot rejects it, this goes unnoticed. That is why `ScriptCheck` exists.
- **`balance stand`** is needed once after `stand up` and stays valid after `sit down`/`rise sit`, until `lay down` or another `stand up`. It is only checked, never sent automatically.
- **Time:** in `Go2Interpreter` always use `self.clock` instead of `time`, otherwise `--no-wait` (`SimulatedClock`) has no effect.
- **SDK import** only in `Go2Robot.__init__`, so that the dry run works without the SDK.

## Rules

- One Go2Com command triggers at most one Go2 command. Exception: `move` and `turn` end with `StopMove`.
- Keep the pause limit (`MAX_DURATION`), the default ranges (`RANGE_MOVE`, `RANGE_TURN`; only a script changes them, via `set range_move`/`range_turn`) and the default speed limits (`MIN_SPEED`, `MAX_SPEED`, `MIN_TURN_SPEED`, `MAX_TURN_SPEED`; only a script changes them, via `set min_speed`/`max_speed` and `set min_turn`/`max_turn` with a number) and report limiting as a warning. No jumps or flips without asking first.
- Add new commands to the grammar, `Go2Interpreter` and, if needed, both robot classes; if they change the posture, also to `ScriptCheck`. Update `FakeSportClient` and the command tables in `Commands.md` as well, and test in a dry run.
- The code has not been tested on the real robot yet, including whether it walks after `rise sit` without another `balance stand`.

## Tests

The clock and the SDK are replaced automatically in every test, tests never move a robot. The test rules are in `.claude/rules/tests.md`.

## Dependencies

- The `override-dependencies` in `pyproject.toml` are intentional: there are no Python 3.12 wheels for cyclonedds 0.10.2, which the SDK requires, and only the SDK examples need numpy/opencv.
