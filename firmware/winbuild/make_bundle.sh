#!/bin/sh
# Baut das fertige "kein eigenes Python noetig"-Windows-Buendel fuer die Tuning-Oberflaeche
# (tuner-windows.zip): eine kleine, eigene Python-Umgebung (aus dem oeffentlichen Projekt
# astral-sh/python-build-standalone) plus pyserial plus die eigenen Dateien und die
# mitgebauten libengine.dll/libfw.dll (siehe winbuild/README.txt).
# Laeuft unter Linux/WSL (braucht curl, tar, python3, pip); Ergebnis ist fuer Windows.
set -e
cd "$(dirname "$0")/.."
TAG=20261215; PYVER=3.12.16
B=/tmp/tuner-windows-bundle
rm -rf "$B"; mkdir -p "$B/python"
curl -sL -o /tmp/pywin.tar.gz "https://github.com/astral-sh/python-build-standalone/releases/download/$TAG/cpython-$PYVER+$TAG-x86_64-pc-windows-msvc-install_only.tar.gz"
tar -xzf /tmp/pywin.tar.gz -C /tmp
cp -r /tmp/python/* "$B/python/"
find "$B/python" -name "*.pdb" -delete
rm -rf "$B/python/tcl" "$B/python/DLLs/tcl86t.dll" "$B/python/DLLs/tk86t.dll" "$B/python/DLLs/_tkinter.pyd" \
       "$B/python/Lib/tkinter" "$B/python/Lib/idlelib" "$B/python/Lib/test" "$B/python/Lib/ensurepip" \
       "$B/python/Lib/lib2to3" "$B/python/Lib/distutils"
mkdir -p "$B/python/Lib/site-packages"
pip download pyserial --no-deps -d /tmp/pyserial_pkg
python3 -m zipfile -e /tmp/pyserial_pkg/pyserial-*.whl /tmp/pyserial_extract
cp -r /tmp/pyserial_extract/serial "$B/python/Lib/site-packages/"
for f in ui.html params.py params_help.py erklaerung.py grenzen.py herkunft.py tuner.py sprache.py englisch.json tune.py cal.py sim.py nativelib.py demo_sim.py hfm_kennlinien.py candef.py momente.py gpo.py; do cp "$f" "$B/"; done
mkdir -p "$B/hw" "$B/winbuild"
cp hw/test_hw.py "$B/hw/"
cp winbuild/libengine.dll winbuild/libfw.dll winbuild/README.txt "$B/winbuild/"
cp winbuild/Tuner_Demo_starten.bat winbuild/Tuner_starten.bat winbuild/LIESMICH.txt winbuild/README_EN.txt "$B/"
find "$B" -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
( cd /tmp && python3 -m zipfile -c tuner-windows.zip "$(basename "$B")" )
echo "fertig: /tmp/tuner-windows.zip"
