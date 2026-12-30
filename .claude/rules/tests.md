---
paths:
  - "tests/**/*.py"
  - "src/go2com/**"
---

# Testregeln

## Sicherheit

- Tests bewegen nie einen echten Roboter. Die Fixtures `client` (falsches SDK) und `clock` (simulierte Uhr) in `tests/conftest.py` gelten automatisch und bleiben `autouse`.
- `--interface` in Tests nur mit erfundenen Namen wie `test` und dem falschen SDK verwenden.
- Tests warten nie wirklich. Zeiten über `clock.now` prüfen, nicht mit echtem `time.sleep`.

## Aufbau

- `tests/test_interpreter.py`: Sprache und Ablauf, Skripte direkt mit `run(script, go2)` ausführen.
- `tests/test_cli.py`: Kommandozeile, Ausgaben, Exit-Codes und Signale über die Fixture `cli`.
- Gleichartige Fälle mit `pytest.mark.parametrize` zusammenfassen.
- Geprüft wird, was beim Roboter ankommt (`client.calls`, `client.names`), nicht der innere Zustand des Interpreters.

## Was getestet sein muss

- Neuer Befehl: der ausgelöste SDK-Aufruf und das Verhalten bei einem Fehlercode (`client.codes`). Neue SDK-Methoden auch in `FakeSportClient` ergänzen.
- Neue Bewegung: Richtung, Dauer, Begrenzung mit Warnung und `StopMove` am Ende.
- Abbruch (Fehler, Strg+C, SIGTERM, SIGHUP): Der letzte Aufruf ist `StopMove`, danach folgt kein weiterer Befehl. Signale mit `clock.interrupt_at` und `clock.signal` auslösen.
- Abgelehnte Skripte (Syntax, Haltung): `client.calls == []`, es darf sich noch nichts bewegt haben.
- Änderungen an `PostureCheck`: erlaubte und verbotene Abläufe, auch innerhalb von `repeat`.
- Grenzwerte: Die Grenze selbst warnt nicht, erst Werte darüber oder darunter.

## Stolperfallen

- `move` und `turn` brauchen im Testskript vorher `balance stand`. Das dauert am simulierten Roboter 1 s und zählt bei Zeiten und `interrupt_at` mit.
- Bewegungen enden im 0,1-s-Raster, Dauer daher mit `pytest.approx(..., abs=0.11)` prüfen.
- `main()` setzt Signalhandler. `restore_signals` stellt sie nach jedem Test wieder her.

## Vor dem Abschluss

- `uv run pytest` ausführen, alle Tests müssen durchlaufen.
- Bei Änderungen an Sprache oder Ausgabe zusätzlich `uv run go2com demo.go2 --no-wait` ansehen.
