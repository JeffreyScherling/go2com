import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


@pytest.fixture
def start(tmp_path):
    """Kopie von start.bash mit eigenen Einstellungen; erreicht nie einen Roboter."""
    (tmp_path / "src").symlink_to(ROOT / "src")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "test.go2").write_text("hello wait 0.01")

    def call(*args, answer="", **settings):
        text = (ROOT / "start.bash").read_text(encoding="utf-8")
        for name, value in {"PYTHON": sys.executable, "SCRIPT": "test",
                            "INTERFACE": "gibtsnicht", **settings}.items():
            lines = [line for line in text.splitlines() if line.startswith(f'{name}="')]
            text = text.replace(lines[0], f'{name}="{value}"', 1)
        script = tmp_path / "start.bash"
        script.write_text(text, encoding="utf-8")
        return subprocess.run(["bash", str(script), *args], input=answer, cwd="/",
                              capture_output=True, text=True, timeout=30)
    return call


@pytest.mark.parametrize("args", [(), ("test",), ("test.go2", "fast"), ("test", "dry"),
                                  ("scripts/test",)])
def test_dry_run(start, args):
    result = start(*args)
    assert (result.returncode, result.stdout) == (0, "Hello\n")


def test_default_does_not_move_the_robot():
    text = (ROOT / "start.bash").read_text(encoding="utf-8")
    assert '\nMODE="fast"' in text
    assert '\nCONFIRM="yes"' in text


@pytest.mark.parametrize("args, message", [
    (("fehlt",), "Skript nicht gefunden: fehlt.go2"),
    (("test", "falsch"), "Unbekannter Modus: falsch"),
    (("test", "fast", "zuviel"), "Aufruf:"),
    (("test", "robot"), "Anschluss nicht gefunden: gibtsnicht"),
])
def test_wrong_settings_start_nothing(start, args, message):
    result = start(*args)
    assert result.returncode == 1
    assert message in result.stderr
    assert result.stdout == ""


def test_never_installs_anything(start, tmp_path, monkeypatch):
    stubs, log = tmp_path / "bin", tmp_path / "log"
    stubs.mkdir()
    for name in ("uv", "pip", "pip3", "git", "curl", "wget", "apt", "sudo", "python3"):
        stub = stubs / name
        stub.write_text(f'#!/bin/bash\necho {name} >> "{log}"\n')
        stub.chmod(0o755)
    monkeypatch.setenv("PATH", str(stubs), prepend=":")
    result = start("test", "fast", PYTHON="auto")  # in tmp_path ist nichts eingerichtet
    assert result.returncode == 1
    assert "noch nicht eingerichtet" in result.stderr
    assert not log.exists()


def test_interactive_mode(start):
    result = start("-i", "fast", answer="hello\nexit\n")
    assert result.returncode == 0
    assert "Hello\n" in result.stdout


def test_interactive_mode_on_robot_needs_confirmation(start):
    result = start("-i", "robot", answer="n\n", INTERFACE="lo", PYTHON="false")
    assert result.returncode == 1
    assert "nichts gesendet" in result.stderr


@pytest.mark.parametrize("answer", ["n\n", "\n", ""])
def test_robot_needs_confirmation(start, answer):
    # PYTHON=false: selbst bei einem Fehler in start.bash würde nichts gesendet
    result = start("test", "robot", answer=answer, INTERFACE="lo", PYTHON="false")
    assert result.returncode == 1
    assert "nichts gesendet" in result.stderr


def test_robot_mode_passes_interface(start):
    result = start("test", "robot", answer="j\n", INTERFACE="lo", PYTHON="echo")
    assert result.returncode == 0
    assert result.stdout.endswith("test --interface lo\n")
