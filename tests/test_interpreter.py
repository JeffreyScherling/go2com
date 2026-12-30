import pytest
from lark.exceptions import UnexpectedInput

from go2com.interpreter import run
from go2com.robot import RobotError


@pytest.mark.parametrize("command, expected", [
    ("stand up", "StandUp"),
    ("balance stand", "BalanceStand"),
    ("sit down", "Sit"),
    ("rise sit", "RiseSit"),
    ("lay down", "StandDown"),
    ("hello", "Hello"),
    ("stop", "StopMove"),
    ("STAND Up  # Kommentar", "StandUp"),
])
def test_simple_commands(go2, client, command, expected):
    run(command, go2)
    assert client.names == [expected]


@pytest.mark.parametrize("command, velocity", [
    ("move forward", (0.3, 0, 0)),
    ("move backward", (-0.3, 0, 0)),
    ("move left", (0, 0.3, 0)),
    ("move right", (0, -0.3, 0)),
    ("turn left", (0, 0, 0.5)),
    ("turn right", (0, 0, -0.5)),
])
def test_motion_direction_and_final_stop(go2, client, command, velocity):
    run(command, go2)
    *moves, last = client.calls
    assert set(moves) == {("Move", *velocity)}
    assert last == ("StopMove",)


@pytest.mark.parametrize("script, speed", [
    ("set speed 0.2", 0.2),
    ("set speed 9", 0.5),
    ("set speed 0", 0.1),
    ("slow", 0.3),
    ("fast", 0.4),
    ("faster", 0.4),
    ("slower", 0.2),
    ("faster faster faster faster", 0.5),
    ("slower slower slower slower", 0.1),
])
def test_speed_and_limits(go2, client, script, speed):
    run(f"{script}\nmove forward 0.1 m", go2)
    assert client.calls[0] == ("Move", speed, 0, 0)


# Bewegungen enden im 0.1-s-Raster, daher die Toleranz
@pytest.mark.parametrize("script, seconds", [
    ("move forward 1.5 m", 5.0),
    ("set distance 0.6 m move forward", 2.0),
    ("turn left 90 deg", 3.14),
    ("turn left 45°", 1.57),
    ("set angle 45 deg turn right", 1.57),
])
def test_motion_duration(go2, clock, script, seconds):
    run(script, go2)
    assert clock.now == pytest.approx(seconds, abs=0.11)


@pytest.mark.parametrize("script", ["move forward 100 m", "turn left 360 deg"])
def test_motion_is_limited_with_warning(go2, clock, capsys, script):
    run(script, go2)
    assert clock.now == pytest.approx(10, abs=0.11)
    assert "Warnung" in capsys.readouterr().out


@pytest.mark.parametrize("script, seconds", [
    ("wait 2 s", 2),
    ("delay 2s", 2),
    ("wait 60 s", 10),
    ("set delay 1 s stop stop", 2),
    ("set delay 60 s stop", 10),
    ("set delay 1 s set speed 0.2", 0),
])
def test_pauses(go2, clock, script, seconds):
    run(script, go2)
    assert clock.now == pytest.approx(seconds)


def test_nested_repeat(go2, client):
    run("repeat 2 { hello repeat 2 { stop } }", go2)
    assert client.names == ["Hello", "StopMove", "StopMove"] * 2


@pytest.mark.parametrize("script", [
    "stand up jump", "stand up repeat 2 { stop", "stand up move forward -1 m",
])
def test_syntax_error_prevents_any_command(go2, client, script):
    with pytest.raises(UnexpectedInput):
        run(script, go2)
    assert client.calls == []


@pytest.mark.parametrize("command, name", [
    ("stand up", "StandUp"),
    ("balance stand", "BalanceStand"),
    ("sit down", "Sit"),
    ("rise sit", "RiseSit"),
    ("lay down", "StandDown"),
    ("hello", "Hello"),
    ("move forward", "Move"),
])
def test_robot_error_stops_and_aborts(go2, client, command, name):
    client.codes[name] = 3104
    with pytest.raises(RobotError, match=f"{name}.*3104"):
        run(f"{command} hello", go2)
    assert client.names.count(name) == 1
    assert set(client.names[1:]) == {"StopMove"}


def test_failed_stop_warns_and_keeps_original_error(go2, client, capsys):
    client.codes = {"StandUp": 3104, "StopMove": 3102}
    with pytest.raises(RobotError, match="StandUp"):
        run("stand up", go2)
    assert "Anhalten fehlgeschlagen" in capsys.readouterr().err


@pytest.mark.parametrize("script", [
    "wait 10 s hello", "stand up hello", "move forward hello",
    "set delay 5 s balance stand hello",
])
def test_ctrl_c_stops_robot(go2, client, clock, script):
    clock.interrupt_at = 1
    with pytest.raises(KeyboardInterrupt):
        run(script, go2)
    assert client.names[-1] == "StopMove"
    assert "Hello" not in client.names
