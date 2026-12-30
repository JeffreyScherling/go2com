import sys
from pathlib import Path

import pytest

from go2com import main

DEMO = Path(__file__).parent.parent / "demo.go2"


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
    assert cli("wait 5 s") == 130


def test_missing_file(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "argv", ["go2com", str(tmp_path / "fehlt.go2")])
    assert main() == 1
    assert "nicht lesbar" in capsys.readouterr().err


def test_file_is_not_utf8(cli):
    assert cli(b"\xff\xfe") == 1


def test_missing_argument(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["go2com"])
    with pytest.raises(SystemExit) as e:
        main()
    assert e.value.code == 2


def test_unknown_interface(cli, monkeypatch, capsys):
    def fail(*args):
        raise Exception("channel factory init error.")
    monkeypatch.setattr(
        sys.modules["unitree_sdk2py.core.channel"], "ChannelFactoryInitialize", fail)
    assert cli("hello", "--interface", "falsch0") == 1
    assert "Keine Verbindung über falsch0" in capsys.readouterr().err
