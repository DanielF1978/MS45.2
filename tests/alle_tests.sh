#!/bin/sh
# Alle Tests, oder nur die genannten:  sh tests/alle_tests.sh [hw can test_kline.py ...]
# Braucht Linux oder WSL mit gcc, clang, lld, llvm und python3 mit dem Paket unicorn. Vorher: sh firmware/absichern.sh
# Ergebnisse stehen in tests/ergebnis/. Rueckgabe 0 = alles gut.
cd "$(dirname "$0")" || exit 1
export PYTHONPATH=../firmware:../firmware/hw:.
O=ergebnis; mkdir -p $O
[ -f ../firmware/flash/standalone.elf ] || { echo "Erst bauen: sh firmware/absichern.sh"; exit 1; }
Q="../engine.c tpu.c fw.c adc.c io.c out.c func.c etc.c lambda.c knock.c kline.c can.c save.c ksp.c protect.c nk.c gpo.c serie.c fahr.c diag.c obd.c bus.c saugrohr.c revmatch.c model.c"
eins() {      # Name, Befehl
  n=$1; shift
  if "$@" >$O/$n.txt 2>&1 && ! grep -q "FEHL" $O/$n.txt; then echo "ok    $n"; else echo "FEHL  $n (siehe tests/$O/$n.txt)"; echo $n >>$O/fehler; fi
}
sv() {        # Speichern im EEPROM gibt es nur mit FEAT_KSP = 0: eigene Bibliothek in einer Kopie
  T=$(mktemp -d); cp -r ../firmware "$T/"; cp -r . "$T/tests"
  (cd "$T/firmware/hw" && gcc -O2 -DSIMULATE -DFEAT_BMW_DIAG=1 -DFEAT_KSP=0 -shared -fPIC $Q -lm -o libfw.so && cd "$T/tests" && python3 test_sv.py); r=$?; rm -rf "$T"; return $r
}
kern() {      # Motorkern als PowerPC-Code gegen das PC-Ergebnis
  clang --target=powerpc-none-eabi -mcpu=601 -msoft-float -Os -ffreestanding -fno-builtin -nostdlib -c ../firmware/engine.c -o /tmp/engine_ppc.o &&
  ld.lld -Ttext=0x10000 -e ec_init /tmp/engine_ppc.o -o /tmp/engine_ppc.elf && llvm-objcopy -O binary -j .text -j .ftext -j .ramtext /tmp/engine_ppc.elf /tmp/engine_ppc.bin && python3 ppc_bench.py
}
ALLE="hw io cyl kline paar etc lk klopf cam vvt hfm can getriebe zwischengas sport gang aus sv schutz nk serie bus fahr diag saugrohr revmatch ksp ui gpo tausch adx sprache release_scope flash standalone bench fuel sim torture recover wheels kern"
if [ "$1" != --eins ]; then      # vier Tests zugleich
  rm -f $O/fehler
  echo ${@:-$ALLE} | tr ' ' '\n' | xargs -P ${JOBS:-4} -n 1 sh alle_tests.sh --eins
  [ ! -f $O/fehler ] && echo "Alles gut." && exit 0
  echo "$(wc -l <$O/fehler) Test(s) mit Fehler."; exit 1
fi
t=${2#test_}; t=${t%.py}
case $t in
  sv) eins sv sv ;;
  kern) eins kern kern ;;
  hw) eins hw python3 ../firmware/hw/test_hw.py ;;
  sim) eins sim python3 ../firmware/sim.py ;;
  bench) eins bench python3 bench_standalone.py --pruefen ;;
  standalone) eins standalone python3 test_standalone.py ../firmware/flash/standalone.bin ;;
  fuel|torture|recover|wheels) eins $t python3 $t.py ;;
  *) eins $t python3 test_$t.py ;;
esac
exit 0
