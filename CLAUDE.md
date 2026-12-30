# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Go2Com is a small command language (DSL) for the Unitree Go2 robot, written with Lark, managed with uv.
Program output, code comments and commit messages are in German, the commands of the language in English. Scripts end in `.go2` and are in `scripts/`: `5_demo.go2` is the example, `1_` to `4_` are for the first tests on the robot.

## Current Status

@STATUS.md

`STATUS.md` is loaded here at every start. After changes that affect what is done, open, decided or a known limitation, update `STATUS.md` in the same commit: keep it short, remove finished items from "Open", update the date. `git log` shows the history.

## Commands

```bash
uv run go2com 5_demo --no-wait                # dry run, finishes immediately
uv run go2com 5_demo                          # dry run in real time (about 24 s)
uv run go2com                               # interactive mode, dry run
uv run pytest                               # all tests
uv run pytest tests/test_interpreter.py::test_nested_repeat   # single test
uv run pytest -k posture                    # tests by name
uv build                                    # build the package
```

`--interface <network interface>` and `./start.bash <script or -i> robot` move the real robot: run them only when explicitly asked to.
No linter is set up.

## How a Script or an Input Runs

`main()` (`__init__.py`) → `Session.execute()` (`interpreter.py`) → robot class (`robot.py`)

1. `Session.execute()` parses the whole input (`grammar.lark`, LALR): a script or one input from `interactive()` (`__init__.py`). `run()` is the short form for one script in a new session. The grammar aliases (`-> stand_up`) are the method names in the Lark `Interpreter` classes.
2. `ScriptCheck` walks the tree before anything moves and raises `ScriptError` if a posture command is missing before `move`/`turn` or a value is impossible (speed limits, step, distance, angle, pause).
3. `Go2Interpreter` executes, limits speed, distance and angle (constants at the top of the file) and calls `DryRunRobot` or `Go2Robot`. Both have the same methods. `Go2Robot` uses the `SportClient` from `unitree_sdk2_python`.

Easy to miss:

- **Stopping:** `_drive()` only stops after a completed movement. On any abort, `Session.execute()` stops the robot (at the prompt `interactive()`) via `except BaseException`. Ctrl+C (`KeyboardInterrupt`) as well as SIGTERM and SIGHUP (`SystemExit` from `_terminate`) rely on this.
- **`Move` is an SDK call without a reply:** if the robot rejects it, this goes unnoticed. That is why `ScriptCheck` exists.
- **`balance stand`:** the README ("Details") describes when it is needed; `ScriptCheck` implements exactly that.
- **State in `Session`:** `Go2Interpreter` and `ScriptCheck` live as long as the session. New input is checked on a copy of `ScriptCheck`; the original only follows commands that were really executed. After an aborted posture command it requires `stand up`.
- **`Pace`** manages speed, levels and limits for both `move` and `turn`. `Go2Interpreter` and `ScriptCheck` each have their own instances.
- **Time:** in `Go2Interpreter` always use `self.clock` instead of `time`, otherwise `--no-wait` (`SimulatedClock`) has no effect.
- **Pauses:** no robot command waits on its own, only `wait` does. Example scripts need a `wait` after every posture command.
- **`start.bash`** starts Go2Com from `src/` with `exec`, so that signals reach it directly, and removes the ROS 2 environment. It uses `../venv` or `../app` on the robot and `.venv` on the PC. It must never install or download anything, so no `uv run`.
- **`install.bash`** sets up Go2Com on the robot. Never install or download anything there without `step`, which shows the commands, asks and executes exactly what it has shown.
- **SDK import** only in `Go2Robot.__init__`, so that the dry run works without the SDK.

## Rules

- One Go2Com command triggers at most one Go2 command. Exception: `move` and `turn` end with `StopMove`.
- Keep the default distance and angle (`DEFAULT_DISTANCE`, `DEFAULT_ANGLE`, also the maximum per command) and the default speed limits (`min` and `max` in `SPEED_LEVELS` and `TURN_LEVELS`). Only a script changes them. Report every limiting as a warning.
- No jumps or flips without asking first.
- Add new commands to the grammar, `Go2Interpreter` and, if needed, both robot classes; if they change the posture, also to `ScriptCheck`. Update `FakeSportClient` and the command tables in `COMMANDS.md` as well, and test in a dry run.

## Tests

The clock and the SDK are replaced automatically in every test, tests never move a robot. The test rules are in `.claude/rules/tests.md`.

## Dependencies

- The `override-dependencies` in `pyproject.toml` are intentional: there are no Python 3.12 wheels for cyclonedds 0.10.2, which the SDK requires, and only the SDK examples need numpy/opencv.
