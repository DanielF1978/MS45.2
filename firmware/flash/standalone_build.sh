#!/bin/sh
# Baut die Firmware ohne Seriensoftware. Auf Hardware noch nie geprueft.
# Baut absichtlich mit allen Bausteinen (FEAT) an: hier ist genug Platz fuer alle MS45-Modelle.
set -e
CAL=${1:+$(realpath "$1")}
cd "$(dirname "$0")"
(cd .. && gcc -O2 -shared -fPIC engine.c -o libengine.so)
(cd ../hw && gcc -O2 -DSIMULATE $SIMFEAT -shared -fPIC ../engine.c tpu.c fw.c adc.c io.c out.c func.c etc.c lambda.c knock.c kline.c can.c save.c ksp.c protect.c nk.c gpo.c serie.c fahr.c diag.c obd.c bus.c saugrohr.c revmatch.c model.c -lm -o libfw.so)
python3 gen_cal.py $CAL
C="clang --target=powerpc-none-eabi -mcpu=601 -msoft-float -O2 -ffreestanding -fno-builtin -nostdlib -Wall -Wextra -DFEAT_BMW_DIAG=1 -DFEAT_KSP=1 $FEAT"
A="clang --target=powerpc-none-eabi -mcpu=601 -msoft-float"
$C -c standalone_start.S -o standalone_start.o
$C -c standalone_stubs.S -o standalone_stubs.o
for f in app_standalone.c mu.c spi.c calibration.c ../engine.c ../hw/fw.c ../hw/tpu.c ../hw/adc.c ../hw/io.c ../hw/out.c ../hw/func.c ../hw/etc.c ../hw/lambda.c ../hw/knock.c ../hw/kline.c ../hw/can.c ../hw/save.c ../hw/ksp.c fl.c ../hw/protect.c ../hw/nk.c ../hw/gpo.c ../hw/serie.c ../hw/fahr.c ../hw/diag.c ../hw/obd.c ../hw/bus.c ../hw/saugrohr.c ../hw/revmatch.c; do
  case $f in
    ../engine.c|../hw/fw.c|../hw/tpu.c|fl.c) O=-Os; T= ;;
    app_standalone.c|../hw/adc.c|../hw/io.c) O=-O2; T= ;;
    *) O=-O2; T= ;;
  esac
  o=$(basename ${f%.c})
  $C $O -I. -S $f -o $o.s
  python3 kurz.py $o.s $o.k.s $T
  $A -c $o.k.s -o $o.o
done
python3 kurz.py --ende ende.s *.k.s
$A -c ende.s -o ende.o
rm -f *.s
ld.lld -T standalone.ld standalone_start.o standalone_stubs.o app_standalone.o mu.o spi.o calibration.o engine.o fw.o tpu.o adc.o io.o out.o func.o etc.o lambda.o knock.o kline.o can.o save.o ksp.o fl.o protect.o nk.o gpo.o serie.o fahr.o diag.o obd.o bus.o saugrohr.o revmatch.o ende.o -o standalone.elf
llvm-objcopy -O binary --gap-fill 0xff -j .e_app -j .f01 -j .f02 -j .f03 -j .f04 -j .f05 -j .f06 -j .f07 -j .f08 -j .f09 -j .f10 -j .f11 -j .f12 -j .f13 -j .ram -j .flash -j .flash2 standalone.elf standalone.bin
llvm-size -A standalone.elf | grep -E "^\.(e_app|f0|f1|ram|flash|bss)"
python3 - <<'EOF'
import subprocess
out = subprocess.run(['llvm-objdump','-t','standalone.elf'], capture_output=True, text=True).stdout
for n in ('__stack_top','__ram_src','__ram_dst','__ram_len','__bss_start','__bss_end'):
    for l in out.splitlines():
        if ' '+n in l or l.endswith(n):
            print(l); break
EOF
