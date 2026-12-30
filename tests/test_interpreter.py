import math

import pytest
from lark.exceptions import UnexpectedInput

from go2com.interpreter import ScriptError, run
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
    ("turn left", (0, 0, 0.31416)),
    ("turn right", (0, 0, -0.31416)),
])
def test_motion_direction_and_final_stop(go2, client, command, velocity):
    run(f"balance stand {command}", go2)
    _, *moves, last = client.calls
    assert set(moves) == {("Move", *velocity)}
    assert last == ("StopMove",)


@pytest.mark.parametrize("script, speed", [
    ("set speed 0.2", 0.2),
    ("set speed 0.25", 0.25),
    ("set speed 0.254", 0.25),  # auf zwei Stellen gerundet
    ("set speed 9", 0.4),
    ("set speed 0", 0.1),
    ("set fast_speed set normal_speed", 0.3),
    ("set slow_speed SET Normal_Speed", 0.3),
    ("set slow_speed", 0.2),
    ("set fast_speed", 0.4),
    ("set min_speed", 0.1),
    ("set MAX_speed", 0.4),
    ("set speed faster", 0.4),
    ("set speed slower", 0.2),
    ("set speed faster " * 4, 0.4),
    ("set speed slower " * 4, 0.1),
])
def test_speed_and_limits(go2, client, script, speed):
    run(f"balance stand {script}\nmove forward 0.1", go2)
    assert client.calls[1] == ("Move", speed, 0, 0)


@pytest.mark.parametrize("script, seconds", [
    ("set distance 2 move forward 1.5", 5.0),
    ("set distance 0.6 move forward", 2.0),
    ("turn left 90", 5.0),
    ("turn left 45", 2.5),
    ("turn left 45.25", 2.5139),
    ("turn left 45.254", 2.5139),  # auf zwei Stellen gerundet
    ("set angle 45 turn right", 2.5),
    ("set angle 45.25 turn right", 2.5139),
    ("set speed 0.25 move forward 1", 4.0),
])
def test_motion_duration(go2, clock, script, seconds):
    run(f"balance stand {script}", go2)
    assert clock.now == pytest.approx(seconds, abs=0.0005)


@pytest.mark.parametrize("script, seconds", [
    ("move forward 100", 10 / 3), ("turn left 360", 5),
])
def test_motion_is_limited_with_warning(go2, clock, capsys, script, seconds):
    run(f"balance stand {script}", go2)
    assert clock.now == pytest.approx(seconds, abs=0.0005)
    assert "Warnung" in capsys.readouterr().out


@pytest.mark.parametrize("script, seconds", [
    ("wait 2", 2),
    ("wait 60", 60),  # ohne Obergrenze
    ("stand up balance stand sit down rise sit lay down hello stop", 0),  # nur `wait` wartet
])
def test_pauses(go2, clock, script, seconds):
    run(script, go2)
    assert clock.now == pytest.approx(seconds)


