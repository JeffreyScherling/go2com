import signal
import sys
from pathlib import Path

import pytest

from go2com import main

DEMO = Path(__file__).parent.parent / "scripts" / "5_demo.go2"


@pytest.fixture
def cli(monkeypatch, tmp_path):
    def call(source, *args):
        script = tmp_path / "test.go2"
        script.write_bytes(source if isinstance(source, bytes) else source.encode())
        monkeypatch.setattr(sys, "argv", ["go2com", str(script), *args])
        return main()
    return call


def test_dry_run_never_touches_robot(cli, client, capsys):
    assert cli(DEMO.read_text(encoding="utf-8")) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "StandUp"
    assert out[-1] == "StandDown"
    assert client.calls == []


@pytest.mark.parametrize("script", sorted(DEMO.parent.glob("[1-4]_*.go2")), ids=lambda p: p.stem)
def test_robot_test_scripts(cli, client, capsys, script):
    assert cli(script.read_text(encoding="utf-8"), "--interface", "test") == 0
    assert capsys.readouterr().out == ""  # keine Warnungen
    assert client.names[-1] in ("StopMove", "StandDown")  # endet angehalten oder liegend
    assert {c[1:] for c in client.calls if c[0] == "Move"} <= {(0.3, 0, 0)}


def test_dry_run_shows_every_command_but_resent_moves_once(cli, capsys):
    assert cli("balance stand repeat 2 { hello hello move forward } stop") == 0
    round_ = ["Hello", "Hello", "Move(0.3, 0, 0)", "StopMove"]
    assert capsys.readouterr().out.splitlines() == [
        "BalanceStand", *round_, *round_, "StopMove"]


def test_no_wait_gives_same_output_without_waiting(cli, clock, capsys):
    demo = DEMO.read_text(encoding="utf-8")
    assert cli(demo) == 0
    expected, waited = capsys.readouterr().out, clock.now
    assert waited > 0
    assert cli(demo, "--no-wait") == 0
    assert capsys.readouterr().out == expected
    assert clock.now == waited


def test_no_wait_is_refused_for_real_robot(cli, client, capsys):
    with pytest.raises(SystemExit) as e:
        cli("hello", "--no-wait", "--interface", "test")
    assert e.value.code == 2
    assert "nur im Trockenlauf" in capsys.readouterr().err
    assert client.calls == []


def test_interface_uses_robot(cli, client):
    assert cli("hello", "--interface", "test") == 0
    assert client.names == ["Hello"]


def test_syntax_error(cli, capsys):
    assert cli("stop\njump") == 1
    assert "Syntaxfehler in Zeile 2, Spalte 1" in capsys.readouterr().err


def test_robot_error(cli, client, capsys):
    client.codes["StandUp"] = 3104
    assert cli("stand up", "--interface", "test") == 1
    assert "StandUp fehlgeschlagen (Code 3104)" in capsys.readouterr().err


def test_ctrl_c(cli, clock):
    clock.interrupt_at = 1
    assert cli("wait 5") == 130


@pytest.mark.parametrize("signum", [signal.SIGTERM, signal.SIGHUP])
@pytest.mark.parametrize("script", ["balance stand move forward hello", "wait 5 hello"])
def test_kill_stops_robot(cli, client, clock, script, signum):
    signal.signal(signum, signal.SIG_DFL)
    clock.interrupt_at, clock.signal = 1.5, signum
    with pytest.raises(SystemExit) as e:
        cli(script, "--interface", "test")
    assert e.value.code == 128 + signum
    assert client.names[-1] == "StopMove"
    assert "Hello" not in client.names


def test_second_signal_does_not_disturb_stopping(cli, client, clock, monkeypatch):
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    signal.signal(signal.SIGHUP, signal.SIG_DFL)
    clock.interrupt_at, clock.signal = 1, signal.SIGHUP
    stop = client.StopMove

    def disturbed_stop():
        signal.raise_signal(signal.SIGTERM)
        return stop()
    monkeypatch.setattr(client, "StopMove", disturbed_stop)
    with pytest.raises(SystemExit) as e:
        cli("wait 5", "--interface", "test")
    assert e.value.code == 128 + signal.SIGHUP
    assert client.names == ["StopMove"]


def test_ignored_hangup_stays_ignored(cli, client, clock):
    signal.signal(signal.SIGHUP, signal.SIG_IGN)  # wie unter nohup
    clock.interrupt_at, clock.signal = 1, signal.SIGHUP
    assert cli("wait 2 hello", "--interface", "test") == 0
    assert client.names == ["Hello"]


def test_wrong_posture(cli, client, capsys):
    assert cli("stand up\nmove forward", "--interface", "test") == 1
    assert "Zeile 2: Vor `move` fehlt `balance stand`" in capsys.readouterr().err
    assert client.calls == []


@pytest.mark.parametrize("name", ["test", "test.go2", "./test", "lauf.v2", "lauf.v2.go2"])
def test_extension_is_optional(monkeypatch, tmp_path, capsys, name):
    monkeypatch.chdir(tmp_path)
    for file in ("test.go2", "lauf.v2.go2"):
        (tmp_path / file).write_text("hello")
    monkeypatch.setattr(sys, "argv", ["go2com", name])
    assert main() == 0
    assert capsys.readouterr().out == "Hello\n"


@pytest.mark.parametrize("name", ["test", "test.go2", "scripts/test", "scripts/test.go2"])
def test_script_is_found_in_scripts_folder(monkeypatch, tmp_path, capsys, name):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "test.go2").write_text("hello")
    monkeypatch.setattr(sys, "argv", ["go2com", name])
    assert main() == 0
    assert capsys.readouterr().out == "Hello\n"


def test_given_path_wins_over_scripts_folder(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "test.go2").write_text("hello")
    (tmp_path / "test.go2").write_text("stop")
    monkeypatch.setattr(sys, "argv", ["go2com", "test"])
    assert main() == 0
    assert capsys.readouterr().out == "StopMove\n"


def test_script_must_end_in_go2(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "test").write_text("hello")  # nur test.go2 zählt
    monkeypatch.setattr(sys, "argv", ["go2com", "test"])
    assert main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "test.go2" in captured.err


def test_missing_file(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "argv", ["go2com", str(tmp_path / "fehlt.go2")])
    assert main() == 1
    assert "nicht lesbar" in capsys.readouterr().err


def test_file_is_not_utf8(cli):
    assert cli(b"\xff\xfe") == 1


def test_unknown_interface(cli, monkeypatch, capsys):
    def fail(*args):
        raise Exception("channel factory init error.")
    monkeypatch.setattr(
        sys.modules["unitree_sdk2py.core.channel"], "ChannelFactoryInitialize", fail)
    assert cli("hello", "--interface", "falsch0") == 1
    assert "Keine Verbindung über falsch0" in capsys.readouterr().err
