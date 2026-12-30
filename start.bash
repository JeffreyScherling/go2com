#!/bin/bash
# Startet Go2Com auf dem PC oder direkt auf dem Roboter.
#
#   ./start.bash                 mit den Einstellungen unten
#   ./start.bash demo fast       Skript und Modus nur für diesen Aufruf ändern

# ---------------------------- Einstellungen ----------------------------

SCRIPT="demo"        # Skript, relativ zu diesem Ordner oder mit vollem Pfad

MODE="fast"          # fast   Trockenlauf ohne Wartezeiten
                     # dry    Trockenlauf in Echtzeit
                     # robot  BEWEGT DEN ECHTEN ROBOTER

INTERFACE="auto"     # Netzwerkanschluss zum Roboter, z. B. eth0
                     # auto   Anschluss mit einer Adresse 192.168.123.x suchen

CONFIRM="yes"        # yes    vor dem Modus robot nachfragen
                     # no     sofort starten

PYTHON="auto"        # auto   ../venv, sonst uv, sonst python3
                     #        oder ein eigener Pfad, z. B. /usr/bin/python3

# Tempo, Strecke, Winkel und Pausen stehen im .go2-Skript (siehe COMMANDS.md).

# ------------------------------ Ablauf ---------------------------------

fail() { echo "start.bash: $*" >&2; exit 1; }

[ $# -le 2 ] || fail "Aufruf: ./start.bash [Skript] [fast|dry|robot]"
SCRIPT="${1:-$SCRIPT}"
MODE="${2:-$MODE}"

cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" || exit 1

[ -f "${SCRIPT%.go2}.go2" ] || fail "Skript nicht gefunden: ${SCRIPT%.go2}.go2"

case "$MODE" in
    fast)  args=(--no-wait) ;;
    dry)   args=() ;;
    robot)
        if [ "$INTERFACE" = auto ]; then
            INTERFACE=$(ip -o -4 addr | awk '$4 ~ /^192\.168\.123\./ {print $2; exit}')
            [ -n "$INTERFACE" ] || fail "Kein Anschluss mit einer Adresse 192.168.123.x gefunden."
        fi
        [ -e "/sys/class/net/$INTERFACE" ] || fail "Anschluss nicht gefunden: $INTERFACE"
        args=(--interface "$INTERFACE")
        if [ "$CONFIRM" != no ]; then
            echo "Der echte Roboter führt gleich $SCRIPT aus (Anschluss $INTERFACE)."
            read -r -p "Platz frei und Not-Halt bereit? [j/N] " answer
            [[ "$answer" == [jJ] ]] || fail "Abgebrochen, nichts gesendet."
        fi ;;
    *) fail "Unbekannter Modus: $MODE (möglich: fast, dry, robot)" ;;
esac

# ROS 2 bringt ein eigenes cyclonedds mit, das nicht zum SDK passt
unset LD_LIBRARY_PATH PYTHONPATH CYCLONEDDS_URI

if [ "$PYTHON" = auto ]; then
    if [ -x ../venv/bin/python ]; then
        PYTHON=../venv/bin/python
    elif command -v uv >/dev/null; then
        exec uv run go2com "$SCRIPT" "${args[@]}"
    else
        PYTHON=python3
    fi
fi

# exec: Strg+C, kill und das Ende der SSH-Verbindung erreichen Go2Com direkt.
# ../app enthält auf dem Roboter lark, falls es dort nicht in ../venv liegt.
export PYTHONPATH="$PWD/src:$PWD/../app"
exec "$PYTHON" -c 'import sys; from go2com import main; sys.exit(main())' "$SCRIPT" "${args[@]}"