@pytest.mark.parametrize("script, warning", [
    ("set speed 9",
     "Zeile 1 falsch konfiguriert: Tempo 9 m/s liegt nicht zwischen "
     "min. 0.1 und max. 0.4 m/s. Es gilt 0.4 m/s."),
    ("set speed 0",
     "Zeile 1 falsch konfiguriert: Tempo 0 m/s liegt nicht zwischen "
     "min. 0.1 und max. 0.4 m/s. Es gilt 0.1 m/s."),
    ("set speed 0.4\nset speed faster",
     "Zeile 2 falsch konfiguriert: Tempo 0.5 m/s liegt nicht zwischen "
     "min. 0.1 und max. 0.4 m/s. Es gilt 0.4 m/s."),
    ("set speed 0.1\nset speed slower",
     "Zeile 2 falsch konfiguriert: Tempo 0 m/s liegt nicht zwischen "
     "min. 0.1 und max. 0.4 m/s. Es gilt 0.1 m/s."),
    ("set max_speed 0.8\nset speed 1",
     "Zeile 2 falsch konfiguriert: Tempo 1 m/s liegt nicht zwischen "
     "min. 0.1 und max. 0.8 m/s. Es gilt 0.8 m/s."),
    ("set fast_speed 0.7",
     "Zeile 1 falsch konfiguriert: Tempo 0.7 m/s liegt nicht zwischen "
     "min. 0.1 und max. 0.4 m/s. Es gilt 0.4 m/s."),
    ("set turn speed 100",
     "Zeile 1 falsch konfiguriert: Drehtempo 100 Grad/s liegt nicht zwischen "
     "min. 6 und max. 36 Grad/s. Es gilt 36 Grad/s."),
    ("set max_speed 0.2",
     "Zeile 1 falsch konfiguriert: Tempo 0.3 m/s liegt nicht zwischen "
     "min. 0.1 und max. 0.2 m/s. Es gilt 0.2 m/s."),
    ("set min_speed 0.35",
     "Zeile 1 falsch konfiguriert: Tempo 0.3 m/s liegt nicht zwischen "
     "min. 0.35 und max. 0.4 m/s. Es gilt 0.35 m/s."),
    ("set max_speed 0.3\nset fast_speed",
     "Zeile 2 falsch konfiguriert: Tempo 0.4 m/s liegt nicht zwischen "
     "min. 0.1 und max. 0.3 m/s. Es gilt 0.3 m/s."),
])
def test_limited_values_warn(go2, capsys, script, warning):
    run(script, go2)
    assert capsys.readouterr().out == f"Warnung: {warning}\n"


@pytest.mark.parametrize("script", [
    "set speed 0.4", "set speed 0.1", "set speed slower " * 2, "set speed faster",
    "set fast_speed", "set min_speed", "set max_speed",
    "wait 60",
])
def test_allowed_values_do_not_warn(go2, capsys, script):
    run(script, go2)
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("script, speed", [
    ("show speed", "0.3"),
    ("set fast_speed SHOW Speed", "0.4"),
    ("set speed 0.25 show speed", "0.25"),
])
def test_show_speed_only_prints(go2, client, capsys, script, speed):
    run(script, go2)
    assert capsys.readouterr().out == f"Tempo: {speed} m/s (min. 0.1, max. 0.4)\n"
    assert client.calls == []


@pytest.mark.parametrize("script, speed", [
    ("set max_speed 0.8 set speed 0.7", 0.7),
    ("set max_speed 0.8 set max_speed", 0.8),
    ("set max_speed 0.8 set speed 2", 0.8),
    ("set max_speed 0.8", 0.3),  # ändert nur die Grenze
    ("set max_speed 0.2", 0.2),
    ("set min_speed 0.05 set min_speed", 0.05),
    ("set min_speed 0.35", 0.35),
    ("set max_speed 0.8 set max_speed 0.4 set speed 0.7", 0.4),
])
def test_speed_limits_can_be_changed(go2, client, script, speed):
    run(f"balance stand {script} move forward 0.1", go2)
    assert client.calls[1] == ("Move", speed, 0, 0)


@pytest.mark.parametrize("script, speed", [
    ("set slow_speed 0.15 set slow_speed", 0.15),
    ("set normal_speed 0.25 set normal_speed", 0.25),
    ("set fast_speed 0.35 set fast_speed", 0.35),
    ("set slow_speed 0.15", 0.3),  # ändert nur die Stufe
    ("set slow_speed 0.15 set fast_speed", 0.4),
    ("set max_speed 0.8 set fast_speed 0.7 set fast_speed", 0.7),
    ("set fast_speed 0.7 set fast_speed", 0.4),
    ("set slow_speed 0 set slow_speed", 0.1),
    ("set max_speed 0.8 set fast_speed 0.7 set max_speed 0.5 set fast_speed", 0.5),
])
def test_speed_levels_can_be_changed(go2, client, script, speed):
    run(f"balance stand {script} move forward 0.1", go2)
    assert client.calls[1] == ("Move", speed, 0, 0)


