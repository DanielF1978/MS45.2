#!/bin/sh
# Build candidate release locally on Linux/WSL. Never publishes or flashes anything.
# Usage: sh release/build.sh <python-runtime.tar.gz> <sha256> <pyserial-3.5.whl> <sha256>
set -eu
[ "$#" -eq 4 ] || { echo "Usage: $0 python-runtime.tar.gz trusted-sha256 pyserial-3.5.whl trusted-sha256" >&2; exit 2; }
R=$(cd "$(dirname "$0")/.." && pwd)
PYTHON_ARCHIVE=$(realpath "$1"); PYTHON_SHA=$2; SERIAL_WHEEL=$(realpath "$3"); SERIAL_SHA=$4
printf '%s  %s\n' "$PYTHON_SHA" "$PYTHON_ARCHIVE" | sha256sum -c -
printf '%s  %s\n' "$SERIAL_SHA" "$SERIAL_WHEEL" | sha256sum -c -
VERSION=$(sed -n 's/^#define KL_VERSION \([0-9][0-9]*\).*/\1/p' "$R/firmware/hw/kline.h")
[ -n "$VERSION" ]
OUT="$R/release/dist/v0.$VERSION.0"
B=$(mktemp -d)
trap 'rm -rf "$B"' EXIT HUP INT TERM
mkdir -p "$B/runtime" "$B/bundle"
echo "== Package preflight: runtime and license files =="
tar -xzf "$PYTHON_ARCHIVE" -C "$B/runtime"
[ -f "$B/runtime/python/python.exe" ] || { echo "Missing python/python.exe in verified runtime archive" >&2; exit 1; }
[ -s "$B/runtime/python/LICENSE.txt" ] || { echo "Missing Python license in verified runtime archive" >&2; exit 1; }
cp -a "$B/runtime/python" "$B/bundle/"
python3 -m zipfile -e "$SERIAL_WHEEL" "$B/bundle/python/Lib/site-packages"
# The official 3.5 wheel contains no LICENSE file; preserve its complete metadata
# unchanged and ship the exact upstream license from pyserial/pyserial tag v3.5.
SITE="$B/bundle/python/Lib/site-packages"
for f in serial/__init__.py pyserial-3.5.dist-info/METADATA pyserial-3.5.dist-info/RECORD; do
  [ -s "$SITE/$f" ] || { echo "Missing pySerial wheel entry: $f" >&2; exit 1; }
done
PY_SERIAL_LICENSE="$R/release/licenses/pyserial-3.5-LICENSE.txt"
printf '%s  %s\n' f91cb9813de6a5b142b8f7f2dede630b5134160aedaeaf55f4d6a7e2593ca3f3 "$PY_SERIAL_LICENSE" | sha256sum -c -
mkdir -p "$B/bundle/THIRD_PARTY_LICENSES"
cp "$PY_SERIAL_LICENSE" "$B/bundle/THIRD_PARTY_LICENSES/pyserial-3.5-LICENSE.txt"
echo "Package preflight passed: verified runtime, complete wheel and upstream BSD-3-Clause license."
if [ "${PREFLIGHT_ONLY:-0}" = 1 ]; then exit 0; fi
mkdir -p "$OUT"
for tool in gcc clang ld.lld llvm-objcopy llvm-size llvm-objdump x86_64-w64-mingw32-gcc python3 sha256sum; do
  command -v "$tool" >/dev/null || { echo "Missing tool: $tool" >&2; exit 1; }
