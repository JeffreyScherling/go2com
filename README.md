# Go2Com

Kleine Kommandosprache (DSL) zur Steuerung des Unitree Go2,
geschrieben in Python mit Lark, verwaltet mit uv.

## Todo
- interactive modus

## Start

    uv run go2com demo.go2                        # Trockenlauf
    uv run go2com demo.go2 --no-wait              # Trockenlauf ohne Wartezeiten
    uv run go2com demo.go2 --interface enp3s0     # echter Roboter

Das SDK (`unitree_sdk2_python`) installiert uv automatisch mit, dafür wird `git`
benötigt. `enp3s0` durch die Netzwerkkarte ersetzen, an der der Go2 hängt
(anzeigen mit `ip addr`). Ist kein Roboter erreichbar, bricht das Programm nach
etwa 20 s mit Code 3102 ab.

## Tests

    uv run pytest

Die Tests nutzen eine simulierte Uhr und ein nachgebautes SDK, sie bewegen nie
einen echten Roboter.

## Befehle

| Befehl | Wirkung |
|---|---|
| `stand up`, `sit down`, `lay down` | Körperhaltung |
| `balance stand` | Bedingung für `move` und `turn`, einmal nach `stand up` |
| `rise sit` | aus dem Sitzen aufstehen |
| `move forward` | auch `backward`, `left`, `right`; ohne Angabe gilt `set distance` |
| `turn left` | auch `right`; ohne Angabe gilt `set angle`, sonst z. B. `turn left 45 deg` |
| `set speed 0.3` | Tempo in m/s (0.1 bis 0.5) |
| `set distance 1 m` | Standardstrecke setzen (fährt nicht los) |
| `set angle 90 deg` | Standarddrehwinkel setzen (dreht nicht) |
| `set delay 1 s` | automatische Pause nach jedem Roboterbefehl |
| `slow`, `fast` | Tempo 0.3 bzw. 0.4 m/s |
| `slower`, `faster` | Tempo um 0.1 m/s ändern |
| `stop`, `hello` | anhalten, grüßen |
| `delay 1s` | einmalige zusätzliche Pause (`wait 1s` tut dasselbe) |
| `repeat 3 { ... }` | wiederholen |

Standard: Tempo 0.3 m/s, Strecke 1 m, Winkel 90 Grad, keine Pause. Strecken sind ungefähr (Tempo mal Zeit),
pro Bewegung höchstens 10 s. Auch Drehwinkel sind ungefähr, maximal etwa 286 Grad
pro Befehl. Wird ein Tempo, eine Pause oder eine Bewegung begrenzt, erscheint eine
Warnung.

`balance stand` ist Bedingung für jedes `move` und `turn`, auch am Skriptanfang.
Nach `stand up` ist es nur einmal nötig und gilt für alle folgenden Bewegungen, auch
nach `sit down` und `rise sit`. Erst nach `lay down` oder einem neuen `stand up`
ist es wieder nötig. Das ganze Skript wird vor dem Start geprüft; fehlt etwas, bricht
das Programm ab, bevor sich etwas bewegt.

Strg+C, `kill` und das Schließen des Terminals halten den Roboter an
(`kill -9` nicht).

## Kontext für KI-Assistenten

Aufbau (in `src/go2com/`):
- `grammar.lark`: Grammatik (LALR-Parser)
- `interpreter.py`: Lark-`Interpreter`, begrenzt Tempo und Dauer;
  `PostureCheck` prüft vorab die Körperhaltung
- `robot.py`: `DryRunRobot` (nur Ausgabe) und `Go2Robot`
  (`SportClient` aus `unitree_sdk2_python`)
- `__init__.py`: Kommandozeile (`main`), ohne `--interface` nur Trockenlauf

`demo.go2` im Projektordner ist das Beispielskript.

Regeln:
- Befehle sind englisch, Skripte enden auf `.go2`.
- Vorerst keine Befehlskombinationen: Ein Go2Com-Befehl löst höchstens
  einen Go2-Befehl aus. Ausnahme: `move` und `turn` enden mit `StopMove`.