@pytest.mark.parametrize("script, speed", [
    ("set speed step 0.05 set speed faster", 0.35),
    ("set speed step 0.05 set speed slower set speed slower", 0.2),
    ("set speed step 0.05", 0.3),
    ("set speed step 5 set speed faster", 0.4),
])
def test_speed_step(go2, client, script, speed):
    run(f"balance stand {script} move forward 0.1", go2)
    assert client.calls[1] == ("Move", speed, 0, 0)


# 45 Grad drehen: Drehtempo mal Dauer muss immer 45 Grad ergeben
@pytest.mark.parametrize("script, rate", [
    ("", 18),
    ("set turn speed 30", 30),
    ("set turn speed 22.55", 22.55),
    ("set min_turn", 6),
    ("set slow_turn", 12),
    ("set fast_turn", 24),
    ("set fast_turn set normal_turn", 18),
    ("set slow_turn 15.5 set slow_turn", 15.5),
    ("set normal_turn 20 set normal_turn", 20),
    ("set fast_turn 30 set fast_turn", 30),
    ("set fast_turn 30", 18),  # ändert nur die Stufe
    ("set fast_turn 50 set fast_turn", 36),
    ("set max_turn", 36),
    ("set turn speed 100", 36),
    ("set turn speed 1", 6),
    ("set max_turn 90", 18),  # ändert nur die Grenze
    ("set max_turn 90 set turn speed 80", 80),
    ("set max_turn 10", 10),
    ("set min_turn 25", 25),
])
@pytest.mark.parametrize("side, sign", [("left", 1), ("right", -1)])
def test_turn_speed(go2, client, clock, script, rate, side, sign):
    run(f"balance stand {script} turn {side} 45", go2)
    name, vx, vy, vyaw = client.calls[1]
    assert (name, vx, vy) == ("Move", 0, 0)
    assert vyaw == pytest.approx(sign * math.radians(rate), abs=0.0001)
    assert clock.now == pytest.approx(45 / rate, abs=0.001)
    assert client.calls[-1] == ("StopMove",)


def test_turn_speed_does_not_change_walking_speed(go2, client):
    run("balance stand set turn speed 36 move forward 0.1", go2)
    assert client.calls[1] == ("Move", 0.3, 0, 0)


def test_slow_turn_reaches_its_angle(go2, clock, capsys):
    run("balance stand set turn speed 6 turn left 90", go2)
    assert clock.now == pytest.approx(15, abs=0.0005)
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("script", [
    "set min_turn 0", "set max_turn 5",
    "set min_turn 40", "set speed step 0", "set speed step 0.001",
    "set distance 0", "set angle 0",
])
def test_impossible_turn_limits_or_step_prevent_any_command(go2, client, script):
    with pytest.raises(ScriptError):
        run(f"stand up {script}", go2)
    assert client.calls == []


@pytest.mark.parametrize("script, seconds, warning", [
    ("set distance 2 move forward 1.5", 5, None),
    ("set distance 2 move forward 2", 20 / 3, None),
    ("set distance 2 move left 3", 20 / 3, "3 m gekürzt auf 2 m (set distance)"),
    ("set distance 0.6 move forward", 2, None),
    ("set distance 0.6 move forward 1", 2, "1 m gekürzt auf 0.6 m (set distance)"),
    ("set distance 6 move forward 6", 20, None),
    ("set distance 6 move forward 9", 20, "9 m gekürzt auf 6 m (set distance)"),
    ("move forward 1", 10 / 3, None),
    # Strecke und Winkel werden überall auf zwei Stellen gerundet
    ("set distance 1.234 move forward 1.234", 1.23 / 0.3, None),
    ("set angle 45.254 turn left 45.254", 45.25 / 18, None),
    ("move forward 0.014", 0.01 / 0.3, None),
    ("move forward 1.01", 10 / 3, "1.01 m gekürzt auf 1 m (set distance)"),
    ("set distance 2 move forward", 20 / 3, None),  # gilt auch ohne Zahl
    ("set angle 45.5 turn left 40", 40 / 18, None),
    ("set angle 45.5 turn right", 45.5 / 18, None),
    ("set angle 45.5 turn right 90", 45.5 / 18,
     "90 Grad gekürzt auf 45.5 Grad (set angle)"),
    ("set angle 360 turn left 360", 20, None),
    ("set angle 360 turn left 720", 20,
     "720 Grad gekürzt auf 360 Grad (set angle)"),
    ("turn left 90", 5, None),
    ("turn left 90.01", 5, "90.01 Grad gekürzt auf 90 Grad (set angle)"),
    ("set distance 6 turn left 360", 5,
     "360 Grad gekürzt auf 90 Grad (set angle)"),
])
def test_distance_and_angle_are_default_and_limit(go2, client, clock, capsys, script, seconds, warning):
    run(f"balance stand {script}", go2)
    assert clock.now == pytest.approx(seconds, abs=0.002)
    expected = f"Warnung: Zeile 1: {warning}\n" if warning else ""
    assert capsys.readouterr().out == expected
    assert client.calls[-1] == ("StopMove",)