done
python3 -c 'import unicorn'
cd "$R"
sh firmware/absichern.sh
sh tests/alle_tests.sh
cd firmware
CC=x86_64-w64-mingw32-gcc
"$CC" -O2 -shared engine.c -o winbuild/libengine.dll -lm
"$CC" -O2 -DSIMULATE -DFEAT_KSP=1 -DFEAT_BMW_DIAG=1 -shared engine.c hw/tpu.c hw/fw.c hw/adc.c hw/io.c hw/out.c hw/func.c hw/etc.c hw/lambda.c hw/knock.c hw/kline.c hw/can.c hw/save.c hw/ksp.c hw/protect.c hw/nk.c hw/gpo.c hw/serie.c hw/fahr.c hw/diag.c hw/obd.c hw/bus.c hw/saugrohr.c hw/revmatch.c hw/model.c -lm -o winbuild/libfw.dll
cd "$R"
for f in ui.html params.py params_help.py erklaerung.py grenzen.py herkunft.py tuner.py sprache.py englisch.json tune.py cal.py sim.py nativelib.py demo_sim.py hfm_kennlinien.py candef.py momente.py gpo.py; do cp "firmware/$f" "$B/bundle/"; done
mkdir -p "$B/bundle/hw" "$B/bundle/winbuild"
cp firmware/hw/test_hw.py "$B/bundle/hw/"
cp firmware/winbuild/libengine.dll firmware/winbuild/libfw.dll firmware/winbuild/README.txt "$B/bundle/winbuild/"
cp firmware/winbuild/Tuner_Demo_starten.bat firmware/winbuild/Tuner_starten.bat firmware/winbuild/LIESMICH.txt firmware/winbuild/README_EN.txt "$B/bundle/"
cp LICENSE LIZENZEN_DRITTER.md HAFTUNG.md "$B/bundle/"
printf 'python runtime SHA256: %s\npyserial wheel SHA256: %s\n' "$PYTHON_SHA" "$SERIAL_SHA" > "$B/bundle/DEPENDENCY_SHA256.txt"
python3 - "$B/bundle" "$OUT/MS45.2_Tuner_v0.$VERSION.0_Windows.zip" <<'PY2'
import pathlib,sys,zipfile
root=pathlib.Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(root.rglob('*')):
        if p.is_file(): z.write(p,p.relative_to(root))
# Inspect the actual deliverable, not just the temporary staging directory.
required = {'python/python.exe', 'python/LICENSE.txt',
            'python/Lib/site-packages/pyserial-3.5.dist-info/METADATA',
            'python/Lib/site-packages/pyserial-3.5.dist-info/RECORD',
            'python/Lib/site-packages/serial/__init__.py',
            'THIRD_PARTY_LICENSES/pyserial-3.5-LICENSE.txt',
            'winbuild/libengine.dll', 'winbuild/libfw.dll',
            'Tuner_Demo_starten.bat', 'LICENSE', 'DEPENDENCY_SHA256.txt'}
with zipfile.ZipFile(sys.argv[2]) as z:
    missing = required.difference(z.namelist())
    if missing:
        raise SystemExit('Missing package entries: '+', '.join(sorted(missing)))
    corrupt = z.testzip()
    if corrupt:
        raise SystemExit('Corrupt package entry: '+corrupt)
    import hashlib
    name = 'THIRD_PARTY_LICENSES/pyserial-3.5-LICENSE.txt'
    if hashlib.sha256(z.read(name)).hexdigest() != 'f91cb9813de6a5b142b8f7f2dede630b5134160aedaeaf55f4d6a7e2593ca3f3':
        raise SystemExit('Incorrect pySerial license in package')
    print('ZIP contents, CRC and upstream license verified.')
PY2
cp MS45.2_Abbild_bauen.html "$OUT/MS45.2_ImageBuilder_v0.$VERSION.0.html"
cp CHANGELOG.md HAFTUNG.md LIZENZEN_DRITTER.md LICENSE "$OUT/"
cp release/WINDOWS_TEST.md "$OUT/"
cd "$OUT"
sha256sum MS45.2_* CHANGELOG.md HAFTUNG.md LIZENZEN_DRITTER.md LICENSE WINDOWS_TEST.md > SHA256SUMS.txt
sha256sum -c SHA256SUMS.txt
echo "Candidate files: $OUT — only after Windows test and review should a maintainer draft a prerelease."
