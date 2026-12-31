#!/bin/sh
# Ein Durchlauf: alles bauen und danach pruefen. Bricht ab, sobald ein Schritt fehlschlaegt.
# Aufruf:  sh firmware/absichern.sh      Braucht Linux oder WSL mit gcc, clang, lld, llvm und python3.
set -e
W=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); export PYTHONPATH="$W"
schritt() { echo "== $1 =="; shift; "$@" >"$T/log" 2>&1 && echo ok || { tail -20 "$T/log"; exit 1; }; }
bau() { cd "$W/flash" && sh standalone_build.sh; }
host() { cd "$W/hw" && gcc -O3 -Wall -Wextra -DSIMULATE -DFEAT_BMW_DIAG=1 -DFEAT_KSP=1 -shared -fPIC ../engine.c tpu.c fw.c adc.c io.c out.c func.c etc.c lambda.c knock.c kline.c can.c save.c ksp.c protect.c nk.c gpo.c serie.c fahr.c diag.c obd.c bus.c saugrohr.c revmatch.c model.c -lm -o libfw.so && gcc -O2 -shared -fPIC ../engine.c -o ../libengine.so; }
html() { cd "$W" && python3 flash/make_standalone_image.py --html flash/standalone.bin ../MS45.2_Abbild_bauen.html; }
schritt "1/4 Firmware bauen (Groessen werden vom Linker geprueft)" bau
schritt "2/4 Host-Bibliotheken bauen" host
schritt "3/4 HTML-Abbild" html
echo "== 4/4 Pruefungen =="
cd "$W" && python3 werkzeug/pruefe_build.py
rm -rf "$T"