def test_distance_limits_each_movement(go2, clock, capsys):
    run("balance stand set distance 1.5 repeat 3 { move forward 1.5 }", go2)
    assert clock.now == pytest.approx(15, abs=0.002)
    assert capsys.readouterr().out == ""


def test_speed_levels_apply_to_one_script_only(go2, client):
    run("set fast_speed 0.35", go2)
    run("balance stand set fast_speed move forward 0.1", go2)
    assert client.calls[1] == ("Move", 0.4, 0, 0)


def test_speed_limits_apply_to_one_script_only(go2, capsys):
    run("set max_speed 0.8 show speed", go2)
    run("show speed", go2)
    first, second = capsys.readouterr().out.splitlines()
    assert "max. 0.8" in first
    assert "max. 0.4" in second


@pytest.mark.parametrize("script", [
    "set min_speed 0", "set min_speed 0.001", "set max_speed 0",
    "set min_speed 0.5", "set max_speed 0.05",
    "repeat 2 { set max_speed 0.15 set max_speed 0.9 set min_speed 0.8 }",
])
def test_impossible_limits_prevent_any_command(go2, client, script):
    with pytest.raises(ScriptError, match="Tempogrenzen"):
        run(f"stand up {script}", go2)
    assert client.calls == []


@pytest.mark.parametrize("script, message", [
    ("move forward 0", "Zeile 2: Strecke und Winkel"),
    ("move left 0.004", "Zeile 2: Strecke und Winkel"),
    ("turn left 0", "Zeile 2: Strecke und Winkel"),
    ("turn right 0.004", "Zeile 2: Strecke und Winkel"),
    ("wait 1e12", "Zeile 2: Die Pause ist zu lang"),
    ("wait 1e999", "Zeile 2: Die Pause ist zu lang"),
])
def test_impossible_values_prevent_any_command(go2, client, script, message):
    with pytest.raises(ScriptError, match=message):
        run(f"stand up balance stand\n{script}", go2)
    assert client.calls == []


@pytest.mark.parametrize("script, output", [
    ("show turn speed", "18 Grad/s (min. 6, max. 36)"),
    ("set slow_turn SHOW Turn Speed", "12 Grad/s (min. 6, max. 36)"),
    ("set max_turn 90 set turn speed 72.25 show turn speed",
     "72.25 Grad/s (min. 6, max. 90)"),
])
def test_show_turn_speed_only_prints(go2, client, capsys, script, output):
    run(script, go2)
    assert capsys.readouterr().out == f"Drehtempo: {output}\n"
    assert client.calls == []


def test_nested_repeat(go2, client):
    run("repeat 2 { hello repeat 2 { stop } }", go2)
    assert client.names == ["Hello", "StopMove", "StopMove"] * 2


