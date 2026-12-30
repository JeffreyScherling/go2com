import signal
import sys

import pytest

from go2com import main

INTRO = "Interaktiver Modus: Strg+C hält an, exit oder Strg+D beendet.\n"


@pytest.fixture
def session(monkeypatch):
    """Startet ohne Skript; jede Zeile ist eine Eingabe, danach folgt Strg+D."""
    def call(*lines, args=("--interface", "test"), tty=True):
        inputs = iter(lines)

        def fake_input(prompt=""):
            line = next(inputs, EOFError())
            if isinstance(line, int):  # Signal, während auf Eingabe gewartet wird
                signal.raise_signal(line)
            if isinstance(line, EOFError):
                raise line
            return line
        monkeypatch.setattr("builtins.input", fake_input)
        monkeypatch.setattr(sys.stdin, "isatty", lambda: tty, raising=False)
        monkeypatch.setattr(sys, "argv", ["go2com", *args])
        return main()
    return call


def test_dry_run_without_interface(session, client, capsys):
    assert session("stand up", "", "# Kommentar", "hello stop", args=()) == 0
    assert capsys.readouterr().out == INTRO + "StandUp\nHello\nStopMove\n\n"
    assert client.calls == []


@pytest.mark.parametrize("end", ["exit", "QUIT", " exit "])
def test_exit(session, client, end):
    assert session("hello", end, "stand up") == 0
    assert client.names == ["Hello"]


def test_state_is_kept_between_inputs(session, client, capsys):
    assert session("stand up", "balance stand", "set speed 0.2", "set distance 0.1",
                   "move forward", "sit down", "rise sit", "move left") == 0
    assert set(c for c in client.calls if c[0] == "Move") == {
        ("Move", 0.2, 0, 0), ("Move", 0, 0.2, 0)}
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("line, message", [
    ("jump", "Syntaxfehler"),
    ("move forward", "fehlt `balance stand`"),
    ("balance stand move forward 0", "mindestens 0.01"),
    ("hello move forward", "fehlt `balance stand`"),
    ("set min_speed 0.9", "Tempogrenzen"),
])
def test_rejected_input_sends_nothing_and_continues(session, client, capsys, line, message):
    assert session(line, "stand up") == 0
    assert client.names == ["StandUp"]
    assert message in capsys.readouterr().err


def test_rejected_input_does_not_change_the_state(session, client):
    # das abgelehnte `balance stand` und die Grenze dürfen nicht zählen
    session("balance stand set max_speed 0.9 jump", "balance stand set max_speed 0.9 move left 0",
            "move forward", "balance stand", "set speed 0.8", "move forward")
    assert client.names[0] == "BalanceStand"
    assert client.calls[1] == ("Move", 0.4, 0, 0)


def test_repeat_over_several_lines(session, client):
    assert session("repeat 2 { # {", "hello", "repeat 2 {", "stop } }") == 0
    assert client.names == ["Hello", "StopMove", "StopMove"] * 2


def test_unfinished_repeat_sends_nothing(session, client):
    assert session("repeat 2 {", "hello") == 0
    assert client.names == []


def test_robot_error_stops_and_continues(session, client, capsys):
    client.codes["Hello"] = 3104
    assert session("hello stand up", "stop") == 0
    assert client.names == ["Hello", "StopMove", "StopMove"]
    assert "Hello fehlgeschlagen (Code 3104)" in capsys.readouterr().err


def test_ctrl_c_stops_movement_and_keeps_posture(session, client, clock, capsys):
    clock.interrupt_at = 0.5
    assert session("balance stand", "move forward 1 hello", "move left 0.1") == 0
    assert "Hello" not in client.names
    first_left = client.calls.index(("Move", 0, 0.3, 0))
    assert client.names[first_left - 2:first_left] == ["Move", "StopMove"]
    assert "Angehalten" in capsys.readouterr().err


def test_aborted_posture_command_requires_stand_up(session, client, capsys):
    client.codes["Sit"] = 3104
    session("balance stand", "sit down", "move forward", "stand up balance stand move forward")
    assert "fehlt `stand up`" in capsys.readouterr().err
    assert client.names[:4] == ["BalanceStand", "Sit", "StopMove", "StandUp"]
    assert "Move" in client.names


def test_ctrl_c_inside_repeat_with_posture_requires_stand_up(session, client, clock, capsys):
    clock.interrupt_at = 1
    session("repeat 2 { lay down wait 2 stand up balance stand }", "move forward")
    assert "fehlt `stand up`" in capsys.readouterr().err
    assert "Move" not in client.names


def test_settings_before_an_abort_are_kept(session, client, clock):
    clock.interrupt_at = 1
    session("repeat 1 { set max_speed 0.8 wait 2 }", "set min_speed 0.6",
            "balance stand move forward 0.1")
    assert ("Move", 0.6, 0, 0) in client.calls


def test_ctrl_c_at_the_prompt_stops_and_continues(session, client):
    assert session("repeat 2 {", signal.SIGINT, "hello") == 0
    assert client.names == ["StopMove", "Hello"]


@pytest.mark.parametrize("signum", [signal.SIGTERM, signal.SIGHUP])
def test_kill_at_the_prompt_stops_robot(session, client, signum):
    signal.signal(signum, signal.SIG_DFL)
    with pytest.raises(SystemExit) as e:
        session("hello", signum, "stand up")
    assert e.value.code == 128 + signum
    assert client.names == ["Hello", "StopMove"]


def test_kill_during_movement_stops_robot(session, client, clock):
    signal.signal(signal.SIGHUP, signal.SIG_DFL)
    clock.interrupt_at, clock.signal = 0.5, signal.SIGHUP
    with pytest.raises(SystemExit):
        session("balance stand move forward", "hello")
    assert client.names[-1] == "StopMove"
    assert "Hello" not in client.names


def test_redirected_input_ends_after_an_error(session, client):
    assert session("jump", "stand up", tty=False) == 1
    assert client.names == []