- Sicherheit zuerst: Tempo- und Dauerlimits beibehalten, nach jeder
  Bewegung `StopMove`, keine Sprünge oder Saltos ohne Rückfrage.
- Neue Befehle in Grammatik, Interpreter und bei Bedarf in beiden
  Roboterklassen ergänzen und im Trockenlauf testen.
- Am echten Roboter ist der Code noch nicht getestet.
- In Skripten die Pause einmal am Anfang mit `set delay 1 s` festlegen.
- Antworte auf Deutsch.

## Project Name: Go2Com
A lark language project, to define a command language for the Go2 python-bridge commands interface.

## Base Commands Description
Lay Down -> StandDown
Stand Up -> StandUp
Balance Stand -> BalanceStand
Sit Down -> Sit
Rise Sit -> RiseSit
Set Speed 0.3 -> no Go2 command (sets speed in m/s)
Set Distance 1 m -> no Go2 command (sets default distance)
Set Angle 90 deg -> no Go2 command (sets default angle)
Set Delay 1 s -> no Go2 command (sets pause after each robot command)
Move Forward -> Move
Turn Left -> Move
Slow -> no Go2 command (0.3 m/s)
Fast -> no Go2 command (0.4 m/s)
Slower -> no Go2 command (decrease by 0.1 m/s)
Faster -> no Go2 command (increase by 0.1 m/s)
Stop -> StopMove
Delay 1s -> no Go2 command (pause)

## Structure

    go2com/
    ├── pyproject.toml
    ├── README.md
    ├── demo.go2
    └── src/
        └── go2com/
            ├── __init__.py
            ├── interpreter.py
            ├── robot.py
            └── grammar.lark

## Command Table

| Go2Com-Befehl | Go2-EDU-Befehl (`SportClient`) |
|---|---|
| `stand up` | `StandUp()` |
| `balance stand` | `BalanceStand()` |
| `sit down` | `Sit()` |
| `rise sit` | `RiseSit()` |
| `lay down` | `StandDown()` |
| `hello` | `Hello()` |
| `stop` | `StopMove()` |
| `move forward 1 m` | `Move(v, 0, 0)` |
| `move backward` | `Move(-v, 0, 0)` |
| `move left` | `Move(0, v, 0)` |
| `move right` | `Move(0, -v, 0)` |
| `turn left` | `Move(0, 0, 0.5)` |
| `turn right` | `Move(0, 0, -0.5)` |
| `set speed 0.3` | kein Roboterbefehl, setzt `v = 0.3` |
| `slow` / `fast` | kein Roboterbefehl, `v = 0.3` / `v = 0.4` |
| `slower` / `faster` | kein Roboterbefehl, `v - 0.1` / `v + 0.1` |
| `set distance 1 m` | kein Roboterbefehl, setzt die Standardstrecke |
| `set angle 90 deg` | kein Roboterbefehl, setzt den Standardwinkel |
| `set delay 1 s` | kein Roboterbefehl, setzt die Pause |
| `delay 1s` / `wait 1s` | kein Roboterbefehl, Pause |
| `repeat 3 { ... }` | kein Roboterbefehl, Schleife |

`v` ist das aktuelle Tempo in m/s (Standard 0.3). `Move` wird alle 0.1 s neu
gesendet, bis die Zeit um ist, danach folgt `StopMove()`. Bei `move` ergibt sich
die Zeit aus Strecke geteilt durch Tempo, bei `turn` aus dem Winkel bei
0.5 rad/s, jeweils höchstens 10 s.

## Demo
- balance stand is necessary, to unlock the motors!
```
set distance 1 m
set delay 1 s
set angle 90 deg
stand up
balance stand         # vor dem Laufen nötig
move forward
move backward
turn left
turn right
stop
sit down
rise sit
lay down
```

## Usage

    uv run go2com demo.go2

## Xclip only for copy Readme.md

    xclip -selection clipboard README.md

## Lizenz

GNU Affero General Public License, Version 3 oder jede spätere Version
(`AGPL-3.0-or-later`), siehe `LICENSE`.
