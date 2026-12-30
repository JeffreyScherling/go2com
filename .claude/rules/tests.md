---
paths:
  - "tests/**/*.py"
  - "src/go2com/**"
---

# Test Rules

## Safety

- Tests never move a real robot. The fixtures `client` (fake SDK) and `clock` (simulated clock) in `tests/conftest.py` apply automatically and stay `autouse`.
- In tests, use `--interface` only with made-up names such as `test` and the fake SDK.
- Tests never really wait. Check times via `clock.now`, not with a real `time.sleep`.

## Structure

- `tests/test_interpreter.py`: language and execution, run scripts directly with `run(script, go2)`.
- `tests/test_cli.py`: command line, output, exit codes and signals via the `cli` fixture.
- `tests/test_interactive.py`: interactive mode via the `session` fixture, one string per input, a signal number for a signal at the prompt.
- `tests/test_start_bash.py`: `start.bash`, always with a made-up interface or `PYTHON` replaced by a harmless program.
- `tests/test_install_bash.py`: `install.bash` with stubs for `git`, `cmake` and `python3`, tests never install or download anything.
- Combine similar cases with `pytest.mark.parametrize`.
- Check what reaches the robot (`client.calls`, `client.names`), not the internal state of the interpreter.

## What Must Be Tested

- New command: the SDK call it triggers and the behavior on an error code (`client.codes`). Add new SDK methods to `FakeSportClient` as well.
- New movement: direction, duration, limiting with a warning, and `StopMove` at the end.
- Abort (error, Ctrl+C, SIGTERM, SIGHUP): the last call is `StopMove`, no further command follows. Trigger signals with `clock.interrupt_at` and `clock.signal`.
- Rejected scripts (syntax, posture): `client.calls == []`, nothing may have moved yet.
- Changes to `ScriptCheck`: allowed and forbidden sequences, including inside `repeat`.
- Limits: the limit itself does not warn, only values above or below it.

## Pitfalls

- In test scripts, `move` and `turn` need a preceding `balance stand`. Only `wait`, `move` and `turn` take time, so `interrupt_at` needs one of them in the script.
- Movements end exactly when their time is up, so check durations with `pytest.approx(..., abs=0.0005)`.
- `main()` installs signal handlers. `restore_signals` restores them after every test.

## Before Finishing

- Run `uv run pytest`, all tests must pass.
- For changes to the language or the output, also look at `uv run go2com 5_demo --no-wait`.
