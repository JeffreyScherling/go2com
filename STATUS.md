# Status

Stand: 2026-12-30, Version 0.1.0

Go2Com läuft vollständig im Trockenlauf, alle 108 Tests sind erfolgreich.
**Am echten Roboter ist der Code noch nicht getestet.**

## Fertig

- Alle Befehle aus der README: Haltung, `move`, `turn`, Tempo, Strecke, Winkel,
  Pausen, `repeat`
- Haltungsprüfung vor dem Start: `balance stand` ist einmal nach `stand up` nötig,
  sonst bricht das Skript ab, bevor sich etwas bewegt
- Anhalten bei Fehlern, Strg+C, `kill` und geschlossenem Terminal (nicht bei `kill -9`)
- Warnungen, wenn Tempo, Pause oder Bewegung begrenzt werden
- Trockenlauf ohne Wartezeiten mit `--no-wait`
- Beschreibung und Lizenz (`AGPL-3.0-or-later`) in `pyproject.toml`
- Claude Code: `CLAUDE.md` (lädt diese Datei beim Start), Testregeln in
  `.claude/rules/tests.md`, Freigaben für pytest und normalen Push in
  `.claude/settings.json`

## Entscheidungen

- `balance stand` wird nur geprüft, nie automatisch gesendet.
- Nach `rise sit` ist kein neues `balance stand` nötig (am Roboter noch zu prüfen).
- Lizenz „Version 3 oder später“ statt nur Version 3.
- Normaler Push auf `backup` und `origin`, kein Force-Push durch Claude.

## Offen

1. **Erster Test am echten Roboter** (siehe unten)
2. Interaktiver Modus. `run()` legt den Interpreter bei jedem Aufruf neu an; Tempo,
   Strecke, Winkel, Pause und Haltung müssten zwischen Eingaben erhalten bleiben.
3. `slow` setzt 0.3 m/s und entspricht damit dem Standardtempo
4. README: Demo und Befehle stehen mehrfach darin, in der Struktur fehlt `tests/`

## Bekannte Grenzen

- Lehnt der Roboter `Move` ab, merkt das Programm es nicht, weil das SDK keine
  Antwort abwartet.
- Strecken und Winkel sind nur ungefähr (Tempo mal Zeit, ohne Rückmeldung).
- Die tatsächliche Haltung des Roboters wird nicht ausgelesen, geprüft wird nur
  das Skript.

## Test am Roboter

Zu klären: Läuft der Go2 nach `rise sit` ohne neues `balance stand`? Genug freie
Fläche lassen und das Skript zuerst mit `--no-wait` prüfen.

```
set delay 1 s
stand up
balance stand
sit down
rise sit
move forward 0.3 m
lay down
```

Bleibt er bei `move forward` stehen, muss `PostureCheck` nach `rise sit` wieder
`balance stand` verlangen.
