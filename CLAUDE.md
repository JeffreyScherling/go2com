# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Go2Com ist eine kleine Kommandosprache (DSL) für den Roboter Unitree Go2, geschrieben mit Lark, verwaltet mit uv.
Antworten, Ausgaben, Kommentare und Commit-Texte sind deutsch, die Befehle der Sprache englisch.

## Aktueller Stand

@STATUS.md

`STATUS.md` wird hier bei jedem Start mitgeladen. Nach Änderungen, die Fertiges, Offenes, bekannte Grenzen oder Entscheidungen betreffen, `STATUS.md` im selben Commit anpassen: kurz halten, Erledigtes aus „Offen“ entfernen, Datum aktualisieren. Den Verlauf zeigt `git log`.

## Befehle

```bash
uv run go2com demo.go2 --no-wait            # Trockenlauf, sofort fertig
uv run go2com demo.go2                      # Trockenlauf in Echtzeit (ca. 23 s)
uv run pytest                               # alle Tests
uv run pytest tests/test_interpreter.py::test_nested_repeat   # einzelner Test
uv run pytest -k posture                    # Tests nach Namen
uv build                                    # Paket bauen
```

`--interface <Netzwerkkarte>` bewegt den echten Roboter: nur auf ausdrücklichen Wunsch ausführen.
Ein Linter ist nicht eingerichtet.

## Ablauf eines Skripts

`main()` (`__init__.py`) → `run()` (`interpreter.py`) → Roboterklasse (`robot.py`)

1. `run()` parst das ganze Skript (`grammar.lark`, LALR). Die Aliasse der Grammatik (`-> stand_up`) sind die Methodennamen in den Lark-`Interpreter`-Klassen.
2. `PostureCheck` läuft über den Baum, bevor sich etwas bewegt, und wirft `ScriptError`, wenn vor `move`/`turn` ein Haltungsbefehl fehlt.
3. `Go2Interpreter` führt aus, begrenzt Tempo und Dauer (Konstanten oben in der Datei) und ruft `DryRunRobot` oder `Go2Robot` auf. Beide haben dieselben Methoden.

Zusammenhänge, die man leicht übersieht:

- **Anhalten:** `_drive()` stoppt nur nach einer vollständigen Bewegung. Bei jedem Abbruch stoppt `run()` über `except BaseException`. Strg+C (`KeyboardInterrupt`) sowie SIGTERM und SIGHUP (`SystemExit` aus `_terminate`) verlassen sich darauf.
- **`Move` ist ein SDK-Aufruf ohne Antwort:** Lehnt der Roboter ihn ab, bleibt das unbemerkt. Deshalb gibt es `PostureCheck`.
- **`balance stand`** ist einmal nach `stand up` nötig und gilt auch nach `sit down`/`rise sit` weiter, bis `lay down` oder ein neues `stand up` kommt. Es wird nur geprüft, nie automatisch gesendet.
- **Zeit:** Im `Go2Interpreter` immer `self.clock` statt `time` verwenden, sonst wirkt `--no-wait` (`SimulatedClock`) nicht.
- **SDK-Import** nur in `Go2Robot.__init__`, damit der Trockenlauf ohne SDK auskommt.

## Regeln

- Ein Go2Com-Befehl löst höchstens einen Go2-Befehl aus. Ausnahme: `move` und `turn` enden mit `StopMove`.
- Tempo- und Dauerlimits beibehalten, Begrenzungen als Warnung ausgeben. Keine Sprünge oder Saltos ohne Rückfrage.
- Neue Befehle in Grammatik, `Go2Interpreter` und bei Bedarf in beiden Roboterklassen ergänzen; ändern sie die Haltung, auch in `PostureCheck`. Dazu `FakeSportClient` und die Befehlstabellen der README anpassen und im Trockenlauf testen.
- Am echten Roboter ist der Code noch nicht getestet, auch nicht, ob er nach `rise sit` ohne neues `balance stand` läuft.

## Tests

Uhr und SDK sind in jedem Test automatisch ersetzt, Tests bewegen nie einen Roboter. Die Testregeln stehen in `.claude/rules/tests.md`.

## Abhängigkeiten und Git

- Die `override-dependencies` in `pyproject.toml` sind Absicht: Für das vom SDK verlangte cyclonedds 0.10.2 gibt es keine Wheels für Python 3.12, und numpy/opencv brauchen nur die SDK-Beispiele.
- Normal auf `backup` und `origin` pushen, nie mit Force.
- Die Zeitstempel-Datei `T-…` im Projektordner nie entfernen, auch wenn sie leer ist.
