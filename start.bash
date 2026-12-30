#!/bin/bash
# Startet Go2Com auf dem PC oder direkt auf dem Roboter. Installiert nichts.
#
#   ./start.bash                 mit den Einstellungen unten
#   ./start.bash 5_demo fast       Skript und Modus nur für diesen Aufruf ändern
#   ./start.bash -i fast         Befehle einzeln eingeben (interaktiver Modus)

# ---------------------------- Einstellungen ----------------------------

SCRIPT="5_demo"      # Skript aus dem Ordner scripts oder mit vollem Pfad
                     # -i     interaktiver Modus: Befehle einzeln eingeben

MODE="fast"          # fast   Trockenlauf ohne Wartezeiten
                     # dry    Trockenlauf in Echtzeit
                     # robot  BEWEGT DEN ECHTEN ROBOTER

INTERFACE="auto"     # Netzwerkanschluss zum Roboter, z. B. eth0
                     # auto   Anschluss mit einer Adresse 192.168.123.x suchen

CONFIRM="yes"        # yes    vor dem Modus robot nachfragen
                     # no     sofort starten

PYTHON="auto"        # auto   auf dem Roboter ../venv oder ../app, auf dem PC .venv
                     #        oder ein eigener Pfad, z. B. /usr/bin/python3

# Tempo, Strecke, Winkel und Pausen stehen im .go2-Skript (siehe COMMANDS.md).

# ------------------------------ Ablauf ---------------------------------

fail() { echo "start.bash: $*" >&2; exit 1; }

[ $# -le 2 ] || fail "Aufruf: ./start.bash [Skript|-i] [fast|dry|robot]"
SCRIPT="${1:-$SCRIPT}"
MODE="${2:-$MODE}"

cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" || exit 1

if [ "$SCRIPT" = -i ]; then
    script=()
    task="nimmt gleich Befehle entgegen"
else
    file="${SCRIPT%.go2}.go2"
    [ -f "$file" ] || [ -f "scripts/$file" ] || fail "Skript nicht gefunden: $file"
    script=("$SCRIPT")
    task="führt gleich $SCRIPT aus"
fi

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
            echo "Der echte Roboter $task (Anschluss $INTERFACE)."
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
    elif [ -d ../app ]; then
        PYTHON=python3
    elif [ -x .venv/bin/python ]; then  # nicht `uv run`, das würde Pakete nachladen
        PYTHON=.venv/bin/python
    else
        fail "Go2Com ist noch nicht eingerichtet. Auf dem Roboter: ./install.bash, auf dem PC: uv sync"
    fi
fi

# exec: Strg+C, kill und das Ende der SSH-Verbindung erreichen Go2Com direkt.
# ../app enthält auf dem Roboter lark, falls es dort nicht in ../venv liegt.
export PYTHONPATH="$PWD/src:$PWD/../app"
exec "$PYTHON" -c 'import sys; from go2com import main; sys.exit(main())' "${script[@]}" "${args[@]}"
