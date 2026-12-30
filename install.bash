#!/bin/bash
# Richtet Go2Com auf dem Rechner im Roboter ein (Ubuntu 20.04, Python 3.8).
#
#   ./install.bash
#
# Zeigt jeden Schritt vorher an und führt ihn erst nach Bestätigung aus.
# Fertige Schritte werden übersprungen, ein erneuter Aufruf macht also dort
# weiter, wo abgebrochen wurde. Alles landet im Ordner über diesem Projekt,
# z. B. ~/go2; System und ROS 2 bleiben unverändert. Sendet nichts an den Roboter.

SYSTEM="ubuntu"   # nur auf diesem System einrichten (ID aus /etc/os-release)
SDK="git+https://github.com/unitreerobotics/unitree_sdk2_python@814556d15970dd2ecf1c9984e845ca02ab07e206"

fail() { echo "install.bash: $*" >&2; exit 1; }

# confirm FRAGE: nur j oder J bestätigt
confirm() {
    local answer=""
    read -r -p "$1 [j/N] " answer
    [[ "$answer" == [jJ] ]]
}

# step TITEL BEFEHLE: anzeigen, fragen, genau das Angezeigte ausführen
step() {
    printf '\n== %s ==\n%s\n\n' "$1" "$2"
    confirm "Ausführen?" || fail "Abgebrochen. Ein neuer Aufruf macht hier weiter."
    bash -euc "$2" </dev/null || fail "Fehlgeschlagen: $1"
}

done_already() { printf '\n== %s: schon vorhanden ==\n' "$1"; }

# has_sdk PYTHON: lassen sich SDK und cyclonedds laden?
has_sdk() {
    "$1" -c 'from unitree_sdk2py.go2.sport.sport_client import SportClient' >/dev/null 2>&1
}

cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." || exit 1

if [ "$SYSTEM" != any ]; then
    (. /etc/os-release && [ "$ID" = "$SYSTEM" ]) ||
        fail "Nur für den Rechner im Roboter ($SYSTEM). Auf dem PC genügt uv, siehe README.md."
fi

# ROS 2 bringt ein eigenes cyclonedds mit, das nicht zum SDK passt
unset CMAKE_PREFIX_PATH LD_LIBRARY_PATH PYTHONPATH CYCLONEDDS_URI

echo "Go2Com wird eingerichtet in: $PWD"

if [ ! -e venv ] && has_sdk python3 && python3 -m pip --version >/dev/null 2>&1; then
    echo "Das vorhandene Unitree-SDK wird benutzt."
    python=python3
    if [ -d app/lark ]; then
        done_already "lark installieren"
    else
        step "lark installieren (nur für Go2Com, nach $PWD/app)" \
            "python3 -m pip install --target app --no-deps lark"
    fi
else
    python=venv/bin/python
    missing=()
    for tool in git cmake gcc g++; do
        command -v "$tool" >/dev/null || missing+=("$tool")
    done
    [ ${#missing[@]} -eq 0 ] || fail "Es fehlt: ${missing[*]}. Bitte zuerst installieren."

    if compgen -G "dds/lib*/libddsc.so" >/dev/null; then
        done_already "cyclonedds bauen"
    else
        step "cyclonedds bauen (dauert einige Minuten)" \
'[ -d dds-build/src ] || git clone -b releases/0.10.x https://github.com/eclipse-cyclonedds/cyclonedds dds-build/src
cmake -S dds-build/src -B dds-build/out -DCMAKE_INSTALL_PREFIX="$PWD/dds"
cmake --build dds-build/out --target install -j2'
    fi

    if [ -x venv/bin/pip ]; then
        done_already "Python-Umgebung anlegen"
    elif python3 -c 'import ensurepip' 2>/dev/null; then
        step "Python-Umgebung anlegen" \
'python3 -m venv venv
venv/bin/python -m pip install -U pip'
    else  # Ubuntu ohne das Paket python3-venv
        step "Python-Umgebung anlegen (pip kommt von pypa.io)" \
'python3 -m venv --without-pip venv
venv/bin/python -c "from urllib.request import urlretrieve as get; get(\"https://bootstrap.pypa.io/pip/3.8/get-pip.py\", \"venv/get-pip.py\")"
venv/bin/python venv/get-pip.py'
    fi

    if $python -c 'import cyclonedds.core, lark' 2>/dev/null; then
        done_already "cyclonedds für Python und lark installieren"
    else
        step "cyclonedds für Python und lark installieren" \
'CYCLONEDDS_HOME="$PWD/dds" venv/bin/python -m pip install --no-binary cyclonedds cyclonedds==0.10.2 lark'
    fi

    if has_sdk $python; then
        done_already "Unitree-SDK installieren"
    else
        step "Unitree-SDK installieren" "venv/bin/python -m pip install --no-deps $SDK"
    fi
fi

has_sdk $python || fail "Das Unitree-SDK lässt sich nicht laden."

if [ -d dds-build ]; then
    printf '\n== Aufräumen (freiwillig) ==\nrm -rf dds-build\n\n'
    if confirm "Den nur zum Bauen nötigen Ordner $PWD/dds-build löschen?"; then
        rm -rf dds-build
    fi
fi

printf '\nFertig. Trockenlauf: ./start.bash 5_demo fast\n'
