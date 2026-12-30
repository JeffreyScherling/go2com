"""install.bash mit Attrappen für git, cmake und python3; lädt und baut nichts."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent


@pytest.fixture
def install(tmp_path):
    project, stubs, log = tmp_path / "go2" / "go2com", tmp_path / "bin", tmp_path / "log"
    project.mkdir(parents=True)
    stubs.mkdir()
    log.touch()

    def call(answers="", system="any", has_sdk=False, failing=()):
        text = (ROOT / "install.bash").read_text(encoding="utf-8")
        (project / "install.bash").write_text(
            text.replace('SYSTEM="ubuntu"', f'SYSTEM="{system}"', 1), encoding="utf-8")
        for name in ("git", "cmake", "gcc", "g++", "python3"):
            code = 1 if name in failing else 0
            if name == "python3":  # Abfragen mit -c beantworten, nicht aufzeichnen
                query = f'[ "$1" = -c ] && exit {0 if has_sdk else 1}\n'
            else:
                query = ""
            stub = stubs / name
            stub.write_text(f'#!/bin/bash\n{query}echo "{name} $*" >> "{log}"\nexit {code}\n')
            stub.chmod(0o755)
        result = subprocess.run(
            [shutil.which("bash"), str(project / "install.bash")], input=answers, cwd="/",
            env={**os.environ, "PATH": f"{stubs}:{os.environ['PATH']}"},
            capture_output=True, text=True, timeout=30)
        calls = [line for line in log.read_text().splitlines() if "--version" not in line]
        return result, calls
    return call


def test_refuses_other_systems(install):
    result, calls = install("j\n" * 9, system="gibtsnicht")
    assert result.returncode == 1
    assert "Nur für den Rechner im Roboter" in result.stderr
    assert calls == []


@pytest.mark.parametrize("answer", ["n\n", "\n", "ja\n", ""])
@pytest.mark.parametrize("has_sdk", [True, False])
def test_nothing_happens_without_confirmation(install, answer, has_sdk):
    result, calls = install(answer, has_sdk=has_sdk)
    assert result.returncode == 1
    assert "Abgebrochen" in result.stderr
    assert calls == []


def test_every_step_is_confirmed_separately(install):
    result, calls = install("j\nn\n")
    assert [c.split()[0] for c in calls] == ["git", "cmake", "cmake"]
    assert "== Python-Umgebung anlegen" in result.stdout  # angezeigt, nicht ausgeführt
    assert "Abgebrochen" in result.stderr


def test_failed_step_ends_the_setup(install):
    result, calls = install("j\n" * 9, failing=["git"])
    assert result.returncode == 1
    assert "Fehlgeschlagen: cyclonedds bauen" in result.stderr
    assert [c.split()[0] for c in calls] == ["git"]


def test_existing_sdk_only_needs_lark(install):
    result, calls = install("j\n", has_sdk=True)
    assert result.returncode == 0
    assert calls == ["python3 -m pip install --target app --no-deps lark"]
    assert "Fertig" in result.stdout