@pytest.mark.parametrize("script", [
    "stand up jump", "stand up repeat 2 { stop", "stand up move forward -1",
    # Einstellungen nur mit `set` davor
    "stand up set speed slow", "stand up set turn speed min", "stand up slow_speed",
    "stand up set range_move 1 m", "stand up set range_turn 90 deg",
    # keine Einheiten
    "stand up move forward 1 m", "stand up turn left 90 deg", "stand up turn left 90°",
    "stand up set distance 1 m", "stand up set angle 90 deg",
    "stand up set turn speed 30 deg/s", "stand up set slow_turn 10 deg/s",
    "stand up wait 1 s", "stand up wait 1s",
    "stand up delay 1", "stand up set delay 1",  # nur `wait`
    "stand up slow", "stand up normal", "stand up fast",
    "stand up slower", "stand up faster", "stand up min", "stand up max", "stand up speed 0.3",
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
    ("balance stand move forward", "Move"),
])
def test_robot_error_stops_and_aborts(go2, client, command, name):
    client.codes[name] = 3104
    with pytest.raises(RobotError, match=f"{name}.*3104"):
        run(f"{command} hello", go2)
    assert client.names.count(name) == 1
    assert set(client.names[client.names.index(name) + 1:]) == {"StopMove"}


def test_failed_stop_warns_and_keeps_original_error(go2, client, capsys):
    client.codes = {"StandUp": 3104, "StopMove": 3102}
    with pytest.raises(RobotError, match="StandUp"):
        run("stand up", go2)
    assert "Anhalten fehlgeschlagen" in capsys.readouterr().err


def test_failed_move_and_stop_reports_move(go2, client, capsys):
    client.codes = {"Move": 3104, "StopMove": 3102}
    with pytest.raises(RobotError, match="Move fehlgeschlagen.*3104"):
        run("balance stand move forward", go2)
    assert "StopMove" in client.names
    assert "Anhalten fehlgeschlagen" in capsys.readouterr().err


@pytest.mark.parametrize("script, needed", [
    ("move forward", "balance stand"),
    ("turn left", "balance stand"),
    ("stand up move forward", "balance stand"),
    ("stand up turn left", "balance stand"),
    ("sit down move forward", "rise sit"),
    ("lay down move forward", "stand up"),
    ("lay down stand up move forward", "balance stand"),
    ("sit down balance stand move forward", "rise sit"),
    ("lay down rise sit move forward", "stand up"),
    ("lay down sit down rise sit balance stand move forward", "stand up"),
    ("sit down lay down rise sit balance stand move forward", "stand up"),
    ("balance stand repeat 2 { move forward lay down sit down rise sit balance stand }",
     "stand up"),
    ("sit down rise sit move forward", "balance stand"),
    ("stand up sit down rise sit move forward", "balance stand"),
    ("balance stand stand up move forward", "balance stand"),
    ("balance stand sit down move forward", "rise sit"),
    ("balance stand lay down stand up move forward", "balance stand"),
    ("balance stand repeat 2 { move forward sit down }", "rise sit"),
    ("repeat 2 { sit down } move forward", "rise sit"),
])
def test_wrong_posture_prevents_any_command(go2, client, script, needed):
    with pytest.raises(ScriptError, match=f"fehlt `{needed}`"):
        run(script, go2)
    assert client.calls == []


@pytest.mark.parametrize("script", [
    "balance stand move forward turn left move backward",
    "stand up balance stand move forward",
    "stand up balance stand sit down rise sit turn left",
    "stand up balance stand repeat 3 { move forward sit down rise sit }",
    "balance stand repeat 1 { move forward sit down }",
    "balance stand repeat 0 { sit down } move forward",
    "sit down repeat 2 { balance stand rise sit } move forward",
    "lay down sit down stand up balance stand move forward",
    "repeat 3 { stand up balance stand move forward lay down }",
])
def test_right_posture_allows_motion(go2, client, script):
    run(script, go2)
    assert "Move" in client.names


@pytest.mark.parametrize("script", [
    "wait 10 hello", "stand up wait 2 hello", "balance stand move forward hello",
])
def test_ctrl_c_stops_robot(go2, client, clock, script):
    clock.interrupt_at = 1.5
    with pytest.raises(KeyboardInterrupt):
        run(script, go2)
    assert client.names[-1] == "StopMove"
    assert "Hello" not in client.names
